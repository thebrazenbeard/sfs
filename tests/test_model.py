import hashlib
import unittest
from sfs.model import Artifact, Binding, Bridge, Consumer, project, read


def digest(data):
    return hashlib.sha256(data).hexdigest()


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.a = Artifact('report@1', digest(b'old'), frozenset({'evidence'}))
        self.b = Artifact('report@2', digest(b'new'), frozenset({'evidence'}))
        self.c = Artifact('private@1', digest(b'secret'), frozenset({'evidence'}))
        self.catalog = (self.a, self.b, self.c)
        self.members = (Binding('lab', 'report', self.a.ref),
                        Binding('archive', 'copy', self.a.ref),
                        Binding('lab', 'hidden', self.c.ref))
        self.bridges = (Bridge('lab', 'analysis'), Bridge('archive', 'analysis'))
        self.scope = frozenset({self.a.ref, self.b.ref})
        self.consumer = Consumer('analysis', frozenset({'evidence'}))

    def view(self, members=None, consumer=None, bridges=None):
        return project(self.catalog, self.members if members is None else members,
                       self.bridges if bridges is None else bridges,
                       self.consumer if consumer is None else consumer, self.scope)

    def test_shared_identity_without_hidden_members(self):
        self.assertEqual(self.view(), (('archive/copy', self.a.ref),
                                       ('lab/report', self.a.ref)))

    def test_consumer_and_direction_control_manifestation(self):
        self.assertEqual(self.view(consumer=Consumer('analysis', frozenset({'other'}))), ())
        self.assertEqual(self.view(bridges=(Bridge('analysis', 'lab'),)), ())
        self.assertEqual(self.view(consumer=Consumer('lab', frozenset({'evidence'}))),
                         (('lab/report', self.a.ref),))

    def test_old_snapshot_and_new_revision(self):
        old = self.view()
        new = self.view(members=(Binding('lab', 'report', self.b.ref),))
        self.assertEqual(dict(old)['lab/report'], self.a.ref)
        self.assertEqual(dict(new)['lab/report'], self.b.ref)
        self.assertEqual(read(self.catalog, old, 'lab/report', self.scope,
                              {self.a.ref: (('new-provider', b'old'),)}), b'old')

    def test_corrupt_copy_skipped_and_missing_reported(self):
        view = self.view()
        self.assertEqual(read(self.catalog, view, 'lab/report', self.scope,
                              {self.a.ref: (('bad', b'wrong'), ('good', b'old'))}), b'old')
        with self.assertRaises(LookupError):
            read(self.catalog, view, 'lab/report', self.scope, {})
        with self.assertRaises(ValueError):
            read(self.catalog, view, 'lab/report', self.scope,
                 {self.a.ref: (('bad', b'wrong'),)})

    def test_scope_checked_again_at_consumption(self):
        with self.assertRaises(PermissionError):
            read(self.catalog, self.view(), 'lab/report', frozenset(),
                 {self.a.ref: (('good', b'old'),)})

    def test_visible_collision_rejected_hidden_collision_ignored(self):
        hidden = self.members + (Binding('lab', 'report', self.c.ref),)
        self.assertEqual(self.view(members=hidden), self.view())
        with self.assertRaises(ValueError):
            self.view(members=self.members + (Binding('lab', 'report', self.b.ref),))
        with self.assertRaises(ValueError):
            self.view(members=self.members + (Binding('lab', 'report/child', self.b.ref),))

    def test_no_path_traversal(self):
        with self.assertRaises(ValueError):
            self.view(members=(Binding('lab', '../escape', self.a.ref),))

    def test_conflicting_identity_rejected(self):
        with self.assertRaises(ValueError):
            project(self.catalog + (Artifact(self.a.ref, self.b.digest, self.a.tags),),
                    self.members, self.bridges, self.consumer, self.scope)


if __name__ == '__main__':
    unittest.main()
