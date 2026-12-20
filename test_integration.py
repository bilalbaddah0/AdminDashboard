"""Run offline before launching Web Bloom. Requires free loopback ports 8740 and 8741."""
import server,access,tempfile,threading,shutil,http.client,json,secrets,subprocess,time
from pathlib import Path
from contextlib import closing
def check(port,url,code,cookie='',payload=None):
    with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=7)) as conn:
        headers={'Cookie':cookie,'Origin':f'http://127.0.0.1:{port}','Content-Type':'application/json','X-WebBloom':'manager' if port==8741 else 'local'}
        conn.request('POST' if payload else 'GET',url,json.dumps(payload) if payload else None,headers)
        r=conn.getresponse()
        body=r.read()
        assert r.status==code,(url,r.status,body[:200])
        return (body,r.getheader('Set-Cookie','').split(';')[0])
def run():
    with tempfile.TemporaryDirectory(dir=server.ROOT) as d,server.ThreadingHTTPServer((server.BASE,server.PORT),server.Handler) as http:
        folder=Path(d)
        server.DB=folder/'test.sqlite3'
        server.init()
        shutil.copytree(server.ROOT/'Control',folder/'bin',ignore=shutil.ignore_patterns('local-data','iis-data','IIS.mode'))
        threading.Thread(target=http.serve_forever,daemon=True).start()
        proc=subprocess.Popen(['dotnet',str(folder/'bin'/'WebBloom.dll')],cwd=folder)
        try:
            password=secrets.token_urlsafe(25)
            user={'name':'test-owner','password':password}
            token=check(8740,'/api/setup',200,payload=user)[1]
            for n in range(45):
                try:check(8741,'/api/manager',401);break
                except ConnectionRefusedError:time.sleep(.15)
            def request(obj,code=200):return check(8741,'/api/manager',code,token,obj)
            def items():return json.loads(check(8741,'/api/manager',200,token)[0])['items']
            assert items()==[]
            monitored=json.loads(check(8741,'/api/manager',200,token)[0])['monitored']
            assert {s['id'] for s in monitored}==set(server.SITES)
            assert all(s['state']=='monitored' and 'note' not in s for s in monitored)
            request(dict(action='delete',id='artisaura',confirm='artisaura',version=''),409)
            check(8740,'/api/controls',409,token,dict(action='pause',id='artisaura',confirm='artisaura',version=''))

            sample='test-cafe'
            request(dict(id=sample,action='create',name='Demo cafe',message='Welcome',style='forest'))
            def preview(status):return check(8741,'/preview/'+sample,status)[0]
            assert b'Welcome' in preview(200)
            request(dict(action='pause',confirm='wrong',id=sample,version=items()[0]['version']),409)
            for action,code in [('pause',503),('resume',200),('delete',404),('restore',503),('resume',200)]:
                request(dict(action=action,id=sample,confirm=sample,version=items()[0]['version']))
                preview(code)
            client=dict(name='demo-client',password=secrets.token_urlsafe(21),grants={},enabled=True)
            check(8740,'/api/account',200,token,client)
            session=check(8740,'/api/login',200,payload=client)[1]
            check(8741,'/api/manager',403,session)
            check(8740,'/api/logout',200,token,{'end':True})
            check(8741,'/api/manager',403,token)
            print('Passed HTTP lifecycle, owner login, client denial and logout.')
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            http.shutdown()
if __name__=='__main__':run()
