"""Compare captured SFS views with an ordinary relational query."""
from hashlib import sha256
from itertools import product
import json
import sqlite3
from sfs.model import Artifact, Binding, Bridge, Consumer
from sfs.snapshot import Snapshot


def subsets(items):
    return [frozenset(x for x, present in zip(items, flags) if present)
            for flags in product((False, True), repeat=len(items))]


def study():
    domains = ('A', 'B', 'C')
    catalog = tuple(Artifact(str(i), sha256(str(i).encode()).hexdigest(), tags)
                    for i, tags in enumerate((frozenset({'e'}),
                                              frozenset({'c'}),
                                              frozenset({'e', 'c'}))))
    members = tuple(Binding(domain, item.ref, item.ref)
                    for domain, item in zip(domains, catalog)) + (Binding('B', 'alias', '0'),)
    scopes = subsets(tuple(item.ref for item in catalog))
    cases = 0
    with sqlite3.connect(':memory:') as db:
        db.executescript('''
        CREATE TABLE artifact(ref TEXT PRIMARY KEY, digest TEXT);
        CREATE TABLE tag(ref TEXT, value TEXT);
        CREATE TABLE member(domain TEXT, path TEXT, ref TEXT);
        CREATE TABLE eligible(ref TEXT);
        CREATE TABLE need(value TEXT);
        CREATE TABLE source(domain TEXT);
        ''')
        db.executemany('INSERT INTO artifact VALUES (?,?)', [(a.ref, a.digest) for a in catalog])
        db.executemany('INSERT INTO tag VALUES (?,?)', [(a.ref, t) for a in catalog for t in a.tags])
        db.executemany('INSERT INTO member VALUES (?,?,?)', [(m.domain, m.path, m.ref) for m in members])
        for domain in domains:
            others = tuple(d for d in domains if d != domain)
            for incoming, scope, required in product(subsets(others), scopes, subsets(('e', 'c'))):
                bridges = tuple(Bridge(s, domain) for s in sorted(incoming))
                captured = Snapshot.capture(catalog, members, bridges, Consumer(domain, required), scope)
                db.executescript('DELETE FROM eligible; DELETE FROM need; DELETE FROM source;')
                db.executemany('INSERT INTO eligible VALUES (?)', [(r,) for r in sorted(scope)])
                db.executemany('INSERT INTO need VALUES (?)', [(t,) for t in sorted(required)])
                db.executemany('INSERT INTO source VALUES (?)', [(s,) for s in sorted(incoming | {domain})])
                expected = tuple(db.execute('''
                SELECT m.domain || '/' || m.path, m.ref, a.digest
                FROM member m JOIN artifact a ON a.ref = m.ref
                JOIN eligible e ON e.ref = m.ref
                JOIN source s ON s.domain = m.domain
                WHERE NOT EXISTS (SELECT 1 FROM need n WHERE NOT EXISTS
                    (SELECT 1 FROM tag t WHERE t.ref = m.ref AND t.value = n.value))
                ORDER BY 1
                '''))
                assert captured.entries == expected
                cases += 1
    pairs = list(product(scopes, repeat=2))
    return {'selection_cases': cases, 'selection_equal': cases,
            'joint_scope_pairs': len(pairs),
            'union_differs_from_intersection': sum((a | b) != (a & b) for a, b in pairs),
            'disjoint_scope_pairs': sum(not (a & b) for a, b in pairs),
            'excess_union_memberships': sum(len(a | b) - len(a & b) for a, b in pairs)}


if __name__ == '__main__':
    print(json.dumps(study(), sort_keys=True))
