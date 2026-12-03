import tempfile,unittest,shutil
from pathlib import Path
from workspace import Workspace,ImageStore,SQLStore,digest,new_id
import hierarchy as h

class Boundaries(unittest.TestCase):
 def test_no_merge_rename(self):
  for cls in (ImageStore,SQLStore):
   with self.subTest(cls=cls),tempfile.TemporaryDirectory() as t:
    p=Path(t)/'img';w=Workspace(cls(p,create=True));w.publish('e',b'a',[])
    w.bind('a','src/x','e','live');w.bind('a','dst/y','e','live');before=p.read_bytes()
    with self.assertRaises(ValueError):w.rename('a','src','dst')
    self.assertEqual(p.read_bytes(),before)
 def test_missing_baseline_open(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'missing'
   with self.assertRaises(FileNotFoundError):SQLStore(p)
   self.assertFalse(p.exists())
 def test_catalog_atomic(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'img';st=ImageStore(p,create=True);w=Workspace(st)
   old=w.publish('e',b'old',['tag']);w.bind('live','file','e','live');w.bind('pin','file','e','pinned')
   token,c=st.load();r=new_id();data=b'new'*401
   c['revisions'][r]={'entity':'e','parent':old,'sha256':digest(data),'tags':['tag']};c['entities']['e']=r
   steps=st.plan(token,c,(r,'e',data));total=sum(len(b) for _,b in steps);q=Path(t)/'cut'
   cuts={0,total};n=0
   for _,b in steps:
    cuts.update(n+x for x in (0,1,len(b)//2,len(b)-1,len(b)));n+=len(b)
   for cut in sorted(cuts):
    shutil.copyfile(p,q);h.apply(q,steps,cut);ws=Workspace(ImageStore(q))
    self.assertEqual(ws.read('pin','file',{'e'}),b'old')
    self.assertEqual(ws.read('live','file',{'e'}),data if cut==total else b'old')
    self.assertEqual(ws.view('live',{'e'})['file']['revision'],r if cut==total else old)
   self.assertEqual(w.read('live','file',{'e'}),b'old')
   # An obsolete plan must be rejected when planned against a new head.
   w.publish('e',b'newer',[]);before=p.read_bytes()
   with self.assertRaises(ValueError):st.plan(token,c,(r,'e',data))
   self.assertEqual(p.read_bytes(),before)
   print('catalog_cut_count',len(cuts),'old',len(cuts)-1,'new',1,'write_bytes',total)
 def test_scope_before_payload(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'img';st=ImageStore(p,create=True);w=Workspace(st);w.publish('e',b'data',['tag']);w.bind('a','f','e','live')
   def forbidden(ref):self.fail('payload accessed out of scope')
   st.read=forbidden
   with self.assertRaises(KeyError):w.read('a','f',set())
 def test_bridge_collision(self):
  with tempfile.TemporaryDirectory() as t:
   w=Workspace(ImageStore(Path(t)/'img',create=True));w.publish('a',b'a',['tag']);w.publish('b',b'b',['tag']);w.bind('source','x','a','live');w.bind('target','x','b','live');w.bridge('source','target','tag')
   self.assertEqual(w.read('target','x',{'a'}),b'a')
   self.assertEqual(w.read('target','x',{'b'}),b'b')
   with self.assertRaises(ValueError):w.view('target',{'a','b'})
if __name__=='__main__':unittest.main()
