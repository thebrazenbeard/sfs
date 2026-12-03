import hashlib
import json
import unittest

from sfs.manifest import decode, encode
from sfs.snapshot import Snapshot


def digest(data):
    return hashlib.sha256(data).hexdigest()


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.commitment = digest(b'payload')
        self.snapshot = Snapshot((('lab/a', 'a@1', self.commitment),
                                  ('lab/b', 'a@1', self.commitment)))

    def test_canonical_roundtrip(self):
        data = encode(self.snapshot)
        self.assertEqual(decode(data, digest(data)), self.snapshot)
        self.assertEqual(encode(Snapshot(tuple(reversed(self.snapshot.entries)))), data)

    def test_commitment_mismatch(self):
        with self.assertRaises(ValueError):
            decode(encode(self.snapshot), '0' * 64)

    def test_invalid_structure_even_with_matching_hash(self):
        bad = [
            [['../outside', 'a@1', self.commitment]],
            [['lab/a', 'a@1', 'not-a-digest']],
            [['lab/a', 'a@1', self.commitment], ['lab/a', 'a@1', self.commitment]],
            [['lab/a', 'a@1', self.commitment], ['lab/a/b', 'b@1', self.commitment]],
            [['lab/a', 'a@1', self.commitment], ['lab/b', 'a@1', '0' * 64]],
        ]
        for entries in bad:
            with self.subTest(entries=entries):
                data = json.dumps({'schema': 'sfs-snapshot-v1', 'entries': entries},
                                  sort_keys=True, separators=(',', ':')).encode('ascii')
                with self.assertRaises(ValueError):
                    decode(data, digest(data))

    def test_noncanonical_representation_rejected(self):
        data = b' ' + encode(self.snapshot)
        with self.assertRaises(ValueError):
            decode(data, digest(data))
