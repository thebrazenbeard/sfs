import tempfile, unittest
from pathlib import Path
from workspace import Workspace,ImageStore
import workspace, hierarchy as h

class Recovery(unittest.TestCase):
 def test_explicit_historical_catalog(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'img';st=ImageStore(p,create=True);w=Workspace(st)
   w.publish('e',b'old',[]);w.bind('work','x','e','live');old=h.head(p)
   w.publish('e',b'new',[]);new=h.head(p)
   self.assertNotEqual(old,new)
   latest=h.roots(p)[0];desc=latest['state']['objects'][latest['state']['worlds']['_sfs']['catalog']]
   with p.open('r+b') as f:
    f.seek(desc[1][0]*h.PAGE);b=f.read(1);f.seek(-1,1);f.write(bytes([b[0]^1]));f.flush()
   self.assertEqual(len(h.roots(p)),2)
   with self.assertRaisesRegex(ValueError,'payload integrity'):w.view('work',{'e'})
   self.assertTrue(hasattr(workspace,'HistoricalImageStore'),'no explicit read-only historical recovery')
   cls=workspace.HistoricalImageStore
   before=p.read_bytes();hist=Workspace(cls(p,old))
   self.assertEqual(hist.read('work','x',{'e'}),b'old')
   self.assertEqual(hist.store.load()[0],old)
   with self.assertRaises(ValueError):hist.publish('e',b'bad',[])
   with self.assertRaises(ValueError):Workspace(cls(p,'0'*64)).view('work',{'e'})
   with self.assertRaises(ValueError):Workspace(cls(p,new)).view('work',{'e'})
   self.assertEqual(p.read_bytes(),before)
