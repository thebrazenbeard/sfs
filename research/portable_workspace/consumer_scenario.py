"""Run actual conventional estimator against consumer-selected inputs.
Control: explicit plain-file manifest, independent path-to-role copy.
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
from workspace import Workspace, ImageStore, SQLStore
from consumer import prepare
from test_consumer import fixture, manifest, SCOPE, RATE

def estimate(dest):
    return subprocess.check_output([sys.executable,'-B',str(Path(__file__).with_name('estimate.py')),str(dest)],text=True,timeout=10).strip()
def rejection(fn):
    try:fn()
    except ValueError as e:return str(e).split(':')[0]
    raise AssertionError('expected rejection')
def run(cls,root):
    root.mkdir();p=root/'volume';w=fixture(cls,p);before=p.read_bytes()
    strict=rejection(lambda:prepare(w,'merged',SCOPE,manifest(True),root/'strict'))
    assert strict=='unavailable dependency'
    r=prepare(w,'merged',SCOPE,manifest(),root/'flex');assert r['status']=='prepared_not_executed'
    assert p.read_bytes()==before
    flexible=estimate(root/'flex');assert flexible=='120.00'
    # Conventional independently mapped source paths. Export copies are not live links.
    w.export('merged',SCOPE,root/'ordinary');dest=root/'mapped';dest.mkdir()
    for role,path in {'rate':'left/rate','hours':'right/hours'}.items():shutil.copyfile(root/'ordinary'/path,dest/role)
    plain=estimate(dest);assert plain==flexible
    # One-input consumer can use a rate even when the pair is unavailable.
    rate_only=prepare(w,'merged',{'rate'},{'rate':manifest()['rate']},root/'rate-only')
    assert set(rate_only['roles'])=={'rate'}
    strict_scope=rejection(lambda:prepare(w,'merged',{'rate'},manifest(),root/'missing'))
    # Changed exact revision, identical content: strict revision pin rejects.
    pin=r['roles']['rate']['revision'];w.publish_branch('merged','rate',RATE,['cost']);m=manifest();m['rate']['revision']=pin
    stale=rejection(lambda:prepare(w,'merged',SCOPE,m,root/'stale'))
    # Different physical/text representation, identical numerical meaning in this consumer.
    w.publish_branch('merged','rate',b'[job]\nrate = 20.00\nunit = USD/hour\n',['cost'])
    r2=prepare(w,'merged',SCOPE,manifest(),root/'alternate');alternate=estimate(root/'alternate');assert alternate==flexible and r2['roles']['rate']['sha256']!=r['roles']['rate']['sha256']
    w.publish_branch('merged','rate',b'[job]\nrate=20\nunit=EUR/hour\n',['cost'])
    unit=rejection(lambda:prepare(w,'merged',SCOPE,manifest(),root/'unit'))
    # Source error: 600 is falsely labeled as hours; syntax and unit checks cannot know truth.
    w.publish_branch('merged','hours',b'[job]\nhours=600\nunit=hour\n',['cost']);w.publish_branch('merged','rate',RATE,['cost'])
    prepare(w,'merged',SCOPE,manifest(),root/'wrong');wrong=estimate(root/'wrong');assert wrong=='12000.00'
    return {'strict':strict,'flexible_estimate':flexible,'plain_explicit_path_estimate':plain,'rate_only_roles':len(rate_only['roles']),'missing_scope':strict_scope,'equal_byte_new_revision':stale,'different_text_same_estimate':alternate,'wrong_unit':unit,'false_but_valid_label_estimate':wrong}
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);a=run(ImageStore,root/'image');b=run(SQLStore,root/'sql');assert a==b
        print(json.dumps({'image':a,'sqlite':b,'matched':True},sort_keys=True))
