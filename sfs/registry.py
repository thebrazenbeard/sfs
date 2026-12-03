"""Append-only trusted-caller custody journal. Historical views are not authority."""
from contextlib import closing
import sqlite3
from pathlib import Path
from sfs.custody import Claim


class Conflict(ValueError):
    pass


class Registry:
    def __init__(self, path):
        self.path = Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('''CREATE TABLE IF NOT EXISTS custody_event (
                generation INTEGER PRIMARY KEY, operation TEXT NOT NULL,
                claim_id TEXT NOT NULL, ref TEXT NOT NULL, provider TEXT NOT NULL,
                locator TEXT NOT NULL, device INTEGER NOT NULL, inode INTEGER NOT NULL)''')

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

    def view(self, generation=None):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN')
            head = db.execute('SELECT COALESCE(MAX(generation),0) FROM custody_event').fetchone()[0]
            generation = head if generation is None else generation
            if type(generation) is not int or not 0 <= generation <= head:
                raise ValueError('invalid generation')
            rows = db.execute('''SELECT operation,claim_id,ref,provider,locator,device,inode
                FROM custody_event WHERE generation<=? ORDER BY generation''', (generation,))
            current = {}
            for op,*fields in rows:
                if op == 'retire':
                    current.pop(fields[0],None)
                else:
                    current[fields[0]] = Claim(*fields)
            return generation,tuple(current[k] for k in sorted(current))
