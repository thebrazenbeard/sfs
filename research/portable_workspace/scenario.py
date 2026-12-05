"""Repeatable end-to-end workload with matched visible semantics."""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore
import hierarchy as h

SCOPE={'rate','hours'}
RATE1=b'[job]\nrate=10\n';RATE2=b'[job]\nrate=20\n';HOURS=b'[job]\nhours=6\n'

def consume(w,world,base,sub):
    assert w.export(world,SCOPE,base)==2
    return subprocess.check_output([sys.executable,'-B',str(Path(__file__).with_name('estimate.py')),str(base/sub)],text=True).strip()

def run(cls,p,base):
    w=Workspace(cls(p,create=True));r1=w.publish('rate',RATE1,['cost']);hr=w.publish('hours',HOURS,['cost'])
    for e in ('rate','hours'):
        w.bind('work','inputs/'+e,e,'live');w.bind('archive','inputs/'+e,e,'pinned')
    w.bridge('work','analysis','cost')
    initial=consume(w,'analysis',base/'before','inputs')
    r2=w.publish('rate',RATE2,['cost']);w.rename('work','inputs','revised')
    live=consume(w,'work',base/'live','revised');old=consume(w,'archive',base/'old','inputs');derived=consume(w,'analysis',base/'derived','revised')
    assert (initial,live,old,derived)==('60.00','120.00','60.00','120.00')
    assert w.view('analysis',{'hours'}).keys()=={'revised/hours'}
    assert w.view('analysis',set())=={}
    r3=w.publish('rate',RATE2,['private']);assert len({r1,r2,r3})==3
    assert set(w.view('analysis',SCOPE))=={'revised/hours'}
    r4=w.publish('rate',RATE2,['cost']);assert len({r1,r2,r3,r4})==4
    assert consume(w,'analysis',base/'restored','revised')=='120.00'
    w=Workspace(cls(p));assert w.read('archive','inputs/rate',SCOPE)==RATE1
    assert w.read('work','revised/rate',SCOPE)==RATE2
    # Real copy to another file; distinct physical file, same logical volume.
    dest=p.with_name('relocated-'+p.name);shutil.copyfile(p,dest)
    moved=Workspace(cls(dest));assert moved.store.volume()==w.store.volume()
    for world in ('work','archive','analysis'):
        assert moved.view(world,SCOPE)==w.view(world,SCOPE)
        for path in moved.view(world,SCOPE):assert moved.read(world,path,SCOPE)==w.read(world,path,SCOPE)
    if cls is ImageStore:
        # Pack selected retained raw revisions using existing image engine.
        w.store.pack([r1,r2,r3,r4,hr]);assert w.store.volume()==moved.store.volume()
        for world in ('work','archive','analysis'):
            assert w.view(world,SCOPE)==moved.view(world,SCOPE)
            for path in w.view(world,SCOPE):assert w.read(world,path,SCOPE)==moved.read(world,path,SCOPE)
    return {'initial':initial,'live':live,'archive':old,'derived':derived,'scope_denial':True,'tag_retraction_restoration':True,'distinct_equal_byte_revisions':True,'copy_relocation':True,'reopen':True,'revision_count':5,'representation_preserved':True if cls is ImageStore else None}

def trial(base):
    base.mkdir(exist_ok=False)
    a=base/'image-run';a.mkdir();b=base/'sql-run';b.mkdir()
    image=run(ImageStore,a/'sample.img',a);sql=run(SQLStore,b/'control.db',b)
    assert {k:v for k,v in image.items() if k!='representation_preserved'}=={k:v for k,v in sql.items() if k!='representation_preserved'}
    result={'image':image,'sqlite':sql,'matched_visible_results':True,'sqlite_version':__import__('sqlite3').sqlite_version,'image_bytes':(a/'sample.img').stat().st_size,'sqlite_bytes':(b/'control.db').stat().st_size}
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path,nargs='?');a=p.parse_args()
    if a.output:trial(a.output)
    else:
        with tempfile.TemporaryDirectory() as t:trial(Path(t)/'trial')
