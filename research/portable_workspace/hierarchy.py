"""Experimental bounded single-writer regular-file image. No authority or driver.
16 hash buckets with COW chains, two fixed roots, noncontiguous raw payload pages.
All metadata is scanned on load; only changed buckets are rewritten.
"""
import os, stat, struct, hashlib, json, re, uuid, copy
from pathlib import Path
PAGE=1024; SIZE=1048576; N=SIZE//PAGE; BUCKETS=16
INLINE_MAX=128
MAGIC=b'SFSH0001'; ROOT=struct.Struct('<8s16sQ'); PTR=struct.Struct('<I32s'); CHAIN=struct.Struct('<I32sH'); EMPTY=(0,b'\0'*32)
def sha(b):return hashlib.sha256(b).digest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def bucket(k):return sha(k.encode())[0]%BUCKETS
def safe(p,mode):
 p=Path(p);s=p.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_size!=SIZE:raise ValueError('regular lab image required')
 f=p.open(mode,buffering=0);n=os.fstat(f.fileno())
 if (s.st_dev,s.st_ino,s.st_size)!=(n.st_dev,n.st_ino,n.st_size):f.close();raise ValueError('changed file')
 return f
def block(f,i):
 if type(i) is not int or not 0<=i<N:raise ValueError('block range')
 f.seek(i*PAGE);b=f.read(PAGE)
 if len(b)!=PAGE:raise ValueError('short block')
 return b
def name(s):
 if type(s) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',s):raise ValueError('name')
 return s
def path(s):
 if type(s) is not str or len(s)>256:raise ValueError('path')
 for k in s.split('/'):name(k)
 return s
def rootbytes(vol,g,ptrs):
 b=ROOT.pack(MAGIC,vol,g)+b''.join(PTR.pack(*p) for p in ptrs);b=b.ljust(PAGE-32,b'\0');return b+sha(b)
def chain(f,p,used):
 out=[]
 while p!=EMPTY:
  i,h=p
  if i<2 or i in used:raise ValueError('metadata overlap/cycle')
  b=block(f,i)
  if sha(b)!=h:raise ValueError('metadata commitment')
  used.add(i);j,d,n=CHAIN.unpack_from(b)
  if not 0<n<=PAGE-CHAIN.size or any(b[CHAIN.size+n:]):raise ValueError('metadata length/padding')
  out.append(b[CHAIN.size:CHAIN.size+n]);p=(j,d)
 return b''.join(out)
def parents(p):
 parts=p.split('/')
 return {'/'.join(parts[:i]) for i in range(1,len(parts))}
def tree(flat,w):
 files={k.split(':',2)[2] for k in flat if k.startswith('B:'+w+':')}
 dirs={k.split(':',2)[2] for k in flat if k.startswith('D:'+w+':')}
 for p in files|dirs:dirs|=parents(p)
 if files&dirs:raise ValueError('file/directory collision')
 return files,dirs
def check_trees(flat):
 for k in flat:
  if k.startswith('W:'):tree(flat,k[2:])
def validate(flat,used):
 s={'objects':{},'worlds':{},'pins':{}};data=set();refs=set();packed={};raw=set()
 for k,v in flat.items():
  parts=k.split(':');typ=parts[0]
  if typ=='O' and len(parts)==2:
   if not re.fullmatch('[0-9a-f]{32}',parts[1]) or type(v) is not list or len(v)!=4:raise ValueError('object record')
   obj,ids,n,h=v;name(obj)
   if type(n) is not int or not 0<=n<=SIZE or type(ids) not in (list,str,dict) or type(h) is not str or not re.fullmatch('[0-9a-f]{64}',h):raise ValueError('payload descriptor')
   if type(ids) is str:
    if n>INLINE_MAX or len(ids)!=2*n or not re.fullmatch('[0-9a-f]*',ids):raise ValueError('inline descriptor')
   elif type(ids) is dict:
    if set(ids)!={'page','offset'} or not 0<n<=INLINE_MAX:raise ValueError('packed descriptor')
    i,off=ids['page'],ids['offset']
    if type(i) is not int or type(off) is not int or not 2<=i<N or i in used or i in raw or not 0<=off<=PAGE-n:raise ValueError('packed bounds/overlap')
    ranges=packed.setdefault(i,[])
    if any(off<end and start<off+n for start,end in ranges):raise ValueError('packed range overlap')
    ranges.append((off,off+n));data.add(i)
   else:
    if len(ids)!=(n+PAGE-1)//PAGE:raise ValueError('page count')
    for i in ids:
     if type(i) is not int or not 2<=i<N or i in used or i in data:raise ValueError('payload overlap')
     data.add(i);raw.add(i)
   s['objects'][parts[1]]=v
  elif typ=='W' and len(parts)==2:
   name(parts[1]);
   if v not in ('worlds','pins'):raise ValueError('world type')
   s[v][parts[1]]={}
  elif typ in ('B','D') and len(parts)==3:name(parts[1]);path(parts[2]);
  else:raise ValueError('record key')
 for k,v in flat.items():
  if k.startswith('D:'):
   _,w,p=k.split(':')
   if flat.get('W:'+w) not in ('worlds','pins') or v is not True:raise ValueError('directory record')
  if k.startswith('B:'):
   _,w,p=k.split(':');g=flat.get('W:'+w)
   if g not in ('worlds','pins') or type(v) is not str or v not in s['objects']:raise ValueError('dangling binding')
   s[g][w][p]=v;refs.add(v)
 check_trees(flat)
 if refs!=set(s['objects']):raise ValueError('unreferenced objects')
 return s,data
def roots(p):
 out=[]
 with safe(p,'rb') as f:
  for slot in range(2):
   try:
    b=block(f,slot);magic,vol,g=ROOT.unpack_from(b)
    if magic!=MAGIC or sha(b[:-32])!=b[-32:]:continue
    ptrs=[PTR.unpack_from(b,ROOT.size+i*PTR.size) for i in range(BUCKETS)]
    if any(b[ROOT.size+BUCKETS*PTR.size:-32]):continue
    used=set();flat={};groups=[]
    for i,ptr in enumerate(ptrs):
     raw=chain(f,ptr,used);part=json.loads(raw) if raw else {}
     if type(part) is not dict or (raw and enc(part)!=raw) or any(bucket(k)!=i for k in part):raise ValueError('bucket')
     groups.append(part);flat.update(part)
    s,data=validate(flat,used)
    out.append(dict(slot=slot,vol=vol,g=g,head=sha(b).hex(),ptrs=ptrs,groups=groups,flat=flat,state=s,meta=used,data=data))
   except (ValueError,TypeError,UnicodeError,RecursionError,KeyError,struct.error):continue
 if not out:raise ValueError('no structural root')
 if len(out)==2 and (out[0]['vol']!=out[1]['vol'] or (out[0]['g']==out[1]['g'] and out[0]['head']!=out[1]['head'])):raise ValueError('conflicting roots')
 return sorted(out,key=lambda x:x['g'],reverse=True)
def create(p):
 with Path(p).open('xb') as f:f.truncate(SIZE);f.seek(0);f.write(rootbytes(uuid.uuid4().bytes,0,[EMPTY]*BUCKETS));f.flush();os.fsync(f.fileno())
def head(p):return roots(p)[0]['head']
def volume(p):return uuid.UUID(bytes=roots(p)[0]['vol']).hex
def inspect(p):return roots(p)[0]['state']
def stats(p):
 rs=roots(p);md=set().union(*(r['meta'] for r in rs));da=set().union(*(r['data'] for r in rs));return {'reserved_bytes':2*PAGE,'protected_metadata_bytes':len(md)*PAGE,'protected_payload_bytes':len(da)*PAGE,'free_bytes':(N-2-len(md|da))*PAGE}
def begin(p,expected):
 rs=roots(p);r=rs[0]
 if r['head']!=expected:raise ValueError('stale expected head')
 free=iter(sorted(set(range(2,N))-set().union(*(x['meta']|x['data'] for x in rs))))
 return r,copy.deepcopy(r['flat']),free
def take(free):
 try:return next(free)
 except StopIteration:raise ValueError('capacity: safe pages exhausted') from None
def world(flat,w):
 name(w);k='W:'+w
 if flat.get(k)=='pins':raise ValueError('pinned world')
 flat[k]='worlds'
def finish(r,flat,free,steps):
 check_trees(flat)
 refs={v for k,v in flat.items() if k.startswith('B:')};flat={k:v for k,v in flat.items() if not k.startswith('O:') or k[2:] in refs}
 groups=[{} for _ in range(BUCKETS)]
 for k,v in flat.items():groups[bucket(k)][k]=v
 ptrs=[]
 for i,group in enumerate(groups):
  if group==r['groups'][i]:ptrs.append(r['ptrs'][i]);continue
  p=EMPTY;raw=enc(group) if group else b'';cap=PAGE-CHAIN.size
  chunks=[raw[j:j+cap] for j in range(0,len(raw),cap)]
  for chunk in reversed(chunks):
   a=take(free);b=(CHAIN.pack(*p,len(chunk))+chunk).ljust(PAGE,b'\0');steps.append((a*PAGE,b));p=(a,sha(b))
  ptrs.append(p)
 steps.append(((1-r['slot'])*PAGE,rootbytes(r['vol'],r['g']+1,ptrs)));return steps
def encode_payload(data,free,steps,inline):
 if inline:
  if len(data)>INLINE_MAX:raise ValueError('inline limit')
  return data.hex()
 ids=[]
 for j in range(0,len(data),PAGE):
  a=take(free);ids.append(a);steps.append((a*PAGE,data[j:j+PAGE].ljust(PAGE,b'\0')))
 return ids
def plan_update(p,expected,w,k,obj,data):
 name(obj);path(k)
 if type(data) is not bytes or len(data)>SIZE:raise ValueError('capacity or data type')
 r,flat,free=begin(p,expected);world(flat,w);ref=uuid.uuid4().hex
 if 'O:'+ref in flat:raise ValueError('revision collision')
 steps=[];ids=encode_payload(data,free,steps,False)
 flat['O:'+ref]=[obj,ids,len(data),sha(data).hex()];flat['B:'+w+':'+k]=ref
 return finish(r,flat,free,steps),ref
def apply(p,steps,budget=None):
 # Trusted plan/test seam, not a public authority boundary.
 count=0
 with safe(p,'r+b') as f:
  for off,b in steps:
   n=len(b) if budget is None else min(len(b),max(0,budget-count))
   if n==0:break
   f.seek(off)
   if f.write(b[:n])!=n:raise OSError('short write')
   os.fsync(f.fileno());count+=n
   if n<len(b):break
 return count
def update(p,expected,w,k,obj,data):
 steps,ref=plan_update(p,expected,w,k,obj,data);apply(p,steps);return ref
def bind(p,expected,w,k,ref):
 r,f,free=begin(p,expected);world(f,w);path(k)
 if 'O:'+ref not in f:raise ValueError('unknown revision')
 f['B:'+w+':'+k]=ref;apply(p,finish(r,f,free,[]))
def pin(p,expected,label,w):
 r,f,free=begin(p,expected);name(label);name(w)
 if 'W:'+label in f or f.get('W:'+w)!='worlds':raise ValueError('pin')
 f['W:'+label]='pins'
 for k,v in list(f.items()):
  if k.startswith(('B:'+w+':','D:'+w+':')):f[k[0]+':'+label+':'+k.split(':',2)[2]]=v
 apply(p,finish(r,f,free,[]))
def unpin(p,expected,label):
 r,f,free=begin(p,expected);name(label)
 if f.get('W:'+label)!='pins':raise ValueError('not pinned')
 del f['W:'+label];f={k:v for k,v in f.items() if not k.startswith(('B:'+label+':','D:'+label+':'))};apply(p,finish(r,f,free,[]))
def unlink(p,expected,w,k):
 r,f,free=begin(p,expected);world(f,w);path(k);del f['B:'+w+':'+k];apply(p,finish(r,f,free,[]))
def read_payload(p,descriptor):
 _,ids,n,h=descriptor
 if type(ids) is str:b=bytes.fromhex(ids)
 elif type(ids) is dict:
  with safe(p,'rb') as f:b=block(f,ids['page'])[ids['offset']:ids['offset']+n]
 else:
  with safe(p,'rb') as f:b=b''.join(block(f,i) for i in ids)[:n]
 if len(b)!=n or sha(b).hex()!=h:raise ValueError('payload integrity')
 return b
def read(p,w,k):
 s=inspect(p);ref=(s['worlds'][w] if w in s['worlds'] else s['pins'][w])[k]
 return read_payload(p,s['objects'][ref])
def plan_relayout(p,expected,ref,representation):
 if representation not in ('inline','pages'):raise ValueError('representation')
 r,f,free=begin(p,expected);d=f['O:'+ref];data=read_payload(p,d);steps=[]
 if (representation=='inline' and type(d[1]) is str) or (representation=='pages' and type(d[1]) is list):return []
 d[1]=encode_payload(data,free,steps,representation=='inline')
 return finish(r,f,free,steps)
def relayout(p,expected,ref,representation):
 return apply(p,plan_relayout(p,expected,ref,representation))

def plan_pack(p,expected,refs):
 # Explicit, bounded batch. Payload bytes are independently verified before any write.
 r,f,free=begin(p,expected)
 if type(refs) not in (list,tuple) or not refs or any(type(x) is not str for x in refs) or len(set(refs))!=len(refs):raise ValueError('pack batch')
 values=[]
 for ref in refs:
  d=f.get('O:'+ref)
  if d is None or not 0<d[2]<=INLINE_MAX:raise ValueError('pack range or unknown revision')
  values.append((ref,read_payload(p,d)))
 steps=[];group=[];buf=bytearray()
 def flush():
  if not group:return
  page=take(free);steps.append((page*PAGE,bytes(buf).ljust(PAGE,b'\0')))
  for ref,off in group:f['O:'+ref][1]={'page':page,'offset':off}
 for ref,b in values:
  if len(buf)+len(b)>PAGE:flush();group=[];buf=bytearray()
  group.append((ref,len(buf)));buf.extend(b)
 flush()
 return finish(r,f,free,steps)
def pack(p,expected,refs):return apply(p,plan_pack(p,expected,refs))

# Directory operations use the same single-writer COW transaction boundary.
def listdir(p,w,k=''):
 name(w)
 if k:path(k)
 f=roots(p)[0]['flat']
 if 'W:'+w not in f:raise KeyError(w)
 files,dirs=tree(f,w)
 if k and k not in dirs:raise KeyError(k)
 prefix=k+'/' if k else ''
 out={}
 for entries,kind in ((files,'file'),(dirs,'directory')):
  for x in entries:
   if x.startswith(prefix) and x!=k:
    rest=x[len(prefix):]
    if rest and '/' not in rest:out[rest]=kind
 return dict(sorted(out.items()))
def mkdir(p,expected,w,k):
 path(k);r,f,free=begin(p,expected);world(f,w)
 files,dirs=tree(f,w)
 if (parents(k)|{k})&files:raise ValueError('file/directory collision')
 for x in parents(k)|{k}:f['D:'+w+':'+x]=True
 apply(p,finish(r,f,free,[]))
def rmdir(p,expected,w,k):
 path(k);r,f,free=begin(p,expected);world(f,w);files,dirs=tree(f,w)
 if k not in dirs or any(x.startswith(k+'/') for x in files|dirs):raise ValueError('missing or nonempty directory')
 del f['D:'+w+':'+k];apply(p,finish(r,f,free,[]))
def plan_rename(p,expected,w,src,dst):
 path(src);path(dst);r,f,free=begin(p,expected);world(f,w);files,dirs=tree(f,w)
 if src not in files|dirs or dst in files|dirs or dst.startswith(src+'/') or parents(dst)&files:raise ValueError('invalid rename')
 moved={}
 for k,v in list(f.items()):
  if k.startswith(('B:'+w+':','D:'+w+':')):
   typ,_,x=k.split(':',2)
   if x==src or x.startswith(src+'/'):
    target=dst+x[len(src):];path(target);moved[typ+':'+w+':'+target]=v;del f[k]
 f.update(moved)
 return finish(r,f,free,[])
def rename(p,expected,w,src,dst):return apply(p,plan_rename(p,expected,w,src,dst))
