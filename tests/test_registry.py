import tempfile
import unittest
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from sfs.custody import Claim, Policy, Unresolved, resolve
from sfs.snapshot import Snapshot
from sfs.registry import Registry, Conflict

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / 'db.sqlite'
        self.reg = Registry(self.path)
        p = self.root / 'data'; p.write_bytes(b'12')
        st = p.stat()
        self.claim = Claim('c','r','p',str(p),st.st_dev,st.st_ino)
        self.snap = Snapshot((('work/data','r',sha256(b'12').hexdigest()),))
        self.policy = Policy(frozenset({'r'}),frozenset({'c'}),('p',))
    def test_reopen_and_history(self):
        self.assertEqual(self.reg.append(self.claim,'admit',0),1)
        moved = self.root / 'moved'; Path(self.claim.locator).rename(moved)
        new = replace(self.claim,locator=str(moved))
        self.assertEqual(self.reg.append(new,'relocate',1),2)
        reopened = Registry(self.path)
        self.assertEqual(reopened.view(),(2,(new,)))
        self.assertEqual(reopened.view(1),(1,(self.claim,)))
        self.assertEqual(resolve(self.snap,'work/data',reopened.view()[1],self.policy)[0],b'12')
        with self.assertRaises(Unresolved): resolve(self.snap,'work/data',reopened.view(1)[1],self.policy)
    def test_stale_writer_and_identity_change(self):
        self.reg.append(self.claim,'admit',0)
        with self.assertRaises(Conflict): Registry(self.path).append(self.claim,'retire',0)
        with self.assertRaises(Conflict): self.reg.append(replace(self.claim,inode=self.claim.inode+1),'relocate',1)
        self.assertEqual(self.reg.view(),(1,(self.claim,)))
    def test_retirement_terminal_and_old_view(self):
        self.reg.append(self.claim,'admit',0)
        self.reg.append(self.claim,'retire',1)
        self.assertEqual(self.reg.view(),(2,()))
        self.assertEqual(self.reg.view(1),(1,(self.claim,)))
        with self.assertRaises(Conflict): self.reg.append(self.claim,'admit',2)
        with self.assertRaises(Conflict): self.reg.append(self.claim,'relocate',2)
        with self.assertRaises(Unresolved): resolve(self.snap,'work/data',self.reg.view()[1],self.policy)
    def test_explicit_replica_distinct_claim(self):
        self.reg.append(self.claim,'admit',0)
        p=self.root/'replica'; p.write_bytes(b'12'); s=p.stat()
        replica=Claim('d','r','q',str(p),s.st_dev,s.st_ino)
        self.reg.append(replica,'admit',1)
        self.assertEqual(self.reg.view(),(2,(self.claim,replica)))
        with self.assertRaises(Conflict): self.reg.append(replica,'admit',2)
        with self.assertRaises(ValueError): self.reg.view(3)

if __name__ == '__main__': unittest.main()
