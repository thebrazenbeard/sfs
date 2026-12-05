import tempfile,unittest
from pathlib import Path
import hierarchy as m
class Packed(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name)/'disk.img';m.create(self.p)
 def put(self,k,b):return m.update(self.p,m.head(self.p),'a',k,k,b)
 def test_pack_and_isolate(self):
  a=self.put('a',b'first');b=self.put('b',b'second');m.bind(self.p,m.head(self.p),'other','alias',a);m.pin(self.p,m.head(self.p),'history','a');v=m.volume(self.p)
  self.assertTrue(callable(getattr(m,'pack',None)))
  m.pack(self.p,m.head(self.p),[a,b]);s=m.inspect(self.p);x=s['objects'][a][1];y=s['objects'][b][1]
  self.assertEqual(x['page'],y['page']);self.assertNotEqual(x['offset'],y['offset']);self.assertEqual(m.volume(self.p),v)
  self.assertEqual(m.read(self.p,'history','a'),b'first');self.assertEqual(m.read(self.p,'other','alias'),b'first')
  # Both recoverable roots reference this packed data page after a metadata-only commit.
  m.bind(self.p,m.head(self.p),'other','second',b);self.assertIn(x['page'],m.roots(self.p)[0]['data']&m.roots(self.p)[1]['data'])
  with self.p.open('r+b') as f:f.seek(x['page']*m.PAGE+x['offset']);f.write(b'X');f.flush()
  self.assertEqual(m.read(self.p,'a','b'),b'second');self.assertEqual(len(m.roots(self.p)),2)
  with self.assertRaisesRegex(ValueError,'payload integrity'):m.read(self.p,'a','a')
 def test_relayout_and_invalid_batch(self):
  a=self.put('a',b'a');b=self.put('b',b'b'*129);before=self.p.read_bytes()
  self.assertTrue(callable(getattr(m,'pack',None)))
  for refs in ([a,b],[a,a],['not-found']):
   with self.assertRaises(ValueError):m.pack(self.p,m.head(self.p),refs)
   self.assertEqual(self.p.read_bytes(),before)
  m.pack(self.p,m.head(self.p),[a]);m.relayout(self.p,m.head(self.p),a,'pages');self.assertIsInstance(m.inspect(self.p)['objects'][a][1],list);self.assertEqual(m.read(self.p,'a','a'),b'a')
 def test_stale_and_shared_page_retention(self):
  a=self.put('a',b'alpha');b=self.put('b',b'beta');old=m.head(self.p)
  self.assertTrue(callable(getattr(m,'pack',None)))
  m.pack(self.p,old,[a,b]);before=self.p.read_bytes()
  with self.assertRaisesRegex(ValueError,'stale'):m.pack(self.p,old,[a])
  self.assertEqual(self.p.read_bytes(),before)
  m.pin(self.p,m.head(self.p),'history','a');self.put('a',b'changed');m.unlink(self.p,m.head(self.p),'a','b')
  for i in range(25):self.put('a',str(i).encode())
  self.assertEqual(m.read(self.p,'history','a'),b'alpha');self.assertEqual(m.read(self.p,'history','b'),b'beta')
if __name__=='__main__':unittest.main()
