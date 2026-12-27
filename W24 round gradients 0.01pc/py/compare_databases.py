"""Every table of two SewerGEMS databases, value by value: which columns differ and in how many rows (R3 against R4: only the material may).
   python compare_databases.py <old .sqlite> <new .sqlite>"""
import sqlite3, sys, os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

def con(p): return sqlite3.connect('file:' + os.path.abspath(p).replace('\\', '/').replace('#', '%23') + '?mode=ro&immutable=1', uri=True)

def one(a):
    old, new, t = a; A, B = con(old), con(new); ia = A.execute(f'pragma table_info("{t}")').fetchall(); ib = B.execute(f'pragma table_info("{t}")').fetchall()
    if [x[1] for x in ia] != [x[1] for x in ib]: return t, 'columns differ', {}, 0
    cols = [x[1] for x in ia]; key = [x[1] for x in sorted((x for x in ia if x[5]), key=lambda x: x[5])]; q = f'select * from "{t}"' + (' order by ' + ','.join(f'"{k}"' for k in key) if key else ' order by rowid')
    c, ex, n = Counter(), {}, 0; ka = [cols.index(k) for k in key]; a, b = A.execute(q), B.execute(q)
    while True:
        x, y = a.fetchone(), b.fetchone()
        if x is None and y is None: break
        n += 1
        if x == y: continue
        if x is None or y is None or [x[k] for k in ka] != [y[k] for k in ka]: return t, f'rows do not line up at row {n}', dict(c), n
        for i, (u, v) in enumerate(zip(x, y)):
            if u != v: c[cols[i], str(u)[:40] if isinstance(u, str) else 'value', str(v)[:40] if isinstance(v, str) else 'value'] += 1
    return t, '', dict(c), n

if __name__ == '__main__':
    old, new = sys.argv[1:3]; T = [r[0] for r in con(old).execute("select name from sqlite_master where type='table'")]; U = [r[0] for r in con(new).execute("select name from sqlite_master where type='table'")]
    print('tables', len(T), len(U), 'only in one:', sorted(set(T) ^ set(U))); rows = 0
    with ProcessPoolExecutor(6) as ex:
        for t, why, d, n in ex.map(one, [(old, new, t) for t in T if t in U], chunksize=4):
            rows += n
            if why: print(t, '|', why)
            for k, v in sorted(d.items(), key=lambda z: -z[1])[:8]: print(f'{t}.{k[0]}: {k[1]!r} -> {k[2]!r} in {v} rows')
    print('rows compared', rows)
