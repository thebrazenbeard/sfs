import os
import shutil
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from sfs.snapshot import Snapshot
from sfs.manifest import encode
from sfs.custody import Claim, Policy, Unresolved, resolve

class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.a = root / 'a'; self.b = root / 'b'; self.fake = root / 'fake'
        self.data = b'120\n'
        for p in (self.a,self.b,self.fake): p.write_bytes(self.data)
        self.snap = Snapshot((('work/rate','rev1',sha256(self.data).hexdigest()),))
        self.other = Snapshot((('archive/invoice','rev1',sha256(self.data).hexdigest()),))
        self.claims = [self.claim('a','local',self.a),self.claim('b','remote',self.b)]
        self.policy = Policy(frozenset({'rev1'}),frozenset({'a','b'}),('local','remote'))
    def claim(self, ident, provider, p):
        s=p.stat(); return Claim(ident,'rev1',provider,str(p),s.st_dev,s.st_ino)
    def read(self, policy=None, claims=None):
        return resolve(self.snap,'work/rate',self.claims if claims is None else claims,policy or self.policy)
    def test_preference_and_independent_world(self):
        payload, receipt = self.read()
        self.assertEqual(payload,self.data); self.assertEqual(receipt.claim_id,'a')
        other=replace(self.policy,preference=('remote','local'))
        payload, receipt = resolve(self.other,'archive/invoice',self.claims,other)
        self.assertEqual(payload,self.data); self.assertEqual(receipt.claim_id,'b')
        self.assertEqual(receipt.manifest_sha256,sha256(encode(self.other)).hexdigest())
    def test_relocation_and_unavailable_scope(self):
        moved=self.a.with_name('moved'); self.a.rename(moved)
        pinned=encode(self.snap)
        only_a=replace(self.policy,claims=frozenset({'a'}))
        with self.assertRaises(Unresolved): self.read(only_a)
        self.assertEqual(self.read()[1].claim_id,'b')
        self.claims[0]=replace(self.claims[0],locator=str(moved))
        self.assertEqual(self.read(only_a)[1].claim_id,'a')
        self.assertEqual(encode(self.snap),pinned)
    def test_equal_byte_wrong_instance_rejected(self):
        self.claims[0]=replace(self.claims[0],locator=str(self.fake))
        self.assertEqual(self.read()[1].outcomes,(('a','identity'),))
        self.assertEqual(self.read()[1].claim_id,'b')
    def test_changed_content_and_attempt_bound(self):
        self.a.write_bytes(b'999\n')
        self.assertEqual(self.read()[1].outcomes,(('a','integrity'),))
        with self.assertRaises(Unresolved) as e: self.read(replace(self.policy,max_attempts=1))
        self.assertEqual(e.exception.outcomes,(('a','integrity'),))
    def test_scope_checked_before_io(self):
        with self.assertRaises(PermissionError): self.read(replace(self.policy,refs=frozenset()))
        with self.assertRaises(Unresolved): self.read(replace(self.policy,claims=frozenset()))
    def test_duplicate_claim_rejected(self):
        with self.assertRaises(ValueError): self.read(claims=self.claims+[replace(self.claims[0],locator=str(self.fake))])
    def test_payload_limit(self):
        with self.assertRaises(Unresolved) as e: self.read(replace(self.policy,max_bytes=1))
        self.assertEqual(e.exception.outcomes,(('a','limit'),('b','limit')))
    def test_denial_stops_fallback(self):
        with patch('sfs.custody.os.open',side_effect=PermissionError('denied')) as op:
            with self.assertRaises(PermissionError): self.read()
            self.assertEqual(op.call_count,1)
    def test_unlisted_provider_and_exact_receipt(self):
        policy=replace(self.policy,preference=('remote',))
        payload,r=self.read(policy)
        self.assertEqual(payload,self.data)
        self.assertEqual(r.claim,self.claims[1]); self.assertEqual(r.policy,policy)
        self.b.unlink()
        with self.assertRaises(Unresolved) as e: self.read(policy)
        self.assertEqual(e.exception.outcomes,(('b','unavailable'),))
    def test_actual_cross_device_copy(self):
        if not Path('/dev/shm').is_dir() or self.a.stat().st_dev==Path('/dev/shm').stat().st_dev:
            self.skipTest('distinct writable device not available')
        with tempfile.TemporaryDirectory(dir='/dev/shm') as td:
            p=Path(td)/'replica'; shutil.copyfile(self.a,p)
            replica=self.claim('c','second-device',p)
            self.assertNotEqual(replica.device,self.claims[0].device)
            self.a.unlink()
            policy=replace(self.policy,claims=frozenset({'a','c'}),preference=('local','second-device'))
            payload,r= self.read(policy,self.claims+[replica])
            self.assertEqual(payload,self.data); self.assertEqual(r.claim_id,'c')
            self.assertEqual(r.outcomes,(('a','unavailable'),))

if __name__=='__main__': unittest.main()
