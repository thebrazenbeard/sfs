import tempfile, unittest
from pathlib import Path
import hierarchy as m
class Hierarchy(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name)/'volume.img';m.create(self.p)
 def h(self):return m.head(self.p)
 def test_empty_dirs(self):
  self.assertTrue(callable(getattr(m,'mkdir',None)))
  m.mkdir(self.p,self.h(),'a','empty/sub');self.assertEqual(m.listdir(self.p,'a',''),{'empty':'directory'});self.assertEqual(m.listdir(self.p,'a','empty'),{'sub':'directory'})
  self.assertEqual(m.listdir(self.p,'a','empty/sub'),{})
  m.pin(self.p,self.h(),'old','a');m.rmdir(self.p,self.h(),'a','empty/sub');self.assertEqual(m.listdir(self.p,'old','empty'),{'sub':'directory'});self.assertEqual(m.listdir(self.p,'a','empty'),{})
 def test_atomic_move(self):
  a=m.update(self.p,self.h(),'a','src/x','object',b'abc');b=m.update(self.p,self.h(),'a','src/y','other',b'def');m.bind(self.p,self.h(),'b','alias',a);m.pin(self.p,self.h(),'old','a');m.pack(self.p,self.h(),[a,b]);vol=m.volume(self.p)
  self.assertTrue(callable(getattr(m,'rename',None)))
  m.rename(self.p,self.h(),'a','src','dst');self.assertEqual(m.listdir(self.p,'a','dst'),{'x':'file','y':'file'});self.assertEqual(m.inspect(self.p)['worlds']['a']['dst/x'],a);self.assertEqual(m.read(self.p,'old','src/x'),b'abc');self.assertEqual(m.read(self.p,'b','alias'),b'abc');self.assertEqual(m.volume(self.p),vol)
  with self.assertRaises(KeyError):m.read(self.p,'a','src/x')
 def test_reject_collisions(self):
  r=m.update(self.p,self.h(),'a','file','f',b'f');m.update(self.p,self.h(),'a','dir/x','x',b'x');m.pin(self.p,self.h(),'old','a');before=self.p.read_bytes()
  for call in [lambda:m.update(self.p,self.h(),'a','file/child','x',b'x'),lambda:m.bind(self.p,self.h(),'a','dir',r)]:
   with self.assertRaises(ValueError):call()
   self.assertEqual(self.p.read_bytes(),before)
  for src,dst in [('dir','dir/sub'),('dir','file'),('file','dir')]:
   with self.assertRaises(ValueError):m.rename(self.p,self.h(),'a',src,dst)
   self.assertEqual(self.p.read_bytes(),before)
  with self.assertRaises(ValueError):m.rename(self.p,self.h(),'old','file','renamed')
  self.assertEqual(self.p.read_bytes(),before)
if __name__=='__main__':unittest.main()
