# Kelvin support-inbox triage

Reads a support inbox and a service-ticket export. For each email it decides whether the reply can be automatic, needs a person to approve it, needs a person to act, or needs no reply. It drafts the reply from the ticket record.

## Demo in one minute

(Use `python3` in place of `python` on macOS or Linux.)

1. Copy the data so the original stays untouched: `cp data/client-inbox.json outputs/demo.json`
2. `python shadow.py --input outputs/demo.json --log outputs/demo-log.jsonl`, then open http://127.0.0.1:8765
3. In `outputs/demo.json`, change the visit date of SR-40087 and save. Do not reload the page.
4. Press **Approve** on email m05. It is refused because the record changed, and you are offered the new draft.

## Run it

Needs Python 3.8 or newer. No packages, no keys, no network.

```bash
python3 triage.py                       # writes outputs/triage.json and outputs/triage.md
python3 -m unittest discover -s tests   # 25 tests
python3 shadow.py                       # review queue on http://127.0.0.1:8765
```

Result on the sample: 24 emails, 8 auto_candidate, 10 human_review, 4 escalate, 2 no_reply. Open `outputs/review.html` in a browser: the review queue the support team would use (urgent first, filter by route, copy-ready drafts, no internet needed). `outputs/triage.md` has the same table in text. The note to the client is in `CLIENT_NOTE.md`.

## Shadow mode

`shadow.py` shows every draft to a person, who approves (as is or edited) or rejects it. **Nothing is sent.** Decisions go to `outputs/decisions.jsonl`, with phone and Aadhaar numbers removed. Status replies count as ready to automate only after 7 days of decisions with no edit or rejection among them. It listens on this computer only and has no login, so it is a pilot tool, not a team server.

## Sender check (dummy data)

`--contacts data/dummy-contacts.json` (on `triage.py` or `shadow.py`) compares each sender with the ticket's owner. On a mismatch, status and cancellation emails go to a person with no draft. The addresses are invented; the client's export has none. With it the sample gives 7 auto, 11 review, 4 escalate, 2 no reply. It trusts the From address, which can be forged, so a real system also needs the mail server's SPF/DKIM/DMARC result.

The ticket file is re-read on every request, and an approval of an out-of-date draft is refused.

## How it works

1. `redact()` removes Aadhaar and phone numbers first.
2. `classify()` picks a category with plain rules (spam, vendor, safety, sensitive data, conduct or legal, cancel, refund, status, booking).
3. For status questions the ticket number is looked up. Number missing digits, ticket not found, visit window today, unassigned, frustrated customer: all go to a person.
4. Only a plain, single-ticket status question (every word in a short allowed list) about a scheduled future visit or an awaiting-part ticket is answered automatically, and the date and slot are copied from the record.
5. Replies are in English or Hinglish, chosen by the customer's own words.

## Decisions

- **No model API.** Rules decide the route and fill the reply, so nothing can be invented and it runs offline. A model would only help with free-text questions the rules don't cover. If added, it should see redacted text only, never decide the route for the four escalate types, and its output should be checked against the record.
- **Escalate beats everything.** Safety, legal, conduct and personal data are checked before status.
- **Replies never promise more than the record says.** Cancel drafts only acknowledge. Refund drafts give no timing.

## Checked

Tests cover: all 24 handled, no Aadhaar or phone in any output, the four urgent emails never automatic, automatic replies containing the exact date and slot from the record, no date given for unknown or malformed tickets, same-day and repeat complaints going to a person, Hinglish replies, no reply for non-customers, cancel and refund drafts not overclaiming, unspaced IDs and bare phone numbers, and the review queue (decision log, readiness rule, refused cross-site posts).

## Limits

- `data/dummy-stress.json` holds 32 invented emails. The first run got 14 right; the rules were then changed to fit them, so passing now says nothing about accuracy on real mail. Safety and conduct detection are still keyword lists and will miss wordings, including most Hindi ones.

- The ticket export is from 07:00. A real system must read live data at send time.
- The rules are written from 24 emails. Real traffic will contain cases they miss, so the "other" category goes to a person and the rules need review on a larger sample.
- Sender identity is checked only against dummy contacts. Real contact details are needed before replies leave the building.
- Not measured: running cost for 1,800 emails a week. With rules it is effectively zero. If a small model were used only to draft on redacted text, my rough estimate is a few dollars a week, but I have not tested it.

## What I'd change with more time

Connect to the live ticket system and check the sender against the ticket owner. That removes the two risks I can only flag today: stale answers and answering the wrong person.
