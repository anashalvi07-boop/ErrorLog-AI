import unittest
import analytics
import pandas as pd


class AnalyticsTests(unittest.TestCase):
    def test_empty(self):
        data = analytics.frame([])
        self.assertEqual(analytics.metrics(data)["total"], 0)
        self.assertIsNone(analytics.resolution_hours(data))

    def test_metrics_and_duration(self):
        data = analytics.frame([
            dict(status="Resolved", severity=5, created_at="2025-01-01T00:00:00+00:00",
                 updated_at="2025-01-01T02:00:00+00:00", resolved_at="2025-01-01T02:00:00+00:00"),
            dict(status="Open", severity=2, created_at="2025-01-02T00:00:00+00:00",
                 updated_at="2025-01-02T00:00:00+00:00", resolved_at=None)])
        self.assertEqual(analytics.metrics(data)["rate"], 50)
        self.assertEqual(analytics.metrics(data)["high"], 1)
        self.assertEqual(analytics.resolution_hours(data), 2)
