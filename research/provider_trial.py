"""Compare SFS resolution and a direct CAS/file manifest on a trusted C fixture."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from research.build_trial import PAYLOADS, PATHS, build
from sfs.manifest import encode, decode
from sfs.model import Artifact, Binding, Bridge, Consumer
from sfs.providers import CAS, LocalFiles, ReadFailure, read_verified
from sfs.snapshot import Snapshot


def digest(data):
    return sha256(data).hexdigest()


def direct_read(ref, expected, scope, locators):
    # Ordinary manifest resolver; same scope, same order, same size limit.
    if ref not in scope:
        raise PermissionError(ref)
    for path in locators:
        try:
            with path.open('rb') as f:
                data = f.read(1025)
        except FileNotFoundError:
            continue
        if len(data) <= 1024 and digest(data) == expected:
            return data
    raise LookupError('no verified copy')


def study():
    catalog = tuple(Artifact(r, digest(b), frozenset({'build'})) for r, b in PAYLOADS.items())
    members = tuple(Binding('project', PATHS[r], r) for r in PAYLOADS)
    common = {'make', 'main', 'value', 'header'}
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for ref, label in [('old', 'historical'), ('new', 'current')]:
            scope = common | {ref}
            snap = Snapshot.capture(catalog, members, (Bridge('project', 'builder'),),
                                    Consumer('builder', frozenset({'build'})), scope)
            raw = encode(snap)
            restored = decode(raw, digest(raw))
            # Independently authored ordinary manifest, not derived from the SFS view.
            baseline = tuple(sorted(('project/' + PATHS[r], r, digest(PAYLOADS[r])) for r in scope))
            assert baseline == restored.entries
            for local_state, cas_state in [('valid', 'valid'), ('missing', 'valid'),
                                           ('corrupt', 'valid'), ('valid', 'missing'),
                                           ('corrupt', 'missing')]:
                case = root / f'{ref}-{local_state}-{cas_state}'
                local, cas = case / 'local', case / 'cas'
                local.mkdir(parents=True)
                cas.mkdir()
                locations = {}
                for r in sorted(scope):
                    data = PAYLOADS[r]
                    locations[r] = local / r
                    for p, state in [(locations[r], local_state), (cas / digest(data), cas_state)]:
                        if r != ref or state == 'valid':
                            p.write_bytes(data)
                        elif state == 'corrupt':
                            p.write_bytes(b'!' * len(data))
                # Presence and correct size alone are deliberately insufficient.
                size_check = locations[ref].exists() and locations[ref].stat().st_size == len(PAYLOADS[ref])
                sfs_data, plain_data = {}, {}
                try:
                    for path in restored.paths():
                        sfs_data[path] = read_verified(restored, path, scope, [LocalFiles(locations), CAS(cas)],
                                                       max_bytes=1024, max_attempts=2)
                except ReadFailure:
                    sfs_data = None
                try:
                    for path, r, d in baseline:
                        plain_data[path] = direct_read(r, d, scope, [locations[r], cas / d])
                except LookupError:
                    plain_data = None
                expected = local_state == 'valid' or cas_state == 'valid'
                assert (sfs_data is not None) == expected and sfs_data == plain_data
                outputs = []
                if expected:
                    for name, files in [('sfs', sfs_data), ('plain', plain_data)]:
                        workspace = case / name
                        workspace.mkdir()
                        for path, data in files.items():
                            target = workspace / path.removeprefix('project/')
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(data)
                        outputs.append(build(workspace, label))
                    assert outputs == [label, label]
                assert encode(restored) == raw
                rows.append({'world': ref, 'local': local_state, 'cas': cas_state,
                             'local_size_check': size_check, 'verified': expected,
                             'build_outputs': outputs, 'manifest_sha256': digest(raw)})
    return {'cases': rows, 'matched': len(rows), 'successful_cases': sum(r['verified'] for r in rows),
            'size_only_false_acceptances': sum(r['local_size_check'] and r['local'] == 'corrupt' for r in rows)}


if __name__ == '__main__':
    print(json.dumps(study(), sort_keys=True))
