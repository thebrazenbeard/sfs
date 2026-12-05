"""Repository-backed realization using a self-authored build fixture only."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile

from research.build_trial import PAYLOADS, PATHS, build
from sfs.git_provider import GitBlobs
from sfs.manifest import decode, encode
from sfs.providers import CAS, ReadFailure, read_verified
from sfs.snapshot import Snapshot


def digest(data):
    return sha256(data).hexdigest()


def git(root, *args, data=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_DATE='2000-01-01T00:00:00Z', GIT_COMMITTER_DATE='2000-01-01T00:00:00Z',
               LC_ALL='C')
    return subprocess.run(['git', '-C', str(root), *args], input=data, env=env,
                          capture_output=True, check=True, timeout=15).stdout


def stage(root, files):
    root.mkdir()
    for path, data in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def study():
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root / 'source'
        src.mkdir()
        git(src, 'init', '-b', 'main', '--object-format=sha1')
        git(src, 'config', 'user.name', 'Fixture')
        git(src, 'config', 'user.email', 'fixture@example.invalid')
        common = {'make', 'main', 'value', 'header'}
        worlds = []
        for ref, label in [('old', 'historical'), ('new', 'current')]:
            scope = common | {ref}
            for r in sorted(scope):
                target = src / PATHS[r]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(PAYLOADS[r])
            git(src, 'add', '.')
            git(src, 'commit', '--no-gpg-sign', '-m', label)
            commit = git(src, 'rev-parse', 'HEAD').decode().strip()
            objects = {r: git(src, 'rev-parse', commit + ':' + PATHS[r]).decode().strip()
                       for r in scope}
            snapshot = Snapshot(tuple(sorted(('project/' + PATHS[r], r, digest(PAYLOADS[r]))
                                             for r in scope)))
            raw = encode(snapshot)
            worlds.append((ref, label, scope, commit, objects, raw))
        orphan = b'untracked but logically referenced\n'
        oid = git(src, 'hash-object', '-w', '--stdin', data=orphan).decode().strip()
        snap = Snapshot((('lab/orphan', 'orphan', digest(orphan)),))
        opts = dict(max_bytes=1024, max_attempts=2)
        assert read_verified(snap, 'lab/orphan', {'orphan'},
                             [GitBlobs(src / '.git', {'orphan': oid})], **opts) == orphan
        bundle = root / 'history.bundle'
        git(src, 'bundle', 'create', str(bundle), 'main')
        restored = root / 'restored.git'
        git(root, 'clone', '--bare', str(bundle), str(restored))
        assert not (restored / 'main.c').exists()
        for ref, label, scope, commit, objects, raw in worlds:
            view = decode(raw, digest(raw))
            provider = GitBlobs(restored, objects)
            sfs = {path.removeprefix('project/'): read_verified(view, path, scope, [provider], **opts)
                   for path in view.paths()}
            plain = {PATHS[r]: git(restored, 'show', commit + ':' + PATHS[r]) for r in scope}
            assert all(digest(plain[PATHS[r]]) == digest(PAYLOADS[r]) for r in scope)
            assert sfs == plain and encode(view) == raw
            for method, files in [('sfs', sfs), ('git', plain)]:
                target = root / (ref + '-' + method)
                stage(target, files)
                assert build(target, label) == label
            rows.append({'world': ref, 'commit': commit, 'paths': len(sfs),
                         'manifest_sha256': digest(raw), 'payload_bytes': sum(map(len, sfs.values())),
                         'build_outputs': [label, label]})
        try:
            read_verified(snap, 'lab/orphan', {'orphan'},
                          [GitBlobs(restored, {'orphan': oid})], **opts)
        except ReadFailure as exc:
            assert exc.outcomes == ('unavailable',)
        else:
            raise AssertionError('unreachable object unexpectedly included in bundle')
        cas = root / 'cas'
        cas.mkdir()
        (cas / digest(orphan)).write_bytes(orphan)
        assert read_verified(snap, 'lab/orphan', {'orphan'},
                             [GitBlobs(restored, {'orphan': oid}), CAS(cas)], **opts) == orphan
    return {'worlds': rows, 'builds': 4, 'orphan_source_available': True,
            'orphan_missing_from_bundle_clone': True, 'orphan_cas_recovery': True,
            'orphan_bytes': len(orphan)}


if __name__ == '__main__':
    print(json.dumps(study(), sort_keys=True))
