import hashlib
import tempfile
import unittest
from pathlib import Path
from sfs.model import Artifact, Binding, Bridge, Consumer
from sfs.snapshot import Snapshot


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.old = Artifact('a@1', hashlib.sha256(b'old').hexdigest(), frozenset({'e'}))
        self.new = Artifact('a@1', hashlib.sha256(b'new').hexdigest(), frozenset({'e'}))
        self.scope = frozenset({'a@1'})
        self.args = ([self.old], [Binding('lab', 'a', 'a@1')],
                     [Bridge('lab', 'analysis')], Consumer('analysis', frozenset({'e'})), self.scope)

    def test_capture_freezes_commitment_and_selection(self):
        snap = Snapshot.capture(*self.args)
        self.args[0][0] = self.new
        self.args[1].clear()
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / 'blob'
            p.write_bytes(b'new')
            self.assertEqual(snap.paths(), ('lab/a',))
            with self.assertRaises(ValueError):
                snap.read('lab/a', self.scope, {'a@1': [p]})
            p.write_bytes(b'old')
            self.assertEqual(snap.read('lab/a', self.scope, {'a@1': [p]}), b'old')

    def test_real_location_change_and_unavailable_state(self):
        snap = Snapshot.capture(*self.args)
        with tempfile.TemporaryDirectory() as root:
            a, b = Path(root) / 'first', Path(root) / 'second'
            a.write_bytes(b'old')
            self.assertEqual(snap.read('lab/a', self.scope, {'a@1': [a]}), b'old')
            a.rename(b)
            with self.assertRaises(LookupError):
                snap.read('lab/a', self.scope, {'a@1': [a]})
            self.assertEqual(snap.read('lab/a', self.scope, {'a@1': [a, b]}), b'old')
            self.assertEqual(snap.paths(), ('lab/a',))

    def test_no_new_path_or_revoked_scope(self):
        snap = Snapshot.capture(*self.args)
        with self.assertRaises(KeyError):
            snap.read('invented', self.scope, {})
        with self.assertRaises(PermissionError):
            snap.read('lab/a', frozenset(), {})

    def test_corrupt_copy_and_valid_alternative(self):
        snap = Snapshot.capture(*self.args)
        with tempfile.TemporaryDirectory() as root:
            a, b = Path(root) / 'bad', Path(root) / 'good'
            a.write_bytes(b'new')
            b.write_bytes(b'old')
            self.assertEqual(snap.read('lab/a', self.scope, {'a@1': [a, b]}), b'old')
            with self.assertRaises(ValueError):
                snap.read('lab/a', self.scope, {'a@1': [a]})
