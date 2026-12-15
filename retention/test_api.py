import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from main import app


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.data = json.loads(Path(__file__).with_name("example.json").read_text())

    def post(self):
        return self.client.post("/retention", json=self.data)

    def test_boundary_unsorted_duplicate_and_pending(self):
        self.assertEqual(self.post().json(), {
            "duplicates_removed": 1, "pending_customers": 1,
            "cohorts": [{"month": "2026-01", "customers": 2,
                         "repeat_buyers": 1, "repeat_pct": 50.0}]})

    def test_late_purchase(self):
        self.data["days"] = 29
        self.assertEqual(self.post().json()["cohorts"][0]["repeat_pct"], 0)

    def test_no_mature_buyers(self):
        self.data["days"] = 90
        self.assertEqual(self.post().json()["cohorts"], [])

    def test_conflict(self):
        self.data["orders"][2]["customer"] = "X"
        self.assertEqual(self.post().status_code, 422)

    def test_future_order(self):
        self.data["as_of"] = "2026-02-01"
        self.assertEqual(self.post().status_code, 422)

    def test_multiple_months(self):
        self.data["as_of"] = "2026-04-01"
        self.assertEqual(self.post().json()["cohorts"][1]["month"], "2026-02")
