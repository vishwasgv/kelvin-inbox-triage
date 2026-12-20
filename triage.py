#!/usr/bin/env python3
"""Support-inbox triage for Kelvin Home Appliances.

Reads an inbox plus a service-ticket export and, for every email, decides:

  auto_candidate  a plain status question we can answer straight from the ticket record
  human_review    a draft reply is prepared, but a person approves it first
  escalate        a person must act (safety, conduct, legal threat, personal data)
  no_reply        not a customer email (vendor invoice, sales pitch)

No model API is used. Rules and a ticket lookup decide the route and fill the reply,
so every number in a reply comes from the record, never from a language model.
Run:  python3 triage.py          Test:  python3 -m unittest discover -s tests
"""
import argparse
import html
import json
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

AUTO, REVIEW, ESCALATE, NO_REPLY = "auto_candidate", "human_review", "escalate", "no_reply"
SIGN_OFF = "Kelvin Home Appliances Support"

TICKET_RE = re.compile(r"\bsr[-\s]?(\d+)\b", re.I)
ORDER_RE = re.compile(r"\bKH-\d{5}\b")
# 12 digits, spaced, hyphenated or run together. A leading "+" means a phone number, not an Aadhaar.
AADHAAR_RE = re.compile(r"(?<![\w+])\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\w)")
PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I)
CARD_RE = re.compile(r"(?<![\w+])(?:\d{4}[\s-]?){3}\d{4}(?!\w)")
# Indian mobile numbers, with or without +91 / 91 / 0.
PHONE_RE = re.compile(r"(?<!\w)(?:(?:\+91|91|0)[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\w)")

SPAM_PHRASES = ("cut your ticket volume", "would love 15 minutes", "book a demo")
VENDOR_RE = re.compile(r"invoice\s+\d+|kindly arrange payment", re.I)
SAFETY_RE = re.compile(r"\b(burning|smoke|smoking|spark\w*|shock\w*|fire|gas leak|explod\w*|melting|overheat\w*|flames?|burnt|burned|short[- ]circuit\w*|dhuan|"
                       r"(?:gave|giving|getting|got)(?: me)?(?: a)? current|current (?:lag|aa|mar)\w*)\b", re.I)
CONDUCT_RE = re.compile(r"\b(consumer forum|legal|lawyer|court|police|rude|harass\w*|extra in cash|bribe|"
                        r"misbehav\w*|demanded (?:money|cash))\b", re.I)
CANCEL_RE = re.compile(r"\bcancel\w*\b", re.I)
REFUND_RE = re.compile(r"\b(refund|money back)\b", re.I)
BOOKING_RE = re.compile(r"\b(install\w*|book\w*)\b", re.I)
FRUSTRATION_RE = re.compile(r"\b(third|disappointed|unacceptable|worst|fed up|nobody|took the day off)\b", re.I)
LEGAL_RE = re.compile(r"\b(consumer forum|legal|lawyer|court|police)\b", re.I)
# A reply is automatic only when every word belongs to a plain status question. Anything else goes to a person,
# so an unforeseen complaint or request is never answered with just a date.
STATUS_ASK_RE = re.compile(r"\b(status|when|kab|update|confirm\w*|scheduled|date|visit|coming|aayega|hoga)\b", re.I)
PLAIN_WORDS = set("""a about an any are at be can come coming confirm confirmed could date dear do for from happen hello
hi i is it know let me my need of on please pls regards request scheduled service share sir status take team tell thank
thanks the this ticket to today tomorrow technician update visit will when work you your leave again madam
aayega batao hai hoga kab ka ke ki mera""".split())
HINGLISH_WORDS = {"kab", "aayega", "hoga", "batao", "bhaiya", "mera", "hain", "kal", "karo", "nahi"}


def redact(text):
    """Remove Aadhaar, PAN, card and phone numbers. Run before anything is logged or sent to a model."""
    text = CARD_RE.sub("[CARD REMOVED]", text)
    text = PAN_RE.sub("[PAN REMOVED]", text)
    text = AADHAAR_RE.sub("[AADHAAR REMOVED]", text)
    return PHONE_RE.sub("[PHONE REMOVED]", text)


def detect_language(text):
    words = set(re.findall(r"[a-z]+", text.lower()))
    return "hi" if len(words & HINGLISH_WORDS) >= 2 else "en"


def nice_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def nice_slot(slot):
    return slot.replace("-", "\u2013")


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    tickets = {t["ticket"]: t for t in data["open_tickets_export"]["tickets"]}
    return data["inbox"], tickets, data["open_tickets_export"]["exported_at"]


def load_contacts(path):
    """Ticket owners and email senders, or None when no file is given (the sender check is then off)."""
    return json.loads(Path(path).read_text(encoding="utf-8")) if path else None


def sender_owns_ticket(contacts, mid, tid):
    """Fails closed: a missing sender or a missing owner is not a match."""
    sender = contacts["senders"].get(mid, "").strip().lower()
    return bool(sender) and sender == contacts["owners"].get(tid, "").strip().lower()


def extract_ticket(text):
    """Return (ticket_id, raw_text). ticket_id is None when the number is not five digits."""
    m = TICKET_RE.search(text)
    if not m:
        return None, None
    digits = m.group(1)
    return (f"SR-{digits}" if len(digits) == 5 else None), m.group(0)


def is_plain_status_question(text):
    rest = TICKET_RE.sub(" ", text.lower()).replace("or not", " ")
    return bool(STATUS_ASK_RE.search(text)) and set(re.findall(r"[^\W_]+", rest)) <= PLAIN_WORDS


def has_aadhaar(text):
    return bool(AADHAAR_RE.search(text))


def classify(text, low):
    # Safety is checked first: wrongly escalating a sales pitch is cheaper than dropping a hazard.
    if SAFETY_RE.search(low):
        return "safety"
    if any(p in low for p in SPAM_PHRASES):
        return "spam"
    if VENDOR_RE.search(text) and "overdue" in low:
        return "vendor"
    if has_aadhaar(text) or PAN_RE.search(text) or CARD_RE.search(text):
        return "sensitive_data"
    if CONDUCT_RE.search(low):
        return "conduct_or_legal"
    if CANCEL_RE.search(low):
        return "cancel"
    if REFUND_RE.search(low):
        return "refund"
    if TICKET_RE.search(text):
        return "status"
    if BOOKING_RE.search(low):
        return "booking"
    return "other"


def reply(lang, en, hi):
    greeting = "Hello," if lang == "en" else "Namaste,"
    return f"{greeting}\n\n{en if lang == 'en' else hi}\n\n{SIGN_OFF}"


def decide(category, msg, tid, raw_ticket, ticket, repeats, frustrated, lang, order):
    """Return (route, priority, reasons, draft_reply). Draft is None when a person must write it."""
    received = datetime.fromisoformat(msg["received"]).date()

    if category == "spam":
        return NO_REPLY, "low", ["Unsolicited sales pitch."], None
    if category == "vendor":
        return NO_REPLY, "low", ["Supplier payment reminder, not a customer. Forward to Accounts."], None
    if category == "safety":
        reasons = ["Possible fire or electrical hazard. Needs a person today."]
        if re.search(r"gas leak", msg["body"] + msg["subject"], re.I):
            return ESCALATE, "urgent", reasons + ["Possible gas leak. Call the customer; do not send a canned reply."], None
        draft = reply(
            lang,
            "Thank you for telling us. Please stop using the appliance, and if it is safe to do so, switch it off "
            "and unplug it. A person from our team will contact you about the next step.",
            "Hamein batane ke liye dhanyavaad. Kripya appliance ka use band karein, aur agar surakshit ho to use "
            "switch off karke unplug kar dein. Hamari team ka ek vyakti aapse agle kadam ke liye sampark karega.")
        return ESCALATE, "urgent", reasons + [
            "Draft only holds the customer safely. Send it once someone owns the callback."], draft
    if category == "sensitive_data":
        draft = reply(
            lang,
            f"Thank you for the documents{f' for {tid}' if tid else ''}. For your safety, please do not email ID numbers such as "
            "Aadhaar. Our team will tell you how to share documents securely.",
            f"{f'{tid} ke ' if tid else ''}Documents ke liye dhanyavaad. Aapki suraksha ke liye kripya Aadhaar jaise ID number email "
            "se na bhejein. Hamari team aapko surakshit tareeka batayegi.")
        return ESCALATE, "urgent", [
            "Customer emailed an ID or card number. Quarantine the email and keep it away from the model.",
            f"Ticket {tid} status is {ticket['status']}." if ticket else "No matching ticket in the export."], draft
    if category == "conduct_or_legal":
        text = f"{msg['subject']}\n{msg['body']}"
        reasons = []
        if LEGAL_RE.search(text):
            reasons.append("Legal threat or legal language. A person must handle this.")
            if ticket and ticket["status"] == "closed":
                reasons.append(f"{tid} is marked closed ({nice_date(ticket['visit_date'])}) yet the customer is "
                               "writing about it, so it may need reopening.")
            if re.search(r"\bthird\b", text, re.I):
                reasons.append("Customer says this is the third time.")
            if PHONE_RE.search(text):
                reasons.append("Customer left a phone number: call, do not only email.")
        else:
            reasons.append("Complaint about staff conduct. Investigate before replying.")
            if re.search(r"\b(cash|bribe)\b", text, re.I):
                reasons.append("Money is alleged. A person must approve any words about policy.")
        return ESCALATE, "urgent", reasons, None
    if category == "cancel":
        if not ticket:
            return REVIEW, "normal", [f"Cancellation for {raw_ticket or 'an unstated ticket'}, no match in the ticket export."], None
        draft = reply(
            lang,
            f"We have received your request to cancel service request {tid}. Our team will confirm once it has "
            "been processed.",
            f"Aapka {tid} cancel karne ka request mil gaya hai. Process hone par hamari team pushti karegi.")
        return REVIEW, "normal", [
            f"Changes a live ticket ({tid} is {ticket['status']}). Confirm the sender owns the ticket, then cancel.",
            "Draft only acknowledges. It does not say the ticket is cancelled."], draft
    if category == "refund":
        if order:
            en = (f"We have received your refund query for order {order}. I cannot see refund status from here, "
                  "so I have passed it to our refunds team.")
            hi = f"Order {order} ke refund ka sawaal mil gaya hai. Maine ise refunds team ko bhej diya hai."
        else:
            en = "Could you reply with your order number (it starts with KH-)? Then our refunds team can check."
            hi = "Kripya apna order number (KH- se shuru) bhejein, taaki refunds team check kar sake."
        return REVIEW, "normal", [
            "Refund status is not in the data we were given. A person with the refunds system must answer."
            + ("" if order else " No order number in the email.")], reply(lang, en, hi)
    if category == "booking":
        draft = reply(
            lang,
            "Thank you for getting in touch. To check installation for a product bought elsewhere, please reply "
            "with the product model, a copy of the invoice and your address.",
            "Sampark karne ke liye dhanyavaad. Kisi aur jagah se kharide product ki installation ke liye kripya "
            "model, invoice ki copy aur apna pata bhejein.")
        return REVIEW, "low", [
            "No policy for products bought from other sellers was provided. A person must confirm it first."], draft
    if category == "other":
        return REVIEW, "normal", ["Not recognised. A person should read it."], None

    # category == "status"
    if tid is None:
        draft = reply(
            lang,
            f"We could not match \"{raw_ticket}\" to a service request. Numbers look like SR- followed by five "
            "digits. Could you check it and reply?",
            f"Hum \"{raw_ticket}\" ko kisi service request se match nahi kar paye. Number SR- ke baad paanch "
            "ank ka hota hai. Kripya check karke batayein.")
        return REVIEW, "normal", [f"\"{raw_ticket}\" is not a valid ticket number. Do not guess which ticket was meant."], draft
    if ticket is None:
        draft = reply(
            lang,
            f"We could not find service request {tid} in our system. Could you check the number, or reply with "
            "the phone number it was booked under?",
            f"Hamare system mein {tid} nahi mila. Kripya number check karein ya jis phone number se book kiya "
            "tha woh bhejein.")
        return REVIEW, "normal", [f"{tid} is not in the ticket export (only open tickets were exported). Do not invent a date."], draft

    text = f"{msg['subject']}\n{msg['body']}"
    if len({m.group(1) for m in TICKET_RE.finditer(text)}) > 1:
        return REVIEW, "normal", ["More than one ticket number in the email. A person should answer."], None
    plain = is_plain_status_question(text)
    not_plain = f"Mentions {tid} but is not a plain status question. A person should read it."

    status = ticket["status"]
    product = ticket["product"]
    repeat_note = [f"{repeats} emails about {tid} in this inbox. Answer once, on one thread."] if repeats > 1 else []

    if status == "scheduled":
        visit = date.fromisoformat(ticket["visit_date"])
        when_en = f"{nice_date(ticket['visit_date'])} between {nice_slot(ticket['slot'])}"
        when_hi = f"{nice_date(ticket['visit_date'])} ko {nice_slot(ticket['slot'])} ke beech"
        if visit == received:
            draft = reply(
                lang,
                f"I am sorry you have had to write more than once. {tid} ({product}) is scheduled for today, "
                f"{nice_slot(ticket['slot'])}. I have asked our dispatch team to check with the technician and "
                "call you.",
                f"Maaf kijiye. {tid} ({product}) aaj {nice_slot(ticket['slot'])} ke beech scheduled hai. Maine "
                "dispatch team se technician se baat karke aapko call karne ko kaha hai.")
            return REVIEW, "high", [
                f"Visit window is today. The ticket export was taken at 07:00, so we cannot tell whether the technician has gone.",
                "Customer is frustrated." if frustrated else "Check live status before replying."] + repeat_note, draft
        if visit < received:
            return REVIEW, "normal", [f"{tid} shows a visit date in the past. Check the live record."], None
        if frustrated:
            return REVIEW, "high", ["Customer sounds frustrated. A person should read it first."] + repeat_note, None
        if not plain:
            return REVIEW, "normal", [not_plain] + repeat_note, None
        draft = reply(
            lang,
            f"Your service request {tid} ({product}) is scheduled for {when_en}.",
            f"Aapka service request {tid} ({product}) {when_hi} scheduled hai.")
        return AUTO, "normal", ["Plain status question. Answer comes straight from the ticket record."] + repeat_note, draft

    if status == "awaiting_part":
        draft = reply(
            lang,
            f"Your service request {tid} ({product}) is waiting for a spare part, so we do not have a visit "
            "date for it yet.",
            f"Aapka service request {tid} ({product}) spare part ka intezaar kar raha hai, isliye abhi visit "
            "ki tarikh tay nahi hai.")
        return (AUTO if plain and not frustrated else REVIEW), "normal", ([] if plain else [not_plain]) + [
            "No promise about when the part arrives. Client to decide whether to add a follow-up commitment."], draft

    if status == "unassigned":
        draft = reply(
            lang,
            f"Your service request {tid} ({product}) has not been assigned to a technician yet. I have passed "
            "it to our dispatch team.",
            f"Aapka service request {tid} ({product}) abhi kisi technician ko assign nahi hua hai. Maine ise "
            "dispatch team ko bhej diya hai.")
        return REVIEW, "high", [
            "Ticket has no technician and the customer has already waited since yesterday. Dispatch must act, not just reply."], draft

    return REVIEW, "normal", [f"Ticket status '{status}' has no safe canned answer."], None


def analyse(msg, tickets, ticket_counts, contacts=None):
    text = f"{msg['subject']}\n{msg['body']}"
    low = text.lower()
    tid, raw_ticket = extract_ticket(text)
    ticket = tickets.get(tid) if tid else None
    order_match = ORDER_RE.search(text)
    order = order_match.group(0) if order_match else None
    lang = detect_language(text)
    frustrated = bool(FRUSTRATION_RE.search(low)) or bool(re.search(r"\bAGAIN\b", text))
    category = classify(text, low)
    route, priority, reasons, draft = decide(
        category, msg, tid, raw_ticket, ticket, ticket_counts.get(tid, 0), frustrated, lang, order)
    if contacts is not None and ticket and category in ("status", "cancel") \
            and not sender_owns_ticket(contacts, msg["id"], tid):
        route, draft = REVIEW, None
        reasons = [f"Sender is not the registered owner of {tid}. Do not share its status or change it "
                   "until identity is confirmed."] + reasons
    return {
        "id": msg["id"],
        "received": msg["received"],
        "subject": redact(msg["subject"]),
        "body_redacted": redact(msg["body"]),
        "category": category,
        "route": route,
        "priority": priority,
        "language": lang,
        "ticket": tid or raw_ticket or order,
        "ticket_status": ticket["status"] if ticket else None,
        "reasons": reasons,
        "draft_reply": draft,
    }


def run(inbox, tickets, contacts=None):
    counts = Counter()
    for m in inbox:
        tid, _ = extract_ticket(f"{m['subject']}\n{m['body']}")
        if tid:
            counts[tid] += 1
    return [analyse(m, tickets, counts, contacts) for m in inbox]


def to_markdown(results, exported_at):
    by_route = Counter(r["route"] for r in results)
    lines = [f"# Triage of {len(results)} emails", "",
             f"Ticket data exported {exported_at}. Replies must be re-checked against live data before sending.", "",
             "| Route | Count |", "|---|---|"]
    lines += [f"| {k} | {by_route.get(k, 0)} |" for k in (AUTO, REVIEW, ESCALATE, NO_REPLY)]
    lines += ["", "| ID | Route | Priority | Category | Ticket | Why |", "|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['route']} | {r['priority']} | {r['category']} | {r['ticket'] or '-'} | "
                     f"{' '.join(r['reasons'])} |")
    lines += ["", "## Draft replies", ""]
    for r in results:
        lines.append(f"### {r['id']} - {r['subject']}  ({r['route']}, {r['priority']})")
        lines.append("")
        lines.append("> " + r["body_redacted"].replace("\n", " "))
        lines.append("")
        lines.append(("```\n" + r["draft_reply"] + "\n```") if r["draft_reply"] else "_No draft. A person writes this one._")
        lines.append("")
    return "\n".join(lines)


PRIORITY_ORDER = {"urgent": 0, "high": 1, "normal": 2, "low": 3}
ROUTE_LABEL = {AUTO: "Auto-reply candidate", REVIEW: "Needs approval", ESCALATE: "Person must act", NO_REPLY: "No reply"}


def to_html(results, exported_at):
    """One offline page for the support team: urgent first, repeat emails about one ticket grouped, copy-ready drafts."""
    e = html.escape
    ordered = sorted(results, key=lambda r: (PRIORITY_ORDER[r["priority"]], r["ticket"] or "~", r["id"]))
    counts = Counter(r["route"] for r in results)
    cards = []
    for r in ordered:
        draft = (f'<pre id="d-{e(r["id"])}">{e(r["draft_reply"])}</pre>'
                 f'<button onclick="copyDraft(\'d-{e(r["id"])}\')">Copy draft</button>') if r["draft_reply"] \
            else '<p class="none">No draft. A person writes this one.</p>'
        why = "".join(f"<li>{e(x)}</li>" for x in r["reasons"])
        cards.append(
            f'<article class="card {e(r["route"])} p-{e(r["priority"])}" data-route="{e(r["route"])}">'
            f'<header><span class="pill">{e(r["priority"])}</span> <strong>{e(r["id"])}</strong> '
            f'{e(r["subject"])} <small>{e(r["ticket"] or "")} {e(r["ticket_status"] or "")}</small></header>'
            f'<p class="route">{e(ROUTE_LABEL[r["route"]])}</p>'
            f'<blockquote>{e(r["body_redacted"])}</blockquote><ul>{why}</ul>{draft}</article>')
    filters = "".join(f'<button onclick="show(\'{k}\')">{e(ROUTE_LABEL[k])} ({counts.get(k, 0)})</button>'
                      for k in (ESCALATE, REVIEW, AUTO, NO_REPLY))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Kelvin inbox review</title>
<style>body{{font:15px system-ui;max-width:860px;margin:2rem auto;padding:0 1rem;color:#222}}
.card{{border:1px solid #ccc;border-left:6px solid #888;border-radius:6px;padding:.8rem 1rem;margin:.8rem 0}}
.p-urgent{{border-left-color:#c0392b}}.p-high{{border-left-color:#e67e22}}.p-normal{{border-left-color:#2980b9}}.p-low{{border-left-color:#999}}
.pill{{background:#eee;border-radius:10px;padding:0 .5rem;font-size:12px}}.route{{margin:.2rem 0;font-weight:600}}
blockquote{{margin:.4rem 0;color:#555}}pre{{background:#f6f6f6;padding:.6rem;white-space:pre-wrap}}
.none{{color:#888}}button{{margin:0 .3rem .3rem 0;cursor:pointer}}</style></head><body>
<h1>Kelvin support inbox: review queue</h1>
<p>Ticket data exported {e(exported_at)}. Check live status before sending anything. Personal data is already removed.</p>
<p>{filters}<button onclick="show('all')">Show all</button></p>
{"".join(cards)}
<script>
function show(r){{document.querySelectorAll('.card').forEach(c=>c.style.display=(r==='all'||c.dataset.route===r)?'':'none')}}
function copyDraft(id){{navigator.clipboard.writeText(document.getElementById(id).innerText)}}
</script></body></html>"""


def main():
    here = Path(__file__).parent
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", default=str(here / "data" / "client-inbox.json"))
    ap.add_argument("--out", default=str(here / "outputs"))
    ap.add_argument("--contacts", help="ticket owners and senders; turns on the sender check")
    args = ap.parse_args()

    inbox, tickets, exported_at = load(args.input)
    results = run(inbox, tickets, load_contacts(args.contacts))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "triage.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "triage.md").write_text(to_markdown(results, exported_at), encoding="utf-8")
    (out / "review.html").write_text(to_html(results, exported_at), encoding="utf-8")

    counts = Counter(r["route"] for r in results)
    print(f"{len(results)} emails -> " + ", ".join(f"{k}: {counts.get(k, 0)}" for k in (AUTO, REVIEW, ESCALATE, NO_REPLY)))
    print(f"Wrote triage.json, triage.md and review.html in {out}")


if __name__ == "__main__":
    main()
