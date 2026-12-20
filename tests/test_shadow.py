import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import shadow  # noqa: E402
import triage  # noqa: E402

inbox, tickets, EXPORTED_AT = triage.load(ROOT / "data" / "client-inbox.json")
RESULTS = triage.run(inbox, tickets)
BY_ID = {r["id"]: r for r in RESULTS}
T0 = datetime(2026, 12, 14, 9, tzinfo=timezone.utc)


class ShadowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "decisions.jsonl"

    def decide(self, mid, action="approve", text=None, days=0):
        text = BY_ID[mid]["draft_reply"] if text is None else text
        return shadow.record(RESULTS, self.log, mid, action, text, T0 + timedelta(days=days))

    def stats(self):
        return shadow.readiness(shadow.read_log(self.log))

    def test_unchanged_and_edited_approvals_are_told_apart(self):
        self.assertTrue(self.decide("m05")["unchanged"])
        self.assertFalse(self.decide("m09", text="Different words")["unchanged"])
        self.assertEqual((self.stats()["decided"], self.stats()["unchanged"]), (2, 1))

    def test_ready_needs_seven_clean_days_and_an_edit_restarts_the_clock(self):
        self.decide("m05", days=0)
        self.decide("m09", days=6)
        self.assertFalse(self.stats()["ready"])
        self.decide("m10", days=7)
        self.assertTrue(self.stats()["ready"])
        self.decide("m12", "reject", days=8)
        self.decide("m17", days=9)
        self.assertFalse(self.stats()["ready"])

    def test_refuses_bad_decisions_and_logs_nothing(self):
        for args in (("nope", "approve", "x"), ("m05", "send", "x"), ("m05", "approve", "  "),
                     ("m06", "approve", "x")):
            with self.assertRaises(ValueError):
                shadow.record(RESULTS, self.log, *args)
        self.assertFalse(self.log.exists())

    def test_log_redacts_text_a_reviewer_types(self):
        self.decide("m05", text="Call 9000011223 about 4521 8890 1234")
        blob = self.log.read_text(encoding="utf-8")
        self.assertNotIn("9000011223", blob)
        self.assertNotIn("4521 8890 1234", blob)

    def test_stale_decision_returns_to_the_queue(self):
        self.decide("m05")
        log = shadow.read_log(self.log)
        self.assertIn("m05", shadow.latest_decisions(RESULTS, log))
        changed = [dict(r, draft_reply="new") if r["id"] == "m05" else r for r in RESULTS]
        self.assertNotIn("m05", shadow.latest_decisions(changed, log))

    def test_server_records_a_decision_and_blocks_cross_site_posts(self):
        self.live = RESULTS
        server = shadow.make_server(lambda: (self.live, EXPORTED_AT), self.log, 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_address[1]}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        body = json.dumps({"id": "m05", "action": "approve", "text": BY_ID["m05"]["draft_reply"],
                           "seen": shadow.version(BY_ID["m05"]["draft_reply"])}).encode()

        for headers in ({"Content-Type": "text/plain"}, {"Content-Type": "application/json", "Host": "evil.test"}):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                opener.open(urllib.request.Request(url + "/decide", body, headers), timeout=5)
            self.assertEqual(caught.exception.code, 403)
            caught.exception.close()
        self.assertFalse(self.log.exists())

        self.assertIn('data-id="m05"', opener.open(url, timeout=5).read().decode())

        # The visit is moved while the old draft is still on screen.
        moved = dict(tickets, **{"SR-40087": dict(tickets["SR-40087"], visit_date="2026-12-16")})
        self.live = triage.run(inbox, moved)
        with self.assertRaises(urllib.error.HTTPError) as caught:
            opener.open(urllib.request.Request(url + "/decide", body, {"Content-Type": "application/json"}), timeout=5)
        self.assertEqual(caught.exception.code, 409)
        caught.exception.close()
        self.assertFalse(self.log.exists())
        self.assertIn("16 Dec 2026", opener.open(url, timeout=5).read().decode())
        self.live = RESULTS
        opener.open(urllib.request.Request(url + "/decide", body, {"Content-Type": "application/json"}), timeout=5)
        self.assertNotIn('data-id="m05"', opener.open(url, timeout=5).read().decode())


if __name__ == "__main__":
    unittest.main()
