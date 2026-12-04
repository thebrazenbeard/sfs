import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
import hierarchy as h
HERE=Path(__file__).resolve().parent
class CLI(unittest.TestCase):
 def test_branch_and_historical_commands(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'demo.img';shutil.copyfile(HERE/'sample.img',p)
   def run(*args,ok=True,flags=()):
    r=subprocess.run([sys.executable,'-B',str(HERE/'sfs.py'),str(p),*flags,*args],capture_output=True,text=True)
    self.assertEqual(r.returncode==0,ok,r.stderr);return r.stdout.strip()
   base=h.head(p);before=p.read_bytes()
   r=subprocess.run([sys.executable,'-B',str(HERE/'sfs.py'),str(p),'fork','work','trial'],capture_output=True,text=True)
   self.assertEqual(r.returncode,0,r.stderr)
   self.assertEqual(json.loads(run('list','trial','--allow','rate','hours'))['revised/rate']['mode'],'live')
   rev=run('publish','rate',str(HERE/'new-rate.ini'),'--tags','cost','--world','trial')
   self.assertEqual(run('read','trial','revised/rate','--allow','rate'),'[job]\nrate=25')
   self.assertEqual(run('read','work','revised/rate','--allow','rate'),'[job]\nrate=20')
   prior=h.head(p)
   run('reconcile','trial','merged')
   self.assertEqual(json.loads(run('list','merged','--allow','rate'))['revised/rate']['revision'],rev)
   self.assertEqual(json.loads(run('info',flags=('--historical-head',prior)))['head'],prior)
   self.assertEqual(run('read','trial','revised/rate','--allow','rate',flags=('--historical-head',prior)),'[job]\nrate=25')
   before=p.read_bytes();run('publish','rate',str(HERE/'new-rate.ini'),ok=False,flags=('--historical-head',prior));run('info',ok=False,flags=('--expected-head',base));self.assertEqual(p.read_bytes(),before)
