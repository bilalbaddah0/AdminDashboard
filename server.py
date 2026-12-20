"""Loopback-only Web Bloom console. No server management or deployment credentials."""
import portfolio,access,iis_bridge
from monitor import ROOT,SITES,probe
import threading,time,json,sqlite3,concurrent.futures,mimetypes,urllib.parse
from contextlib import contextmanager,closing
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
PORT=8740
BASE='127.0.0.1'
PUBLIC=ROOT/'public'
DB=ROOT/'checks.sqlite3'
lock=threading.Lock()
active=set()
@contextmanager
def db():
    with closing(sqlite3.connect(DB,timeout=15)) as conn, conn:
        yield conn
def init():
    with db() as c:
        portfolio.install(c)
        access.install(c)
        c.executescript('''
        CREATE TABLE IF NOT EXISTS checks(seq INTEGER PRIMARY KEY,id TEXT,checked INTEGER,data TEXT);
        CREATE INDEX IF NOT EXISTS sid ON checks(id,seq DESC);
        CREATE TABLE IF NOT EXISTS actions(seq INTEGER PRIMARY KEY,id TEXT,ts INTEGER,mode TEXT);
        CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY, note TEXT NOT NULL);
        ''')
def check(key):
    try:
        r=probe(key)
        with db() as c:
            c.execute('INSERT INTO checks(id,checked,data) VALUES(?,?,?)',(key,r['checked'],json.dumps(r)))
            c.execute('DELETE FROM checks WHERE id=? AND seq NOT IN (SELECT seq FROM checks WHERE id=? ORDER BY seq DESC LIMIT 100)',(key,key))
    finally:
        with lock:active.discard(key)
pool=concurrent.futures.ThreadPoolExecutor(5)
def start(key=None):
    with lock,db() as c:
        waiting=[]
        for k in ([key] if key else SITES):
            recent=c.execute('SELECT MAX(checked) FROM checks WHERE id=?',(k,)).fetchone()[0] or 0
            if k not in active and time.time()-recent>=10:
                active.add(k)
                waiting.append(k)
                pool.submit(check,k)
        return len(waiting)
def snapshot():
    with lock:busy=list(active)
    with db() as c:
        events=[dict(id=k,ts=t,mode=m) for k,t,m in c.execute('SELECT id,ts,mode FROM actions ORDER BY seq DESC LIMIT 200')]
        notes=dict(c.execute('SELECT id,note FROM notes'))
        profiles=portfolio.read(c)
        edits=portfolio.history(c)
        items=[]
        for k,s in SITES.items():
            history=[json.loads(x[0]) for x in c.execute('SELECT data FROM checks WHERE id=? ORDER BY seq DESC LIMIT 12',(k,))]
            last=c.execute('SELECT mode FROM actions WHERE id=? ORDER BY seq DESC LIMIT 1',(k,)).fetchone()
            items.append(dict(**s,profile=profiles.get(k,portfolio.DEFAULT),history=history,mode=last[0] if last else 'normal',note=notes.get(k,'')))
    return {'items':items,'events':events,'edits':edits,'busy':busy}
def save(payload):
    k=payload.get('id')
    if not isinstance(k,str) or k not in SITES:raise ValueError()
    with db() as c:
        if 'profile' in payload:
            portfolio.save(c,k,payload['profile'])
        elif 'mode' in payload:
            mode=payload['mode']
            if mode not in ('normal','maintenance','suspended'):raise ValueError()
            c.execute('INSERT INTO actions(id,ts,mode) VALUES(?,?,?)',(k,int(time.time()),mode))
        else:
            note=payload.get('note')
            if not isinstance(note,str) or len(note)>1000:raise ValueError()
            c.execute('INSERT OR REPLACE INTO notes VALUES (?,?)',(k,note.strip()))
def safe_host(req):
    return req.headers.get('Host') in ('localhost:'+str(PORT),BASE+':'+str(PORT))
paths={'/':'index.html','/app.js':'app.js','/style.css':'style.css','/sans.woff2':'sans.woff2','/brand.svg':'brand.svg'}
paths.update({"/login":"login.html","/login.js":"login.js","/admin.js":"admin.js","/admin.css":"admin.css"})
paths.update({'/controls.js':'controls.js','/controls.css':'controls.css'})
paths.update({s['image']:s['image'][1:] for s in SITES.values()})
class Handler(BaseHTTPRequestHandler):
    def reply(self,data,kind='application/json',code=200):
        if not isinstance(data,bytes):data=json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type',kind)
        if getattr(self,'cookie',None):self.send_header('Set-Cookie',self.cookie)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','private, max-age=86400' if kind.startswith('font') else 'no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Referrer-Policy','same-origin')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        try:self.wfile.write(data)
        except OSError:pass
    def user(self):
        with db() as c:return access.verify(c,self.headers.get('Cookie'))
    def do_GET(self):
        if not safe_host(self):return self.send_error(403)
        path=urllib.parse.urlsplit(self.path).path
        user=self.user()
        if path=='/api/session':
            with db() as c:return self.reply({'setup':access.setup(c),'authenticated':bool(user),'owner':bool(user and user['admin'])})
        if path=='/api/controls':
            if not user or not user['admin']:return self.reply({'error':'Owner access required'},code=403)
            try:return self.reply(iis_bridge.get(user))
            except iis_bridge.Unavailable as e:return self.reply({'error':str(e)},code=409)
        if path=='/api/sites':
            if not user:return self.reply({'error':'Sign in required'},code=401)
            data=snapshot()
            for item in data['items']:
                for record in item['history']:
                    if record['status']=='planned' and any(h['status']=='online' for h in item['history']):record['status']='attention'
            with db() as c:
                data.update(access.metadata(c,user))
                if not user['admin']:
                    visible={k for k in user['grants'] if access.permitted(c,user,k)}
                    data['items']=[{**{k:s[k] for k in ('name','id','domain','image','history')},'rights':user['grants'][s['id']]} for s in data['items'] if s['id'] in visible]
                    data['busy']=[k for k in data['busy'] if k in visible]
                    data['events']=data['edits']=[]
            return self.reply(data)
        if path=='/' and not user:path='/login'
        if path.startswith('/img/') and (not user or (not user['admin'] and not self.can_view_image(user,path))):return self.send_error(403)
        if path not in paths:return self.send_error(404)
        p=PUBLIC/paths[path]
        if not p.is_file() or not p.resolve().is_relative_to(PUBLIC):return self.send_error(404)
        mime={'.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.html':'text/html; charset=utf-8','.woff2':'font/woff2'}.get(p.suffix,mimetypes.guess_type(str(p))[0])
        self.reply(p.read_bytes(),mime)
    def can_view_image(self,user,path):
        with db() as c:return any(s['image']==path and access.permitted(c,user,k) for k,s in SITES.items())
    def do_POST(self):
        if not safe_host(self) or self.headers.get('Origin')!='http://'+self.headers['Host'] or self.headers.get_content_type()!='application/json' or self.headers.get('X-WebBloom')!='local':
            return self.send_error(403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<2 or size>12000:raise ValueError()
            obj=json.loads(self.rfile.read(size))
            if not isinstance(obj,dict):raise ValueError()
            with db() as c:
                if self.path in ('/api/setup','/api/login'):
                    token=access.login(c,obj,self.path=='/api/setup')
                    self.cookie=access.COOKIE+'='+token+'; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800'
                    return self.reply({'ok':True})
                user=access.verify(c,self.headers.get('Cookie'))
                if not user:raise access.Denied('Sign in required.',401)
                key=obj.get('id')
                if key is not None and (not isinstance(key,str) or key not in SITES):raise ValueError()
                if self.path=='/api/logout':
                    iis_bridge.disconnect(user)
                    c.execute('DELETE FROM sessions WHERE digest=?',(user['digest'],))
                    self.cookie=access.COOKIE+'=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict'
                elif self.path=='/api/password':access.change_password(c,user,obj)
                elif self.path=='/api/check':
                    if not access.permitted(c,user,key,'check'):raise access.Denied()
                    return self.reply({'started':start(key)})
                elif self.path=='/api/ticket' and key:
                    if not access.permitted(c,user,key,'requests'):raise access.Denied()
                    action=obj.get('request')
                    if action not in ('pause','resume','renew','support'):raise ValueError()
                    c.execute('BEGIN IMMEDIATE')
                    if c.execute("SELECT 1 FROM tickets WHERE actor=? AND id=? AND request=? AND status='Open'",(user['name'],key,action)).fetchone():raise access.Denied('This request is already open.',409)
                    c.execute("INSERT INTO tickets(ts,actor,id,request,status) VALUES(?,?,?,?,'Open')",(int(time.time()),user['name'],key,action))
                    access.log(c,user['name'],'Requested '+action+' · '+key)
                elif not user['admin']:raise access.Denied()
                elif self.path=='/api/connect':
                    if obj.get('disconnect') is True:
                        iis_bridge.disconnect(user)
                        return self.reply({'mode':'offline','entries':{}})
                    if not obj.get('code'):raise ValueError()
                    return self.reply(iis_bridge.get(user,obj['code']))
                elif self.path=='/api/controls':
                    updated=iis_bridge.apply(user,obj)
                    access.log(c,user['name'],'IIS · '+obj['action']+' · '+key)
                    c.commit()
                    return self.reply(updated)
                elif self.path=='/api/resolve':
                    seq=obj.get('seq')
                    if type(seq)!=int or not c.execute("UPDATE tickets SET status='Closed' WHERE seq=? AND status='Open'",(seq,)).rowcount:raise ValueError()
                    access.log(c,user['name'],'Closed request #'+str(seq))
                elif self.path=='/api/account':access.account(c,user['name'],obj,SITES)
                elif self.path=='/api/license' and key:access.license_action(c,user['name'],key,obj)
                elif self.path=='/api/local':save(obj)
                else:return self.send_error(404)
                c.commit()
            return self.reply({'saved':True})
        except iis_bridge.Unavailable as e:return self.reply({'error':str(e)},code=409)
        except access.Denied as e:return self.reply({'error':e.reason},code=e.code)
        except (TypeError,ValueError,KeyError,OverflowError):self.reply({'error':'Check the fields and refresh if the record has changed.'},code=400)

    def log_message(self,*a):pass
def serve(open_browser=False, refresh=True):
    init()
    with ThreadingHTTPServer((BASE,PORT),Handler) as http:
        with db() as c:
            last=c.execute('SELECT MAX(checked) FROM checks').fetchone()[0] or 0
        if refresh and time.time()-last>300:
            start()
        url=f'http://{BASE}:{PORT}/'
        print('Web Bloom running at',url,flush=True)
        print('Keep this window open. Press Ctrl+C to stop the local dashboard.',flush=True)
        if open_browser:
            import webbrowser
            threading.Timer(0.4,webbrowser.open,args=(url,)).start()
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__=='__main__':
    serve()
