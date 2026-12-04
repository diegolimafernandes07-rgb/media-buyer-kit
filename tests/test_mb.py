"""Run: python3 -m unittest discover -s tests   (stdlib only)"""
import io, json, os, sys, unittest
from contextlib import redirect_stdout

ROOT = os.path.join(os.path.dirname(__file__), "..", "plugins", "media-buyer")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import mb  # noqa: E402

SAMPLE = os.path.join(ROOT, "examples", "sample-export.csv")
PREV = os.path.join(ROOT, "examples", "sample-export-prev-week.csv")


def run(*args):
    buf = io.StringIO()
    with redirect_stdout(buf):
        mb.main(list(args))
    return buf.getvalue()


class TestMB(unittest.TestCase):
    def test_columns_mapped(self):
        _, mapping, _ = mb.load(SAMPLE)
        for k in ("campaign", "adset", "ad", "spend", "impressions", "clicks", "results", "value"):
            self.assertIn(k, mapping)

    def test_totals(self):
        rows, _, _ = mb.load(SAMPLE)
        t = mb.totals(mb.aggregate(rows, "ad"))
        self.assertAlmostEqual(t["spend"], 2491.45, places=2)
        self.assertEqual(t["results"], 94)
        self.assertAlmostEqual(t["cpa"], 26.50, places=2)

    def test_verdicts(self):
        out = json.loads(run("diagnose", SAMPLE, "--target-cpa", "30", "--json"))
        by = {(e["adset"], e["name"]): e for e in out["entities"]}
        self.assertEqual(by[("BROAD_ADVPLACE_PURCH", "VID_QUESTION_PAIN_V2")]["verdict"], "SCALE")
        self.assertEqual(by[("New Ad Set", "Ad 2")]["verdict"], "KILL")
        self.assertEqual(by[("BROAD_ADVPLACE_PURCH", "VID_DEMO_TEXTURE_V1")]["verdict"], "WAIT")
        self.assertIn("FATIGUE", by[("RET30-ATC_ADVPLACE_PURCH", "IMG_OFFER_DISCOUNT_V1")]["flags"])
        self.assertIn("POST_CLICK", by[("BROAD_ADVPLACE_PURCH", "UGC_UNBOXING_GIFT_V1")]["flags"])
        self.assertIn("WEAK_HOOK", by[("LAL1-PURCH_ADVPLACE_PURCH", "IMG_BEFOREAFTER_RESULT_V1")]["flags"])
        self.assertIn("EXPENSIVE_REACH", by[("New Ad Set", "Ad 3 final FINAL")]["flags"])

    def test_audit_score_range(self):
        out = json.loads(run("audit", SAMPLE, "--target-cpa", "30", "--json"))
        self.assertTrue(0 <= out["score"] <= 100)
        self.assertEqual(out["score"], 59)

    def test_names(self):
        out = json.loads(run("names", SAMPLE, "--json"))
        self.assertEqual(out["ad"]["non_compliant"], ["Ad 1 - copy", "Ad 2", "Ad 3 final FINAL"])
        self.assertEqual(out["campaign"]["non_compliant"], ["Summer promo - copy"])

    def test_report_wow(self):
        out = run("report", SAMPLE, "--prev", PREV, "--client", "Demo", "--target-cpa", "30")
        self.assertIn("| Spend | $2,491.45 | $2,142.64 | +16% |", out)

    def test_number_parsing(self):
        self.assertEqual(mb.to_num("$1,234.50"), 1234.5)
        self.assertEqual(mb.to_num("—"), 0.0)
        self.assertEqual(mb.norm_header("Amount spent (EUR)"), "amount spent")
        self.assertEqual(mb.norm_header("CTR (link click-through rate)"), "ctr (link click-through rate)")


if __name__ == "__main__":
    unittest.main()
