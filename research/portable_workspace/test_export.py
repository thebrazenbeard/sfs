import tempfile,unittest
from pathlib import Path
from workspace import Workspace,ImageStore
class Export(unittest.TestCase):
 def test_portable_names(self):
  for paths in [('CON',),('Data/x','data/y'),('x','X'),('NUL/file',)]:
   with self.subTest(paths=paths),tempfile.TemporaryDirectory() as t:
    dest=Path(t)/'out';w=Workspace(ImageStore(Path(t)/'image',create=True));w.publish('e',b'a',[])
    for p in paths:w.bind('w',p,'e','live')
    with self.assertRaises(ValueError):w.export('w',{'e'},dest)
    self.assertFalse(dest.exists())
 def test_destination_exists(self):
  with tempfile.TemporaryDirectory() as t:
   dest=Path(t)/'out';dest.mkdir();(dest/'x').write_bytes(b'existing')
   w=Workspace(ImageStore(Path(t)/'image',create=True));w.publish('e',b'a',[]);w.bind('w','x','e','live')
   with self.assertRaises(FileExistsError):w.export('w',{'e'},dest)
   self.assertEqual((dest/'x').read_bytes(),b'existing')
