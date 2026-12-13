# -*- coding: utf-8 -*-
import duckdb
for p in [r"data/mimic-code-build/mimiciv_concepts.duckdb"]:
    print("=== ", p)
    try:
        c = duckdb.connect(p, read_only=True)
        tabs = [r[0] for r in c.execute("select table_name from duckdb_tables() order by 1").fetchall()]
        views = [r[0] for r in c.execute("select view_name from duckdb_views() where not internal order by 1").fetchall()]
        print("  tables:", len(tabs), "| views:", len(views))
        print("  tables[:40]:", tabs[:40])
        inter = [t for t in tabs if any(k in t.lower() for k in ['sepsis','sofa','icustay','first_day','diagnos','patient'])]
        print("  相关:", inter[:30])
        c.close()
    except Exception as e:
        print("  ERR:", str(e)[:200])
