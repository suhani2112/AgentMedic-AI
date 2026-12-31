from unittest import TestCase
from latency import evaluate


class TemporalBenchmark(TestCase):
    def test_future_read_cannot_change_its_forecast(self):
        rows=[dict(recorded_at=str(i+100),outcome='healthy',latency_ms=50+i%9) for i in range(80)]
        original=evaluate(rows)
        rows[-1]["latency_ms"]=5000
        changed=evaluate(rows)
        self.assertEqual(original["forecast"],changed["forecast"])
        self.assertNotEqual(original["mae"],changed["mae"])
        self.assertEqual(original["fit"]+original["test"],75)
        self.assertEqual(original["incidents"],0)
        with self.assertRaises(ValueError):
            evaluate(rows[::-1])
        with self.assertRaises(ValueError):
            evaluate(rows[:30])
