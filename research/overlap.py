"""Finite counterexample: pairwise-compatible local choices can fail globally."""
from itertools import product
import json
import sqlite3


def study():
    records = []
    for ab, bc, ca in product((0, 1), repeat=3):
        relations = [set((x, y) for x, y in product((0, 1), repeat=2) if x ^ y == bit)
                     for bit in (ab, bc, ca)]
        # Every shared variable has both values in every neighboring relation.
        assert all({x for x, _ in r} == {y for _, y in r} == {0, 1} for r in relations)
        witnesses = [(a, b, c) for a, b, c in product((0, 1), repeat=3)
                     if (a, b) in relations[0] and (b, c) in relations[1] and (c, a) in relations[2]]
        with sqlite3.connect(':memory:') as db:
            for table, columns, rows in zip(('ab', 'bc', 'ca'), ('a,b', 'b,c', 'c,a'), relations):
                db.execute(f'CREATE TABLE {table} ({columns})')
                db.executemany(f'INSERT INTO {table} VALUES (?,?)', sorted(rows))
            joined = db.execute('SELECT a,b,c FROM ab NATURAL JOIN bc NATURAL JOIN ca ORDER BY a,b,c').fetchall()
        assert witnesses == joined
        assert bool(witnesses) == (ab ^ bc ^ ca == 0)
        records.append({'constraints': [ab, bc, ca], 'witnesses': witnesses})
    return {'cases': len(records), 'pairwise_compatible': len(records),
            'globally_feasible': sum(bool(r['witnesses']) for r in records), 'records': records}


if __name__ == '__main__':
    print(json.dumps(study(), sort_keys=True))
