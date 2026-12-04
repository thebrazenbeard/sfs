"""Previous full-replay batch algorithm, frozen for matched-work comparison."""
from contextlib import closing
import sqlite3
from sfs.registry import Registry, RegistryStamp, BatchReceipt, Conflict
from sfs.custody import resolve

class LegacyRegistry(Registry):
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
            claims = self._claims(rows)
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
