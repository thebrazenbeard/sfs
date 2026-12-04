import shutil
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from sfs.custody import Claim, Policy, Unresolved
from sfs.registry import Registry, Conflict
from sfs.snapshot import Snapshot

class CurrentBatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = self.root / 'registry.db'
        self.reg = Registry(self.db)
        self.claims = []
        for name, data in [('a', b'12'), ('b', b'34')]:
            p = self.root / name; p.write_bytes(data); st = p.stat()
            self.claims.append(Claim(name, name, 'p', str(p), st.st_dev, st.st_ino))
        for i, c in enumerate(self.claims): self.reg.append(c, 'admit', i)
        self.snap = Snapshot((('w/a', 'a', sha256(b'12').hexdigest()), ('w/b', 'b', sha256(b'34').hexdigest())))
        self.policy = Policy(frozenset({'a','b'}), frozenset({'a','b'}), ('p',))

    def test_receipt_and_reopen(self):
        expected = self.reg.stamp()
        reopened = Registry(self.db)
        self.assertEqual(reopened.stamp(), expected)
        values, receipt = reopened.resolve_batch(self.snap, ('w/a','w/b'), self.policy, expected)
        self.assertEqual(values, (b'12',b'34'))
        self.assertEqual(receipt.stamp, expected)
        self.assertEqual(tuple(r.path for r in receipt.reads), ('w/a','w/b'))
        self.assertEqual(tuple(r.claim_id for r in receipt.reads), ('a','b'))

    def test_retirement_invalidates_stamp(self):
        expected = self.reg.stamp()
        self.reg.append(self.claims[1], 'retire', 2)
        self.assertEqual(Path(self.claims[1].locator).read_bytes(), b'34')
        self.assertEqual(self.reg.view(2)[1], tuple(self.claims))
        with self.assertRaises(Conflict): self.reg.resolve_batch(self.snap, ('w/a','w/b'), self.policy, expected)
        with self.assertRaises(Unresolved): self.reg.resolve_batch(self.snap, ('w/a','w/b'), self.policy, self.reg.stamp())

    def test_registry_substitution_and_same_generation_fork(self):
        other = Registry(self.root/'other.db')
        for i,c in enumerate(self.claims): other.append(c,'admit',i)
        with self.assertRaises(Conflict): other.resolve_batch(self.snap, ('w/a',), self.policy, self.reg.stamp())
        fork_path = self.root/'fork.db'; shutil.copyfile(self.db, fork_path)
        fork = Registry(fork_path)
        self.reg.append(self.claims[0],'retire',2)
        fork.append(self.claims[1],'retire',2)
        self.assertEqual(fork.stamp().registry_id, self.reg.stamp().registry_id)
        self.assertEqual(fork.stamp().generation, self.reg.stamp().generation)
        with self.assertRaises(Conflict): fork.resolve_batch(self.snap, ('w/a',), self.policy, self.reg.stamp())

    def test_competing_writers(self):
        gate = Barrier(2)
        def retire(c):
            reg = Registry(self.db); gate.wait(timeout=5)
            try: return reg.append(c,'retire',2)
            except Conflict: return 'conflict'
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(retire, self.claims))
        self.assertCountEqual(results,[3,'conflict'])
        self.assertEqual(len(self.reg.view()[1]),1)
        self.assertEqual(self.reg.stamp().generation,3)

    def test_batch_limits_and_integrity(self):
        token = self.reg.stamp()
        with self.assertRaises(ValueError): self.reg.resolve_batch(self.snap, (), self.policy, token)
        with self.assertRaises(ValueError): self.reg.resolve_batch(self.snap, ('w/a','w/a'), self.policy, token)
        with self.assertRaises(ValueError): self.reg.resolve_batch(self.snap, ('w/a','w/b'), self.policy, token, max_total_bytes=3)
        Path(self.claims[1].locator).write_bytes(b'99')
        with self.assertRaises(Unresolved): self.reg.resolve_batch(self.snap, ('w/a','w/b'), self.policy, token)
        self.assertEqual(self.reg.stamp(), token)

if __name__ == '__main__': unittest.main()
