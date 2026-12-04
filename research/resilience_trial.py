"""Real calculation on disposable, pinned data, with observer-relative availability."""
import csv
import io
import json
import tempfile
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from dataclasses import replace
from sfs.custody import Claim, Policy, Unresolved, resolve
from sfs.registry import Registry
from sfs.snapshot import Snapshot
from sfs.manifest import encode


def calculate(name, inputs):
    if name == 'hours':
        return str(sum(Decimal(r['hours']) for r in csv.DictReader(io.StringIO(inputs['hours'].decode('ascii')))))
    if name == 'estimate':
        hours = Decimal(calculate('hours',inputs))
        return format(hours * Decimal(inputs['rate'].decode('ascii')), '.2f')
    if name == 'total':
        return format(Decimal(calculate('estimate',inputs)) + Decimal(inputs['parts'].decode('ascii')), '.2f')
    raise ValueError('unknown function')


def run():
    data = {'hours': b'job,hours\na,2\nb,3\n', 'rate': b'24\n', 'parts': b'80\n'}
    dependencies = {'hours': ('hours',), 'estimate': ('hours','rate'), 'total': ('hours','rate','parts')}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        reg = Registry(root/'registry.sqlite')
        primary = root/'primary'; primary.mkdir()
        secondary = root/'secondary'; secondary.mkdir()
        gen = 0
        claims = []
        for provider, directory, names in [('primary',primary,data),('secondary',secondary,('hours','rate'))]:
            for name in names:
                path = directory/name; path.write_bytes(data[name]); s = path.stat()
                claim = Claim(provider+'-'+name,name,provider,str(path),s.st_dev,s.st_ino)
                gen = reg.append(claim,'admit',gen); claims.append(claim)
        worlds = {name:Snapshot(tuple((name+'/'+dep,dep,sha256(data[dep]).hexdigest()) for dep in sorted(deps))) for name,deps in dependencies.items()}
        manifest_hashes = {name:sha256(encode(s)).hexdigest() for name,s in worlds.items()}
        def phase():
            # One coherent registry generation for the whole batch. No claim of atomic physical reads.
            generation, admitted = Registry(root/'registry.sqlite').view()
            result={}
            for name,deps in dependencies.items():
                preference = ('secondary','primary') if name=='hours' else ('primary','secondary')
                policy=Policy(frozenset(deps),frozenset(c.claim_id for c in claims if c.ref in deps),preference)
                got={}; selected={}; missing=[]
                for dep in deps:
                    try:
                        payload, receipt = resolve(worlds[name],name+'/'+dep,admitted,policy)
                        got[dep]=payload; selected[dep]=receipt.claim_id
                        assert receipt.manifest_sha256 == manifest_hashes[name]
                    except Unresolved:
                        missing.append(dep)
                # Plain ordered locator + digest baseline, no world runtime.
                plain={}
                for dep in deps:
                    for provider in preference:
                        for c in admitted:
                            if c.ref!=dep or c.provider!=provider or c.claim_id not in policy.claims: continue
                            try:
                                p=Path(c.locator); st=p.stat(); b=p.read_bytes()
                            except FileNotFoundError: continue
                            if (st.st_dev,st.st_ino)==(c.device,c.inode) and sha256(b).hexdigest()==sha256(data[dep]).hexdigest():
                                plain[dep]=b; break
                        if dep in plain: break
                assert got==plain
                value=None if missing else calculate(name,got)
                assert value==(calculate(name,plain) if len(plain)==len(deps) else None)
                result[name]={'value':value,'missing':missing,'selected':selected}
            assert manifest_hashes=={n:sha256(encode(s)).hexdigest() for n,s in worlds.items()}
            return {'generation':generation,'functions':result}
        out={'initial':phase()}
        primary.rename(root/'offline')  # stale locators, not independent physical failure
        out['primary_unavailable']=phase()
        (secondary/'rate').write_bytes(b'99\n')
        out['secondary_rate_corrupted']=phase()
        (secondary/'rate').write_bytes(data['rate'])
        # Relocate original claims to their actual new paths; native identity must remain the same.
        for c in claims:
            if c.provider=='primary':
                new=replace(c,locator=str(root/'offline'/c.ref))
                gen=reg.append(new,'relocate',gen)
        out['custody_reconciled']=phase()
        # Retire the sole parts claim without destroying the actual bytes.
        parts=next(c for c in reg.view()[1] if c.ref=='parts')
        gen=reg.append(parts,'retire',gen)
        out['parts_retired']=phase()
        assert [[p['functions'][n]['value'] for n in dependencies] for p in out.values()]==[
            ['5','120.00','200.00'],['5','120.00',None],['5',None,None],['5','120.00','200.00'],['5','120.00',None]]
        assert (root/'offline'/'parts').read_bytes()==data['parts']
        return out

if __name__=='__main__': print(json.dumps(run(),sort_keys=True,indent=2))
