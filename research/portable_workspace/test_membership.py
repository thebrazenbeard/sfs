import tempfile, unittest
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore

class Membership(unittest.TestCase):
 def test_competing_moves(self):
  for cls in (ImageStore, SQLStore):
   with self.subTest(backend=cls.__name__), tempfile.TemporaryDirectory() as t:
    p=Path(t)/'volume';w=Workspace(cls(p,create=True));w.publish('rate',b'10',[])
    w.bind('work','inputs/rate','rate','live');w.fork('work','trial')
    w.rename('work','inputs','left');w.rename('trial','inputs','right');before=p.read_bytes()
    with self.assertRaisesRegex(ValueError,'membership conflict'):w.reconcile('trial','merged')
    self.assertEqual(p.read_bytes(),before)
 def test_alias_and_one_sided_move(self):
  for cls in (ImageStore, SQLStore):
   with self.subTest(backend=cls.__name__), tempfile.TemporaryDirectory() as t:
    p=Path(t)/'volume';w=Workspace(cls(p,create=True));w.publish('rate',b'10',[])
    w.bind('work','inputs/rate','rate','live');w.fork('work','trial')
    w.rename('work','inputs','left');w.bind('trial','alias/rate','rate','live');w.reconcile('trial','merged')
    self.assertEqual(set(w.view('merged',{'rate'})),{'left/rate','alias/rate'})
    self.assertTrue(hasattr(w,'memberships'),'membership identities not exposed')
    left=w.memberships('work',{'rate'})['left/rate'];base=w.memberships('trial',{'rate'})['inputs/rate'];alias=w.memberships('merged',{'rate'})['alias/rate']
    self.assertEqual(left['id'],base['id']);self.assertNotEqual(left['revision'],base['revision']);self.assertNotEqual(alias['id'],left['id'])
    self.assertEqual(w.memberships('merged',{'rate'})['left/rate'],left)
    self.assertEqual(Workspace(cls(p)).memberships('merged',{'rate'}),w.memberships('merged',{'rate'}))
 def test_explicit_choice(self):
  for cls in (ImageStore, SQLStore):
   with self.subTest(backend=cls.__name__), tempfile.TemporaryDirectory() as t:
    p=Path(t)/'volume';w=Workspace(cls(p,create=True));w.publish('rate',b'10',[])
    w.bind('work','inputs/rate','rate','live');w.fork('work','trial');w.rename('work','inputs','left');w.rename('trial','inputs','right')
    self.assertTrue(hasattr(w,'memberships'),'membership identities not exposed')
    a=w.memberships('work',{'rate'})['left/rate'];b=w.memberships('trial',{'rate'})['right/rate'];before=p.read_bytes()
    with self.assertRaises(ValueError):w.reconcile('trial','merged',resolve_memberships={a['id']:'wrong'})
    self.assertEqual(p.read_bytes(),before)
    w.reconcile('trial','merged',resolve_memberships={a['id']:b['revision']})
    self.assertEqual(set(w.view('merged',{'rate'})),{'right/rate'});self.assertEqual(w.memberships('merged',{'rate'})['right/rate'],b)
    self.assertEqual(set(w.view('work',{'rate'})),{'left/rate'})
 def test_legacy_fork_not_guessed(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'volume';w=Workspace(SQLStore(p,create=True));w.publish('rate',b'10',[]);w.bind('work','inputs/rate','rate','live')
   token,c=w.store.load();b=c['worlds']['work']['inputs/rate'];r=c['entities']['rate'];c.update(schema=2,local_heads={'trial':{'rate':r}},forks={'trial':{'source':'work','bindings':{'inputs/rate':b.copy()},'heads':{'rate':r}}});c['worlds']['trial']={'inputs/rate':b.copy()};w.store.commit(token,c,None)
   self.assertEqual(w.read('trial','inputs/rate',{'rate'}),b'10');before=p.read_bytes()
   with self.assertRaisesRegex(ValueError,'legacy'):w.reconcile('trial','merged')
   self.assertEqual(p.read_bytes(),before)
