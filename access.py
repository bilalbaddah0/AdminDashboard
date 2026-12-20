"""Local account store. Authorize from current grants and dates on every request."""
from datetime import date
import hashlib,hmac,secrets,sqlite3,time,re,json,threading
from http.cookies import SimpleCookie
from collections import deque

COOKIE='wbAdmin'
class Denied(Exception):
    def __init__(self,reason='Access denied',code=403):
        self.reason=reason
        self.code=code

def install(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,hash BLOB,salt BLOB,role TEXT,enabled INTEGER,grants TEXT);
    CREATE TABLE IF NOT EXISTS sessions(digest BLOB PRIMARY KEY,username TEXT,until INTEGER);
    CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY,ts INTEGER,actor TEXT,detail TEXT);
    CREATE TABLE IF NOT EXISTS licenses(id TEXT PRIMARY KEY,start TEXT,end TEXT,revoked INTEGER);
    CREATE TABLE IF NOT EXISTS tickets(seq INTEGER PRIMARY KEY,ts INTEGER,actor TEXT,id TEXT,request TEXT,status TEXT);
    """)

def log(c,user,detail):
    c.execute('INSERT INTO audit(ts,actor,detail) VALUES(?,?,?)',(int(time.time()),user,detail))

def digest(token):
    return hashlib.sha256(token.encode()).digest()

def verify(c,raw):
    cookie=SimpleCookie()
    try:
        cookie.load(raw or '')
        token=cookie[COOKIE].value
    except Exception:return None
    row=c.execute('SELECT name,role,grants FROM users JOIN sessions ON users.name=sessions.username WHERE enabled=1 AND until>? AND digest=?',(time.time(),digest(token))).fetchone()
    if row:return dict(name=row[0],admin=row[1]=='owner',grants=json.loads(row[2]),digest=digest(token))

def encode(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)

def password_hash(password):
    if not isinstance(password,str) or not 8<=len(password)<=256:raise Denied('Use 8 to 256 characters for the password.',400)
    salt=secrets.token_bytes(16)
    return encode(password,salt),salt

def setup(c):return not c.execute('SELECT 1 FROM users LIMIT 1').fetchone()
attempts=deque()
auth_lock=threading.Lock()
def login(c,obj,first):
    name=obj.get('name')
    password=obj.get('password')
    if not isinstance(name,str) or not isinstance(password,str) or len(password)>256:raise Denied('Invalid input.',400)
    name=name.strip().lower()
    with auth_lock:
        now=time.monotonic()
        while attempts and now-attempts[0]>60:attempts.popleft()
        if len(attempts)>=8:raise Denied('Too many attempts. Try again in a minute.',429)
        if first:
            c.execute('BEGIN IMMEDIATE')
            if not setup(c):raise Denied('An owner already exists. Sign in instead.',409)
            if not re.fullmatch('[a-z0-9][a-z0-9._@-]{2,69}',name):raise Denied('Use a username or email with 3 to 70 characters.',400)
            c.execute('INSERT INTO users VALUES(?,?,?,"owner",1,?)',(name,*password_hash(password),'{}'))
            log(c,name,'Created owner account')
        else:
            row=c.execute('SELECT hash,salt,enabled FROM users WHERE name=?',(name,)).fetchone()
            expected,salt,active=row or (bytes(32),bytes(16),0)
            if not hmac.compare_digest(encode(password,salt),expected) or not active:
                attempts.append(now)
                raise Denied('Incorrect username or password.',401)
        token=secrets.token_urlsafe(36)
        c.execute('DELETE FROM sessions WHERE until<=?',(time.time(),))
        c.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),name,int(time.time())+8*3600))
        log(c,name,'Signed in')
        c.commit()
        return token

def account(c,actor,obj,sites):
    name=obj.get('name')
    if not isinstance(name,str) or not re.fullmatch('[a-z0-9][a-z0-9._@-]{2,69}',name):raise Denied('Use a username or email with 3 to 70 characters.',400)
    c.execute('BEGIN IMMEDIATE')
    row=c.execute('SELECT role FROM users WHERE name=?',(name,)).fetchone()
    if row and row[0]=='owner':raise Denied()
    if bool(row)!=bool(obj.get('edit')):raise Denied('Account changed or username already in use.',409)
    grants=obj.get('grants')
    enabled=obj.get('enabled')
    if type(enabled)!=bool or not isinstance(grants,dict):raise ValueError()
    for k,v in grants.items():
        if k not in sites or not isinstance(v,list) or not set(v)<=set(('check','requests')):raise ValueError()
    vals=(int(enabled),json.dumps(grants),name)
    if not row:
        c.execute('INSERT INTO users(enabled,grants,name,role,hash,salt) VALUES(?,?,?,"client",?,?)',(*vals,*password_hash(obj.get('password'))))
    else:
        c.execute('UPDATE users SET enabled=?,grants=? WHERE name=?',vals)
        if obj.get('password'):c.execute('UPDATE users SET hash=?,salt=? WHERE name=?',(*password_hash(obj['password']),name))
    c.execute('DELETE FROM sessions WHERE username=?',(name,))
    log(c,actor,('Updated' if row else 'Created')+' account '+name+('' if enabled else ' · disabled'))

def change_password(c,user,obj):
    c.execute('BEGIN IMMEDIATE')
    row=c.execute('SELECT hash,salt FROM users WHERE name=?',(user['name'],)).fetchone()
    old=obj.get('current')
    if not isinstance(old,str) or not hmac.compare_digest(encode(old,row[1]),row[0]):raise Denied('Current password is incorrect.')
    c.execute('UPDATE users SET hash=?,salt=? WHERE name=?',(*password_hash(obj.get('password')),user['name']))
    c.execute('DELETE FROM sessions WHERE username=?',(user['name'],))
    log(c,user['name'],'Changed password and signed out all sessions')

def year(d):
    try:return d.replace(year=d.year+1)
    except ValueError:return d.replace(year=d.year+1,day=28)

def licenses(c):
    today=date.today()
    output={}
    for k,a,b,r in c.execute('SELECT id,start,end,revoked FROM licenses'):
        left=(date.fromisoformat(b)-today).days
        status='Suspended' if r else 'Scheduled' if a>today.isoformat() else 'Expired' if left<=0 else 'Expiring' if left<=30 else 'Active'
        output[k]=dict(start=a,end=b,days=left,status=status,allowed=status in ('Active','Expiring'))
    return output

def license_action(c,actor,k,obj):
    c.execute('BEGIN IMMEDIATE')
    old=licenses(c).get(k)
    op=obj.get('action')
    if (old or {}).get('end','')!=obj.get('expected') or (old or {}).get('status','')!=obj.get('status'):raise Denied('Refresh the license list and try again.',409)
    if op=='issue' and not old:
        a=date.fromisoformat(obj['start'])
        if not 2000<=a.year<=2100:raise ValueError()
        c.execute('INSERT INTO licenses VALUES (?,?,?,0)',(k,a.isoformat(),year(a).isoformat()))
    elif op=='renew' and old and old['status']!='Suspended':
        a=date.fromisoformat(old['start'])
        b=date.fromisoformat(old['end'])
        if b<=date.today():a=b=date.today()
        c.execute('UPDATE licenses SET start=?,end=? WHERE id=?',(a.isoformat(),year(b).isoformat(),k))
    elif old and op in ('suspend','reinstate'):
        c.execute('UPDATE licenses SET revoked=? WHERE id=?',(int(op=='suspend'),k))
    else:raise ValueError()
    log(c,actor,'License · '+op+' · '+k)

def permitted(c,user,k,permission=None):
    if user['admin']:return True
    return k in user['grants'] and (not permission or permission in user['grants'][k]) and licenses(c).get(k,{}).get('allowed',False)

def metadata(c,user):
    d={'user':dict(name=user['name'],admin=user['admin']),'licenses':licenses(c)}
    if user['admin']:
        d['accounts']=[dict(name=n,role=r,enabled=bool(e),grants=json.loads(g)) for n,r,e,g in c.execute('SELECT name,role,enabled,grants FROM users ORDER BY role DESC,name')]
        d['audit']=[dict(ts=t,actor=a,detail=b) for t,a,b in c.execute('SELECT ts,actor,detail FROM audit ORDER BY seq DESC LIMIT 150')]
    else:
        d['licenses']={k:v for k,v in d['licenses'].items() if k in user['grants']}
    d['tickets']=[dict(seq=q,ts=t,actor=a,id=k,request=r,status=s) for q,t,a,k,r,s in c.execute('SELECT * FROM tickets WHERE ? OR actor=? ORDER BY seq DESC LIMIT 100',(user['admin'],user['name'])) if permitted(c,user,k)]
    return d

