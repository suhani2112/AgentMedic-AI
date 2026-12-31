from unittest import TestCase
import json
from field_eval import BASE, FIELD, report


class FieldReport(TestCase):
    def setUp(self):
        self.base=json.loads(BASE.read_text())
        self.rows=[json.loads(line) for line in FIELD.read_text().splitlines()]

    def test_horizons(self):
        r=report(self.base,self.rows)
        self.assertEqual(r["latency_samples"],len(self.rows)-5)
        self.assertEqual(r["risk_samples"],len(self.rows)-1)
        for row in self.rows:
            row["outcome"]="healthy"
        self.assertIsNone(report(self.base,self.rows)["risk"]["linear"]["auc"])
        self.rows[-1]["outcome"]="recovered"
        self.assertIsNotNone(report(self.base,self.rows)["risk"]["linear"]["auc"])

    def test_reject_leakage(self):
        with self.assertRaises(ValueError):
            report(self.base,self.rows[::-1])
        self.rows[-1]["prediction_ms"]+=1
        with self.assertRaises(ValueError):
            report(self.base,self.rows)
