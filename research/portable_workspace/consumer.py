"""Bounded trusted-caller consumer preparation, not ACLs or inference."""
import argparse, configparser, decimal, json, re, sys
from pathlib import Path
from workspace import Workspace, ImageStore, digest
import hierarchy as h

import utils.transport
import utils.session
RESERVED={'con','prn','aux','nul'}|{f'{p}{n}' for p in ('com','lpt') for n in range(10)}

def prepare(workspace, world, allowed, manifest, destination, *, expected_head=None):
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=64:raise ValueError('manifest size/type')
    dest=Path(destination)
    if dest.exists() or dest.is_symlink():raise ValueError('destination exists')
    seen=set()
    for role,req in manifest.items():
        h.name(role)
        if role.lower() in RESERVED or role.lower() in seen:raise ValueError('unsafe output role')
        seen.add(role.lower())
        if not isinstance(req,dict) or not {'entity','key','unit'}<=req.keys() or req.keys()-{'entity','key','unit','path','revision'}:raise ValueError('invalid requirement')
        h.name(req['entity']);h.name(req['key'])
        if not isinstance(req['unit'],str) or not 1<=len(req['unit'])<=64:raise ValueError('invalid unit')
        if 'path' in req:h.path(req['path'])
        if 'revision' in req and not (isinstance(req['revision'],str) and re.fullmatch('[0-9a-f]{32}',req['revision'])):raise ValueError('invalid revision')
    token,catalog=workspace.store.load()
    if expected_head is not None and token!=expected_head:raise ValueError('head mismatch')
    rows=workspace._view(catalog,world,allowed);selected={}
    for role,req in sorted(manifest.items()):
        matches=[(p,row) for p,row in rows.items() if row['entity']==req['entity'] and ('path' not in req or p==req['path'])]
        if not matches:raise ValueError('unavailable dependency: '+role)
        if len(matches)!=1:raise ValueError('ambiguous dependency: '+role)
        p,row=matches[0]
        if 'revision' in req and req['revision']!=row['revision']:raise ValueError('revision mismatch: '+role)
        selected[role]={'path':p,**row}
    contents={};total=0
    for role,row in selected.items():
        b=workspace.store.read(row['revision'])
        if digest(b)!=row['sha256']:raise ValueError('revision integrity: '+role)
        total+=len(b)
        if total>h.SIZE:raise ValueError('consumer payload limit')
        req=manifest[role];cfg=configparser.ConfigParser(interpolation=None)
        try:
            cfg.read_string(b.decode('ascii'))
            if cfg.defaults() or cfg.sections()!=['job']:raise ValueError('invalid section')
            value=cfg['job'][req['key']];unit=cfg['job']['unit']
        except (ValueError,UnicodeError,KeyError,configparser.Error) as exc:
            raise ValueError('invalid payload: '+role) from exc
        if unit!=req['unit']:raise ValueError('unit mismatch: '+role)
        if not re.fullmatch(r'[0-9]{1,18}(?:\.[0-9]{1,9})?',value) or decimal.Decimal(value)<=0:raise ValueError('invalid number: '+role)
        contents[role]=b
    # Optimistic check, not a lock or authentication.
    if workspace.store.load()[0]!=token:raise ValueError('head changed during preparation')
    volume=workspace.store.volume();dest.mkdir(exist_ok=False)
    for role,b in contents.items():
        with (dest/role).open('xb') as f:f.write(b)
    return {'world':world,'volume':volume,'head':token,'roles':selected,'status':'prepared_not_executed'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('image',type=Path);p.add_argument('world');p.add_argument('manifest',type=Path);p.add_argument('destination',type=Path);p.add_argument('--allow',nargs='+',required=True);p.add_argument('--expected-head');a=p.parse_args()
    try:
        if not a.image.is_file():raise ValueError('existing image required')
        with a.manifest.open('rb') as f:raw=f.read(65537)
        if len(raw)>65536:raise ValueError('manifest limit')
        def pairs(xs):
            out={}
            for k,v in xs:
                if k in out:raise ValueError('duplicate manifest key')
                out[k]=v
            return out
        print(json.dumps(prepare(Workspace(ImageStore(a.image)),a.world,set(a.allow),json.loads(raw,object_pairs_hook=pairs),a.destination,expected_head=a.expected_head),sort_keys=True))
    except (OSError,ValueError,KeyError) as exc:
        print('consumer:',exc,file=sys.stderr);sys.exit(2)
