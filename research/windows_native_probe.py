"""Disposable native Windows WebClient probe. No drive mapping or service changes."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from sfs.custody import Claim, Policy
from sfs.dav import make_server
from sfs.registry import Registry
from sfs.snapshot import Snapshot


def run():
    if os.name != 'nt':
        raise RuntimeError('Windows with an already available WebClient required')
    with tempfile.TemporaryDirectory(prefix='sfs-native-list-') as td:
        root=Path(td)
        data=b'one payload two worlds\n'
        p=root/'payload';p.write_bytes(data);st=p.stat()
        reg=Registry(root/'catalog.db')
        reg.append(Claim('c','r','local',str(p),st.st_dev,st.st_ino),'admit',0)
        snap=Snapshot(tuple((q,'r',hashlib.sha256(data).hexdigest()) for q in ('world/a.txt','other/b.txt')))
        pol=Policy(frozenset({'r'}),frozenset({'c'}),('local',))
        server=make_server(snap,reg,pol,reg.stamp())
        seen=[]
        def log(self,code='-',size='-'):
            seen.append([self.command,self.path,str(code),self.headers.get('Depth')])
        server.RequestHandlerClass.log_request=log
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            path=r'\\127.0.0.1@'+str(server.server_port)+r'\DavWWWRoot'
            child="""import pathlib,sys,json
root=pathlib.Path(sys.argv[1]); out={}
for name in ('','world','other','world/a.txt','other/b.txt'):
 p=root/name
 out[name]={'list':sorted(x.name for x in p.iterdir())} if name in ('','world','other') else {'size':p.stat().st_size,'data':p.read_bytes().hex()}
print(json.dumps(out))
"""
            proc=subprocess.run([sys.executable,'-I','-B','-c',child,path],capture_output=True,text=True,timeout=15,check=True)
            observed=json.loads(proc.stdout)
            expected={'':{'list':['other','world']},'world':{'list':['a.txt']},'other':{'list':['b.txt']}}
            expected.update({q:{'size':len(data),'data':data.hex()} for q in ('world/a.txt','other/b.txt')})
            assert observed==expected,observed
            assert all(any(r[0]=='GET' and r[1]=='/'+q and r[2]=='200' for r in seen) for q in ('world/a.txt','other/b.txt'))
            assert p.read_bytes()==data
        finally:
            server.shutdown();server.server_close();thread.join(3)
        result={'observed':observed,'requests':seen,'source_payloads':1,'logical_files':2}
    result['temporary_fixture_removed']=not root.exists()
    assert result['temporary_fixture_removed']
    return result


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True))
