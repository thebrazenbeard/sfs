import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class MembershipCLI(unittest.TestCase):
 def test_explicit_move_choice(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'demo.img';shutil.copyfile(HERE/'sample.img',p)
   def run(*args,ok=True):
    r=subprocess.run([sys.executable,'-B',str(HERE/'sfs.py'),str(p),*args],capture_output=True,text=True)
    self.assertEqual(r.returncode==0,ok,r.stderr);return r.stdout
   run('fork','work','trial');run('rename','work','revised','left');run('rename','trial','revised','right')
   before=p.read_bytes();run('reconcile','trial','merged',ok=False);self.assertEqual(p.read_bytes(),before)
   rows=json.loads(run('memberships','trial','--allow','rate','hours'))
   self.assertEqual(set(rows),{'right/rate','right/hours'})
   args=[item for row in rows.values() for item in ('--choose-membership',row['id']+'='+row['revision'])]
   run('reconcile','trial','merged',*args)
   self.assertEqual(set(json.loads(run('list','merged','--allow','rate','hours'))),set(rows))
