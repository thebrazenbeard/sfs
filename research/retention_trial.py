"""Test provider-recognized retention and functional recovery in temporary Git repos."""
import json
from pathlib import Path
import tempfile

from research.build_trial import PAYLOADS, PATHS, build, run
from research.git_trial import digest, git, stage
from sfs.git_provider import GitBlobs
from sfs.manifest import encode, decode
from sfs.providers import ReadFailure, read_verified
from sfs.snapshot import Snapshot


def study():
    scope = {'make', 'main', 'value', 'header', 'old'}
    snapshot = Snapshot(tuple(sorted(('project/' + PATHS[r], r, digest(PAYLOADS[r]))
                                     for r in scope)))
    raw = encode(snapshot)
    pin = digest(raw)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / 'source'
        source.mkdir()
        git(source, 'init', '-b', 'main', '--object-format=sha1')
        git(source, 'config', 'user.name', 'Fixture')
        git(source, 'config', 'user.email', 'fixture@example.invalid')
        for ref in sorted(scope - {'old'}):
            target = source / PATHS[ref]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(PAYLOADS[ref])
        git(source, 'add', '.')
        git(source, 'commit', '--no-gpg-sign', '-m', 'incomplete main')
        main = git(source, 'rev-parse', 'HEAD').decode().strip()
        objects = {r: git(source, 'rev-parse', main + ':' + PATHS[r]).decode().strip()
                   for r in sorted(scope - {'old'})}
        objects['old'] = git(source, 'hash-object', '-w', '--stdin',
                             data=PAYLOADS['old']).decode().strip()
        manifest_oid = git(source, 'hash-object', '-w', '--stdin', data=raw).decode().strip()
        # Provider-recognized root in this disposable repository only.
        tree_input = ('100644 blob ' + objects['old'] + '\tconfig-header\n' +
                      '100644 blob ' + manifest_oid + '\tmanifest.json\n').encode('ascii')
        tree = git(source, 'mktree', data=tree_input).decode().strip()
        retention = git(source, 'commit-tree', tree, '-p', main, '-m', 'retention fixture').decode().strip()
        git(source, 'update-ref', 'refs/heads/retention-fixture', retention)
        assert git(source, 'rev-parse', 'refs/heads/retention-fixture').decode().strip() == retention
        assert git(source, 'rev-parse', retention + ':config-header').decode().strip() == objects['old']
        assert git(source, 'rev-parse', retention + ':manifest.json').decode().strip() == manifest_oid
        for include_root in (False, True):
            name = 'complete' if include_root else 'main-only'
            bundle = root / (name + '.bundle')
            refs = ['main', 'retention-fixture'] if include_root else ['main']
            git(source, 'bundle', 'create', str(bundle), *refs)
            restored = root / (name + '.git')
            git(root, 'clone', '--bare', str(bundle), str(restored))
            git(restored, 'fsck', '--full', '--strict')
            # fsck verifies the Git backup's own graph, not this external manifest.
            snap = decode(raw, pin)
            provider = GitBlobs(restored, objects)
            files, unavailable = {}, []
            for path, ref, commitment in snap.entries:
                try:
                    data = read_verified(snap, path, scope, [provider], max_bytes=1024, max_attempts=1)
                except ReadFailure as exc:
                    assert exc.outcomes == ('unavailable',)
                    unavailable.append(ref)
                    continue
                plain = git(restored, 'cat-file', 'blob', objects[ref])
                assert data == plain and digest(plain) == commitment
                files[path.removeprefix('project/')] = data
            assert unavailable == ([] if include_root else ['old'])
            assert len(files) == (5 if include_root else 4)
            if include_root:
                restored_manifest = git(restored, 'cat-file', 'blob', manifest_oid)
                assert decode(restored_manifest, pin) == snapshot
                workspace = root / 'recovered'
                stage(workspace, files)
                assert build(workspace, 'historical') == 'historical'
                # Same exact bytes, but deliberately unusable compiler configuration.
                blocked = root / 'blocked'
                stage(blocked, files)
                failed = run(['make', '-B', 'CC=/bin/false', 'app'], blocked)
                assert failed.returncode != 0 and not (blocked / 'app').exists()
                assert all(digest((blocked / path).read_bytes()) == digest(data)
                           for path, data in files.items())
                blocked_exit = failed.returncode
            else:
                blocked_exit = None
            rows.append({'backup': name, 'git_fsck_pass': True,
                         'verified_inputs': len(files), 'missing_refs': unavailable,
                         'restored_manifest_verified': include_root,
                         'build_output': 'historical' if include_root else None,
                         'bad_compiler_exit': blocked_exit})
    return {'manifest_sha256': pin, 'retention_commit': retention, 'cases': rows}


if __name__ == '__main__':
    print(json.dumps(study(), sort_keys=True))
