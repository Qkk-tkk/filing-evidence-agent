"""Period-aware filing verifier. Monetary values are integer USD."""
import json
import sqlite3
from pathlib import Path
from fetch import COMPANIES

def database():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("""create table facts(symbol text, metric text, start text, end text,
               filed text, accn text, value integer, form text, fp text, fy integer)""")
    for path in sorted(Path("data").glob("*.json")):
        symbol, metric = path.stem.split("-")
        records = json.loads(path.read_text())["units"].get("USD", [])
        db.executemany("insert into facts values(?,?,?,?,?,?,?,?,?,?)", [
            (symbol,metric,r["start"],r["end"],r["filed"],r["accn"],r["val"],r["form"],r["fp"],r["fy"])
            for r in records if r.get("start") and r.get("form") in {"10-Q","10-K","10-Q/A","10-K/A"}])
    db.execute("create index lookup on facts(symbol,metric,end,filed)")
    return db

def lookup(db, case, tool):
    bounds = {"direct":(case["qstart"],case["end"]),
              "nine":(case["start"],case["end"]), "six":(case["start"],case["mid"])}
    start,end = bounds[tool]
    if tool in case.get("hidden",[]):
        return None
    rows = db.execute("""select * from facts where symbol=? and metric=? and start=? and end=?
                     and filed<=? order by filed desc, accn desc""",
                     (case["symbol"],case["metric"],start,end,case["asof"])).fetchall()
    if not rows:
        return None
    # Conflicting amounts with indistinguishable disclosure dates require manual review.
    newest = [r for r in rows if r["filed"] == rows[0]["filed"]]
    if len({r["value"] for r in newest}) != 1:
        return None
    fact = dict(newest[0])
    accession = fact["accn"]
    fact["url"] = f"https://www.sec.gov/Archives/edgar/data/{COMPANIES[case['symbol']]}/{accession.replace('-','')}/{accession}-index.htm"
    return fact

def verify(db, case, policy="adaptive", budget=3):
    """Each read consumes one unit. Stop when one sufficient evidence path exists."""
    trace, found = [], {}
    # Cash-flow statements commonly report year-to-date amounts. Inspect that path first.
    order = ["direct","nine","six"]
    if policy == "adaptive" and case["metric"] == "cash":
        order = ["nine","six","direct"]
    if policy == "direct":
        order = ["direct"]
    remaining = list(order)
    while remaining and len(trace) < budget:
        if policy == "adaptive":
            # A failed component rules out the subtraction path. Spend the
            # remaining budget on the independent direct disclosure instead.
            failed = {step["tool"] for step in trace if step["fact"] is None}
            if failed & {"nine","six"}:
                remaining = [name for name in remaining if name == "direct"]
            if not remaining:
                break
            if budget - len(trace) == 1 and not found and "direct" in remaining:
                remaining.remove("direct")
                remaining.insert(0,"direct")
        tool = remaining.pop(0)
        fact = lookup(db, case, tool)
        trace.append({"tool":tool,"fact":fact})
        if fact:
            found[tool] = fact["value"]
        if "direct" in found:
            amount = found["direct"]
        elif "nine" in found and "six" in found:
            amount = found["nine"] - found["six"]
        else:
            continue
        return {"value":amount,"status":"confirmed" if amount == case["candidate"] else "corrected",
                "trace":trace}
    return {"value":None,"status":"insufficient","trace":trace}
