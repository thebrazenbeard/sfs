"""Executable counterfactual worlds: trusted synthetic C only; no external effects."""
from dataclasses import replace
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
from sfs.custody import Claim, Policy, Unresolved
from sfs.manifest import encode
from sfs.registry import Registry
from sfs.snapshot import Snapshot
from research.incident_benchmark import conventional, digest

PROGRAM = b'#include <stdio.h>\n#include "hyp.h"\nint main(void){for(int x=0;x<6;x++) printf("%d\\n",P(x));return 0;}\n'
FORMULAS = ('10+2*(x)', '10+3*(x)', '10+2*(x)+(x)*((x)-1)', '10+2*(x)+(x)*((x)-1)/2')
# Authored measurement oracle, separate from the compiled hypothesis expressions.
TRUTH = ((10,12,14,16,18,20),(10,13,16,19,22,25),(10,12,16,22,30,40),(10,12,15,19,24,30),(10,12,14,22,42,80))


def predict(cc, stage, payloads):
    stage.mkdir()
    for name, data in zip(('main.c','hyp.h'), payloads):
        (stage/name).write_bytes(data)
    subprocess.run([cc,'-std=c99','-Wall','-Werror','main.c','-o','trial'],cwd=stage,check=True,capture_output=True,timeout=10)
    result = subprocess.run([str(stage/'trial')],cwd=stage,check=True,capture_output=True,text=True,timeout=5)
    return tuple(map(int,result.stdout.splitlines()))


def investigate(predictions, truth, adaptive):
    """Choose among unit-cost probes 1..3; reserve x=5 for validation."""
    remaining = [i for i,p in predictions.items() if p[0]==truth[0]]
    unused = [1,2,3]
    probes = []
    while len(remaining)>1 and unused:
        def worst(x):
            return max(sum(predictions[j][x]==predictions[i][x] for j in remaining) for i in remaining)
        x = min(unused,key=lambda x:(worst(x),x)) if adaptive else unused[0]
        unused.remove(x); probes.append(x)
        remaining = [i for i in remaining if predictions[i][x]==truth[x]]
    status = 'unresolved' if len(remaining)!=1 else 'validated' if predictions[remaining[0]][5]==truth[5] else 'falsified_on_holdout'
    return {'probes':probes,'remaining':remaining,'status':status}


def assess(predictions, measurements, n):
    return {str(i): ('unknown' if i not in predictions else 'consistent' if all(predictions[i][x]==y for x,y in measurements.items()) else 'contradicted') for i in range(n)}


def run():
    cc = shutil.which('cc')
    if not cc: raise RuntimeError('existing C compiler required')
    with tempfile.TemporaryDirectory() as td:
        root = Path(td); reg = Registry(root/'registry.db'); claims=[]; pins={}
        for provider in ('a','b'): (root/provider).mkdir()
        inputs = {'program':PROGRAM, **{f'h{i}':f'#define P(x) ({f})\n'.encode() for i,f in enumerate(FORMULAS)}}
        for provider in ('a','b'):
            for ref,data in inputs.items():
                p=root/provider/ref; p.write_bytes(data); st=p.stat(); pins[ref]=digest(data)
                c=Claim(provider+':'+ref,ref,provider,str(p),st.st_dev,st.st_ino)
                reg.append(c,'admit',len(claims)); claims.append(c)
        worlds={i:Snapshot((('w/main.c','program',pins['program']),('w/hyp.h',f'h{i}',pins[f'h{i}']))) for i in range(4)}
        manifests={i:encode(w) for i,w in worlds.items()}
        def phase(label):
            out={}; unavailable=[]; token=reg.stamp()
            for i,snap in worlds.items():
                refs=frozenset(r for _,r,_ in snap.entries)
                policy=Policy(refs,frozenset(c.claim_id for c in claims if c.ref in refs),('a','b'))
                paths=snap.paths()
                outcomes={}
                for mode in ('sfs','sql'):
                    try:
                        if mode=='sfs':
                            payload,receipt=reg.resolve_batch(snap,paths,policy,token)
                            ids=tuple(r.claim_id for r in receipt.reads)
                        else: payload,ids=conventional(root/'registry.db',snap,paths,policy,token)
                        outcomes[mode]=(predict(cc,root/f'{label}-{i}-{mode}',payload),ids)
                    except Unresolved: outcomes[mode]=None
                assert outcomes['sfs']==outcomes['sql']
                if outcomes['sfs'] is None: unavailable.append(i)
                else: out[i]=outcomes['sfs'][0]
                assert encode(snap)==manifests[i]
            return out,unavailable
        nominal,missing=phase('nominal')
        assert not missing and tuple(nominal.values())==TRUTH[:4]
        active=[investigate(nominal,t,True) for t in TRUTH]
        fixed=[investigate(nominal,t,False) for t in TRUTH]
        assert [a['remaining'] for a in active[:4]]==[[0],[1],[2],[3]]
        assert all(a['status']=='validated' for a in active[:4]+fixed[:4])
        assert active[4]['status']==fixed[4]['status']=='falsified_on_holdout'
        assert sum(len(a['probes']) for a in active[:4])==6
        assert sum(len(a['probes']) for a in fixed[:4])==7
        (root/'a').rename(root/'moved')
        (root/'b'/'h2').write_bytes(b'corrupt')
        degraded,missing=phase('degraded')
        assert missing==[2]
        state=assess(degraded,{1:12,2:16},4)
        assert state=={'0':'contradicted','1':'contradicted','2':'unknown','3':'contradicted'}
        ambiguous=assess(degraded,{2:14},4)
        assert ambiguous['0']=='consistent' and ambiguous['2']=='unknown'
        for c in claims:
            if c.provider=='a': reg.append(replace(c,locator=str(root/'moved'/c.ref)),'relocate',reg.stamp().generation)
        recovered,missing=phase('recovered')
        assert recovered==nominal and not missing
        assert assess(recovered,{1:12,2:16},4)['2']=='consistent'
        return {'worlds':4,'unique_source_payloads':len(inputs),'source_replicas':len(claims),'nominal_predictions':nominal,'adaptive':active,'fixed':fixed,'known_model_probe_totals':[6,7],'degraded_unknown':state,'degraded_ambiguous':ambiguous,'recovered':True,'compiler_invocations':22,'baseline_matches':True}


if __name__=='__main__': print(json.dumps(run(),sort_keys=True,indent=2))
