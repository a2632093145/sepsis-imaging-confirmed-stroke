# -*- coding: utf-8 -*-
import duckdb
c = duckdb.connect(r"data/mimic-code-build/mimiciv_concepts.duckdb", read_only=True)
for t in ["mimiciv_derived.first_day_lab","mimiciv_derived.first_day_bg","mimiciv_derived.first_day_bg_art"]:
    cols = [r[0] for r in c.execute("describe " + t).fetchall()]
    print("===", t, len(cols))
    print("   ", cols)
    print()
c.close()
