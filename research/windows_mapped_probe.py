"""Disposable two-drive Windows WebClient trial, for trusted synthetic data only."""
import ctypes
from ctypes import wintypes as w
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
        raise RuntimeError('Windows with an existing WebClient required')
    class Resource(ctypes.Structure):
        _fields_=[('scope',w.DWORD),('type',w.DWORD),('display',w.DWORD),('usage',w.DWORD),('local',w.LPWSTR),('remote',w.LPWSTR),('comment',w.LPWSTR),('provider',w.LPWSTR)]
    mpr=ctypes.WinDLL('mpr');kernel=ctypes.WinDLL('kernel32')
    mpr.WNetAddConnection2W.argtypes=[ctypes.POINTER(Resource),w.LPCWSTR,w.LPCWSTR,w.DWORD]
    mpr.WNetAddConnection2W.restype=w.DWORD
    mpr.WNetCancelConnection2W.argtypes=[w.LPCWSTR,w.DWORD,w.BOOL]
    mpr.WNetCancelConnection2W.restype=w.DWORD
    mpr.WNetGetConnectionW.argtypes=[w.LPCWSTR,w.LPWSTR,ctypes.POINTER(w.DWORD)]
    mpr.WNetGetConnectionW.restype=w.DWORD
    kernel.GetLogicalDrives.restype=w.DWORD
    sep=chr(92)
    def connection(letter):
        buf=ctypes.create_unicode_buffer(2048);n=w.DWORD(len(buf))
        rc=mpr.WNetGetConnectionW(letter,buf,ctypes.byref(n))
        return int(rc),buf.value
    def free(letter):
        mask=kernel.GetLogicalDrives()
        if not mask: raise RuntimeError('cannot inspect drive occupancy')
        return not (mask & (1 << (ord(letter[0])-65))) and connection(letter)[0]==2250
    def matches(letter,target):
        rc,remote=connection(letter)
        return rc==0 and remote.rstrip(sep).lower()==target.rstrip(sep).lower()
    letters=[x+':' for x in 'ZYXWVUTSRQP' if free(x+':')][:2]
    if len(letters)!=2: raise RuntimeError('two unused drive letters unavailable')
    with tempfile.TemporaryDirectory(prefix='sfs-drive-map-') as td:
        root=Path(td)
        data=b'one physical file two mapped worlds\n'
        p=root/'payload';p.write_bytes(data);st=p.stat()
        reg=Registry(root/'catalog.db')
        reg.append(Claim('c','r','local',str(p),st.st_dev,st.st_ino),'admit',0)
        snap=Snapshot(tuple((q,'r',hashlib.sha256(data).hexdigest()) for q in ('world/a.txt','other/b.txt')))
        policy=Policy(frozenset({'r'}),frozenset({'c'}),('local',))
        server=make_server(snap,reg,policy,reg.stamp());seen=[]
        def log(self,code='-',size='-'):
            seen.append([self.command,self.path,str(code),self.headers.get('Depth')])
        server.RequestHandlerClass.log_request=log
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        owned=[];observed={};cleanup=[];child_observed=None
        try:
            for letter,world,name in zip(letters,('world','other'),('a.txt','b.txt')):
                if not free(letter): raise RuntimeError('drive occupied before mapping')
                target=sep*2+'127.0.0.1@'+str(server.server_port)+sep+'DavWWWRoot'+sep+world
                nr=Resource(0,1,0,0,letter,target,None,None)
                rc=mpr.WNetAddConnection2W(ctypes.byref(nr),None,None,4)  # CONNECT_TEMPORARY
                if rc: raise OSError(int(rc),'temporary mapping failed')
                owned.append((letter,target))
                if not matches(letter,target): raise RuntimeError('unexpected mapping identity')
                drive=Path(letter+sep);f=drive/name
                observed[world]={'files':sorted(x.name for x in drive.iterdir()),'size':f.stat().st_size,'data':f.read_bytes().hex()}
                assert observed[world]=={'files':[name],'size':len(data),'data':data.hex()}
            # Confirm another ordinary process in this same logon session sees both.
            child_code="""import pathlib,sys,json
out={}
for world,drive,name in zip(('world','other'),sys.argv[1:],('a.txt','b.txt')):
 root=pathlib.Path(drive);f=root/name
 out[world]={'files':sorted(x.name for x in root.iterdir()),'size':f.stat().st_size,'data':f.read_bytes().hex()}
print(json.dumps(out))
"""
            child=subprocess.run([sys.executable,'-I','-B','-c',child_code,*[x+sep for x in letters]],capture_output=True,text=True,timeout=15,check=True)
            child_observed=json.loads(child.stdout)
            assert child_observed==observed
            assert p.read_bytes()==data
            assert all(any(r[0]=='GET' and r[1]==q and r[2]=='200' for r in seen) for q in ('/world/a.txt','/other/b.txt'))
        finally:
            for letter,target in reversed(owned):
                if matches(letter,target):
                    rc=mpr.WNetCancelConnection2W(letter,0,False)
                    cleanup.append([letter,int(rc),free(letter)])
                else: cleanup.append([letter,'ownership_unconfirmed',False])
            server.shutdown();server.server_close();thread.join(3)
            print('cleanup',json.dumps(cleanup),flush=True)
        assert len(owned)==2 and all(x[1]==0 and x[2] for x in cleanup)
        result={'letters':letters,'observed':observed,'child_observed':child_observed,'cleanup':cleanup,'requests':seen,'source_payloads':1}
    result['temporary_fixture_removed']=not root.exists()
    assert result['temporary_fixture_removed']
    return result


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True))
