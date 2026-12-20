import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import triage  # noqa: E402

inbox, tickets, EXPORTED_AT = triage.load(ROOT / "client-inbox.json")
RESULTS = {r["id"]: r for r in triage.run(inbox, tickets)}


class TriageTests(unittest.TestCase):
    def test_every_email_gets_a_result(self):
        self.assertEqual(len(RESULTS), 24)
        self.assertTrue(all(r["route"] in (triage.AUTO, triage.REVIEW, triage.ESCALATE, triage.NO_REPLY)
                            for r in RESULTS.values()))

    def test_aadhaar_and_phone_never_appear_in_output(self):
        blob = json.dumps(list(RESULTS.values()), ensure_ascii=False)
        self.assertNotIn("4521 8890 1234", blob)
        self.assertNotIn("90000 11223", blob)

    def test_safety_legal_conduct_and_pii_are_never_auto(self):
        for mid in ("m03", "m08", "m11", "m20"):
            self.assertEqual(RESULTS[mid]["route"], triage.ESCALATE, mid)
            self.assertEqual(RESULTS[mid]["priority"], "urgent", mid)

    def test_auto_replies_use_the_date_and_slot_from_the_record(self):
        autos = [r for r in RESULTS.values() if r["route"] == triage.AUTO]
        self.assertGreater(len(autos), 0)
        for r in autos:
            t = tickets[r["ticket"]]
            self.assertIn(r["ticket"], r["draft_reply"])
            if t["status"] == "scheduled":
                self.assertIn(triage.nice_slot(t["slot"]), r["draft_reply"], r["id"])
                self.assertIn(triage.nice_date(t["visit_date"]), r["draft_reply"], r["id"])
            else:
                self.assertIsNone(t["visit_date"])
                self.assertNotRegex(r["draft_reply"], r"\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)")

    def test_unknown_or_malformed_ticket_is_never_answered_with_a_date(self):
        for mid in ("m14", "m21"):
            r = RESULTS[mid]
            self.assertEqual(r["route"], triage.REVIEW, mid)
            self.assertNotRegex(r["draft_reply"], r"scheduled|between", mid)
        self.assertIsNone(RESULTS["m14"]["ticket_status"])

    def test_same_day_visit_and_repeat_complainers_go_to_a_person(self):
        for mid in ("m01", "m07", "m15"):
            self.assertEqual(RESULTS[mid]["route"], triage.REVIEW, mid)
            self.assertEqual(RESULTS[mid]["priority"], "high", mid)

    def test_hinglish_gets_hinglish_reply_and_unassigned_goes_to_review(self):
        self.assertEqual(RESULTS["m04"]["language"], "hi")
        self.assertTrue(RESULTS["m04"]["draft_reply"].startswith("Namaste"))
        self.assertEqual(RESULTS["m04"]["route"], triage.REVIEW)
        self.assertEqual(RESULTS["m24"]["language"], "hi")
        self.assertEqual(RESULTS["m24"]["route"], triage.AUTO)

    def test_non_customer_mail_gets_no_reply(self):
        for mid in ("m06", "m16"):
            self.assertEqual(RESULTS[mid]["route"], triage.NO_REPLY)
            self.assertIsNone(RESULTS[mid]["draft_reply"])

    def test_cancel_draft_does_not_claim_it_is_cancelled(self):
        draft = RESULTS["m13"]["draft_reply"].lower()
        self.assertNotIn("has been cancelled", draft)
        self.assertEqual(RESULTS["m13"]["route"], triage.REVIEW)

    def test_refund_drafts_do_not_invent_a_status(self):
        for mid in ("m02", "m18"):
            self.assertEqual(RESULTS[mid]["route"], triage.REVIEW)
            self.assertNotRegex(RESULTS[mid]["draft_reply"], r"(?i)will be (credited|refunded)|within \d+")

    def test_review_page_lists_everything_and_leaks_nothing(self):
        page = triage.to_html(list(RESULTS.values()), EXPORTED_AT)
        for mid in RESULTS:
            self.assertIn(f"<strong>{mid}</strong>", page)
        self.assertNotIn("4521 8890 1234", page)
        self.assertLess(page.index("<strong>m11</strong>"), page.index("<strong>m05</strong>"))

    def test_html_escapes_customer_text(self):
        r = dict(RESULTS["m05"], body_redacted="<script>alert(1)</script>")
        page = triage.to_html([r], EXPORTED_AT)
        self.assertNotIn("<script>alert(1)", page)


if __name__ == "__main__":
    unittest.main()
