"""Disposable, trusted-local custody experiment. No production locator service."""
import os, shutil, sqlite3, tempfile, json
from pathlib import Path
from hashlib import sha256
from sfs.model import Artifact, Binding, Consumer
from sfs.snapshot import Snapshot
from sfs.manifest import encode, decode


def run():
    results = {}
    def check(name, condition):
        assert condition, name
        results[name] = True
    def rejects(fn, exc):
        try:
            fn()
        except exc:
            return True
        return False
    def identity(p):
        s = p.stat()
        return (s.st_dev, s.st_ino)
    with tempfile.TemporaryDirectory() as td, sqlite3.connect(':memory:') as db:
        root = Path(td)
        a, b, clone, sym, hard = (root / n for n in ('original','relocated','clone','symbolic','hard'))
        payload = b'120\n'
        d = sha256(payload).hexdigest()
        a.write_bytes(payload)
        origin = identity(a)
        catalog = [Artifact('r1', d, frozenset({'amount'}))]
        members = [Binding('work','rate.txt','r1'), Binding('archive','invoice.txt','r1')]
        scope = {'r1'}
        worlds = {w: Snapshot.capture(catalog,members,[],Consumer(w,frozenset({'amount'})),scope) for w in ('work','archive')}
        manifests = {w: encode(s) for w,s in worlds.items()}
        worlds = {w: decode(m,sha256(m).hexdigest()) for w,m in manifests.items()}
        db.execute('create table locator(ref text, path text)')
        db.execute('insert into locator values (?,?)', ('r1', str(a)))
        def locators():
            return {'r1': [p for p, in db.execute('select path from locator where ref=? order by rowid',('r1',))]}
        def read(w, s=scope):
            return worlds[w].read(worlds[w].paths()[0],s,locators())
        def baseline():
            for p in locators()['r1']:
                try: data = Path(p).read_bytes()
                except OSError: continue
                if sha256(data).hexdigest() == d: return data
            return None
        check('two_worlds_one_payload',read('work') == read('archive') == payload and a.stat().st_nlink == 1)
        sym.symlink_to(a)
        os.link(a,hard)
        a.rename(b)
        check('same_volume_identity_preserved', identity(b)==origin)
        check('symbolic_link_stale', not sym.exists())
        check('hard_link_remains_live', hard.read_bytes()==payload and identity(hard)==origin)
        check('stale_locator_fails', rejects(lambda:read('work'),LookupError) and baseline() is None)
        db.execute('update locator set path=? where ref=?',(str(b),'r1'))
        check('logical_worlds_resume_without_payload_copy',read('work')==read('archive')==baseline()==payload and b.stat().st_nlink==2 and not a.exists())
        check('manifest_bytes_unchanged',all(encode(s)==manifests[w] for w,s in worlds.items()))
        shutil.copyfile(b,clone)
        check('equal_bytes_distinct_physical_identity',clone.read_bytes()==b.read_bytes() and identity(clone)!=identity(b))
        db.execute('insert into locator values (?,?)',('r1',str(clone)))
        b.write_bytes(b'999\n')
        check('same_identity_changed_revision',identity(b)==origin and hard.read_bytes()==b'999\n')
        check('verified_replica_fallback',read('work')==baseline()==payload)
        db.execute('delete from locator where path=?',(str(clone),))
        check('changed_content_rejected',rejects(lambda:read('archive'),ValueError) and baseline() is None)
        db.execute('delete from locator')
        check('unavailable_custody_preserves_world',rejects(lambda:read('work'),LookupError) and encode(worlds['work'])==manifests['work'])
        db.execute('insert into locator values (?,?)',('r1',str(clone)))
        check('scope_still_required',rejects(lambda:read('work',set()),PermissionError))
        check('content_recovered_not_original_instance',read('work')==baseline()==payload and identity(clone)!=origin)
        # Positive result doesn't establish transfer authority; this intentionally wrong
        # assignment is accepted by both readers because trusted locators are an assumption.
        check('identity_misattribution_not_detected',worlds['work'].read('work/rate.txt',scope,{'r1':[clone]})==payload)
    return results

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
