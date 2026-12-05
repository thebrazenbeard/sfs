"""Append-only trusted-caller custody journal. Historical views are not authority."""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import json
from uuid import uuid4
import sqlite3
from pathlib import Path
from sfs.custody import Claim, Receipt, resolve


class Conflict(ValueError):
    pass


@dataclass(frozen=True)
class RegistryStamp:
    registry_id: str
    generation: int
    history_sha256: str


@dataclass(frozen=True)
class BatchReceipt:
    stamp: RegistryStamp
    reads: tuple[Receipt, ...]


class Registry:
    def __init__(self, path):
        self.path = Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('''CREATE TABLE IF NOT EXISTS custody_event (
                generation INTEGER PRIMARY KEY, operation TEXT NOT NULL,
                claim_id TEXT NOT NULL, ref TEXT NOT NULL, provider TEXT NOT NULL,
                locator TEXT NOT NULL, device INTEGER NOT NULL, inode INTEGER NOT NULL)''')
            db.execute('''CREATE TABLE IF NOT EXISTS registry_meta (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1), registry_id TEXT NOT NULL)''')
            db.execute('INSERT OR IGNORE INTO registry_meta VALUES (1,?)', (uuid4().hex,))

    def append(self, claim, operation, expected):
        if not isinstance(claim, Claim) or operation not in ('admit', 'relocate', 'retire'):
            raise ValueError('invalid event')
        if type(expected) is not int or expected < 0:
            raise ValueError('invalid expected generation')
        if any(not isinstance(x, str) or not x for x in (claim.claim_id, claim.ref, claim.provider, claim.locator)):
            raise ValueError('invalid claim')
        if any(type(x) is not int or not 0 <= x < 2**63 for x in (claim.device, claim.inode)):
            raise ValueError('invalid native identity')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            head = db.execute('SELECT COALESCE(MAX(generation),0) FROM custody_event').fetchone()[0]
            if head != expected:
                raise Conflict('stale generation')
            old = db.execute('''SELECT operation, ref, provider, locator, device, inode
                FROM custody_event WHERE claim_id=? ORDER BY generation DESC LIMIT 1''', (claim.claim_id,)).fetchone()
            if operation == 'admit':
                if old is not None:
                    raise Conflict('claim ID already used')
            else:
                if old is None or old[0] == 'retire':
                    raise Conflict('claim not active')
                if (claim.ref, claim.provider, claim.device, claim.inode) != (old[1],old[2],old[4],old[5]):
                    raise Conflict('identity change requires new claim')
                if operation == 'retire' and claim.locator != old[3]:
                    raise Conflict('retirement must bind current claim')
            db.execute('INSERT INTO custody_event VALUES (?,?,?,?,?,?,?,?)',
                (head+1,operation,claim.claim_id,claim.ref,claim.provider,claim.locator,claim.device,claim.inode))
            return head+1

    @staticmethod
    def _events(db):
        return db.execute('SELECT * FROM custody_event ORDER BY generation').fetchall()

    @staticmethod
    def _claims(rows):
        current = {}
        for _,op,*fields in rows:
            if op == 'retire':
                current.pop(fields[0],None)
            else:
                current[fields[0]] = Claim(*fields)
        return tuple(current[k] for k in sorted(current))

    @staticmethod
    def _stamp(db, rows):
        ident = db.execute('SELECT registry_id FROM registry_meta WHERE singleton=1').fetchone()[0]
        generation = rows[-1][0] if rows else 0
        digest = sha256(json.dumps(rows, ensure_ascii=True, separators=(',', ':')).encode('ascii')).hexdigest()
        return RegistryStamp(ident, generation, digest)

    def view(self, generation=None):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN')
            rows = self._events(db)
            head = rows[-1][0] if rows else 0
            generation = head if generation is None else generation
            if type(generation) is not int or not 0 <= generation <= head:
                raise ValueError('invalid generation')
            return generation,self._claims(row for row in rows if row[0] <= generation)

    def stamp(self):
        """Observe registry state; a stamp is not authority or an external trust anchor."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN')
            return self._stamp(db, self._events(db))

    def resolve_batch(self, snapshot, paths, policy, expected, *, max_total_bytes=16*1024*1024):
        """Read a complete batch against an exact, caller-expected current registry state.

        The registry write lock spans resolution. This excludes cooperating SQLite writers,
        not physical file writers or subsequent use of returned bytes. Trusted local paths
        and externally established current policy/stamp remain prerequisites.
        """
        if not isinstance(paths, (tuple,list)) or not 1 <= len(paths) <= 64 or any(not isinstance(p,str) for p in paths) or len(set(paths)) != len(paths):
            raise ValueError('invalid batch paths')
        paths = tuple(paths)
        if type(max_total_bytes) is not int or not 0 <= max_total_bytes <= 64*1024*1024:
            raise ValueError('invalid total byte bound')
        if not isinstance(expected, RegistryStamp):
            raise ValueError('expected registry stamp required')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            rows = self._events(db)
            actual = self._stamp(db, rows)
            if expected != actual:
                raise Conflict('registry state changed')
            # A claim cannot change reference through the journal API.
            # Keep the full history commitment but replay only requested references.
            refs = {ref for path, ref, _ in snapshot.entries if path in paths}
            claims = self._claims(row for row in rows if row[3] in refs)
            total = 0
            values, receipts = [], []
            for path in paths:
                payload, receipt = resolve(snapshot, path, claims, policy)
                total += len(payload)
                if total > max_total_bytes:
                    raise ValueError('batch exceeds total byte bound')
                values.append(payload)
                receipts.append(receipt)
            return tuple(values), BatchReceipt(actual, tuple(receipts))
