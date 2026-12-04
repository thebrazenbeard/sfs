import tempfile, unittest, shutil
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore

class Coherence(unittest.TestCase):
 def test_competing_group_split(self):
  for cls in (ImageStore, SQLStore):
   with self.subTest(backend=cls.__name__), tempfile.TemporaryDirectory() as t:
    p=Path(t)/'volume';w=Workspace(cls(p,create=True));w.publish('rate',b'10',[]);w.publish('hours',b'6',[])
    scope={'rate','hours'}
    for e in sorted(scope):w.bind('work','inputs/'+e,e,'live')
    w.fork('work','trial');w.rename('work','inputs','left');w.rename('trial','inputs','right')
    left=w.memberships('work',scope);right=w.memberships('trial',scope)
    mixed={left['left/rate']['id']:left['left/rate']['revision'],right['right/hours']['id']:right['right/hours']['revision']}
    before=p.read_bytes()
    with self.assertRaisesRegex(ValueError,'group coherence'):w.reconcile('trial','bad',resolve_memberships=mixed)
    self.assertEqual(p.read_bytes(),before)
    w.reconcile('trial','merged',resolve_memberships={x['id']:x['revision'] for x in right.values()})
    self.assertEqual(w.memberships('merged',scope),right)
    self.assertEqual(w.memberships('work',scope),left)
 def test_later_move_cannot_erase_group(self):
  for cls in (ImageStore, SQLStore):
   with self.subTest(backend=cls.__name__), tempfile.TemporaryDirectory() as t:
    p=Path(t)/'volume';w=Workspace(cls(p,create=True));w.publish('rate',b'10',[]);w.publish('hours',b'6',[]);scope={'rate','hours'}
    for e in sorted(scope):w.bind('work','inputs/'+e,e,'live')
    w.fork('work','trial');w.rename('work','inputs','left');w.rename('work','left/rate','later/rate');w.rename('trial','inputs/rate','right/rate')
    left=w.memberships('work',scope);right=w.memberships('trial',scope);a=right['right/rate'];before=p.read_bytes()
    with self.assertRaisesRegex(ValueError,'group coherence'):w.reconcile('trial','bad',resolve_memberships={a['id']:a['revision']})
    self.assertEqual(p.read_bytes(),before)
    a=left['later/rate'];w.reconcile('trial','merged',resolve_memberships={a['id']:a['revision']})
    self.assertEqual(w.memberships('merged',scope),left)
 def test_shared_group_allows_later_independent_moves(self):
  for cls in (ImageStore, SQLStore):
   with self.subTest(backend=cls.__name__), tempfile.TemporaryDirectory() as t:
    p=Path(t)/'volume';w=Workspace(cls(p,create=True));w.publish('rate',b'10',[]);w.publish('hours',b'6',[]);scope={'rate','hours'}
    for e in sorted(scope):w.bind('work','inputs/'+e,e,'live')
    w.fork('work','trial');w.rename('trial','inputs','shared');w.fork('trial','later')
    w.rename('trial','shared/rate','rate');w.rename('later','shared/hours','hours');w.bind('later','alias/rate','rate','live')
    w.reconcile('later','merged');self.assertEqual(set(w.view('merged',scope)),{'rate','hours','alias/rate'})
    q=p.with_name('copy');shutil.copyfile(p,q);self.assertEqual(Workspace(cls(q)).memberships('merged',scope),w.memberships('merged',scope))
