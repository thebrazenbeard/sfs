from dataclasses import dataclass
from hashlib import sha256

@dataclass(frozen=True)
class Artifact:
    ref: str
    digest: str
    tags: frozenset[str]

@dataclass(frozen=True)
class Binding:
    domain: str
    path: str
    ref: str

@dataclass(frozen=True)
class Bridge:
    source: str
    target: str

@dataclass(frozen=True)
class Consumer:
    domain: str
    required: frozenset[str]


def _index(catalog):
    index = {}
    for item in catalog:
        if item.ref in index and index[item.ref] != item:
            raise ValueError('conflicting artifact descriptor')
        index[item.ref] = item
    return index


def _parts(path):
    parts = path.split('/')
    if any(p in ('', '.', '..') or '\\' in p or ':' in p or '\x00' in p for p in parts):
        raise ValueError('invalid logical path')
    return parts


def project(catalog, members, bridges, consumer, scope):
    """Return a frozen, read-only logical path-to-version map."""
    index = _index(catalog)
    sources = {consumer.domain} | {b.source for b in bridges if b.target == consumer.domain}
    result = {}
    for member in members:
        if member.domain not in sources or member.ref not in scope:
            continue
        item = index[member.ref]
        if not consumer.required <= item.tags:
            continue
        if len(_parts(member.domain)) != 1:
            raise ValueError('domain must be one logical component')
        _parts(member.path)
        path = member.domain + '/' + member.path
        if path in result and result[path] != item.ref:
            raise ValueError('visible path collision')
        result[path] = item.ref
    for path in result:
        parts = path.split('/')
        if any('/'.join(parts[:i]) in result for i in range(1, len(parts))):
            raise ValueError('file/directory collision')
    return tuple(sorted(result.items()))


def read(catalog, view, path, scope, copies):
    """Read exact bytes from a supplied current realization, without modifying it."""
    ref = dict(view)[path]
    if ref not in scope:
        raise PermissionError('reference not permitted')
    item = _index(catalog)[ref]
    available = copies.get(ref, ())
    for _, payload in available:
        if type(payload) is bytes and sha256(payload).hexdigest() == item.digest:
            return payload
    if available:
        raise ValueError('no verified copy')
    raise LookupError('no available copy')
