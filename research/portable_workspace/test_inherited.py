import unittest,tempfile,shutil,uuid
from pathlib import Path
import hierarchy as m
class Tests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name)/'disk.img';m.create(self.p)
 def put(self,w,k,o,b):return m.update(self.p,m.head(self.p),w,k,o,b)
 def test_identity(self):
  a=self.put('a','dir/x','object',b'abc');m.bind(self.p,m.head(self.p),'b','x',a);m.pin(self.p,m.head(self.p),'history','a')
  b=self.put('a','dir/x','object',b'changed');c=self.put('a','dir/x','object',b'abc');self.assertEqual(len({a,b,c}),3)
  self.assertEqual(m.read(self.p,'b','x'),b'abc');self.assertEqual(m.read(self.p,'history','dir/x'),b'abc');self.assertEqual(m.read(self.p,'a','dir/x'),b'abc')
  q=self.p.with_name('moved.img');shutil.copyfile(self.p,q);self.assertEqual(m.volume(self.p),m.volume(q));self.assertEqual(m.head(self.p),m.head(q))
 def test_many(self):
  for i in range(300):self.put('a',f'x{i}',f'o{i}',b'')
  for i in range(300):self.assertEqual(m.read(self.p,'a',f'x{i}'),b'')
  self.assertEqual(m.stats(self.p)['reserved_bytes'],2048)
 def test_retention(self):
  a=self.put('a','x','o',b'a'*32768);m.pin(self.p,m.head(self.p),'old','a');m.bind(self.p,m.head(self.p),'b','same',a)
  for i in range(100):self.put('a','x','o',bytes([i])*32768)
  self.assertEqual(m.read(self.p,'old','x'),b'a'*32768);self.assertEqual(m.read(self.p,'b','same'),b'a'*32768)
  self.assertLess(m.stats(self.p)['protected_payload_bytes'],130000)
 def test_stale_capacity(self):
  h=m.head(self.p);self.put('a','x','o',b'x');before=self.p.read_bytes()
  with self.assertRaises(ValueError):m.update(self.p,h,'a','x','o',b'y')
  with self.assertRaises(ValueError):self.put('a','x','o',b'y'*m.SIZE)
  self.assertEqual(self.p.read_bytes(),before)
 def test_corrupt(self):
  self.put('a','good','g',b'good');r=self.put('a','bad','b',b'bad');block=m.inspect(self.p)['objects'][r][1][0]
  with self.p.open('r+b') as f:f.seek(block*m.PAGE);f.write(b'X')
  self.assertEqual(m.read(self.p,'a','good'),b'good')
  with self.assertRaises(ValueError):m.read(self.p,'a','bad')
 def test_unpin_unlink(self):
  r=self.put('a','x','o',b'abc');m.pin(self.p,m.head(self.p),'history','a');m.unlink(self.p,m.head(self.p),'a','x');self.assertEqual(m.read(self.p,'history','x'),b'abc')
  m.unpin(self.p,m.head(self.p),'history');m.pin(self.p,m.head(self.p),'empty','a');self.assertNotIn(r,m.inspect(self.p)['objects']);self.assertEqual(m.stats(self.p)['protected_payload_bytes'],0)
if __name__=='__main__':unittest.main()
