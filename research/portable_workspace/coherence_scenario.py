"""Compare the same actual application workload with and without group ancestry.
Run --baseline with the exact prior workspace on PYTHONPATH from a separate
copy of this script (which imports that copy's workspace and scenario).
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore
from scenario import consume, SCOPE, RATE1, RATE2, HOURS

def run(cls,root,baseline):
    root.mkdir();p=root/'volume';w=Workspace(cls(p,create=True))
    w.publish('rate',RATE1,['cost']);w.publish('hours',HOURS,['cost'])
    for e in sorted(SCOPE):
        w.bind('work','inputs/'+e,e,'live');w.bind('archive','inputs/'+e,e,'pinned')
    w.fork('work','trial');w.rename('work','inputs','left');w.rename('trial','inputs','right')
    w.publish('rate',RATE2,['cost']);rev=w.publish_branch('trial','rate',b'[job]\nrate=30\n',['cost'])
    left=w.memberships('work',SCOPE);right=w.memberships('trial',SCOPE)
    mixed={left['left/rate']['id']:left['left/rate']['revision'],right['right/hours']['id']:right['right/hours']['revision']}
    before=p.read_bytes();bad_paths=[];bad_app_exit=None
    try:w.reconcile('trial','split',{'rate':rev},mixed)
    except ValueError as e:
        assert not baseline and 'group coherence' in str(e),str(e)
        assert p.read_bytes()==before
        disposition='rejected_unchanged'
    else:
        assert baseline
        disposition='accepted'
        bad_paths=sorted(w.view('split',SCOPE));assert bad_paths==['left/rate','right/hours']
        dest=root/'split-export';assert w.export('split',SCOPE,dest)==2
        result=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('estimate.py')),str(dest/'left')],capture_output=True,text=True,timeout=10)
        bad_app_exit=result.returncode;assert bad_app_exit!=0
    w.reconcile('trial','merged',{'rate':rev},{b['id']:b['revision'] for b in right.values()})
    results={name:consume(w,name,root/('export-'+name),sub) for name,sub in [('work','left'),('trial','right'),('archive','inputs'),('merged','right')]}
    assert results=={'work':'120.00','trial':'180.00','archive':'60.00','merged':'180.00'}
    # Counterexample: a shared historical group is not an application contract.
    w.fork('merged','later');w.rename('merged','right/rate','new/rate');w.rename('later','right/hours','different/hours')
    w.reconcile('later','later-result')
    dest=root/'later-export';assert w.export('later-result',SCOPE,dest)==2
    result=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('estimate.py')),str(dest/'new')],capture_output=True,text=True,timeout=10)
    assert result.returncode!=0
    return {'shared_history_split_application_exit':result.returncode,'split':disposition,'split_paths':bad_paths,'split_application_exit':bad_app_exit,'coherent_application':results}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--baseline',action='store_true');args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);a=run(ImageStore,root/'image',args.baseline);b=run(SQLStore,root/'sqlite',args.baseline)
        assert a==b
        print(json.dumps({'image':a,'sqlite':b,'matched':True},sort_keys=True))
