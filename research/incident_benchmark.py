"""Paired read/compute benchmark, trusted local fixture; not a security boundary."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import stat
import statistics
import tempfile
import time
from sfs.custody import Claim, Policy, Unresolved
from sfs.registry import Registry, Conflict
from sfs.snapshot import Snapshot
from sfs.manifest import encode

N = 64
MODES = ('sfs', 'sql', 'naive')
ROLES = ('release', 'diagnosis', 'audit')
PHASES = ('nominal', 'churn', 'drift', 'aliases', 'stale', 'recovered')

def digest(b): return sha256(b).hexdigest()
def wire(x): return json.dumps(x, sort_keys=True, separators=(',', ':')).encode('ascii')

def conventional(dbpath, snap, paths, policy, expected, naive=False):
    """Independent relational selection/read path; shared input journal and contracts."""
    with closing(sqlite3.connect(dbpath)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if not naive:
            rows = db.execute('SELECT * FROM custody_event ORDER BY generation').fetchall()
            ident = db.execute('SELECT registry_id FROM registry_meta WHERE singleton=1').fetchone()[0]
            if (ident, rows[-1][0] if rows else 0, digest(json.dumps(rows, ensure_ascii=True, separators=(',', ':')).encode('ascii'))) != (expected.registry_id, expected.generation, expected.history_sha256):
                raise Conflict('state changed')
        entries = {p: (r,d) for p,r,d in snap.entries}
        values, selected = [], []
        for path in paths:
            ref, pin = entries[path]
            if ref not in policy.refs: raise PermissionError('scope')
            candidates = db.execute('''SELECT e.claim_id,e.provider,e.locator,e.device,e.inode FROM custody_event e
                WHERE e.ref=? AND e.operation!='retire' AND e.generation=(SELECT MAX(x.generation) FROM custody_event x WHERE x.claim_id=e.claim_id)''', (ref,)).fetchall()
            rank = {p:i for i,p in enumerate(policy.preference)}
            candidates = sorted((c for c in candidates if c[0] in policy.claims and c[1] in rank),key=lambda c:(rank[c[1]],c[0]))
            for cid,provider,locator,device,inode in candidates[:policy.max_attempts]:
                try:
                    with os.fdopen(os.open(locator,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW),'rb') as stream:
                        a = os.fstat(stream.fileno())
                        if not stat.S_ISREG(a.st_mode) or a.st_size > policy.max_bytes: continue
                        if not naive and (a.st_dev,a.st_ino)!=(device,inode): continue
                        data = stream.read(policy.max_bytes+1); b = os.fstat(stream.fileno())
                        if len(data)>policy.max_bytes: continue
                        if not naive and ((a.st_size,a.st_mtime_ns,a.st_ctime_ns)!=(b.st_size,b.st_mtime_ns,b.st_ctime_ns) or digest(data)!=pin): continue
                except PermissionError: raise
                except OSError: continue
                values.append(data); selected.append(cid); break
            else: raise Unresolved(())
        if sum(map(len,values))>16*1024*1024: raise ValueError('limit')
        return tuple(values),tuple(selected)


def expected(phase,i,role):
    # Authored oracle, independent of reader and computation implementations.
    if phase=='stale' and i%8==0: return ['conflict']
    if phase=='churn' and i%8==0 and role!='diagnosis': return ['unavailable']
    if phase in ('drift','aliases','stale') and i%4==0 and role!='diagnosis': return ['incompatible']
    if role=='release': return ['ok',2*i+205]
    if role=='diagnosis': return ['ok',1,1]
    return ['ok','verified']


def compute(role, values, snap, paths, naive):
    data = dict(zip((p.split('/')[-1] for p in paths),map(json.loads,values)))
    if role=='diagnosis':
        records = data['log']['evidence']+data['note']['mentions']
        support = [r['root'] for r in records if r['polarity']=='support']
        oppose = [r['root'] for r in records if r['polarity']=='oppose']
        return ['ok',len(support if naive else set(support)),len(oppose if naive else set(oppose))]
    cfg,cal,log = (data[k] for k in ('config','cal','log'))
    if not naive and cfg['calibration']!=cal['version']: return ['incompatible']
    if role=='release': return ['ok',sum(v+cal['offset'] for v in log['samples'])]
    pins = {p:d for p,_,d in snap.entries}
    return ['ok','verified'] if all(digest(b)==pins[p] for p,b in zip(paths,values)) else ['integrity']


def run_matched(readers):
    return run(readers)


def run(readers=None):
    modes = tuple(readers) if readers else MODES
    results = {m:[] for m in modes}; timings={m:[] for m in modes}; delivered={m:0 for m in modes}
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); dbpath=root/'catalog.db'; reg=Registry(dbpath)
        for p in ('a','b'): (root/p).mkdir()
        generation=0; claims={}; pins={}; active={}
        def event(claim,op):
            nonlocal generation
            generation=reg.append(claim,op,generation)
        def publish(i,kind,rev,obj):
            ref=f'{i}/{kind}@{rev}'; payload=wire(obj); pins[ref]=digest(payload); active[i,kind]=ref
            for provider in ('a','b'):
                path=root/provider/ref.replace('/','-'); path.write_bytes(payload); st=path.stat()
                c=Claim(provider+':'+ref,ref,provider,str(path),st.st_dev,st.st_ino)
                claims[provider,ref]=c; event(c,'admit')
        def calibration(i,rev): publish(i,'cal',rev,{'version':rev,'offset':2 if rev==1 else 200})
        def note(i,rev): publish(i,'note',rev,{'mentions':[{'root':f'{i}:s','polarity':'support'}]*rev})
        for i in range(N):
            publish(i,'config',1,{'calibration':1}); calibration(i,1)
            publish(i,'log',1,{'samples':[i+100,i+101],'evidence':[{'root':f'{i}:s','polarity':'support'},{'root':f'{i}:c','polarity':'oppose'}]})
            note(i,1)
        with closing(sqlite3.connect(dbpath)) as db, db:
            db.execute('CREATE INDEX claim_generation ON custody_event(claim_id,generation)')
            db.execute('CREATE INDEX ref_lookup ON custody_event(ref)')
        for phase in PHASES:
            old=reg.stamp()
            if phase=='churn':
                (root/'a').rename(root/'moved')
                for i in range(0,N,8): Path(claims['b',active[i,'cal']].locator).write_bytes(wire({'version':1,'offset':999}))
            if phase=='drift':
                (root/'moved').rename(root/'a')
                for i in range(0,N,8): Path(claims['b',active[i,'cal']].locator).write_bytes(wire({'version':1,'offset':2}))
                for i in range(0,N,4): calibration(i,2)
            if phase=='aliases':
                for i in range(N): note(i,2)
            if phase=='stale':
                for i in range(0,N,8): event(claims['a',active[i,'cal']],'retire')
            if phase=='recovered':
                for i in range(0,N,4): active[i,'cal']=f'{i}/cal@1'
            now=reg.stamp()
            for i in range(N):
                for role in ROLES:
                    kinds=('log','note') if role=='diagnosis' else ('config','cal','log'); paths=tuple('w/'+k for k in kinds)
                    refs=tuple(active[i,k] for k in kinds)
                    snap=Snapshot(tuple((p,r,pins[r]) for p,r in zip(paths,refs)))
                    policy=Policy(frozenset(refs),frozenset(p+':'+r for p in ('a','b') for r in refs),('a','b'))
                    token=old if phase=='stale' and i%8==0 else now
                    # Rotate execution order to reduce systematic warm-cache advantage.
                    shift=(i+ROLES.index(role)+PHASES.index(phase))%3
                    receipts = []
                    for mode in modes[shift:]+modes[:shift]:
                        t=time.perf_counter_ns()
                        try:
                            if readers:
                                values,receipt=readers[mode](reg,snap,paths,policy,token)
                                assert receipt.stamp==token and all(r.manifest_sha256==digest(encode(snap)) for r in receipt.reads)
                                chosen=tuple(r.claim_id for r in receipt.reads)
                                receipts.append(receipt)
                            elif mode=='sfs':
                                values,receipt=reg.resolve_batch(snap,paths,policy,token)
                                assert receipt.stamp==token and all(r.manifest_sha256==digest(encode(snap)) for r in receipt.reads)
                                chosen=tuple(r.claim_id for r in receipt.reads)
                            else: values,chosen=conventional(dbpath,snap,paths,policy,token,mode=='naive')
                            delivered[mode]+=sum(map(len,values)); out=compute(role,values,snap,paths,mode=='naive')
                        except Conflict: out=['conflict']; chosen=()
                        except Unresolved: out=['unavailable']; chosen=()
                        timings[mode].append(time.perf_counter_ns()-t)
                        results[mode].append([phase,i,role,out,list(chosen)])
                    if readers:
                        assert len(receipts) in (0,len(modes)) and all(r==receipts[0] for r in receipts)
        size=dbpath.stat().st_size; events=generation
    summary={}
    for mode,rows in results.items():
        wrong=[r for r in rows if r[3]!=expected(*r[:3])]
        summary[mode]={'operations':len(rows),'wrong':len(wrong),'incorrect_success':sum(r[3][0]=='ok' for r in wrong),'correct_success':sum(r[3][0]=='ok' and r[3]==expected(*r[:3]) for r in rows),'p50_ms':round(statistics.median(timings[mode])/1e6,3),'p95_ms':round(sorted(timings[mode])[int(.95*len(rows))-1]/1e6,3),'delivered_bytes':delivered[mode], 'wrong_by_phase':{p:sum(r[0]==p for r in wrong) for p in PHASES}, 'wrong_by_role':{role:sum(r[2]==role for r in wrong) for role in ROLES}}
    assert not summary['sfs']['wrong'] and not summary['sql']['wrong']
    assert results['sfs']==results['sql']
    if readers:
        assert all(results[m]==results['sfs'] for m in modes)
    else:
        assert summary['naive']['incorrect_success']>0
    return {'groups':N,'initial_revisions':4*N,'final_revisions':len(pins),'events':events,'shared_db_bytes':size,'summary':summary,'semantic_sha256':digest(wire(results))}

if __name__=='__main__': print(json.dumps(run(),indent=2,sort_keys=True))
