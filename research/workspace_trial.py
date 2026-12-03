"""Compare a temporary projected tree with explicit GNU grep access.

Linux synthetic fixture only. Not an access sandbox or a native filesystem.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from sfs.model import Artifact, Binding, Bridge, Consumer
from sfs.snapshot import Snapshot


def digest(data):
    return hashlib.sha256(data).hexdigest()


def grep(args, cwd):
    result = subprocess.run(['grep', '-Hn', '-e', 'ALERT', *args], cwd=cwd,
                            capture_output=True, text=True, check=False,
                            env={**os.environ, 'LC_ALL': 'C'}, timeout=5)
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def study():
    payloads = {'report@1': b'ALERT old\n', 'report@2': b'ALERT new\n',
                'hidden@1': b'ALERT hidden\n'}
    catalog = tuple(Artifact(ref, digest(data), frozenset({'evidence'}))
                    for ref, data in payloads.items())
    members = tuple(Binding(domain, name, ref)
                    for ref in ('report@1', 'report@2')
                    for domain, name in (('lab', 'report.txt'), ('archive', 'alias.txt')))
    members += (Binding('lab', 'hidden.txt', 'hidden@1'),)
    bridges = (Bridge('lab', 'analysis'), Bridge('archive', 'analysis'))
    consumer = Consumer('analysis', frozenset({'evidence'}))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        provider = root / 'provider'
        provider.mkdir()
        copies = {}
        for ref, data in payloads.items():
            file = provider / ref
            file.write_bytes(data)
            copies[ref] = (file,)
        for ref in ('report@1', 'report@2'):
            scope = frozenset({ref})
            view = Snapshot.capture(catalog, members, bridges, consumer, scope)
            # Baseline: verify each unique eligible payload, then invoke grep on
            # the physical file and map its results to the logical names.
            baseline = []
            searched = {}
            for path, identity, commitment in view.entries:
                file = copies[identity][0]
                assert digest(file.read_bytes()) == commitment
                if identity not in searched:
                    searched[identity] = [line.split(':', 1)[1]
                                          for line in grep([file.name], provider)]
                baseline.extend(path + ':' + match for match in searched[identity])
            with tempfile.TemporaryDirectory(dir=root) as workspace:
                tree = Path(workspace)
                for path in view.paths():
                    target = tree / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(view.read(path, scope, copies))
                actual = sorted(line.removeprefix('./') for line in grep(['-r', '.'], tree))
                assert actual == sorted(baseline)
                assert not (tree / 'lab/hidden.txt').exists()
                assert len(actual) == 2 and len(searched) == 1
                copied_bytes = sum(p.stat().st_size for p in tree.rglob('*') if p.is_file())
                assert copied_bytes == 2 * len(payloads[ref])
                # Revocation of future reads does not revoke already exported bytes.
                try:
                    view.read('lab/report.txt', frozenset(), copies)
                except PermissionError:
                    pass
                else:
                    raise AssertionError('revoked SFS read accepted')
                assert (tree / 'lab/report.txt').read_bytes() == payloads[ref]
                handle = (tree / 'lab/report.txt').open('rb')
                try:
                    (tree / 'archive/alias.txt').write_bytes(b'local mutation\n')
                    assert (tree / 'lab/report.txt').read_bytes() == payloads[ref]
                    assert copies[ref][0].read_bytes() == payloads[ref]
                except BaseException:
                    handle.close()
                    raise
            try:
                assert not tree.exists()
                assert handle.read() == payloads[ref]
            finally:
                handle.close()
            rows.append({'reference': ref, 'paths': list(view.paths()),
                         'matches': actual, 'unique_provider_files_searched': len(searched),
                         'workspace_files_searched': len(view.paths()),
                         'extra_payload_bytes': copied_bytes,
                         'revocation_denied_new_sfs_read': True,
                         'export_survived_revocation': True,
                         'open_handle_survived_workspace_removal': True,
                         'alias_mutation_isolated': True})
        assert all(copies[r][0].read_bytes() == data for r, data in payloads.items())
    return {'cases': rows, 'provider_payload_bytes': sum(map(len, payloads.values()))}


if __name__ == '__main__':
    print(json.dumps(study(), sort_keys=True))
