"""Canonical portable snapshot descriptors, not authenticated capabilities."""
import json
import re
from hashlib import sha256

from sfs.model import _parts
from sfs.snapshot import Snapshot

SCHEMA = 'sfs-snapshot-v1'


def _validated(entries):
    paths = set()
    commitments = {}
    result = []
    for entry in entries:
        if not isinstance(entry, (tuple, list)) or len(entry) != 3:
            raise ValueError('invalid entry')
        path, ref, digest = entry
        if not all(isinstance(x, str) for x in entry) or not ref:
            raise ValueError('invalid entry values')
        _parts(path)
        if len(path.split('/')) < 2 or not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise ValueError('invalid path or digest')
        if path in paths or commitments.setdefault(ref, digest) != digest:
            raise ValueError('duplicate path or inconsistent reference')
        paths.add(path)
        result.append((path, ref, digest))
    for path in paths:
        parts = path.split('/')
        if any('/'.join(parts[:i]) in paths for i in range(1, len(parts))):
            raise ValueError('file/directory collision')
    return tuple(sorted(result))


def encode(snapshot):
    entries = _validated(snapshot.entries)
    return json.dumps({'schema': SCHEMA, 'entries': entries},
                      sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def decode(data, expected_sha256):
    """Restore a snapshot only against a separately supplied trusted digest."""
    if sha256(data).hexdigest() != expected_sha256:
        raise ValueError('manifest commitment mismatch')
    obj = json.loads(data)
    if not isinstance(obj, dict) or set(obj) != {'schema', 'entries'} or obj['schema'] != SCHEMA:
        raise ValueError('invalid manifest schema')
    if not isinstance(obj['entries'], list):
        raise ValueError('invalid entries')
    snapshot = Snapshot(_validated(obj['entries']))
    if encode(snapshot) != data:
        raise ValueError('noncanonical manifest')
    return snapshot
