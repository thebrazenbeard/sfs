import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

from sfs.git_provider import GitBlobs
from sfs.providers import CAS, ReadFailure, read_verified
from sfs.snapshot import Snapshot


class GitProviderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / 'repo.git'
        subprocess.run(['git', 'init', '--bare', '--object-format=sha1', str(self.repo)],
                       check=True, capture_output=True)
        self.payload = b'payload\x00\xff'
        self.oid = self.git('hash-object', '-w', '--stdin', data=self.payload).decode().strip()
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.snap = Snapshot((('lab/a', 'a@1', self.digest),))

    def git(self, *args, data=None):
        return subprocess.run(['git', '--git-dir=' + str(self.repo), *args], input=data,
                              capture_output=True, check=True).stdout

    def resolve(self, objects, limit=32, alternatives=()):
        try:
            return read_verified(self.snap, 'lab/a', {'a@1'},
                                 [GitBlobs(self.repo, objects), *alternatives],
                                 max_bytes=limit, max_attempts=2)
        except ReadFailure as exc:
            return exc.outcomes

    def test_binary_blob_without_checkout(self):
        self.assertEqual(self.resolve({'a@1': self.oid}), self.payload)
        self.assertFalse((self.repo / 'lab').exists())

    def test_missing_and_size(self):
        self.assertEqual(self.resolve({'a@1': '0' * 40}), ('unavailable',))
        self.assertEqual(self.resolve({'a@1': self.oid}, limit=1), ('limit',))

    def test_wrong_blob_and_cas_fallback(self):
        wrong = self.git('hash-object', '-w', '--stdin', data=b'wrong').decode().strip()
        self.assertEqual(self.resolve({'a@1': wrong}), ('integrity',))
        (self.root / self.digest).write_bytes(self.payload)
        self.assertEqual(self.resolve({'a@1': wrong}, alternatives=(CAS(self.root),)), self.payload)

    def test_symbolic_revision_not_allowed(self):
        rejected = False
        try:
            self.resolve({'a@1': 'HEAD'})
        except ValueError:
            rejected = True
        self.assertTrue(rejected)

    def test_tree_not_a_blob(self):
        tree = self.git('mktree', data=b'').decode().strip()
        rejected = False
        try:
            self.resolve({'a@1': tree})
        except ValueError:
            rejected = True
        self.assertTrue(rejected)
