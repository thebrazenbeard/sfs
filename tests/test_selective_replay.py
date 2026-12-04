"""Differential qualification of the already-written selective-replay candidate."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from research.legacy_registry import LegacyRegistry
from sfs.custody import Claim, Policy, Unresolved
from sfs.registry import Conflict, Registry
from sfs.snapshot import Snapshot


class SelectiveReplayTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.registry = Registry(self.root / 'registry.db')
        self.claims = {}
        for name, ref, payload in [('a', 'r', b'hello'), ('b', 'r', b'hello'), ('c', 's', b'world'), ('d', 't', b'other')]:
            path = self.root / name
            path.write_bytes(payload)
            st = path.stat()
            claim = Claim(name, ref, name, str(path), st.st_dev, st.st_ino)
            self.registry.append(claim, 'admit', self.registry.stamp().generation)
            self.claims[name] = claim
        self.snapshot = Snapshot(tuple((path, ref, sha256(data).hexdigest()) for path, ref, data in [('w/a', 'r', b'hello'), ('w/alias', 'r', b'hello'), ('w/c', 's', b'world'), ('other/d', 't', b'other')]))
        self.policy = Policy(frozenset({'r', 's', 't'}), frozenset(self.claims), ('a', 'b', 'c', 'd'))

    def compare(self, paths, stamp=None):
        stamp = self.registry.stamp() if stamp is None else stamp
        results = []
        for resolve in (self.registry.resolve_batch, lambda *args: LegacyRegistry.resolve_batch(self.registry, *args)):
            try:
                results.append(('ok', resolve(self.snapshot, paths, self.policy, stamp)))
            except Unresolved as exc:
                results.append(('unavailable', exc.outcomes))
            except Conflict:
                results.append(('stale',))
        self.assertEqual(results[0], results[1])
        return results[0]

    def test_aliases_and_failed_attempt_receipts(self):
        Path(self.claims['a'].locator).write_bytes(b'wrong')
        status, (values, receipt) = self.compare(('w/a', 'w/alias', 'w/c'))
        self.assertEqual(status, 'ok')
        self.assertEqual(values, (b'hello', b'hello', b'world'))
        self.assertEqual([r.claim_id for r in receipt.reads], ['b', 'b', 'c'])
        self.assertEqual(receipt.reads[0].outcomes, (('a', 'integrity'),))
        self.assertEqual(receipt.reads[1].outcomes, (('a', 'integrity'),))
        self.registry.append(self.claims['b'], 'retire', self.registry.stamp().generation)
        self.assertEqual(self.compare(('w/a',)), ('unavailable', (('a', 'integrity'),)))

    def test_unrelated_update_still_invalidates_global_stamp(self):
        before = self.registry.stamp()
        self.assertEqual(self.compare(('w/a',), before)[0], 'ok')
        self.registry.append(self.claims['d'], 'retire', before.generation)
        self.assertEqual(self.compare(('w/a',), before), ('stale',))
        self.assertEqual(self.compare(('w/a',))[0], 'ok')
        self.assertEqual(self.compare(('other/d',)), ('unavailable', ()))

    def test_relocation_and_reference_immutability(self):
        before = self.registry.stamp()
        a = self.claims['a']
        path = self.root / 'relocated'
        Path(a.locator).rename(path)
        moved = replace(a, locator=str(path))
        self.registry.append(moved, 'relocate', before.generation)
        status, (_, receipt) = self.compare(('w/alias', 'w/a'))
        self.assertEqual(status, 'ok')
        self.assertEqual([r.claim for r in receipt.reads], [moved, moved])
        with self.assertRaises(Conflict):
            self.registry.append(replace(moved, ref='s'), 'relocate', self.registry.stamp().generation)
        self.assertEqual(self.compare(('w/c',))[0], 'ok')


if __name__ == '__main__':
    unittest.main()
