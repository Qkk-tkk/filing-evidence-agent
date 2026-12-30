"""Cache official SEC concept records without embedding personal contact information."""
from pathlib import Path
import json, os, subprocess, time

COMPANIES = {"AAPL":320193,"MSFT":789019,"ORCL":1341439,"ADBE":796343,
             "INTC":50863,"AMD":2488,"QCOM":804328,"TXN":97476,
             "WMT":104169,"COST":909832,"TGT":27419,"HD":354950}
TAGS = {"cash":"NetCashProvidedByUsedInOperatingActivities","profit":"OperatingIncomeLoss",
        "sales":"RevenueFromContractWithCustomerExcludingAssessedTax"}

def fetch():
    agent = os.environ["SEC_USER_AGENT"]
    for symbol, cik in COMPANIES.items():
        for metric, tag in TAGS.items():
            path = Path(f"data/{symbol}-{metric}.json")
            if path.exists():
                continue
            url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010}/us-gaap/{tag}.json"
            response = subprocess.run(["curl","-fsSL","--retry","2","--max-time","30","-A",agent,url],capture_output=True)
            if response.returncode:
                print(symbol,metric,"unavailable",flush=True)
                continue
            payload = json.loads(response.stdout)
            assert int(payload["cik"]) == cik and payload["tag"] == tag
            path.write_bytes(response.stdout)
            time.sleep(.25)
if __name__ == "__main__":
    fetch()
