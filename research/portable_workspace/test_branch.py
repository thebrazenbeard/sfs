import tempfile, unittest, shutil
from pathlib import Path
from workspace import Workspace,ImageStore,SQLStore

class Branches(unittest.TestCase):
 def exercise(self,cls,p):
  w=Workspace(cls(p,create=True));base=w.publish('rate',b'10',['cost']);w.publish('hours',b'6',['cost'])
  w.bind('work','inputs/rate','rate','live');w.bind('work','inputs/hours','hours','live');w.bind('archive','rate','rate','pinned')
  self.assertTrue(hasattr(w,'fork'),'workspace has no independent fork operation')
  w.fork('work','trial');w.bridge('trial','derived','cost')
  left=w.publish('rate',b'20',['cost']);right=w.publish_branch('trial','rate',b'30',['cost'])
  self.assertEqual(w.read('work','inputs/rate',{'rate'}),b'20');self.assertEqual(w.read('trial','inputs/rate',{'rate'}),b'30');self.assertEqual(w.read('derived','inputs/rate',{'rate'}),b'30');self.assertEqual(w.read('archive','rate',{'rate'}),b'10')
  _,c=w.store.load();self.assertEqual(c['revisions'][right]['parent'],base);self.assertEqual(c['entities']['rate'],left)
  w.rename('work','inputs/hours','hours');w.rename('trial','inputs/rate','rate')
  before=p.read_bytes()
  with self.assertRaisesRegex(ValueError,'head conflict'):w.reconcile('trial','merged')
  self.assertEqual(p.read_bytes(),before)
  with self.assertRaises(ValueError):w.reconcile('trial','merged',{'rate':base})
  self.assertEqual(p.read_bytes(),before)
  w.reconcile('trial','merged',{'rate':right})
  self.assertEqual(set(w.view('merged',{'rate','hours'})),{'hours','rate'})
  self.assertEqual(w.read('merged','rate',{'rate'}),b'30')
  w.publish('rate',b'40',['cost']);self.assertEqual(w.read('merged','rate',{'rate'}),b'30');self.assertEqual(w.read('trial','rate',{'rate'}),b'30');self.assertEqual(w.read('work','inputs/rate',{'rate'}),b'40')
  w=Workspace(cls(p));self.assertEqual(w.read('merged','rate',{'rate'}),b'30')
  q=p.with_name('copy');shutil.copyfile(p,q);self.assertEqual(Workspace(cls(q)).view('merged',{'rate','hours'}),w.view('merged',{'rate','hours'}))
 def test_image(self):
  with tempfile.TemporaryDirectory() as t:self.exercise(ImageStore,Path(t)/'img')
 def test_sql(self):
  with tempfile.TemporaryDirectory() as t:self.exercise(SQLStore,Path(t)/'db')
 def test_path_conflict(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'img';w=Workspace(ImageStore(p,create=True));w.publish('a',b'a',[]);w.publish('b',b'b',[]);w.bind('work','root','a','live')
   self.assertTrue(hasattr(w,'fork'),'workspace has no independent fork operation')
   w.fork('work','trial');w.bind('work','x','a','live');w.bind('trial','x/y','b','live');before=p.read_bytes()
   with self.assertRaisesRegex(ValueError,'file/directory conflict'):w.reconcile('trial','merged')
   self.assertEqual(p.read_bytes(),before)
if __name__=='__main__':unittest.main()
