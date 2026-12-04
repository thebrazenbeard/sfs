import tempfile, unittest, shutil
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore

class Integration(unittest.TestCase):
 def exercise(self,cls,p):
  w=Workspace(cls(p,create=True))
  a=w.publish('rate',b'[job]\nrate=10\n',['cost'])
  self.assertIsInstance(a,str)
  w.bind('work','inputs/rate','rate','live')
  w.bind('archive','inputs/rate','rate','pinned')
  w.bridge('work','analysis','cost')
  self.assertEqual(w.read('analysis','inputs/rate',{'rate'}),b'[job]\nrate=10\n')
  b=w.publish('rate',b'[job]\nrate=20\n',['cost'])
  self.assertNotEqual(a,b)
  self.assertEqual(w.read('work','inputs/rate',{'rate'}),b'[job]\nrate=20\n')
  self.assertEqual(w.read('archive','inputs/rate',{'rate'}),b'[job]\nrate=10\n')
  self.assertEqual(w.view('analysis',set()),{})
  w.rename('work','inputs','revised')
  self.assertEqual(set(w.view('analysis',{'rate'})),{'revised/rate'})
  self.assertEqual(set(w.view('archive',{'rate'})),{'inputs/rate'})
  c=w.publish('rate',b'[job]\nrate=20\n',['private'])
  self.assertNotEqual(b,c)
  self.assertEqual(w.view('analysis',{'rate'}),{})
  self.assertEqual(w.read('work','revised/rate',{'rate'}),b'[job]\nrate=20\n')
  with self.assertRaises((KeyError,PermissionError)):w.read('work','revised/rate',set())
  w=Workspace(cls(p))
  self.assertEqual(w.read('archive','inputs/rate',{'rate'}),b'[job]\nrate=10\n')
  return w
 def test_image(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'image';w=self.exercise(ImageStore,p)
   self.assertTrue(p.is_file())
   q=Path(t)/'moved';shutil.copyfile(p,q)
   moved=Workspace(ImageStore(q))
   self.assertEqual(w.view('work',{'rate'}),moved.view('work',{'rate'}))
   self.assertEqual(w.read('work','revised/rate',{'rate'}),moved.read('work','revised/rate',{'rate'}))
 def test_sql(self):
  with tempfile.TemporaryDirectory() as t:self.exercise(SQLStore,Path(t)/'control.db')
if __name__=='__main__':unittest.main()
