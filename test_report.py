"""Check the exported offline document, including its policy and fictional example."""

import base64
import hashlib
import re
import unittest
from pathlib import Path

from planner import parse_utc, plan
from report import html_report


class ReportTests(unittest.TestCase):
    def test_offline_example(self):
        inventory = Path(__file__).parent / "examples" / "inventory.csv"
        data = plan(inventory.read_bytes(), parse_utc("2026-12-13T12:00:00Z"))
        self.assertEqual([i["record"] for i in data["items"]], [2, 6, 3, 4, 5])
        self.assertEqual(data["unassigned"], 2)
        self.assertEqual(
            data["counts"], {"expired": 1, "due": 2, "upcoming": 1, "later": 1}
        )
        doc = html_report(data)
        self.assertNotRegex(doc, r"C-[0-9]{4}|https?:|\b(?:src|href)=")
        self.assertIn("default-src 'none'", doc)
        self.assertIn("form-action 'none'", doc)
        styles = re.findall(r"<style>(.*?)</style>", doc, re.DOTALL)
        self.assertEqual(len(styles), 1)
        digest = base64.b64encode(hashlib.sha256(styles[0].encode()).digest()).decode()
        self.assertIn(f"style-src 'sha256-{digest}'", doc)
        self.assertEqual(doc.count('<th scope="row">'), 5)
