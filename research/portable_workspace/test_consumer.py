import tempfile, unittest, subprocess, sys, json
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore
from consumer import prepare

SCOPE={'rate','hours'}
RATE=b'[job]\nrate=20\nunit=USD/hour\n'
HOURS=b'[job]\nhours=6\nunit=hour\n'
def manifest(path_bound=False):
    roles={k:{'entity':k,'key':k,'unit':u} for k,u in [('rate','USD/hour'),('hours','hour')]}
    if path_bound:
        for k,r in roles.items():r['path']='inputs/'+k
    return roles

def fixture(cls,p):
    w=Workspace(cls(p,create=True));w.publish('rate',RATE,['cost']);w.publish('hours',HOURS,['cost'])
    for e in sorted(SCOPE):w.bind('work','inputs/'+e,e,'live')
    w.fork('work','trial');w.rename('trial','inputs','shared');w.fork('trial','later')
    w.rename('trial','shared/rate','left/rate');w.rename('later','shared/hours','right/hours');w.reconcile('later','merged')
    return w

class Consumer(unittest.TestCase):
 def test_consumer_relative_arrangement(self):
  for cls in (ImageStore,SQLStore):
   with self.subTest(backend=cls.__name__),tempfile.TemporaryDirectory() as t:
    p=Path(t);w=fixture(cls,p/'volume');before=(p/'volume').read_bytes()
    with self.assertRaisesRegex(ValueError,'unavailable'):prepare(w,'merged',SCOPE,manifest(True),p/'strict')
    self.assertFalse((p/'strict').exists())
    receipt=prepare(w,'merged',SCOPE,manifest(),p/'flex')
    self.assertEqual(receipt['roles']['rate']['path'],'left/rate')
    self.assertEqual((p/'flex'/'hours').read_bytes(),HOURS)
    app=subprocess.check_output([sys.executable,str(Path(__file__).with_name('estimate.py')),str(p/'flex')],text=True)
    self.assertEqual(app.strip(),'120.00');self.assertEqual((p/'volume').read_bytes(),before)
 def test_preflight_before_payload_access(self):
  for cls in (ImageStore,SQLStore):
   with self.subTest(backend=cls.__name__),tempfile.TemporaryDirectory() as t:
    p=Path(t);w=fixture(cls,p/'volume');m=manifest();m['rate']['revision']='0'*32
    original=w.store.read;reads=[]
    def read(r):reads.append(r);return original(r)
    w.store.read=read
    with self.assertRaisesRegex(ValueError,'revision mismatch'):prepare(w,'merged',SCOPE,m,p/'stale')
    with self.assertRaisesRegex(ValueError,'unavailable'):prepare(w,'merged',{'rate'},manifest(),p/'denied')
    with self.assertRaisesRegex(ValueError,'head mismatch'):prepare(w,'merged',SCOPE,manifest(),p/'head',expected_head='wrong')
    self.assertEqual(reads,[]);self.assertFalse((p/'stale').exists());self.assertFalse((p/'denied').exists())
 def test_invalid_payload_and_ambiguity(self):
  for cls in (ImageStore,SQLStore):
   with self.subTest(backend=cls.__name__),tempfile.TemporaryDirectory() as t:
    p=Path(t);w=fixture(cls,p/'volume')
    w.publish_branch('merged','rate',b'[job]\nrate=20\nunit=EUR/hour\n',['cost'])
    with self.assertRaisesRegex(ValueError,'unit mismatch'):prepare(w,'merged',SCOPE,manifest(),p/'unit')
    self.assertFalse((p/'unit').exists())
    w.publish_branch('merged','rate',b'[job]\nrate=NaN\nunit=USD/hour\n',['cost'])
    with self.assertRaisesRegex(ValueError,'invalid number'):prepare(w,'merged',SCOPE,manifest(),p/'nan')
    w.publish_branch('merged','rate',RATE,['cost']);w.bind('merged','alias/rate','rate','live')
    with self.assertRaisesRegex(ValueError,'ambiguous'):prepare(w,'merged',SCOPE,manifest(),p/'ambig')
    m=manifest();m['rate']['path']='left/rate';prepare(w,'merged',SCOPE,m,p/'explicit')
    self.assertEqual((p/'explicit'/'rate').read_bytes(),RATE)
 def test_integrity_no_export(self):
  for cls in (ImageStore,SQLStore):
   with self.subTest(backend=cls.__name__),tempfile.TemporaryDirectory() as t:
    p=Path(t);w=fixture(cls,p/'volume');original=w.store.read
    rev=w.view('merged',SCOPE)['left/rate']['revision']
    w.store.read=lambda r: b'bad' if r==rev else original(r)
    with self.assertRaisesRegex(ValueError,'integrity'):prepare(w,'merged',SCOPE,manifest(),p/'broken')
    self.assertFalse((p/'broken').exists())
 def test_cli_sample(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);w=fixture(ImageStore,p/'volume');(p/'manifest.json').write_text(json.dumps(manifest()))
   result=subprocess.run([sys.executable,str(Path(__file__).with_name('consumer.py')),str(p/'volume'),'merged',str(p/'manifest.json'),str(p/'export'),'--allow','rate','hours'],capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stderr)
   self.assertEqual(json.loads(result.stdout)['roles']['rate']['path'],'left/rate')
   self.assertEqual((p/'export'/'rate').read_bytes(),RATE)
