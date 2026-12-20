"""Test the extracted dashboard with a disposable store and mock IIS on loopback."""
import os, sys, subprocess, tempfile, zipfile
from pathlib import Path

def exercise():
    import server, json, threading, secrets, http.client, contextlib
    assert server.ROOT == Path.cwd() and (server.ROOT/'VPS.mode').is_file()
    items={k:dict(id=k,domain=v['domain'],state='running',version='a') for k,v in server.SITES.items()}
    token=secrets.token_hex(32).upper()
    class Mock(server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path!='/api/manager' or self.headers['X-Session']!=token or self.headers['X-WebBloom']!='manager':
                return self.send_error(403)
            if self.command=='GET':
                result=dict(iis=True,readOnly=False,items=list(items.values()))
            else:
                assert self.headers['Origin']=='http://127.0.0.1:8742'
                payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                i=items[payload['id']]
                assert i['id']==payload['confirm'] and i['version']==payload['version']
                i['state']=dict(pause='paused',resume='running',delete='deleted',restore='paused')[payload['action']]
                i['version']+='x'
                result={'saved':True}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
        do_POST=do_GET
    with server.ThreadingHTTPServer((server.BASE,8742),Mock) as mock,server.ThreadingHTTPServer((server.BASE,0),server.Handler) as web:
        server.PORT=web.server_port
        server.init()
        for s in [mock,web]:threading.Thread(target=s.serve_forever,daemon=True).start()
        cookie=''
        def request(path,body=None,expected=200):
            nonlocal cookie
            with contextlib.closing(http.client.HTTPConnection(server.BASE,server.PORT,timeout=6)) as c:
                headers={'Origin':f'http://127.0.0.1:{server.PORT}','Content-Type':'application/json','Cookie':cookie,'X-WebBloom':'local'}
                c.request('POST' if body else 'GET','/api/'+path,json.dumps(body) if body else None,headers)
                r=c.getresponse()
                assert r.status==expected,(r.status,path)
                if r.getheader('Set-Cookie'):cookie=r.getheader('Set-Cookie').split(';')[0]
                return json.loads(r.read())
        try:
            assert request('session')['setup']
            request('setup',dict(name='test-operator',password=secrets.token_hex(16)))
            assert len(request('sites')['items'])==len(server.SITES)
            request('connect',{'code':'Z'*64},409)
            request('connect',{'code':('F' if token[0]!='F' else 'E')+token[1:]},409)
            clients=request('connect',{'code':token})
            assert clients['mode']=='live' and len(clients['entries'])==len(server.SITES)
            for action in ('pause','delete','restore','resume'):
                for k in ('artisaura','mellas'):
                    clients=request('controls',dict(id=k,confirm=k,version=clients['entries'][k]['version'],action=action))
            assert all(x['state']=='running' for x in items.values())
            assert len([i for i in items.values() if i['version']!='a'])==2
            request('logout',{'end':True})
            request('controls',expected=403)
            assert not server.active
            print('Passed bundled dashboard over HTTP, mock IIS, wrong key rejection, all matches, two-site lifecycle, logout')
        finally:
            web.shutdown()
            mock.shutdown()

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--inside':
        exercise()
    else:
        root=Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(dir=root) as d,zipfile.ZipFile(root/'WebBloom-Dashboard-VPS.zip') as z:
            z.extractall(d)
            work=Path(d)/'WebBloom-Dashboard'
            subprocess.run([str(work/'runtime/python.exe'),'-B','-X','utf8',str(Path(__file__).resolve()),'--inside'],cwd=work,check=True)

