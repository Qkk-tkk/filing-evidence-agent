import hashlib,json,unittest
from pathlib import Path
from engine import database,verify
from evaluate import build,HOLDOUT

class FilingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=database()
        cls.cases=build(cls.db)
    def test_snapshot_integrity(self):
        for name,digest in json.loads(Path("results/sha256.json").read_text()).items():
            self.assertEqual(hashlib.sha256((Path("data")/name).read_bytes()).hexdigest(),digest)
    def test_apple_reference(self):
        case=self.cases[0]["case"]
        self.assertEqual((case["symbol"],case["qstart"],case["end"]),("AAPL","2021-03-28","2021-06-26"))
        out=verify(self.db,case)
        self.assertEqual(out["value"],21_094_000_000)
        self.assertEqual(len(out["trace"]),2)
        self.assertEqual(verify(self.db,{**case,"asof":"2021-07-01"})["value"],None)
        self.assertEqual(verify(self.db,{**case,"hidden":["six","direct"]})["value"],None)
    def test_causal_evidence(self):
        for row in self.cases:
            c=row["case"]
            for budget in [1,2,3]:
                out=verify(self.db,c,budget=budget)
                self.assertLessEqual(len(out["trace"]),budget)
                for s in out["trace"]:
                    if s["fact"]:
                        self.assertLessEqual(s["fact"]["filed"],c["asof"])
                        self.assertEqual(s["fact"]["symbol"],c["symbol"])
    def test_split_and_labels(self):
        self.assertEqual(len({r["id"] for r in self.cases}),120)
        self.assertEqual(sum(r["split"]=="holdout" for r in self.cases),40)
        for r in self.cases:
            self.assertEqual(r["case"]["symbol"] in HOLDOUT,r["split"]=="holdout")
            out=verify(self.db,r["case"])
            self.assertEqual((out["status"],out["value"]),(r["expected"],r["answer"]))
if __name__=="__main__":unittest.main()
