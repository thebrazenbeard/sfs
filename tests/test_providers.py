import hashlib
import tempfile
import unittest
from pathlib import Path

from sfs.snapshot import Snapshot
from sfs.providers import CAS, LocalFiles, ReadFailure, read_verified


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.payload = b'abc'
        self.digest = hashlib.sha256(self.payload).hexdigest()
        self.snap = Snapshot((('lab/a', 'a@1', self.digest),))
        self.scope = {'a@1'}
        self.path = self.root / 'first'
        self.path.write_bytes(self.payload)
        self.cas = self.root / 'cas'
        self.cas.mkdir()
        (self.cas / self.digest).write_bytes(self.payload)

    def read(self, providers, **kw):
        return read_verified(self.snap, 'lab/a', self.scope, providers,
                             max_bytes=kw.get('max_bytes', 3),
                             max_attempts=kw.get('max_attempts', 3))

    def test_local_and_cas_replacement(self):
        local = LocalFiles({'a@1': self.path})
        self.assertEqual(self.read([local]), self.payload)
        self.path.rename(self.root / 'moved')
        self.assertEqual(self.read([local, CAS(self.cas)]), self.payload)

    def test_wrong_bytes_then_valid(self):
        self.path.write_bytes(b'bad')
        local = LocalFiles({'a@1': self.path})
        self.assertEqual(self.read([local, CAS(self.cas)]), self.payload)
        with self.assertRaises(ReadFailure) as caught:
            self.read([local])
        self.assertEqual(caught.exception.outcomes, ('integrity',))

    def test_limit_and_fallback(self):
        self.path.write_bytes(b'x' * 10000)
        local = LocalFiles({'a@1': self.path})
        with self.assertRaises(ReadFailure) as caught:
            self.read([local])
        self.assertEqual(caught.exception.outcomes, ('limit',))
        self.assertEqual(self.read([local, CAS(self.cas)]), self.payload)
        with self.assertRaises(ReadFailure) as caught:
            self.read([CAS(self.cas)], max_bytes=2)
        self.assertEqual(caught.exception.outcomes, ('limit',))

    def test_scope_before_provider_access(self):
        class Unexpected:
            def read(self, *args):
                raise AssertionError('provider must not be contacted')
        with self.assertRaises(PermissionError):
            read_verified(self.snap, 'lab/a', set(), [Unexpected()],
                          max_bytes=3, max_attempts=1)

    def test_permission_denial_does_not_fallback(self):
        class Denied:
            def read(self, *args):
                raise PermissionError('denied')
        with self.assertRaises(PermissionError):
            self.read([Denied(), CAS(self.cas)])

    def test_attempt_budget(self):
        def providers():
            yield LocalFiles({})
            raise AssertionError('attempt budget must not fetch another provider')
        with self.assertRaises(ReadFailure) as caught:
            self.read(providers(), max_attempts=1)
        self.assertEqual(caught.exception.outcomes, ('unavailable',))

    def test_empty_file_and_nonregular_path(self):
        empty = self.root / 'empty'
        empty.write_bytes(b'')
        snap = Snapshot((('lab/empty', 'e', hashlib.sha256(b'').hexdigest()),))
        self.assertEqual(read_verified(snap, 'lab/empty', {'e'},
                         [LocalFiles({'e': empty})], max_bytes=0, max_attempts=1), b'')
        with self.assertRaises(ReadFailure) as caught:
            self.read([LocalFiles({'a@1': self.root})])
        self.assertEqual(caught.exception.outcomes, ('unavailable',))

    def test_invalid_budget(self):
        for kwargs in ({'max_bytes': -1}, {'max_attempts': 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.read([CAS(self.cas)], **kwargs)
