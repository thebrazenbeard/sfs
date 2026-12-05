"""Same fixture, same receipts, same guards; compare lookup work only."""
from contextlib import closing
import json
import sqlite3
from sfs.custody import Claim, resolve
from sfs.registry import Registry, Conflict, BatchReceipt
from research.legacy_registry import LegacyRegistry
from research import incident_benchmark as trial


def sql_batch(registry, snap, paths, policy, expected):
    with closing(sqlite3.connect(registry.path)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        actual=Registry._stamp(db,Registry._events(db))
        if actual!=expected: raise Conflict('state changed')
        refs={r for p,r,d in snap.entries if p in paths}
        claims=[]
        for ref in sorted(refs):
            rows=db.execute('''SELECT e.claim_id,e.ref,e.provider,e.locator,e.device,e.inode FROM custody_event e
                WHERE e.ref=? AND e.operation!='retire' AND e.generation=(SELECT MAX(x.generation) FROM custody_event x WHERE x.claim_id=e.claim_id)''',(ref,))
            claims.extend(Claim(*row) for row in rows)
        values=[]; receipts=[]
        for path in paths:
            payload,receipt=resolve(snap,path,claims,policy)
            values.append(payload);receipts.append(receipt)
        if sum(map(len,values))>16*1024*1024: raise ValueError('limit')
        return tuple(values),BatchReceipt(actual,tuple(receipts))


def run():
    # All three paths use the same actual receipt objects, not a selected-ID proxy.
    return trial.run_matched({'sfs':lambda reg,s,p,pol,t:reg.resolve_batch(s,p,pol,t),
                              'legacy':lambda reg,s,p,pol,t:LegacyRegistry.resolve_batch(reg,s,p,pol,t),
                              'sql':sql_batch})

if __name__=='__main__': print(json.dumps(run(),indent=2,sort_keys=True))
