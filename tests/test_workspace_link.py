"""Integrated worlds and external custody; disposable fixtures only."""
from dataclasses import replace
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from research.portable_workspace.workspace import Workspace, SQLStore, ImageStore
from sfs.custody import Claim, Policy, Unresolved
from sfs.registry import Registry, Conflict
from sfs.snapshot import Snapshot
from sfs.workspace_link import capture, read_batch


class IntegratedWorlds(unittest.TestCase):
    def fixture(self, kind, root):
        store = kind(root / 'workspace', create=True)
        w = Workspace(store)
        rev = w.publish('rate', b'10', ['cost'])
        w.bind('work', 'inputs/rate', 'rate', 'live')
        w.fork('work', 'trial')
        return w, rev

    def admit(self, reg, path, ref, content, name):
        path.write_bytes(content)
        st = path.stat()
        claim = Claim(name, ref, 'local', str(path), st.st_dev, st.st_ino)
        reg.append(claim, 'admit', reg.stamp().generation)
        return claim

    def test_stale_edits_rejected_on_both_backends(self):
        for kind in (SQLStore, ImageStore):
            with self.subTest(backend=kind.__name__), tempfile.TemporaryDirectory() as td:
                w, rev = self.fixture(kind, Path(td))
                old = w.stamp()
                w.rename('trial', 'inputs/rate', 'first/rate')
                current = w.stamp()
                with self.assertRaisesRegex(ValueError, 'workspace state changed'):
                    w.rename('trial', 'first/rate', 'wrong/rate', expected=old)
                with self.assertRaisesRegex(ValueError, 'workspace state changed'):
                    w.publish_branch('trial', 'rate', b'99', [], expected=old)
                with self.assertRaisesRegex(ValueError, 'workspace state changed'):
                    w.fork('trial', 'wrong', expected=old)
                self.assertEqual(w.stamp(), current)
                self.assertEqual(w.view('trial', {'rate'})['first/rate']['revision'], rev)
                self.assertEqual(w.view('work', {'rate'})['inputs/rate']['revision'], rev)

    def test_world_reads_and_explicit_revision_admission(self):
        for kind in (SQLStore, ImageStore):
            with self.subTest(backend=kind.__name__), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                w, rev = self.fixture(kind, root)
                reg = Registry(root / 'custody.db')
                source = root / 'source'
                claim = self.admit(reg, source, rev, b'10', 'old')
                policy = Policy(frozenset({rev}), frozenset({'old'}), ('local',))
                def view(world):
                    return capture(w, world, frozenset({'rate'}), w.stamp(), reg, reg.stamp())
                left, trial = view('work'), view('trial')
                data, receipt = read_batch(w, reg, trial, ('trial/inputs/rate',), policy)
                self.assertEqual(data, (b'10',))
                self.assertEqual(receipt.view, trial)
                self.assertEqual(receipt.custody.reads[0].claim, claim)
                self.assertEqual(read_batch(w, reg, left, ('work/inputs/rate',), policy)[0], data)
                w.rename('trial', 'inputs/rate', 'new/rate', expected=trial.workspace)
                self.assertEqual(source.read_bytes(), b'10')
                with self.assertRaisesRegex(ValueError, 'workspace state changed'):
                    read_batch(w, reg, trial, ('trial/inputs/rate',), policy)
                self.assertEqual(read_batch(w, reg, view('work'), ('work/inputs/rate',), policy)[0], data)
                renamed = view('trial')
                self.assertEqual(read_batch(w, reg, renamed, ('trial/new/rate',), policy)[0], data)
                moved = root / 'moved'
                source.rename(moved)
                reg.append(replace(claim, locator=str(moved)), 'relocate', reg.stamp().generation)
                with self.assertRaises(Conflict):
                    read_batch(w, reg, renamed, ('trial/new/rate',), policy)
                renamed = view('trial')
                self.assertEqual(read_batch(w, reg, renamed, ('trial/new/rate',), policy)[0], data)
                newer = w.publish_branch('trial', 'rate', b'25', ['cost'], expected=renamed.workspace)
                broad = Policy(frozenset({rev, newer}), frozenset({'old', 'new'}), ('local',))
                fresh = view('trial')
                with self.assertRaises(Unresolved):
                    read_batch(w, reg, fresh, ('trial/new/rate',), broad)
                self.assertEqual(w.read('trial', 'new/rate', {'rate'}), b'25')
                self.admit(reg, root / 'new-source', newer, b'25', 'new')
                self.assertEqual(read_batch(w, reg, view('trial'), ('trial/new/rate',), broad)[0], (b'25',))
                self.assertEqual(read_batch(w, reg, view('work'), ('work/inputs/rate',), broad)[0], (b'10',))
                self.assertEqual(moved.read_bytes(), b'10')
                w = Workspace(kind(root / 'workspace'))
                self.assertEqual(read_batch(w, reg, view('trial'), ('trial/new/rate',), broad)[0], (b'25',))
                forged = replace(view('trial'), snapshot=Snapshot((('trial/new/rate', rev, claim_digest(b'10')),)))
                with self.assertRaisesRegex(ValueError, 'view mismatch'):
                    read_batch(w, reg, forged, ('trial/new/rate',), broad)

    def test_same_generation_fork_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            w, _ = self.fixture(SQLStore, root)
            other = root / 'copy'
            shutil.copyfile(w.store.p, other)
            branch = Workspace(SQLStore(other))
            w.rename('trial', 'inputs/rate', 'one/rate')
            branch.rename('trial', 'inputs/rate', 'two/rate')
            self.assertEqual(w.stamp().head, branch.stamp().head)
            self.assertEqual(w.stamp().volume, branch.stamp().volume)
            before = branch.stamp()
            with self.assertRaisesRegex(ValueError, 'workspace state changed'):
                branch.rename('trial', 'two/rate', 'bad/rate', expected=w.stamp())
            self.assertEqual(branch.stamp(), before)

    def test_sql_commit_failure_leaves_no_new_payload(self):
        with tempfile.TemporaryDirectory() as td:
            w, _ = self.fixture(SQLStore, Path(td))
            before = w.stamp()
            with closing(sqlite3.connect(w.store.p)) as db, db:
                n = db.execute('SELECT count(*) FROM payload').fetchone()[0]
                db.execute("CREATE TRIGGER reject_update BEFORE UPDATE ON state BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
            with self.assertRaises(sqlite3.IntegrityError):
                w.publish_branch('trial', 'rate', b'new', [], expected=before)
            with closing(sqlite3.connect(w.store.p)) as db, db:
                self.assertEqual(db.execute('SELECT count(*) FROM payload').fetchone()[0], n)
            self.assertEqual(w.stamp(), before)


def claim_digest(data):
    from hashlib import sha256
    return sha256(data).hexdigest()


if __name__ == '__main__':
    unittest.main()
