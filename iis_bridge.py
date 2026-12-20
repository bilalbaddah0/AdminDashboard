"""Only an existing private loopback connection to the IIS controller is supported."""
from contextlib import closing
from http.client import HTTPConnection,HTTPException
from threading import Lock
import json,re,time
from monitor import SITES

sessions={}
lock=Lock()
class Unavailable(Exception):pass

def disconnect(user):
    with lock:sessions.pop(user['digest'],None)

def call(token,body=None):
    headers={'X-WebBloom':'manager','X-Session':token,'Content-Type':'application/json','Origin':'http://127.0.0.1:8742'}
    try:
        with closing(HTTPConnection('127.0.0.1',8742,timeout=90 if body else 6)) as conn:
            conn.request('POST' if body else 'GET','/api/manager',json.dumps(body) if body else None,headers)
            r=conn.getresponse()
            if r.status!=200:
                if r.status==409:raise Unavailable('State changed or IIS refused the action. Refresh and check the site.')
                raise Unavailable('Controller unavailable or session expired.')
            result=json.loads(r.read(2_000_000))
            if not isinstance(result,dict):raise ValueError()
            return result
    except (OSError,ValueError,HTTPException):
        raise Unavailable('No confirmed IIS response. Check the controller before retrying.') from None

def state(token):
    r=call(token)
    if r.get('iis') is not True or type(r.get('readOnly'))!=bool or not isinstance(r.get('items'),list):
        raise Unavailable('Unexpected controller response.')
    entries={}
    for s in r['items']:
        if not isinstance(s,dict) or not isinstance(s.get('id'),str):raise Unavailable('Unexpected site record.')
        k=s['id']
        if k not in SITES:continue
        if s.get('domain')!=SITES[k]['domain'] or k in entries:raise Unavailable('Website identity mismatch.')
        if s.get('state') not in ('running','paused','deleted','unmatched') or not isinstance(s.get('version'),str):
            raise Unavailable('Invalid IIS state.')
        entries[k]={'state':s['state'],'version':s['version']}
    if len(entries)!=len(SITES):raise Unavailable('Incomplete site inventory.')
    return dict(mode='review' if r['readOnly'] else 'live',entries=entries)

def get(user,token=None):
    if not user['admin']:raise Unavailable('Owner access required.')
    now=time.monotonic()
    with lock:
        for k in list(sessions):
            if sessions[k][1]<=now:del sessions[k]
        if token is None:token=sessions.get(user['digest'],(None,))[0]
    if not token:return {'mode':'offline','entries':{}}
    if not isinstance(token,str) or not re.fullmatch('[A-F0-9]{64}',token):raise Unavailable('Enter the controller session code.')
    try:result=state(token)
    except Unavailable:
        disconnect(user)
        raise
    with lock:sessions[user['digest']]=(token,now+900)
    return result

def apply(user,obj):
    op=obj.get('action')
    k=obj.get('id')
    if op not in ('resume','pause','delete','restore') or not isinstance(k,str) or k not in SITES or obj.get('confirm')!=k:raise ValueError()
    current=get(user)
    item=current['entries'].get(k)
    expected={'resume':'paused','pause':'running','delete':'paused','restore':'deleted'}[op]
    if current['mode']!='live' or not item:raise Unavailable('Connect a writable IIS controller first.')
    if item['version']!=obj.get('version') or item['state']!=expected:raise Unavailable('Website state changed. Refresh first.')
    with lock:token=sessions[user['digest']][0]
    body=dict(id=k,action=op,confirm=k,version=item['version'])
    if call(token,body).get('saved') is not True:raise Unavailable('IIS did not confirm this change.')
    updated=state(token)
    if updated['entries'][k]['state']!={'resume':'running','pause':'paused','delete':'deleted','restore':'paused'}[op]:
        raise Unavailable('IIS state could not be confirmed. Refresh before retrying.')
    return updated

