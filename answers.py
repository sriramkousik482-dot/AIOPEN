"""Runs every query in sql/queries.sql and writes reports/answers.md + answers.csv.
Q10 and Q11 come from the cleaning log / raw file (counts of rows removed or tagged)."""
import duckdb, re, pandas as pd
sql = open("sql/queries.sql").read()
blocks = re.split(r"^-- name: (\S+)\n", sql, flags=re.M)[1:]
con = duckdb.connect()
out = []
for name, body in zip(blocks[::2], blocks[1::2]):
    if name == "setup":
        con.execute(body); continue
    df = con.execute(body).df()
    out.append((name, body.strip(), df)); print("\n##", name); print(df.to_string(index=False))
raw = pd.read_csv("data/raw/orders.csv")
q10 = int(raw.order_id.duplicated().sum()); q11 = int(raw.created_at.str.endswith("Z").sum())
print("\n## Q10 duplicate rows removed:", q10, "\n## Q11 raw UTC rows:", q11)
with open("reports/answers.md", "w") as f:
    for name, body, df in out:
        f.write(f"### {name}\n```sql\n{body}\n```\n{df.to_markdown(index=False)}\n\n")
    f.write(f"### Q10_duplicates_removed\n```python\nraw.order_id.duplicated().sum()  # after tz-normalisation every dup is a true copy\n```\n{q10}\n\n")
    f.write(f"### Q11_raw_utc_rows\n```python\nraw.created_at.str.endswith('Z').sum()  # == source_system='legacy_pos'\n```\n{q11}\n")
