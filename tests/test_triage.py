import csv
import datetime as dt
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import latest_core_update  # noqa: E402
import triage  # noqa: E402

T = dict(triage.DEFAULTS, min_impressions=100)


def page(pre_pos, post_pos, pre_clk, post_clk, pre_imp=5000, post_imp=5000):
    return {"pre_position": pre_pos, "post_position": post_pos, "pre_clicks": pre_clk, "post_clicks": post_clk,
            "pre_impressions": pre_imp, "post_impressions": post_imp,
            "pre_ctr": pre_clk / pre_imp, "post_ctr": post_clk / post_imp if post_imp else 0}


class Verdicts(unittest.TestCase):
    def v(self, *a, **k):
        return triage.classify(page(*a, **k), T, True)[0]

    def test_google_small_example_is_no_action(self):
        self.assertEqual(self.v(2, 4, 100, 95), "NO ACTION")

    def test_google_large_example_needs_seo(self):
        self.assertEqual(self.v(4, 29, 100, 10), "SEO NEEDED")

    def test_improvement_is_winner(self):
        self.assertEqual(self.v(8, 4, 50, 80), "WINNER")

    def test_vanished_page_is_technical(self):
        self.assertEqual(self.v(5, 50, 100, 0, post_imp=10), "CHECK TECHNICAL")

    def test_stable_rank_fewer_clicks_is_ctr(self):
        self.assertEqual(self.v(3, 3.2, 100, 50), "MONITOR (CTR)")

    def test_low_data(self):
        self.assertEqual(self.v(5, 30, 1, 0, pre_imp=20, post_imp=20), "LOW DATA")


class SampleExport(unittest.TestCase):
    def test_runs_end_to_end(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "triage.py"),
                            os.path.join(ROOT, "examples", "sample-export"), "--out-dir", out,
                            "--brand", "example", "--no-pdf"], check=True, capture_output=True)
            with open(os.path.join(out, "core_update_pages.csv")) as fh:
                rows = {r["page"]: r["verdict"] for r in csv.DictReader(fh)}
        self.assertEqual(rows["https://example.com/pricing/"], "SEO NEEDED")
        self.assertEqual(rows["https://example.com/blog/old-news/"], "CHECK TECHNICAL")
        self.assertEqual(rows["https://example.com/"], "NO ACTION")
        self.assertTrue(any(v == "PARAMETER URLS" for v in rows.values()))

    def test_pdf_is_built(self):
        try:
            import reportlab  # noqa: F401
        except ImportError:
            self.skipTest("reportlab not installed")
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "triage.py"),
                            os.path.join(ROOT, "examples", "sample-export"), "--out-dir", out], check=True,
                           capture_output=True)
            pdf = os.path.join(out, "core_update_report.pdf")
            self.assertGreater(os.path.getsize(pdf), 5000)
            with open(pdf, "rb") as fh:
                self.assertIn(b"/Encrypt", fh.read())


class CoreUpdateFeed(unittest.TestCase):
    FEED = [
        {"external_desc": "December 2026 core update", "begin": "2026-11-24T15:02:00+00:00",
         "updates": [{"when": "2026-11-24T15:03:00+00:00", "text": "Preannounced the December 2026 core update"}]},
        {"external_desc": "November 2026 core update", "begin": "2026-11-10T18:06:00+00:00",
         "end": "2026-11-24T14:03:00+00:00",
         "updates": [{"when": "2026-11-24T14:03:00+00:00", "text": "The rollout was complete"},
                     {"when": "2026-11-10T18:06:00+00:00", "text": "Released the November 2026 core update"}]},
        {"external_desc": "Spam update", "begin": "2026-08-01T00:00:00+00:00", "updates": []},
    ]

    def test_parses_core_updates_only(self):
        ups = latest_core_update.core_updates(self.FEED)
        self.assertEqual([u["name"] for u in ups], ["December 2026 core update", "November 2026 core update"])
        self.assertEqual(ups[0]["state"], "announced")
        self.assertEqual(ups[1]["start"], dt.date(2026, 11, 10))
        self.assertEqual(ups[1]["end"], dt.date(2026, 11, 24))

    def test_compare_windows(self):
        nov = latest_core_update.core_updates(self.FEED)[1]
        p = latest_core_update.plan(nov, dt.date(2026, 12, 20))
        self.assertTrue(p["ready"])
        self.assertEqual(p["after"][0], dt.date(2026, 11, 25))
        self.assertEqual(p["before"][1], dt.date(2026, 11, 9))
        self.assertEqual((p["after"][1] - p["after"][0]), (p["before"][1] - p["before"][0]))

    def test_too_early(self):
        nov = latest_core_update.core_updates(self.FEED)[1]
        self.assertFalse(latest_core_update.plan(nov, dt.date(2026, 11, 28))["ready"])


if __name__ == "__main__":
    unittest.main()
