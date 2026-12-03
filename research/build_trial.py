"""Trusted synthetic GNU Make/C workload; never stage or execute unknown code."""
import json
import os
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from sfs.manifest import decode, encode
from sfs.model import Artifact, Binding, Bridge, Consumer
from sfs.snapshot import Snapshot


import utils.transport
import utils.session
def digest(data):
    return sha256(data).hexdigest()


PAYLOADS = {
    'make': b'app: main.c lib/value.c lib/value.h config/version.h\n\t$(CC) main.c lib/value.c -o app\n',
    'main': b'#include <stdio.h>\n#include "lib/value.h"\nint main(void) { puts(value()); return 0; }\n',
    'value': b'#include "value.h"\n#include "../config/version.h"\nconst char *value(void) { return LABEL; }\n',
    'header': b'const char *value(void);\n',
    'old': b'#define LABEL "historical"\n',
    'new': b'#define LABEL "current"\n',
}
PATHS = {'make': 'Makefile', 'main': 'main.c', 'value': 'lib/value.c',
         'header': 'lib/value.h', 'old': 'config/version.h', 'new': 'config/version.h'}


def stage_fixture(manifest, expected, scope, locators, destination):
    """Only the hard-coded, trusted fixture paths are eligible for this study."""
    snap = decode(Path(manifest).read_bytes(), expected)
    eligible = frozenset(scope)
    expected_entries = {('project/' + PATHS[r], r, digest(PAYLOADS[r])) for r in eligible}
    assert set(snap.entries) == expected_entries
    root = Path(destination)
    root.mkdir()
    for path, ref, _ in snap.entries:
        target = root / path.removeprefix('project/')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(snap.read(path, eligible, {ref: (locators[ref],)}))


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=15,
                          env={'PATH': os.environ['PATH'], 'LC_ALL': 'C'})


def build(root, expected):
    result = run(['make', '-B', 'app'], root)
    assert result.returncode == 0, result.stderr
    app = run([str(root / 'app')], root)
    assert app.returncode == 0 and app.stdout.strip() == expected, app.stderr
    return app.stdout.strip()


def child_stage(manifest, expected, scope, locators, root):
    command = ('import json,sys; from research.build_trial import stage_fixture; '
               'stage_fixture(sys.argv[1],sys.argv[2],json.loads(sys.argv[3]),'
               'json.loads(sys.argv[4]),sys.argv[5])')
    locators = {r: str(p) for r, p in locators.items()}
    result = run([sys.executable, '-c', command, str(manifest), expected,
                  json.dumps(sorted(scope)), json.dumps(locators), str(root)], Path.cwd())
    assert result.returncode == 0, result.stderr


def study():
    catalog = tuple(Artifact(r, digest(data), frozenset({'build'}))
                    for r, data in PAYLOADS.items())
    members = tuple(Binding('project', PATHS[r], r) for r in PAYLOADS)
    bridge = (Bridge('project', 'builder'),)
    consumer = Consumer('builder', frozenset({'build'}))
    common = {'make', 'main', 'value', 'header'}
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        provider = root / 'provider'
        provider.mkdir()
        locators = {}
        for ref, data in PAYLOADS.items():
            path = provider / ref
            path.write_bytes(data)
            locators[ref] = path
        for ref, label in (('old', 'historical'), ('new', 'current')):
            scope = common | {ref}
            snap = Snapshot.capture(catalog, members, bridge, consumer, scope)
            manifest = root / (ref + '.json')
            raw = encode(snap)
            manifest.write_bytes(raw)
            commitment = digest(raw)
            # Rebind an actual provider file after manifest creation.
            moved = root / ('relocated-' + ref)
            locators[ref].rename(moved)
            locators[ref] = moved
            staged = root / ('sfs-' + ref)
            child_stage(manifest, commitment, scope, locators, staged)
            manual, linked = root / ('copy-' + ref), root / ('link-' + ref)
            manual.mkdir()
            linked.mkdir()
            # Ordinary authored staging uses the same explicit bindings and bytes.
            for r in sorted(scope):
                for target_root in (manual, linked):
                    target = target_root / PATHS[r]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if target_root == manual:
                        shutil.copyfile(locators[r], target)
                    else:
                        target.symlink_to(locators[r])
            size = sum(len(PAYLOADS[r]) for r in scope)
            assert build(staged, label) == build(manual, label) == build(linked, label)
            # Change the provider after successful staging. A raw symlink view
            # is live; a verified copied view is pinned. Force recompilation.
            moved.write_bytes(b'#define LABEL "changed"\n')
            assert build(staged, label) == build(manual, label)
            assert build(linked, 'changed') == 'changed'
            try:
                snap.read('project/config/version.h', scope, {ref: (moved,)})
            except ValueError:
                pass
            else:
                raise AssertionError('changed provider accepted')
            moved.write_bytes(PAYLOADS[ref])
            rows.append({'world': ref, 'initial_output': label, 'files': len(scope),
                         'manifest_bytes': len(raw), 'manifest_sha256': commitment,
                         'sfs_copy_bytes': size, 'ordinary_copy_bytes': size,
                         'symlink_copied_payload_bytes': 0, 'child_restore_after_relocation': True,
                         'copy_output_after_provider_change': label,
                         'symlink_output_after_provider_change': 'changed',
                         'changed_provider_rejected': True})
        # Selection need not include dependencies: no automatic expansion of scope.
        scope = common
        snap = Snapshot.capture(catalog, members, bridge, consumer, scope)
        manifest = root / 'incomplete.json'
        raw = encode(snap)
        manifest.write_bytes(raw)
        target = root / 'incomplete'
        child_stage(manifest, digest(raw), scope, locators, target)
        failed = run(['make', '-B', 'app'], target)
        assert failed.returncode != 0 and not (target / 'app').exists()
        assert all(locators[r].read_bytes() == data for r, data in PAYLOADS.items())
    return {'worlds': rows, 'provider_payload_bytes': sum(map(len, PAYLOADS.values())),
            'missing_dependency_build_exit': failed.returncode,
            'missing_dependency_no_output': True, 'provider_bytes_restored': True}


if __name__ == '__main__':
    print(json.dumps(study(), sort_keys=True))
