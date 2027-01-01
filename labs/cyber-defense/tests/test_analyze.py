import tempfile
import unittest
from pathlib import Path
from analyze_lab import alert_summary, network_summary

ROOT = Path(__file__).resolve().parents[1]

class LabTests(unittest.TestCase):
    def test_alert_fixture(self):
        result = alert_summary(ROOT/"fixtures"/"alerts.jsonl")
        self.assertEqual(result["alert_count"], 4)
        self.assertEqual(result["severities"], {"high": 1, "medium": 3})
        self.assertEqual(len(result["input_sha256"]), 64)
    def test_network_fixture(self):
        result = network_summary(ROOT/"fixtures"/"network.csv")
        self.assertEqual(result["frame_count"], 6)
        self.assertEqual(result["total_bytes"], 1654)
        self.assertEqual(result["protocols"], {"DNS": 2, "TCP": 2, "TLS": 2})
    def test_reject_duplicate_alert(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"input.jsonl"
            f.write_text('{"id":"a","rule":"R","severity":"low"}\n'*2)
            with self.assertRaises(ValueError): alert_summary(f)
    def test_reject_invalid_network(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"input.csv"
            f.write_text("frame,src,dst,protocol,bytes\n1,not-ip,192.0.2.1,TCP,10\n")
            with self.assertRaises(ValueError): network_summary(f)
    def test_reject_negative_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"input.csv"
            f.write_text("frame,src,dst,protocol,bytes\n1,192.0.2.1,192.0.2.2,TCP,-5\n")
            with self.assertRaises(ValueError): network_summary(f)
