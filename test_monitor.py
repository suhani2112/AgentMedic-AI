import tempfile
import unittest
from unittest.mock import Mock
from monitor import Monitor


class Monitoring(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.m = Monitor(tmp.name + "/runs.db")

    def test_adapt(self):
        read = Mock(side_effect=TimeoutError("private payload"))
        backup = Mock(return_value=42)
        with self.assertRaises(TimeoutError):
            self.m.read("stock", read, bool, fallback=backup)
        predictions = []
        self.assertEqual(self.m.read("stock", read, bool, fallback=backup,
                                     on_forecast=predictions.append), 42)
        self.assertIn("neural", predictions[0])
        self.assertEqual(read.call_count, 3)
        self.assertEqual(self.m.recent("stock")[0][3:], ("fallback","recovered"))
        self.assertNotIn("private", str(self.m.recent("stock")))

    def test_permission(self):
        backup = Mock()
        with self.assertRaises(PermissionError):
            self.m.read("stock", Mock(side_effect=PermissionError()), bool, fallback=backup)
        backup.assert_not_called()

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.m.read("stock", lambda: {}, bool, fallback=lambda: {})
        self.assertEqual(self.m.recent("stock")[0][-1], "escalated")
