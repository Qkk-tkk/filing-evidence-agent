"""Replay held-out cases and independently validate the returned evidence chain."""
from collections import Counter
import csv
import json
from pathlib import Path
from engine import database, verify

def audit(case, output, budget):
    trace = output["trace"]
    assert len(trace) <= budget
    evidence = {}
    for step in trace:
        fact = step["fact"]
        if fact is None:
            continue
        tool = step["tool"]
        bounds = {"direct":("qstart","end"),"six":("start","mid"),"nine":("start","end")}
        start,end = bounds[tool]
        assert (fact["start"],fact["end"]) == (case[start],case[end])
        assert fact["symbol"] == case["symbol"] and fact["metric"] == case["metric"]
        assert fact["filed"] <= case["asof"] and fact["accn"] in fact["url"]
        evidence[tool] = fact["value"]
    reconstructed = evidence.get("direct")
    if reconstructed is None and {"nine","six"} <= evidence.keys():
        reconstructed = evidence["nine"] - evidence["six"]
    assert reconstructed == output["value"]
    status = "insufficient" if reconstructed is None else ("confirmed" if reconstructed == case["candidate"] else "corrected")
    assert status == output["status"]

def main():
    db = database()
    counts = Counter()
    for row in json.loads(Path("results/cases.json").read_text()):
        if row["split"] != "holdout":
            continue
        for policy in ("fixed","adaptive"):
            for budget in (1,2,3):
                output = verify(db,row["case"],policy,budget)
                audit(row["case"],output,budget)
                counts[policy,budget,row["expected"],output["status"]] += 1
    with open("results/evidence_audit.csv","w",newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["policy","budget","expected","returned","count"])
        writer.writerows([*k,v] for k,v in sorted(counts.items()))
if __name__ == "__main__":
    main()
