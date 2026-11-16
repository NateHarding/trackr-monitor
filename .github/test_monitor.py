from datetime import date
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import monitor


def row(identifier="1", opening="2026-11-16", closing=None):
    return dict(id=identifier, name="Summer internship", company={"name": "Example"},
                openingDate=opening, closingDate=closing)


class MonitorTests(unittest.TestCase):
    today = date(2026, 11, 16)

    def test_date_boundaries(self):
        self.assertTrue(monitor.is_open(row(closing="2026-11-16"), self.today))
        self.assertFalse(monitor.is_open(row(closing="2026-11-15"), self.today))
        self.assertFalse(monitor.is_open(row(opening="2026-11-17"), self.today))
        self.assertFalse(monitor.is_open(row(opening=None), self.today))

    def test_baseline_and_future_opening(self):
        rows = [row("open"), row("future", opening="2026-11-17")]
        fresh, seen = monitor.plan(rows, None, self.today)
        self.assertEqual(fresh, [])
        self.assertEqual(seen, ["open"])
        fresh, _ = monitor.plan(rows, seen, date(2026, 11, 17))
        self.assertEqual([r["id"] for r in fresh], ["future"])

    def test_duplicate_and_disappearance(self):
        self.assertEqual(monitor.plan([], ["1"], self.today)[1], ["1"])
        self.assertEqual(monitor.plan([row()], ["1"], self.today)[0], [])

    def test_failed_email_keeps_state(self):
        import json
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            old = json.dumps({"version": 1, "seen": {
                "UK/Finance/2027/summer-internships": [],
                "UK/Tech/2027/summer-internships": []}})
            path.write_text(old)
            with patch.object(monitor, "fetch", return_value=[row(opening="2020-01-01")]), \
                    patch.object(monitor, "send", side_effect=RuntimeError("SMTP failed")):
                with self.assertRaises(RuntimeError):
                    monitor.run(path, "2027")
            self.assertEqual(path.read_text(), old)

    def test_dry_run_does_not_create_history_or_send(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            with patch.object(monitor, "fetch", return_value=[row()]), \
                    patch.object(monitor, "send") as send:
                monitor.run(path, "2027", dry_run=True)
            send.assert_not_called()
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
