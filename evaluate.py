"""Build deterministic benchmark cases and evaluate without passing labels to the verifier."""
from datetime import date,timedelta
from pathlib import Path
import csv, hashlib, json
from collections import defaultdict
from engine import database, verify
from fetch import COMPANIES

HOLDOUT = {"MSFT","QCOM","COST","HD"}

def next_day(value, shift=1):
    return str(date.fromisoformat(value)+timedelta(days=shift))

def anchors(db,symbol):
    results=[]
    for year in range(2021,2025):
        for metric in ("cash","sales","profit"):
            records=[dict(r) for r in db.execute("""select * from facts where symbol=? and metric=?
                and fy=? and form='10-Q' order by filed, start""",(symbol,metric,year))]
            nine=[r for r in records if r["fp"]=="Q3" and 248 <= (date.fromisoformat(r["end"])-date.fromisoformat(r["start"])).days <= 290
                  and 0 <= (date.fromisoformat(r["filed"])-date.fromisoformat(r["end"])).days <= 90]
            for n in nine[:1]:
                six=[r for r in records if r["fp"]=="Q2" and r["start"]==n["start"] and r["filed"]<n["filed"]
                     and 155 <= (date.fromisoformat(r["end"])-date.fromisoformat(r["start"])).days <= 200]
                if not six: continue
                h=six[-1]
                # Reference from two original submissions; direct value independently agrees where available.
                amount=n["value"]-h["value"]
                qstart=next_day(h["end"])
                direct=[r for r in records if r["accn"]==n["accn"] and r["start"]==qstart and r["end"]==n["end"]]
                if direct and direct[0]["value"] != amount: continue
                results.append((dict(symbol=symbol,metric=metric,year=year,start=n["start"],mid=h["end"],
                    qstart=qstart,end=n["end"],asof=n["filed"],candidate=amount),amount,n["value"]))
    return results

def build(db):
    cases=[]
    for idx,symbol in enumerate(COMPANIES):
        available=anchors(db,symbol)
        if len(available)<4: raise ValueError(f"{symbol} only {len(available)} anchors")
        clean_count=4 if idx%3==0 else 3
        for j in range(10):
            c,amount,ytd=available[(j*5+idx)%len(available)]
            c=c.copy()
            label="原始核验"
            if clean_count<=j<clean_count+5:
                label=["累计值误作单季","单位缩放","符号颠倒","累计与单位复合","误取上半年"][j-clean_count]
                c["candidate"]=[ytd,amount*1000,-amount,ytd*1000,ytd-amount][j-clean_count]
            elif j>=clean_count+5:
                label="证据缺失" if j%2 else "提前查询"
                if j%2: c["hidden"]=["direct","six"]
                else: c["asof"]=next_day(c["asof"],-1)
                amount=None
            expected="insufficient" if amount is None else ("confirmed" if c["candidate"]==amount else "corrected")
            cases.append(dict(id=f"{symbol}-{j+1:02}",case=c,label=label,expected=expected,answer=amount,
                              split="holdout" if symbol in HOLDOUT else "development"))
    return cases

def main():
    db=database()
    cases=build(db)
    metrics=defaultdict(list)
    demos=[]
    for row in cases:
        c=row["case"]
        for policy in ["direct","fixed","adaptive"]:
            for budget in [1,2,3]:
                output=verify(db,c,policy,budget)
                matches=output["status"]==row["expected"] and output["value"]==row["answer"]
                metrics[row["split"],policy,budget].append((matches,len(output["trace"])))
        variants={}
        for name,changes in [("normal",{}),("earlier",{"asof":next_day(c["asof"],-1)}),
                             ("masked",{"hidden":["direct","six"]})]:
            variants[name]=verify(db,{**c,**changes})
        demos.append({**row,"variants":variants})
    Path("results").mkdir(exist_ok=True)
    Path("results/cases.json").write_text(json.dumps(demos,ensure_ascii=False))
    with open("results/metrics.csv","w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["split","policy","budget","n","correct","mean_reads"])
        for (split,policy,budget),values in sorted(metrics.items()):
            writer.writerow([split,policy,budget,len(values),sum(x[0] for x in values),round(sum(x[1] for x in values)/len(values),3)])
    manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path("data").glob("*.json"))}
    Path("results/sha256.json").write_text(json.dumps(manifest,indent=2))
if __name__=="__main__":main()
