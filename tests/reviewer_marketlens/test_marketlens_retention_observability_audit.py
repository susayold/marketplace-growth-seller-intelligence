"""Synthetic, offline tests for the standalone retention reviewer."""
import csv
from hashlib import sha256
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from tools.marketlens_review.marketlens_retention_observability_audit import (
    FILES, REQUIRED, audit, month, ym,
)


AUDIT_SCRIPT = (
    pathlib.Path(__file__).resolve().parents[2]
    / "tools" / "marketlens_review" / "marketlens_retention_observability_audit.py"
)


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.rows = {"periods": [], "cohorts": [], "display": [], "obs": [], "monthly": []}
        for month_, orders, days, edge in [
            ("2017-12", 2, 1, True),
            ("2018-01", 100, 23, False),
            ("2018-03", 100, 19, False),
            ("2018-04", 1, 1, False),
            ("2018-05", 100, 29, False),
            ("2018-06", 2, 1, True),
        ]:
            volume, coverage = orders >= 5, not edge and days >= 1
            complete = not edge and volume and coverage
            self.rows["periods"].append({
                "month": month_, "raw_orders": orders, "active_days": days, "is_edge_month": edge,
                "volume_flag": volume, "coverage_flag": coverage, "is_executive_complete": complete,
                "reason": "complete interior month" if complete else ("edge month" if edge else "below volume threshold"),
                "volume_threshold": 5,
            })
            self.rows["monthly"].append({"purchase_month": month_, "orders": orders})
        self.rows["obs"] = [{"cohort_month": "2018-01", "cohort_sellers": 4,
                             "eligible_m1": 4, "eligible_m3": 4, "eligible_m6": 0}]
        for age, retained in enumerate((4, 0, 0, 1, 2, None, None)):
            self.rows["cohorts"].append({
                "cohort_month": "2018-01", "age_month": age,
                "eligible_flag": int(retained is not None), "cohort_sellers": 4,
                "retained_sellers": retained, "retention_rate": None if retained is None else retained / 4,
            })
        self.rows["display"] = [{"Cohort": "2018-01", "R0": 1, "R1": 0, "R2": 0, "R3": .25}]
        self.write()

    def write(self):
        for key, rel in FILES.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=REQUIRED[key].split())
                writer.writeheader()
                writer.writerows(self.rows[key])

    def test_positive_partial_blank_missing_not_zero_and_confirmed_zero_preserved(self):
        out = audit(self.root)
        self.assertEqual(out["latest_complete_month"], "2018-05")
        self.assertEqual(out["missing_calendar_months"], ["2018-02"])
        missing, partial = out["blank_candidates"]
        self.assertEqual((missing["target_month"], missing["target_status"], missing["reviewer_candidate"]),
                         ("2018-02", "NO_CALENDAR_ROW", "BLANK"))
        self.assertEqual((partial["target_month"], partial["target_status"],
                          partial["published_rate"], partial["reviewer_candidate"]),
                         ("2018-04", "FLAGGED_INCOMPLETE", "0.25", "BLANK"))
        zero, = out["complete_target_zeros"]
        self.assertEqual((zero["target_month"], zero["retained_sellers"], zero["cohort_sellers"],
                          zero["reviewer_candidate"]),
                         ("2018-03", 0, 4, "KEEP_OBSERVED_ZERO"))

    def test_flag_must_follow_the_published_completeness_rule(self):
        partial = next(row for row in self.rows["periods"] if row["month"] == "2018-04")
        partial["is_executive_complete"] = True
        self.write()
        with self.assertRaisesRegex(ValueError, "official flags disagree"):
            audit(self.root)

    def test_same_numerator_denominator_and_pivot_are_reconciled(self):
        target = self.rows["cohorts"][3]
        target["cohort_sellers"] = 5
        self.write()
        with self.assertRaisesRegex(ValueError, "changed cohort denominator"):
            audit(self.root)
        target["cohort_sellers"] = 4
        target["retained_sellers"] = 2
        self.write()
        with self.assertRaisesRegex(ValueError, "same numerator and denominator"):
            audit(self.root)
        target["retained_sellers"] = 1
        self.rows["display"][0]["R3"] = 0
        self.write()
        with self.assertRaisesRegex(ValueError, "pivot disagrees"):
            audit(self.root)

    def test_no_r1_observability_population_mix(self):
        self.rows["obs"][0]["eligible_m1"] = 3
        self.write()
        with self.assertRaisesRegex(ValueError, "old observability denominator disagrees"):
            audit(self.root)

    def test_cli_is_read_only_and_uses_calendar_year_arithmetic(self):
        self.assertEqual(ym(month("2017-12") + 1), "2018-01")
        snapshot = lambda: {
            str(p): (sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            for p in self.root.rglob("*.csv")
        }
        before = snapshot()
        p = subprocess.run(
            [sys.executable, "-B", str(AUDIT_SCRIPT), "--reports-root", str(self.root)],
            check=True, capture_output=True, text=True,
        )
        self.assertEqual(len(json.loads(p.stdout)["blank_candidates"]), 2)
        self.assertEqual(before, snapshot())


if __name__ == "__main__":
    unittest.main()

