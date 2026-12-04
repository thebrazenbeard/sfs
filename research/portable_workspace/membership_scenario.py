"""Real ordinary estimator after identity-aware reconciliation; matched backends."""
import json, tempfile, shutil
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore
from scenario import consume, SCOPE, RATE1, RATE2, HOURS

def run(cls,root):
 root.mkdir();p=root/'volume';w=Workspace(cls(p,create=True))
 w.publish('rate',RATE1,['cost']);w.publish('hours',HOURS,['cost'])
 for e in ('rate','hours'):
  w.bind('work','inputs/'+e,e,'live');w.bind('archive','inputs/'+e,e,'pinned')
 w.fork('work','trial');w.rename('work','inputs','left');w.rename('trial','inputs','right')
 w.publish('rate',RATE2,['cost']);rev=w.publish_branch('trial','rate',b'[job]\nrate=30\n',['cost'])
 left=w.memberships('work',SCOPE);right=w.memberships('trial',SCOPE)
 assert {r['id'] for r in left.values()}=={r['id'] for r in right.values()}
 before=p.read_bytes()
 try:w.reconcile('trial','merged',{'rate':rev})
 except ValueError as e:assert 'membership conflict' in str(e)
 else:raise AssertionError('expected membership conflict')
 assert p.read_bytes()==before
 choices={r['id']:r['revision'] for r in right.values()}
 w.reconcile('trial','merged',{'rate':rev},choices)
 assert w.memberships('merged',SCOPE)==right
 results={world:consume(w,world,root/('export-'+world),sub) for world,sub in [('work','left'),('trial','right'),('archive','inputs'),('merged','right')]}
 assert results=={'work':'120.00','trial':'180.00','archive':'60.00','merged':'180.00'}
 w.bind('merged','intentional/rate','rate','live')
 rows=w.memberships('merged',SCOPE);assert rows['intentional/rate']['id']!=rows['right/rate']['id']
 assert w.read('merged','intentional/rate',SCOPE)==w.read('merged','right/rate',SCOPE)
 q=root/'copy';shutil.copyfile(p,q);m=Workspace(cls(q));assert m.memberships('merged',SCOPE)==rows
 # Known limitation: independent identical moves still conflict because revision events differ.
 w.fork('work','same-move');w.rename('work','left','common');w.rename('same-move','left','common')
 before=p.read_bytes()
 try:w.reconcile('same-move','same-result')
 except ValueError as e:assert 'membership conflict' in str(e)
 else:raise AssertionError('expected conservative conflict')
 assert p.read_bytes()==before
 return {'application':results,'competing_memberships':len(choices),'explicit_selection':True,'rejection_unchanged_bytes':True,'intentional_alias_distinct':True,'relocation_preserved_memberships':True,'identical_moves_require_explicit_choice':True}
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);a=run(ImageStore,root/'image');b=run(SQLStore,root/'sqlite');assert a==b
  print(json.dumps({'image':a,'sqlite':b,'matched':True},sort_keys=True))
