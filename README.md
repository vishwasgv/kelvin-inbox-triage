# Kelvin support-inbox triage

Reads a support inbox and a service-ticket export. For each email it decides whether the reply can be automatic, needs a person to approve it, needs a person to act, or needs no reply. It drafts the reply from the ticket record.

## Run it

Needs Python 3.8 or newer. No packages, no keys, no network.

```bash
python3 triage.py                       # writes triage.json, triage.md and review.html next to the script
python3 -m unittest -v                  # 12 tests
```

Result on the sample: 24 emails, 8 auto_candidate, 10 human_review, 4 escalate, 2 no_reply. Open `review.html` in a browser: the review queue the support team would use (urgent first, filter by route, copy-ready drafts, no internet needed). `triage.md` has the same table in text. The note to the client is in `CLIENT_NOTE.md`.

## How it works

1. `redact()` removes Aadhaar and phone numbers first.
2. `classify()` picks a category with plain rules (spam, vendor, safety, sensitive data, conduct or legal, cancel, refund, status, booking).
3. For status questions the ticket number is looked up. Number missing digits, ticket not found, visit window today, unassigned, frustrated customer: all go to a person.
4. Only a scheduled future visit or an awaiting-part ticket is answered automatically, and the date and slot are copied from the record.
5. Replies are in English or Hinglish, chosen by the customer's own words.

## Decisions

- **No model API.** Rules decide the route and fill the reply, so nothing can be invented and it runs offline. A model would only help with free-text questions the rules don't cover. If added, it should see redacted text only, never decide the route for the four escalate types, and its output should be checked against the record.
- **Escalate beats everything.** Safety, legal, conduct and personal data are checked before status.
- **Replies never promise more than the record says.** Cancel drafts only acknowledge. Refund drafts give no timing.

## Checked

Tests cover: all 24 handled, no Aadhaar or phone in any output, the four urgent emails never automatic, automatic replies containing the exact date and slot from the record, no date given for unknown or malformed tickets, same-day and repeat complaints going to a person, Hinglish replies, no reply for non-customers, cancel and refund drafts not overclaiming.

## Limits

- The ticket export is from 07:00. A real system must read live data at send time.
- The rules are written from 24 emails. Real traffic will contain cases they miss, so the "other" category goes to a person and the rules need review on a larger sample.
- Sender identity is not checked (the export has no contact details). This is needed before replies leave the building.
- Not measured: running cost for 1,800 emails a week. With rules it is effectively zero. If a small model were used only to draft on redacted text, my rough estimate is a few dollars a week, but I have not tested it.

## What I'd change with more time

Read the tickets live and check the sender against the ticket owner. That removes the two risks I can only flag today: stale answers and answering the wrong person.
