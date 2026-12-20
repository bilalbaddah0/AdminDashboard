"""Offline checks. Uses a temporary SQLite file and a private HTTP listener."""
import gc
import http.client
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import server
import monitor

class Dashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=server.ROOT)
        cls.original = server.DB, server.PORT
        server.DB = Path(cls.tmp.name) / 'test.sqlite3'
        server.init()
        cls.http = server.ThreadingHTTPServer((server.BASE,0),server.Handler)
        server.PORT = cls.http.server_port
        cls.thread = threading.Thread(target=cls.http.serve_forever,daemon=True)
        cls.thread.start()
        with server.db() as c:
            token=server.access.login(c,dict(name="tester",password=__import__('secrets').token_urlsafe(30)),True)
        cls.cookie=server.access.COOKIE+'='+token

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join()
        server.DB, server.PORT = cls.original
        gc.collect()
        cls.tmp.cleanup()

    def request(self, path, payload=None, override=None):
        conn = http.client.HTTPConnection(server.BASE, server.PORT, timeout=3)
        headers = {'Cookie':self.cookie,'Origin':f'http://{server.BASE}:{server.PORT}', 'Content-Type':'application/json','X-WebBloom':'local'}
        headers.update(override or {})
        try:
            conn.request('GET' if payload is None else 'POST',path,
                         None if payload is None else json.dumps(payload),headers)
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_controls(self):
        self.assertEqual(json.loads(self.request('/api/controls')[1])['mode'],'offline')
        self.assertEqual(self.request('/api/controls',override={'Cookie':''})[0],403)
        self.assertEqual(self.request('/api/controls',dict(action='pause',id='artisaura',confirm='artisaura',version=''))[0],409)
        items={k:dict(id=k,domain=s['domain'],state='running',version='v1') for k,s in server.SITES.items()}
        def fake(token,body=None):
            if body is not None:
                item=items[body['id']]
                item['state']={'resume':'running','pause':'paused','delete':'deleted','restore':'paused'}[body['action']]
                item['version']+='x'
                return {'saved':True}
            return dict(iis=True,readOnly=False,items=list(items.values()))
        with patch.object(server.iis_bridge,'call',side_effect=fake):
            self.assertEqual(self.request('/api/connect',{'code':'F'*64})[0],200)
            for key in ('artisaura','goudar'):
                def command(op,version=None):
                    return self.request('/api/controls',dict(id=key,confirm=key,action=op,version=version or items[key]['version']))[0]
                self.assertEqual(command('delete'),409)
                self.assertEqual(command('pause','stale'),409)
                for action in ('pause','delete','restore','resume'):
                    self.assertEqual(command(action),200)
            self.assertEqual(self.request('/api/connect',dict(disconnect=True))[0],200)
        self.assertEqual(json.loads(self.request('/api/controls')[1])['mode'],'offline')

    def test_password_minimum(self):
        import secrets
        password=secrets.token_hex(4)
        with patch.object(server,'DB',Path(self.tmp.name)/'passwords.sqlite3'):
            server.init()
            owner=dict(name='owner-test',password=password)
            endpoint='/api/setup'
            self.assertEqual(self.request(endpoint,dict(owner,password=password[:7]))[0],400)
            self.assertEqual(self.request(endpoint,owner)[0],200)
            with server.db() as c:
                token=server.access.login(c,owner,False)
            auth={'Cookie':server.access.COOKIE+'='+token}
            client=dict(name='client-test',enabled=True,grants={})
            for edit in (False,True):
                new=secrets.token_hex(4)
                self.assertEqual(self.request('/api/account',dict(client,edit=edit,password=new[:7]),auth)[0],400)
                self.assertEqual(self.request('/api/account',dict(client,edit=edit,password=new),auth)[0],200)
            change=dict(current=password,password=secrets.token_hex(4))
            self.assertEqual(self.request('/api/password',dict(change,password=change['password'][:7]),auth)[0],400)
            self.assertEqual(self.request('/api/password',change,auth)[0],200)
            self.assertEqual(self.request('/api/login',dict(owner,password=change['password']))[0],200)

    def test_accounts(self):
        import secrets
        from datetime import date,timedelta
        password=secrets.token_urlsafe(24)
        owner=self.cookie
        anonymous={'Cookie':''}
        self.assertEqual(self.request('/api/sites',override=anonymous)[0],401)
        self.assertEqual(self.request('/api/setup',{'name':'second','password':password},anonymous)[0],409)
        k='artisaura'
        account={'name':'client','password':password,'enabled':True,'grants':{k:['requests']}}
        self.assertEqual(self.request('/api/account',account)[0],200)
        with server.db() as c:
            token=server.access.login(c,account,False)
        auth={'Cookie':server.access.COOKIE+'='+token}
        def snapshot():return json.loads(self.request('/api/sites',override=auth)[1])
        self.assertEqual(snapshot()['items'],[])
        issue={'action':'issue','id':k,'start':date.today().isoformat(),'expected':'','status':''}
        self.assertEqual(self.request('/api/license',issue)[0],200)
        self.assertEqual(self.request('/api/license',issue)[0],409)
        self.assertEqual(len(snapshot()['items']),1)
        self.assertNotIn('note',snapshot()['items'][0])
        self.assertNotIn('accounts',snapshot())
        self.assertNotIn('profile',snapshot()['items'][0])
        for target in ['account','local','resolve','license','check','controls','connect']:
            self.assertEqual(self.request('/api/'+target,{'id':k},auth)[0],403)
        ticket={'id':k,'request':'pause'}
        self.assertEqual(self.request('/api/ticket',ticket,auth)[0],200)
        self.assertEqual(self.request('/api/ticket',ticket,auth)[0],409)
        self.assertEqual(self.request('/api/ticket',dict(ticket,id='mellas'),auth)[0],403)
        self.assertEqual(self.request(server.SITES['mellas']['image'],override=auth)[0],403)
        with server.db() as c:
            c.execute('UPDATE licenses SET end=? WHERE id=?',(date.today().isoformat(),k))
        self.assertEqual(snapshot()['licenses'][k]['status'],'Expired')
        self.assertEqual(snapshot()['items'],[])
        self.assertEqual(self.request('/api/ticket',ticket,auth)[0],403)
        self.assertEqual(self.request('/api/license',dict(issue,expected=date.today().isoformat(),status='Expired',action='renew'))[0],200)
        self.assertEqual(snapshot()['licenses'][k]['status'],'Active')
        self.assertEqual(server.access.year(date(2024,2,29)),date(2025,2,28))
        self.assertEqual(self.request('/api/account',dict(account,edit=True,enabled=False,password=''))[0],200)
        self.assertEqual(self.request('/api/sites',override=auth)[0],401)

    def test_business_records(self):
        record=dict(server.portfolio.DEFAULT,kind='real',billing='paid',client='Demo customer',amount='99.50')
        payload={'id':'mellas','profile':record}
        self.assertEqual(self.request('/api/local',payload)[0],200)
        self.assertEqual(self.request('/api/local',payload)[0],400)
        self.assertEqual(next(s for s in server.snapshot()['items'] if s['id']=='mellas')['profile']['kind'],'real')


    def test_sync_adds_new_iis_sites_only(self):
        import sync_sites, tempfile, shutil
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            t=Path(t)
            for f in ['sites.json']:shutil.copyfile(sync_sites.ROOT/f,t/f)
            pub=t/'C/Sites/BusinessWebsites/new-shop/publish'; (pub/'Content').mkdir(parents=True); (pub/'wwwroot/images').mkdir(parents=True)
            (pub/'wwwroot/images/a.jpg').write_bytes(b'x')
            (pub/'Content/catalog.json').write_text(json.dumps({'brand':'New Shop','contactMode':'whatsapp','phone':'96170000001','instagram':'','hero':'/images/a.jpg','products':[{},{}]}))
            st=t/'C/Sites/BusinessWebsites/new-static/site'; st.mkdir(parents=True); (st/'p.jpg').write_bytes(b'x')
            (st/'catalog.json').write_text(json.dumps([{'img':'p.jpg'}])); (st/'index.html').write_text('<title>Home · New Static</title>')
            def site(name,host,folder):return f'<site name="{name}"><bindings><binding bindingInformation="*:80:{host}"/><binding bindingInformation="*:443:{host}"/></bindings><application path="/"><virtualDirectory path="/" physicalPath="{folder}"/></application></site>'
            xml='<appcmd>'+site('ArtisanNewShop','new-shop.duckdns.org',r'C:\Sites\BusinessWebsites\new-shop\publish')+site('new-static','new-static.duckdns.org',r'C:\Sites\BusinessWebsites\new-static\site')+site('Dup','artisaura.duckdns.org',r'C:\Sites\BusinessWebsites\dup\publish')+site('Elsewhere','x.duckdns.org',r'C:\inetpub\wwwroot')+site('ArtisanArtisaura','artisaura.duckdns.org',r'C:\Sites\BusinessWebsites\artisaura\publish')+'</appcmd>'
            old=(sync_sites.ROOT,os.environ.get('WB_FAKE_ROOT'),sync_sites.CONTROLLER)
            (t/'public/img').mkdir(parents=True); (t/'ctl').mkdir(); (t/'ctl/inventory.json').write_text('[]')
            sync_sites.ROOT,sync_sites.CONTROLLER=t,t/'ctl'; os.environ['WB_FAKE_ROOT']=str(t)
            try:
                sites,added,skipped=sync_sites.sync(xml)
                again=sync_sites.sync(xml)[1]
            finally:
                sync_sites.ROOT,sync_sites.CONTROLLER=old[0],old[2]
                if old[1] is None:os.environ.pop('WB_FAKE_ROOT',None)
                else:os.environ['WB_FAKE_ROOT']=old[1]
            self.assertEqual([a['id'] for a in added],['new-shop','new-static'])
            self.assertEqual(added[0]['direct'],'https://wa.me/96170000001');self.assertEqual(added[0]['iis'],'ArtisanNewShop');self.assertFalse(added[0]['planned'])
            self.assertEqual(added[1]['name'],'New Static');self.assertTrue(added[1]['planned']);self.assertEqual(added[1]['iis'],'')
            self.assertEqual(len(skipped),1);self.assertIn('already used',skipped[0])
            self.assertEqual(again,[])
            self.assertEqual(json.loads((t/'ctl/inventory.json').read_text()),sites)
            self.assertEqual(len(sites),52)

    def test_inventory(self):
        status, data = self.request('/api/sites')
        self.assertEqual(status,200)
        items = json.loads(data)['items']
        self.assertEqual(len(items),50)
        self.assertEqual(sum(s['planned'] for s in items),9)
        self.assertEqual(sum(s['count'] for s in items),216+78)
        self.assertEqual(sum(bool(s['ig']) for s in items),34+11)
        self.assertEqual(sum(s['direct'] != 'Unavailable' for s in items),31+7)
        for path in server.paths:
            code, body = self.request(path)
            self.assertEqual(code,200,path)
            self.assertTrue(body,path)

    def test_boundaries(self):
        self.assertEqual(self.request('/checks.sqlite3')[0],404)
        self.assertEqual(self.request('/api/sites',override={'Host':'outside.invalid'})[0],403)
        self.assertEqual(self.request('/api/check',{}, {'Origin':'https://outside.invalid'})[0],403)
        self.assertEqual(self.request('/api/check',{'id':'not-a-shop'})[0],400)
        self.assertEqual(self.request('/api/local',{'id':'artisaura','mode':'delete'})[0],400)
        self.assertEqual(self.request('/api/local',{'id':'artisaura','note':'a'*1001})[0],400)

    def test_local_preview(self):
        for mode in ('maintenance','suspended','normal'):
            self.assertEqual(self.request('/api/local',{'id':'artisaura','mode':mode})[0],200)
            self.assertEqual(self.request('/api/local',{'id':'artisaura','note':'  local test  '})[0],200)
            data = json.loads(self.request('/api/sites')[1])
            item = next(s for s in data['items'] if s['id']=='artisaura')
            self.assertEqual((item['mode'],item['note']),(mode,'local test'))
            self.assertEqual(data['events'][0]['mode'],mode)
            self.assertFalse(item['history'])

    def test_identity(self):
        shop = server.SITES['artisaura']
        self.assertTrue(monitor.matches(shop,'<title>Artisaura | Home</title>'))
        self.assertFalse(monitor.matches(shop,'<title>Default IIS page</title>'))
        with patch('monitor.socket.getaddrinfo',return_value=[(2,1,6,'',('127.0.0.1',443))]):
            result = monitor.probe('artisaura')
            self.assertEqual(result['status'],'attention')
            self.assertEqual(result['detail'],'Non-public address blocked')

if __name__ == '__main__':
    unittest.main(verbosity=2)
