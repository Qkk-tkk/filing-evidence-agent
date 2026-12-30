import csv,json
from pathlib import Path
metrics=list(csv.DictReader(Path("results/metrics.csv").open()))
names={"fixed":"固定顺序","adaptive":"主动取证","direct":"仅查单季"}
body=""
for budget in ("2","3"):
    for r in metrics:
        if r["budget"]==budget and r["split"]=="holdout":
            body+=f"<tr><td>{names[r['policy']]} · 上限 {budget} 次</td><td>{r['correct']} / {r['n']}</td><td>{r['mean_reads']}</td></tr>"
data=Path("results/cases.json").read_text().replace("</","<\\/")
page=Path("demo.html").read_text().replace("每题最多两次取证","每题最多两次或三次取证")
Path("filing-agent.html").write_text(page.replace("METRICS",body).replace("const rows=DATA","const rows="+data))
