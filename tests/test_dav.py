import http.client
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from sfs.custody import Claim, Policy
from sfs.registry import Registry
from sfs.snapshot import Snapshot
from sfs.dav import make_server

class DavTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name); self.reg=Registry(root/'catalog.db')
        self.claims=[]
        for name,data in [('one',b'hello'),('two',b'hello'),('hidden',b'secret')]:
            p=root/name;p.write_bytes(data);s=p.stat()
            c=Claim(name,'hidden' if name=='hidden' else 'r',name,str(p),s.st_dev,s.st_ino)
            self.reg.append(c,'admit',len(self.claims));self.claims.append(c)
        self.snap=Snapshot((('world/a.txt','r',sha256(b'hello').hexdigest()),('other/b.txt','r',sha256(b'hello').hexdigest()),('secret/h.txt','hidden',sha256(b'secret').hexdigest())))
        self.policy=Policy(frozenset({'r'}),frozenset({'one','two'}),('one','two'))
        self.start()
    def start(self):
        self.server=make_server(self.snap,self.reg,self.policy,self.reg.stamp())
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.addCleanup(self.stop,self.server,self.thread)
    @staticmethod
    def stop(server,thread):
        server.shutdown();thread.join(3);server.server_close()
    def request(self,method,path,headers=None,body=None):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=3)
        try:
            c.request(method,path,body=body,headers=headers or {});r=c.getresponse();return r.status,dict(r.getheaders()),r.read()
        finally:c.close()
    def test_worlds_and_listing(self):
        self.assertEqual(self.request('GET','/world/a.txt')[::2],(200,b'hello'))
        self.assertEqual(self.request('GET','/other/b.txt')[::2],(200,b'hello'))
        status,headers,body=self.request('PROPFIND','/',{'Depth':'1'})
        self.assertEqual(status,207)
        paths=[e.text for e in ET.fromstring(body).findall('.//{DAV:}href')]
        self.assertCountEqual(paths,['/','/other/','/world/'])
        self.assertEqual(self.request('GET','/secret/h.txt')[0],404)
        self.assertEqual(self.request('GET','/missing/h.txt')[0],404)
        status,headers,body=self.request('HEAD','/world/a.txt')
        self.assertEqual((status,headers['Content-Length'],body),(200,'5',b''))
    def test_verified_file_size_and_unavailable_metadata(self):
        def propstats():
            status,_,body=self.request('PROPFIND','/world',{'Depth':'1'})
            self.assertEqual(status,207)
            rows=ET.fromstring(body).findall('{DAV:}response')
            file=next(r for r in rows if r.findtext('{DAV:}href')=='/world/a.txt')
            return {p.findtext('{DAV:}status'):p.find('{DAV:}prop') for p in file.findall('{DAV:}propstat')}
        self.assertEqual(propstats()['HTTP/1.1 200 OK'].findtext('{DAV:}getcontentlength'),'5')
        Path(self.claims[0].locator).write_bytes(b'wrong')
        self.assertEqual(propstats()['HTTP/1.1 200 OK'].findtext('{DAV:}getcontentlength'),'5')
        Path(self.claims[1].locator).write_bytes(b'wrong')
        props=propstats()
        self.assertIsNone(props['HTTP/1.1 200 OK'].find('{DAV:}getcontentlength'))
        self.assertIsNotNone(props['HTTP/1.1 503 Service Unavailable'].find('{DAV:}getcontentlength'))
    def test_failure_and_reconciliation(self):
        one,two,_=self.claims
        Path(one.locator).write_bytes(b'wrong')
        self.assertEqual(self.request('GET','/world/a.txt')[::2],(200,b'hello'))
        Path(two.locator).write_bytes(b'wrong')
        self.assertEqual(self.request('GET','/world/a.txt')[0],503)
        Path(two.locator).write_bytes(b'hello')
        new=Path(two.locator).with_name('moved');Path(two.locator).rename(new)
        self.reg.append(replace(two,locator=str(new)),'relocate',3)
        self.assertEqual(self.request('GET','/world/a.txt')[0],409)
        self.assertEqual(self.request('PROPFIND','/',{'Depth':'1'})[0],409)
        self.start()
        self.assertEqual(self.request('GET','/other/b.txt')[::2],(200,b'hello'))
    def test_read_only_and_paths(self):
        self.assertEqual(self.request('PUT','/world/a.txt',body=b'evil')[0],405)
        self.assertEqual(self.request('DELETE','/world/a.txt')[0],405)
        self.assertEqual(self.request('GET','/world/a.txt')[::2],(200,b'hello'))
        for p in ('/world/../secret/h.txt','/world/%2e%2e/secret/h.txt','/world%2fa.txt','/world/a.txt?x=1'):
            self.assertEqual(self.request('GET',p)[0],400,p)
        self.assertEqual(self.request('PROPFIND','/',{'Depth':'infinity'})[0],403)
        self.assertEqual(self.request('OPTIONS','/')[0],200)

if __name__=='__main__':unittest.main()
