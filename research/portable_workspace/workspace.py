"""Trusted local, single-writer demonstration. Not an ACL or mount driver.
Semantic catalog and payload commits share an existing image-engine transaction.
All published revisions retained in this first demonstrator; no unpin/pruning.
"""
import copy, hashlib, json, sqlite3, uuid
from contextlib import contextmanager, closing
from pathlib import Path
from dataclasses import dataclass
if __package__:
    from . import hierarchy as h
else:
    import hierarchy as h

VAULT='_sfs'
CAT='catalog'
def digest(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')
def initial():return {'schema':1,'entities':{},'revisions':{},'worlds':{},'bridges':{}}
def new_id():return uuid.uuid4().hex

@dataclass(frozen=True)
class CatalogStamp:
    volume: str
    head: int | str
    catalog_sha256: str

def check_paths(paths):
    paths=set(paths)
    for p in paths:
        h.path(p)
        if h.parents(p)&paths:raise ValueError('file/directory conflict')

def checked(c):
    if c.get('schema') not in (1,2,3,4):raise ValueError('catalog schema')
    if c['schema']==1 and ('local_heads' in c or 'forks' in c):raise ValueError('catalog schema mismatch')
    for e,r in c['entities'].items():
        h.name(e)
        if c['revisions'][r]['entity']!=e:raise ValueError('current entity mismatch')
    for r,record in c['revisions'].items():
        if record['entity'] not in c['entities']:raise ValueError('unknown revision entity')
        if not isinstance(record['tags'],list):raise ValueError('tags')
    for w,bindings in c['worlds'].items():
        h.name(w);check_paths(bindings)
        for b in bindings.values():
            if b['entity'] not in c['entities']:raise ValueError('unknown binding entity')
            if b['mode']=='pinned':
                if c['revisions'][b['revision']]['entity']!=b['entity']:raise ValueError('pin mismatch')
            elif b['mode']!='live':raise ValueError('binding mode')
    for target,rule in c['bridges'].items():
        if target not in c['worlds'] or rule['source'] not in c['worlds'] or target==rule['source']:raise ValueError('bridge')
    if c['schema'] in (2,3,4):
        for world,heads in c['local_heads'].items():
            if world not in c['worlds'] or world in c['bridges']:raise ValueError('local world')
            for entity,rev in heads.items():
                if c['revisions'][rev]['entity']!=entity:raise ValueError('local head mismatch')
            if any(b['mode']=='live' and b['entity'] not in heads for b in c['worlds'][world].values()):raise ValueError('missing local head')
        for world,fork in c['forks'].items():
            if world not in c['local_heads'] or fork['source'] not in c['worlds'] or fork['source']==world:raise ValueError('fork origin')
            check_paths(fork['bindings'])
            for entity,rev in fork['heads'].items():
                if c['revisions'][rev]['entity']!=entity:raise ValueError('fork head mismatch')
            for b in fork['bindings'].values():
                rev=fork['heads'][b['entity']] if b['mode']=='live' else b['revision']
                if c['revisions'][rev]['entity']!=b['entity']:raise ValueError('fork binding mismatch')
    if c['schema'] in (3,4):
        events={}
        for bindings in [*c['worlds'].values(),*(f['bindings'] for f in c['forks'].values())]:
            ids=set()
            for path,b in bindings.items():
                mid,rev=b['membership'],b['relation_revision']
                if any(type(x) is not str or len(x)!=32 or any(ch not in '0123456789abcdef' for ch in x) for x in (mid,rev)):
                    raise ValueError('membership identifier')
                if mid in ids:raise ValueError('duplicate membership')
                ids.add(mid)
                record=(path,b)
                if rev in events and events[rev]!=record:raise ValueError('inconsistent relationship revision')
                events[rev]=record
            if c['schema']==4:check_group_coherence(bindings,c['move_groups'])
    return c

def check_group_coherence(bindings,groups):
    # A recorded atomic move belongs to every affected membership's ancestry.
    # A world may retain all or none of that event, not just selected fragments.
    observed={}
    for record in bindings.values():
        history=record.get('move_history',[])
        if not isinstance(history,list) or len(set(history))!=len(history):raise ValueError('group history')
        for event in history:
            if event not in groups:raise ValueError('unknown move group')
            observed.setdefault(event,set()).add(record['membership'])
    for event,members in observed.items():
        if members!=set(groups[event]):raise ValueError('group coherence: '+event)


def enroll(c):
    # No historical identity inference for path-only forks.
    if c['schema']==2:raise ValueError('legacy fork history has no membership identities')
    if c['schema']==1:
        c.update(schema=3,local_heads={},forks={})
        for bindings in c['worlds'].values():
            for b in bindings.values():b.update(membership=new_id(),relation_revision=new_id())

def merge_memberships(base,left,right,choices):
    def index(bindings):return {b['membership']:(p,b) for p,b in bindings.items()}
    a,b,d=map(index,(base,left,right));merged={}
    for mid in sorted(set(a)|set(b)|set(d)):
        x,y,z=a.get(mid),b.get(mid),d.get(mid)
        if y==z:v=y
        elif y==x:v=z
        elif z==x:v=y
        else:
            choice=choices.pop(mid,None)
            matches=[item for item in (y,z) if item is not None and item[1]['relation_revision']==choice]
            if len(matches)!=1:raise ValueError('membership conflict: '+mid)
            v=matches[0]
        if v is not None:
            p,record=v
            if p in merged:raise ValueError('path conflict: '+p)
            merged[p]=copy.deepcopy(record)
    if choices:raise ValueError('unused membership resolution')
    check_paths(merged)
    return merged

def localize(c):
    if c['schema']==1:
        c.update(schema=2,local_heads={},forks={})
    return c['local_heads']

def head_for(c,w,e):
    return c.get('local_heads',{}).get(w,c['entities'])[e]

def live_heads(c,w):
    return {b['entity']:head_for(c,w,b['entity']) for b in c['worlds'][w].values() if b['mode']=='live'}

class ImageStore:
    def __init__(self,p,create=False):
        self.p=Path(p)
        if create:
            h.create(self.p)
            self.commit(h.head(self.p),initial(),None)
    def load_bound(self):
        r=h.roots(self.p)[0]
        ref=r['state']['worlds'][VAULT][CAT]
        raw=h.read_payload(self.p,r['state']['objects'][ref])
        c=checked(json.loads(raw))
        return CatalogStamp(uuid.UUID(bytes=r['vol']).hex,r['head'],digest(encode(c))),c
    def load(self):
        stamp,c=self.load_bound()
        return stamp.head,c
    def read(self,r):return h.read(self.p,VAULT,'revs/'+r)
    def volume(self):return h.volume(self.p)
    def plan(self,token,c,new):
        # Exact same SFSH0001 format; trusted internal transaction builder.
        r,f,free=h.begin(self.p,token);h.world(f,VAULT);steps=[]
        def put(path,obj,ref,b):
            if 'O:'+ref in f:raise ValueError('revision collision')
            ids=h.encode_payload(b,free,steps,False)
            f['O:'+ref]=[obj,ids,len(b),digest(b)]
            f['B:'+VAULT+':'+path]=ref
        if new:
            ref,entity,b=new
            put('revs/'+ref,entity,ref,b)
        put(CAT,'catalog',new_id(),encode(checked(c)))
        return h.finish(r,f,free,steps)
    def commit(self,token,c,new,*,expected=None):
        # Existing image contract remains single trusted writer.
        if expected is not None:
            stamp,_=self.load_bound()
            if stamp!=expected or stamp.head!=token:raise ValueError('workspace state changed')
        h.apply(self.p,self.plan(token,c,new))
    def pack(self,refs):h.pack(self.p,h.head(self.p),list(refs))

class HistoricalImageStore:
    """Read-only exact retained-root inspection. Caller pin is not authentication."""
    def __init__(self,p,expected):self.p=Path(p);self.expected=expected
    def _root(self):
        for r in h.roots(self.p):
            if r['head']==self.expected:return r
        raise ValueError('requested historical root unavailable')
    def load(self):
        r=self._root();ref=r['state']['worlds'][VAULT][CAT]
        raw=h.read_payload(self.p,r['state']['objects'][ref])
        return r['head'],checked(json.loads(raw))
    def read(self,rev):
        r=self._root();ref=r['state']['worlds'][VAULT]['revs/'+rev]
        return h.read_payload(self.p,r['state']['objects'][ref])
    def volume(self):return uuid.UUID(bytes=self._root()['vol']).hex
    def commit(self,*args):raise ValueError('historical root is read-only')

class SQLStore:
    """Conventional transactional baseline, same semantic layer/retention."""
    def __init__(self,p,create=False):
        self.p=Path(p)
        if not create and not self.p.is_file():raise FileNotFoundError(self.p)
        if create:
            with self.p.open('xb'):pass
            with self._db() as db:
                db.execute('create table state (id integer primary key, generation integer, volume text, catalog blob)')
                db.execute('create table payload (revision text primary key, content blob)')
                db.execute('insert into state values (1,0,?,?)',(new_id(),encode(initial())))
    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self.p)) as db:
            with db:yield db
    @staticmethod
    def _bound(db):
        g,v,raw=db.execute('select generation,volume,catalog from state where id=1').fetchone()
        c=checked(json.loads(raw))
        return CatalogStamp(v,g,digest(encode(c))),c
    def load_bound(self):
        with self._db() as db:return self._bound(db)
    def load(self):
        stamp,c=self.load_bound()
        return stamp.head,c
    def read(self,r):
        with self._db() as db:row=db.execute('select content from payload where revision=?',(r,)).fetchone()
        if row is None:raise KeyError(r)
        return row[0]
    def volume(self):
        with self._db() as db:return db.execute('select volume from state').fetchone()[0]
    def commit(self,token,c,new,*,expected=None):
        with self._db() as db:
            db.execute('begin immediate')
            if expected is not None:
                stamp,_=self._bound(db)
                if stamp!=expected or stamp.head!=token:raise ValueError('workspace state changed')
            if new:db.execute('insert into payload values (?,?)',(new[0],new[2]))
            result=db.execute('update state set generation=generation+1,catalog=? where id=1 and generation=?',(encode(checked(c)),token))
            if result.rowcount!=1:raise ValueError('stale expected head')

class Workspace:
    def __init__(self,store):self.store=store
    def stamp(self):
        # A catalog commitment, not an authenticated capability.
        if not hasattr(self.store,'load_bound'):raise ValueError('current workspace required')
        return self.store.load_bound()[0]
    def _load_expected(self,expected):
        if expected is None:return self.store.load()
        if not isinstance(expected,CatalogStamp) or not hasattr(self.store,'load_bound'):
            raise ValueError('current workspace stamp required')
        stamp,c=self.store.load_bound()
        if stamp!=expected:raise ValueError('workspace state changed')
        return stamp.head,c
    def _commit_expected(self,token,c,new,expected):
        if expected is None:self.store.commit(token,c,new)
        else:self.store.commit(token,c,new,expected=expected)
    def publish(self,entity,b,tags):
        h.name(entity)
        if type(b) is not bytes or len(b)>h.SIZE:raise ValueError('payload type/size')
        tags=sorted(set(h.name(t) for t in tags))
        token,c=self.store.load();r=new_id()
        if r in c['revisions']:raise ValueError('revision collision')
        c['revisions'][r]={'entity':entity,'parent':c['entities'].get(entity),'sha256':digest(b),'tags':tags}
        c['entities'][entity]=r
        self.store.commit(token,c,(r,entity,b));return r
    def bind(self,w,p,e,mode):
        h.name(w);h.path(p)
        token,c=self.store.load();r=c['entities'][e]
        if w in c.get('local_heads',{}):
            r=c['local_heads'][w].setdefault(e,r)
        if mode not in ('live','pinned'):raise ValueError('mode')
        bindings=c['worlds'].setdefault(w,{})
        if p in bindings:raise ValueError('binding exists')
        bindings[p]={'entity':e,'mode':mode}
        if mode=='pinned':bindings[p]['revision']=r
        if c['schema'] in (3,4):bindings[p].update(membership=new_id(),relation_revision=new_id())
        self.store.commit(token,c,None)
    def bridge(self,source,target,tag):
        h.name(source);h.name(target);h.name(tag)
        token,c=self.store.load()
        if source not in c['worlds'] or source==target:raise ValueError('source/target')
        if target in c['bridges']:raise ValueError('one direct bridge per target in demo')
        if target in c.get('local_heads',{}):raise ValueError('derived target cannot be independent world')
        c['worlds'].setdefault(target,{})
        c['bridges'][target]={'source':source,'tag':tag,'id':new_id()}
        self.store.commit(token,c,None)
    def rename(self,w,src,dst,*,expected=None):
        h.path(src);h.path(dst)
        if dst==src or dst.startswith(src+'/'):raise ValueError('invalid rename')
        token,c=self._load_expected(expected);bindings=c['worlds'][w]
        moving={p:b for p,b in bindings.items() if p==src or p.startswith(src+'/')}
        if not moving:raise KeyError(src)
        remaining={p:b for p,b in bindings.items() if p not in moving}
        if any(p==dst or p.startswith(dst+'/') for p in remaining):raise ValueError('destination exists')
        group=None
        if c['schema'] in (3,4) and len(moving)>1:
            if c['schema']==3:c.update(schema=4,move_groups={})
            group=new_id()
            if group in c['move_groups']:raise ValueError('move group collision')
            c['move_groups'][group]=sorted(b['membership'] for b in moving.values())
        for p,b in moving.items():
            target=dst+p[len(src):]
            if target in remaining:raise ValueError('destination exists')
            if c['schema'] in (3,4):b['relation_revision']=new_id()
            if group is not None:b.setdefault('move_history',[]).append(group)
            remaining[target]=b
        check_paths(remaining);c['worlds'][w]=remaining
        self._commit_expected(token,c,None,expected)
    def fork(self,source,target,*,expected=None):
        h.name(source);h.name(target)
        token,c=self._load_expected(expected)
        if source in c['bridges'] or source not in c['worlds'] or target in c['worlds']:raise ValueError('fork requires direct source and new target')
        enroll(c)
        bindings=copy.deepcopy(c['worlds'][source]);heads=live_heads(c,source)
        c['worlds'][target]=copy.deepcopy(bindings);c['local_heads'][target]=dict(heads)
        c['forks'][target]={'source':source,'bindings':bindings,'heads':heads}
        self._commit_expected(token,c,None,expected)
    def publish_branch(self,world,entity,b,tags,*,expected=None):
        h.name(entity)
        if type(b) is not bytes or len(b)>h.SIZE:raise ValueError('payload type/size')
        tags=sorted(set(h.name(t) for t in tags))
        token,c=self._load_expected(expected)
        if world not in c.get('local_heads',{}) or entity not in c['local_heads'][world]:raise ValueError('independent head required')
        r=new_id()
        if r in c['revisions']:raise ValueError('revision collision')
        c['revisions'][r]={'entity':entity,'parent':head_for(c,world,entity),'sha256':digest(b),'tags':tags}
        c['local_heads'][world][entity]=r
        self._commit_expected(token,c,(r,entity,b),expected);return r
    def reconcile(self,branch,target,resolve_heads=None,resolve_memberships=None):
        # Create a new independent world. No changes to either input or global heads.
        h.name(branch);h.name(target);choices=dict(resolve_heads or {})
        token,c=self.store.load()
        if branch not in c.get('forks',{}) or target in c['worlds']:raise ValueError('reconcile requires recorded fork and new target')
        fork=c['forks'][branch];source=fork['source']
        if source in c['bridges'] or branch in c['bridges']:raise ValueError('derived input unsupported')
        if c['schema'] not in (3,4):raise ValueError('legacy fork history has no membership identities')
        merged=merge_memberships(fork['bindings'],c['worlds'][source],c['worlds'][branch],dict(resolve_memberships or {}))
        if c['schema']==4:check_group_coherence(merged,c['move_groups'])
        lh,rh=live_heads(c,source),live_heads(c,branch);heads={}
        for e in sorted({b['entity'] for b in merged.values() if b['mode']=='live'}):
            a,b,d=fork['heads'].get(e),lh.get(e),rh.get(e)
            if b is None:v=d
            elif d is None or b==d:v=b
            elif b==a:v=d
            elif d==a:v=b
            else:
                v=choices.pop(e,None)
                if v not in (b,d):raise ValueError('head conflict: '+e)
            if v is None:raise ValueError('missing reconciled head: '+e)
            heads[e]=v
        if choices:raise ValueError('unused head resolution')
        c['worlds'][target]=merged;c['local_heads'][target]=heads
        self.store.commit(token,c,None)
    def memberships(self,w,allowed):
        _,c=self.store.load()
        if c['schema'] not in (3,4):raise ValueError('membership identities not enrolled')
        return {p:{'id':b['membership'],'revision':b['relation_revision'],'entity':b['entity'],'mode':b['mode']} for p,b in sorted(c['worlds'][w].items()) if b['entity'] in allowed}
    def _view(self,c,w,allowed):
        direct=c['worlds'][w];rule=c['bridges'].get(w);out={}
        def add(bindings,world,tag=None):
            for p,b in bindings.items():
                e=b['entity']
                if e not in allowed:continue
                r=head_for(c,world,e) if b['mode']=='live' else b['revision']
                record=c['revisions'][r]
                if tag is not None and tag not in record['tags']:continue
                row={'entity':e,'revision':r,'sha256':record['sha256'],'mode':b['mode'] if tag is None else 'derived'}
                if p in out:raise ValueError('visible bridge collision')
                out[p]=row
        add(direct,w)
        if rule:add(c['worlds'][rule['source']],rule['source'],rule['tag'])
        check_paths(out)
        return dict(sorted(out.items()))
    def view(self,w,allowed):
        _,c=self.store.load();return self._view(c,w,allowed)
    def read(self,w,p,allowed):
        row=self.view(w,allowed)[p]
        b=self.store.read(row['revision'])
        if digest(b)!=row['sha256']:raise ValueError('revision integrity')
        return b
    def export(self,w,allowed,destination):
        # Materialized copy, not live filesystem access. Verify before creating destination.
        rows=self.view(w,allowed);contents={}
        # Conservative portable export names. Source grammar is already ASCII.
        seen={};reserved={'con','prn','aux','nul'}|{f'{prefix}{n}' for prefix in ('com','lpt') for n in range(10)}
        for p in rows:
            parts=p.split('/')
            if any(part.lower() in reserved for part in parts):raise ValueError('reserved device name')
            for i in range(1,len(parts)+1):
                prefix='/'.join(parts[:i]);key=prefix.lower()
                if key in seen and seen[key]!=prefix:raise ValueError('case-insensitive name conflict')
                seen[key]=prefix
        for p,row in rows.items():
            b=self.store.read(row['revision'])
            if digest(b)!=row['sha256']:raise ValueError('revision integrity')
            contents[p]=b
        dest=Path(destination);dest.mkdir(exist_ok=False)
        for p,b in contents.items():
            q=dest.joinpath(*p.split('/'));q.parent.mkdir(parents=True,exist_ok=True)
            with q.open('xb') as f:f.write(b)
        return len(contents)
