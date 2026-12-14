"""Exercise the planner as a CLI, using synthetic snapshots in temporary files."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEADER = "ref,expires_at,lead_days,owner_assigned\n"
NOW = "2026-12-13T12:00:00Z"
LATER = "C-0001,2027-01-15T12:00:00Z,10,yes\n"


class PlannerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "private-snapshot.csv"

    def invoke(self, data, *, code=0, at=NOW, fmt="json"):
        if data is not None:
            self.path.write_bytes(data if isinstance(data, bytes) else data.encode())
        args = [sys.executable, "-B", "-X", "utf8", "planner.py", str(self.path)]
        args.extend(["--as-of", at])
        if fmt:
            args.extend(["--format", fmt])
        result = subprocess.run(
            args,
            check=False,
            cwd=ROOT,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        output = result.stdout + result.stderr
        self.assertNotIn(self.path.name, output)
        self.assertNotIn(str(self.path.parent), output)
        self.assertNotRegex(output, r"C-[0-9]{4}|PRIVATE-MARKER|Traceback")
        self.assertEqual(result.returncode, code, output[:250])
        if code == 2:
            self.assertEqual(result.stdout, "")
            self.assertTrue(result.stderr.strip())
        return result.stdout

    def test_utc_boundaries_to_the_second(self):
        rows = [
            ("2026-12-13T11:59:59Z", "expired"),
            (NOW, "expired"),
            ("2026-12-13T12:00:01Z", "due"),
            ("2026-12-14T12:00:00Z", "due"),
            ("2026-12-14T12:00:01Z", "upcoming"),
            ("2026-12-21T12:00:00Z", "upcoming"),
            ("2026-12-21T12:00:01Z", "later"),
        ]
        csv = "".join(
            f"C-{i:04},{stamp},1,yes\n" for i, (stamp, _) in enumerate(rows, 1)
        )
        report = json.loads(self.invoke(HEADER + csv, code=1))
        self.assertEqual(report["as_of"], NOW)
        self.assertEqual(
            report["counts"], {"expired": 2, "due": 2, "upcoming": 2, "later": 1}
        )
        self.assertEqual(
            [(item["expires_at"], item["state"]) for item in report["items"]], rows
        )

    def test_window_includes_leap_day(self):
        snapshot = HEADER + "C-0020,2028-03-01T00:00:00Z,1,yes\n"
        report = json.loads(self.invoke(snapshot, at="2028-02-28T23:59:59Z"))
        item = report["items"][0]
        self.assertEqual(item["renew_at"], "2028-02-29T00:00:00Z")
        self.assertEqual(item["state"], "upcoming")
        self.assertIs(item["owner_assigned"], True)

    def test_missing_owner_alone_requires_review(self):
        report = json.loads(self.invoke(HEADER + LATER.replace("yes", "no"), code=1))
        self.assertEqual(report["unassigned"], 1)
        self.assertEqual(report["items"][0]["state"], "later")
        self.assertIs(report["items"][0]["owner_assigned"], False)

    def test_expiry_then_record_order_is_repeatable(self):
        data = HEADER + LATER + "C-0003,2027-01-11T00:00:00Z,1,yes\n"
        data += "C-0002,2027-01-11T00:00:00Z,2,yes\n"
        output = self.invoke(data)
        self.assertEqual(output, self.invoke(data))
        self.assertEqual([r["record"] for r in json.loads(output)["items"]], [3, 4, 2])

    def test_maximum_lead_is_allowed(self):
        self.invoke(HEADER + "C-0001,2027-12-01T00:00:00Z,180,yes\n")

    def test_invalid_dates_and_offsets(self):
        for stamp in ("2026-02-29T00:00:00Z", "2026-12-13", NOW[:-1] + "+00:00"):
            with self.subTest(stamp=stamp):
                self.invoke(HEADER + f"C-0001,{stamp},10,yes\n", code=2)
        self.invoke(HEADER + LATER, at="PRIVATE-MARKER", code=2)

    def test_invalid_lead_days(self):
        for lead in ("0", "-1", "181", "1.5", ""):
            with self.subTest(lead=lead):
                self.invoke(HEADER + LATER.replace(",10,", f",{lead},"), code=2)

    def test_renewal_date_underflow_is_handled(self):
        self.invoke(HEADER + "C-0001,0001-01-01T00:00:00Z,1,yes\n", code=2)

    def test_duplicate_alias_and_bad_records_never_emit_partial_reports(self):
        for extra in (LATER, "C-0002,too,few\n", f"C-0002,{NOW},1,unknown\n"):
            with self.subTest(extra=extra):
                self.invoke(HEADER + LATER + extra, code=2)
        self.invoke(HEADER + LATER + f"PRIVATE-MARKER,{NOW},1,no\n", code=2, fmt="html")

    def test_unreadable_empty_and_invalid_inputs(self):
        for data in (None, "", HEADER, "PRIVATE-MARKER\n" + LATER, b"\xff\xfe\xff"):
            with self.subTest(data=data):
                self.invoke(data, code=2)

    def test_oversize_input(self):
        self.invoke(HEADER + LATER + "x" * 1_048_576, code=2)

    def test_default_text_and_script_free_html(self):
        data = HEADER + LATER
        self.assertTrue(self.invoke(data, fmt=None).strip())
        html = self.invoke(data, fmt="html").lower()
        self.assertIn("<html", html)
        self.assertIn("content-security-policy", html)
        self.assertNotRegex(html, r"<(?:script|iframe|form|object|embed)\b|\bon\w+=")

    def test_owner_gap_and_expiry_are_counted_independently(self):
        data = HEADER + f"C-0001,{NOW},1,no\n"
        report = json.loads(self.invoke(data, code=1))
        self.assertEqual(report["unassigned"], 1)
        self.assertEqual(report["counts"]["expired"], 1)
        self.assertEqual(len(report["items"]), 1)


if __name__ == "__main__":
    unittest.main()
