"""Experimental trusted-caller local custody resolution."""
from dataclasses import dataclass
from hashlib import sha256
import os
import stat
from sfs.manifest import encode

@dataclass(frozen=True)
class Claim:
    claim_id: str
    ref: str
    provider: str
    locator: str
    device: int
    inode: int

@dataclass(frozen=True)
class Policy:
    refs: frozenset
    claims: frozenset
    preference: tuple
    max_bytes: int = 1048576
    max_attempts: int = 8

class Unresolved(LookupError):
    def __init__(self, outcomes):
        self.outcomes = tuple(outcomes)
        super().__init__('no verified custody')

@dataclass(frozen=True)
class Receipt:
    manifest_sha256: str
    path: str
    digest: str
    claim: Claim
    policy: Policy
    outcomes: tuple

    @property
    def claim_id(self):
        return self.claim.claim_id


def resolve(snapshot, path, claims, policy):
    """Resolve from explicitly admitted, trusted local claims; never infer admission.

    Native identity is scoped to this host/filesystem lifetime, not a global ID.
    Locators and policy are caller-supplied; this is not an authentication boundary.
    """
    ref, digest = {p: (r, d) for p, r, d in snapshot.entries}[path]
    if ref not in policy.refs:
        raise PermissionError('reference not permitted')
    manifest_hash = sha256(encode(snapshot)).hexdigest()
    if type(policy.max_bytes) is not int or not 0 <= policy.max_bytes <= 64 * 1024 * 1024:
        raise ValueError('invalid byte bound')
    if type(policy.max_attempts) is not int or not 1 <= policy.max_attempts <= 64:
        raise ValueError('invalid attempt bound')
    if len(set(policy.preference)) != len(policy.preference):
        raise ValueError('duplicate provider preference')
    rank = {p: i for i, p in enumerate(policy.preference)}
    seen = set()
    eligible = []
    for claim in claims:
        if claim.claim_id in seen:
            raise ValueError('duplicate custody claim')
        seen.add(claim.claim_id)
        if claim.ref == ref and claim.claim_id in policy.claims and claim.provider in rank:
            eligible.append(claim)
    outcomes = []
    for claim in sorted(eligible, key=lambda c: (rank[c.provider], c.claim_id))[:policy.max_attempts]:
        try:
            flags = os.O_RDONLY | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0)
            with os.fdopen(os.open(claim.locator, flags), 'rb') as stream:
                before = os.fstat(stream.fileno())
                if not stat.S_ISREG(before.st_mode):
                    outcome = 'unavailable'
                elif (before.st_dev, before.st_ino) != (claim.device, claim.inode):
                    outcome = 'identity'
                elif before.st_size > policy.max_bytes:
                    outcome = 'limit'
                else:
                    payload = stream.read(policy.max_bytes + 1)
                    after = os.fstat(stream.fileno())
                    if len(payload) > policy.max_bytes:
                        outcome = 'limit'
                    elif (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                        outcome = 'changed_during_read'
                    elif sha256(payload).hexdigest() != digest:
                        outcome = 'integrity'
                    else:
                        return payload, Receipt(manifest_hash, path, digest, claim, policy, tuple(outcomes))
        except PermissionError:
            raise
        except OSError:
            outcome = 'unavailable'
        outcomes.append((claim.claim_id, outcome))
    raise Unresolved(outcomes)
