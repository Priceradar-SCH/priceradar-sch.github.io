"""Offline checks for the daily run's coverage check and the backup-run guard."""
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import check_run  # noqa: E402


class Coverage(unittest.TestCase):
    def test_normal_day_passes(self):
        self.assertEqual(check_run.problems({"ok": 16, "total": 18, "fetch_errors": []}), [])

    def test_credits_used_up_fails(self):
        found = check_run.problems({"ok": 4, "total": 18, "fetch_errors": [
            "HTTP Error 402: Payment Required"] * 14})
        self.assertEqual(len(found), 2)
        self.assertIn("credits", found[0])

    def test_single_402_fails_even_if_most_came_in(self):
        found = check_run.problems({"ok": 17, "total": 18, "fetch_errors": [
            "HTTP Error 402: Payment Required"]})
        self.assertEqual(len(found), 1)

    def test_transient_500_alone_passes(self):
        self.assertEqual(check_run.problems({"ok": 17, "total": 18, "fetch_errors": [
            "HTTP Error 500: Internal Server Error"]}), [])

    def test_missing_summary_fails(self):
        self.assertEqual(check_run.main(["x", "/nonexistent/run-summary.json"]), 1)


class ScrapedToday(unittest.TestCase):
    def _db(self, when):
        tmp = Path(tempfile.mkdtemp()) / "p.db"
        conn = sqlite3.connect(tmp)
        conn.execute("CREATE TABLE snapshots (id INTEGER PRIMARY KEY, scraped_at TEXT)")
        conn.execute(f"INSERT INTO snapshots (scraped_at) VALUES (datetime('now', '{when}'))")
        conn.commit()
        return tmp

    def test_today(self):
        self.assertTrue(check_run.scraped_today(self._db("+0 seconds")))

    def test_yesterday(self):
        self.assertFalse(check_run.scraped_today(self._db("-1 day")))


if __name__ == "__main__":
    unittest.main()
