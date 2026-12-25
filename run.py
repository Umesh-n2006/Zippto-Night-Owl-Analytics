import sqlite3, re, sys, pandas as pd
d = sys.argv[1] if len(sys.argv) > 1 else "data"
db = sqlite3.connect(":memory:")
for table, file in {"orders":"orders","stores":"stores","experiment":"experiment_assignment","rider_cost":"cost_rider_by_hour"}.items():
    pd.read_csv(f"{d}/{file}.csv", dtype=str).to_sql(table, db, index=False)
for block in re.split(r"^-- name: ", open("analysis.sql").read(), flags=re.M)[1:]:
    name, sql = block.split("\n", 1)
    if name == "clean":
        db.executescript(sql)
    else:
        print(f"\n## {name}\n{pd.read_sql(sql, db).to_string(index=False)}")
