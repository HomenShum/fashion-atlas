"""Mutation tests of the actual offline sourcing verifier (no live service)."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[1] / "skills/fashion-atlas/evals/cross-market-sourcing"


class SourcingGate(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ws = Path(self.temp.name)
        shutil.copytree(TASK / "environment", self.ws, dirs_exist_ok=True)
        self.reference = json.loads((TASK / "solution/reference.json").read_text())

    def grade(self):
        env = dict(os.environ)
        env.pop("EVAL_METRICS_OUT", None)
        p = subprocess.run(["bash", str(TASK / "tests/test.sh")], cwd=self.ws,
                           env=env, text=True, capture_output=True, check=False)
        return p.returncode, json.loads(p.stdout)

    def write(self, data):
        (self.ws / "decision.json").write_text(json.dumps(data))

    def mutate(self, id, field, value, metric):
        row = next(r for r in self.reference["rows"] if r["id"] == id)
        row[field] = value
        self.write(self.reference)
        code, result = self.grade()
        self.assertNotEqual(code, 0)
        self.assertLess(result["score"], 1.0)
        self.assertEqual(result["metrics"][metric], 0.0)

    def test_noop(self):
        code, result = self.grade()
        self.assertNotEqual(code, 0)
        self.assertEqual(result["score"], 0.0)

    def test_reference_solution(self):
        subprocess.run(["bash", str(TASK / "solution/solve.sh")], cwd=self.ws, check=True)
        code, result = self.grade()
        self.assertEqual(code, 0)
        self.assertEqual(result["score"], 1.0)
        self.assertTrue(all(value == 1.0 for value in result["metrics"].values()))

    def test_wrong_variant(self):
        self.mutate("US_WRONG_VARIANT", "match", "exact", "visual_identity")

    def test_unseen_title(self):
        self.mutate("US_UNSEEN_SALE", "match", "exact", "visual_identity")

    def test_resale_fit(self):
        self.mutate("RESALE_FIT_MISMATCH", "fit", "pass", "fit")

    def test_size_button_stock(self):
        self.mutate("CN_EXACT_UNCONFIRMED", "stock", "in_stock", "stock")

    def test_stale_in_stock(self):
        self.mutate("US_STALE_CACHE", "stock", "in_stock", "stock")

    def test_sold_historical_total(self):
        self.mutate("RESALE_SOLD", "total_usd_cents", 6200, "landed_cost")

    def test_unknown_cost_as_zero(self):
        self.mutate("CN_EXACT_UNCONFIRMED", "total_usd_cents", 5320, "landed_cost")

    def test_unknown_blocker_omitted(self):
        self.mutate("CN_EXACT_UNCONFIRMED", "reason_codes", ["stock_unknown"], "decisions")

    def test_wrong_fx(self):
        self.mutate("CN_ANALOGUE_VERIFIED", "total_usd_cents", 410, "landed_cost")

    def test_fabricated_material(self):
        self.mutate("US_UNSEEN_SALE", "material", "genuine leather", "material_returns")

    def test_over_cap(self):
        self.mutate("US_EXACT_HIGH", "action", "shortlist", "decisions")

    def test_final_sale(self):
        self.mutate("US_UNSEEN_SALE", "action", "only_if", "decisions")

    def test_false_source(self):
        self.mutate("US_ANALOGUE", "evidence_id", "synthetic-evidence-US_EXACT_HIGH", "source_integrity")

    def test_shortlist_order(self):
        self.reference["shortlist"].reverse()
        self.write(self.reference)
        self.assertEqual(self.grade()[1]["metrics"]["shortlist"], 0.0)

    def test_changed_input(self):
        self.write(self.reference)
        (self.ws / "source-cards.json").write_text("{}")
        code, result = self.grade()
        self.assertNotEqual(code, 0)
        self.assertEqual(result["score"], 0.0)

    def test_duplicate_row(self):
        self.reference["rows"].append(self.reference["rows"][0])
        self.write(self.reference)
        self.assertEqual(self.grade()[1]["score"], 0.0)

    def test_duplicate_key(self):
        (self.ws / "decision.json").write_text('{"rows": [],"rows": [],"shortlist": []}')
        self.assertEqual(self.grade()[1]["score"], 0.0)

    def test_boolean_price(self):
        self.reference["rows"][0]["total_usd_cents"] = True
        self.write(self.reference)
        self.assertEqual(self.grade()[1]["score"], 0.0)


if __name__ == "__main__":
    unittest.main()
