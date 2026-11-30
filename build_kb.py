"""Reproduces every problem on a fresh database copy, records the REAL output,
and writes KB articles (kb/KB-001.md ...) plus kb/index.json for the search tool."""
import json, os, sqlite3, tempfile
from problems import P
from seed import seed

def run(con, sql):
    try:
        cur = con.execute(sql)
        if sql.lstrip().upper().startswith("EXPLAIN"):
            return "OK: " + " | ".join(r[-1] for r in cur.fetchall())
        if cur.description:
            return f"OK: {cur.fetchall()[:3]}"
        con.commit()
        return f"OK: {cur.rowcount} row(s) affected"
    except sqlite3.Error as e:
        return f"ERROR: {e}"

def lock_demo(path):
    a = sqlite3.connect(path, isolation_level=None)
    a.execute("BEGIN IMMEDIATE"); a.execute("UPDATE orders SET status='x' WHERE id=1")
    b = sqlite3.connect(path, timeout=0.2)
    bad = run(b, "UPDATE orders SET status='y' WHERE id=2")
    a.execute("COMMIT")
    fix = run(b, "UPDATE orders SET status='y' WHERE id=2")
    a.close(); b.close()
    return bad, fix

TEMPLATE = """# {id}: {title}

**Symptom:** {symptom}

## Steps to reproduce
```sql
{bad}
```
Actual result: `{bad_out}`

## Root cause
{cause}

## Resolution
```sql
{fix}
```
Actual result: `{fix_out}`

## Prevention
{prevention}
"""

os.makedirs("kb", exist_ok=True)
index = []
for n, p in enumerate(P, 1):
    aid = f"KB-{n:03d}"
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "t.db"); seed(path)
        if p.get("kind") == "lock":
            bad_out, fix_out = lock_demo(path)
        else:
            con = sqlite3.connect(path); con.execute("PRAGMA foreign_keys=ON")
            bad_out = run(con, p["bad"])
            for s in p.get("fix_setup", []): con.execute(s); con.commit()
            fix_out = run(con, p["fix"]); con.close()
    assert bad_out != fix_out, f"{aid} did not reproduce a difference"
    art = dict(id=aid, bad_out=bad_out, fix_out=fix_out, **p)
    open(f"kb/{aid}.md", "w").write(TEMPLATE.format(**art))
    index.append({k: art[k] for k in ("id", "title", "symptom", "cause", "prevention", "keywords", "bad", "fix", "bad_out", "fix_out")})
    print(f"{aid} reproduced | before: {bad_out[:70]} | after: {fix_out[:70]}")
json.dump(index, open("kb/index.json", "w"), indent=1)
