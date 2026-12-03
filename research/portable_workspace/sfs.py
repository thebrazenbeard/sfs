"""Local single-writer research CLI. Python standard library only."""
import argparse, json, sys
from pathlib import Path
from workspace import ImageStore, HistoricalImageStore, Workspace
import hierarchy as h

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    guard=p.add_mutually_exclusive_group()
    guard.add_argument('--historical-head',help='Exact retained root; read-only, not current authority')
    guard.add_argument('--expected-head',help='Reject mismatched recovered structural head; caller-supplied commitment')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('init');sub.add_parser('info')
    s=sub.add_parser('publish');s.add_argument('entity');s.add_argument('source',type=Path);s.add_argument('--tags',nargs='*',default=[]);s.add_argument('--world',help='Publish to independent world only')
    s=sub.add_parser('bind');s.add_argument('world');s.add_argument('path');s.add_argument('entity');s.add_argument('mode',choices=['live','pinned'])
    s=sub.add_parser('bridge');s.add_argument('source');s.add_argument('target');s.add_argument('tag')
    s=sub.add_parser('rename');s.add_argument('world');s.add_argument('source');s.add_argument('destination')
    s=sub.add_parser('fork');s.add_argument('source');s.add_argument('target')
    s=sub.add_parser('reconcile');s.add_argument('branch');s.add_argument('target');s.add_argument('--choose-head',action='append',default=[],metavar='ENTITY=REVISION')
    s.add_argument('--choose-membership',action='append',default=[],metavar='MEMBERSHIP=REVISION')
    for name in ('list','read','export','memberships'):
        s=sub.add_parser(name);s.add_argument('world');s.add_argument('--allow',nargs='+',required=True,help='Explicit caller-selected entity scope; not authentication')
        if name=='read':s.add_argument('path')
        if name=='export':s.add_argument('destination',type=Path)
    a=p.parse_args()
    if a.command!='init' and not a.image.is_file():p.error('existing image required')
    if a.command=='init' and (a.expected_head or a.historical_head):p.error('head guard requires existing image')
    if a.historical_head and a.command not in ('info','list','read','export','memberships'):p.error('historical root is read-only')
    if a.expected_head and h.head(a.image)!=a.expected_head:raise ValueError('expected head mismatch')
    st=HistoricalImageStore(a.image,a.historical_head) if a.historical_head else ImageStore(a.image,create=a.command=='init');w=Workspace(st)
    if a.command=='init':print(st.volume())
    elif a.command=='info':
        token,c=st.load();print(json.dumps({'volume':st.volume(),'head':token,'historical_read_only':bool(a.historical_head),'worlds':sorted(c['worlds']),'independent_worlds':sorted(c.get('local_heads',{})),'entities':len(c['entities']),'revisions':len(c['revisions']),'storage':h.stats(a.image)},indent=2))
    elif a.command=='publish':
        with a.source.open('rb') as f:b=f.read(h.SIZE+1)
        print(w.publish_branch(a.world,a.entity,b,a.tags) if a.world else w.publish(a.entity,b,a.tags))
    elif a.command=='bind':w.bind(a.world,a.path,a.entity,a.mode)
    elif a.command=='bridge':w.bridge(a.source,a.target,a.tag)
    elif a.command=='rename':w.rename(a.world,a.source,a.destination)
    elif a.command=='fork':w.fork(a.source,a.target)
    elif a.command=='reconcile':
        pairs=[x.split('=',1) for x in a.choose_head]
        if any(len(x)!=2 for x in pairs) or len({x[0] for x in pairs})!=len(pairs):raise ValueError('invalid or duplicate head choice')
        members=[x.split('=',1) for x in a.choose_membership]
        if any(len(x)!=2 for x in members) or len({x[0] for x in members})!=len(members):raise ValueError('invalid or duplicate membership choice')
        w.reconcile(a.branch,a.target,dict(pairs),dict(members))
    elif a.command=='memberships':print(json.dumps(w.memberships(a.world,set(a.allow)),indent=2))
    elif a.command=='list':print(json.dumps(w.view(a.world,set(a.allow)),indent=2))
    elif a.command=='read':sys.stdout.buffer.write(w.read(a.world,a.path,set(a.allow)))
    elif a.command=='export':print('Exported',w.export(a.world,set(a.allow),a.destination),'files')
if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,OSError) as exc:
        print('SFS:',exc,file=sys.stderr);sys.exit(2)
