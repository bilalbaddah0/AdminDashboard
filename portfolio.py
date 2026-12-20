"""Business records for monitored sites, independent of network checks and IIS."""
from datetime import date
import json, time

DEFAULT = dict(kind='demo', client='', renewal='', billing='none', amount='', period='monthly', version=0)
def install(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS profiles(id TEXT PRIMARY KEY, details TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS edits(seq INTEGER PRIMARY KEY, id TEXT, ts INTEGER, detail TEXT);
    """)

def read(c):
    return {k:json.loads(v) for k,v in c.execute('SELECT id,details FROM profiles')}

def history(c):
    return [dict(id=k,ts=t,detail=d) for k,t,d in c.execute('SELECT id,ts,detail FROM edits ORDER BY seq DESC LIMIT 150')]

def save(c, key, obj):
    import re
    if not isinstance(obj,dict) or set(obj)!=set(DEFAULT):raise ValueError()
    if any(not isinstance(obj[k],str) for k in DEFAULT if k!='version'):raise ValueError()
    if obj['kind'] not in ('real','demo') or obj['period'] not in ('monthly','yearly','once'):raise ValueError()
    if obj['billing'] not in ('none','pending','paid','overdue'):raise ValueError()
    if len(obj['client'])>90 or not obj['client'].isprintable() and obj['client']:raise ValueError()
    if obj['renewal'] and date.fromisoformat(obj['renewal']).isoformat()!=obj['renewal']:raise ValueError()
    if obj['amount'] and not re.fullmatch(r'[0-9]{1,7}(?:\.[0-9]{1,2})?',obj['amount']):raise ValueError()
    c.execute('BEGIN IMMEDIATE')
    before=read(c).get(key,DEFAULT)
    if before['version']!=obj['version']:raise ValueError()
    if before==obj:return
    detail='Moved to '+obj['kind']+' websites' if before['kind']!=obj['kind'] else 'Updated client or billing record'
    c.execute('INSERT OR REPLACE INTO profiles VALUES (?,?)',(key,json.dumps(dict(obj,version=before['version']+1))))
    c.execute('INSERT INTO edits(id,ts,detail) VALUES (?,?,?)',(key,int(time.time()),detail))

