#!/usr/bin/env python3
"""Shadow-mode review queue: a person decides on every draft, and every decision is logged.

Nothing is sent. "Approve" records that the reviewer would send that exact text.
The log answers the go-live question: are status replies being approved unchanged?

The inbox and ticket file is re-read on every request. If a ticket changes while a reply is on screen,
the approval is refused and the reviewer is shown the new draft.

Run:  python3 shadow.py     then open http://127.0.0.1:8765
"""
import argparse
import hashlib
import html
import json
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import triage

ACTIONS = ("approve", "reject")
MAX_BODY = 20_000


class Stale(ValueError):
    """The draft changed after the reviewer's page was loaded."""


def version(draft):
    return hashlib.sha256((draft or "").encode("utf-8")).hexdigest()[:12]


def read_log(path):
    if not Path(path).exists():
        return []
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def latest_decisions(results, log):
    """Last decision per email. A decision made against a different draft is out of date and ignored."""
    drafts = {r["id"]: r["draft_reply"] for r in results}
    return {d["id"]: d for d in log if d["id"] in drafts and d["draft"] == drafts[d["id"]]}


def record(results, log_path, mid, action, text, now=None, seen=None):
    """Validate and append one decision. Raises ValueError if it cannot be accepted."""
    result = next((r for r in results if r["id"] == mid), None)
    if result is None:
        raise ValueError("unknown email id")
    if action not in ACTIONS:
        raise ValueError("unknown action")
    if result["route"] == triage.NO_REPLY:
        raise ValueError("this email gets no reply")
    if seen is not None and seen != version(result["draft_reply"]):
        raise Stale("The ticket record changed while this was on screen. Nothing was logged.")
    text = (text or "").replace("\r\n", "\n").strip()
    if action == "approve" and not text:
        raise ValueError("cannot approve an empty reply")
    entry = {
        "at": (now or datetime.now().astimezone()).isoformat(timespec="seconds"),
        "id": mid,
        "route": result["route"],
        "action": action,
        "unchanged": action == "approve" and text == result["draft_reply"],
        "text": triage.redact(text) if action == "approve" else None,
        "draft": result["draft_reply"],
    }
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def readiness(log):
    """Status-reply track record, counted over every decision ever logged, not just today's inbox.

    Ready means at least 7 days of auto-candidate decisions with no edit or rejection in them.
    """
    autos = sorted((datetime.fromisoformat(d["at"]), d["unchanged"]) for d in log if d["route"] == triage.AUTO)
    clean_since = None
    for at, unchanged in autos:
        clean_since = (clean_since or at) if unchanged else None
    return {
        "decided": len(autos),
        "unchanged": sum(1 for _, u in autos if u),
        "ready": bool(clean_since) and autos[-1][0] - clean_since >= timedelta(days=7),
    }


STYLE = """
:root{--ink:#17202a;--mute:#5f6b7a;--line:#dde3ea;--bg:#f4f6f8;--card:#fff;--accent:#1f5fbf}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--ink)}
header.top{background:#14263d;color:#fff;padding:1.1rem 1rem}.wrap{max-width:900px;margin:0 auto}
h1{margin:0;font-size:1.35rem}header.top p{margin:.2rem 0 0;color:#c3d0e0;font-size:13px}
main{max-width:900px;margin:0 auto;padding:1rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.6rem}
.tile{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:.6rem .8rem}
.tile b{display:block;font-size:1.5rem}.tile span{color:var(--mute);font-size:13px}
nav{margin:1rem 0 .4rem;display:flex;flex-wrap:wrap;gap:.4rem}
button{font:inherit;border:1px solid var(--line);background:var(--card);border-radius:6px;padding:.35rem .8rem;cursor:pointer}
button:focus-visible,textarea:focus-visible{outline:3px solid #8ab4f8;outline-offset:1px}
nav button[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
article{background:var(--card);border:1px solid var(--line);border-left:5px solid #8b98a9;border-radius:8px;
padding:.9rem 1rem;margin:.8rem 0}
.p-urgent{border-left-color:#b42318}.p-high{border-left-color:#d97706}.p-normal{border-left-color:var(--accent)}
h2{font-size:1rem;margin:0}.meta{color:var(--mute);font-size:13px;margin:.15rem 0}
.tag{display:inline-block;border-radius:99px;padding:0 .55rem;background:#e8edf3;color:var(--ink);font-weight:600}
.p-urgent .tag{background:#fde4e1;color:#8f1c13}
blockquote{margin:.6rem 0;padding:.5rem .8rem;background:var(--bg);border-radius:6px}
ul{margin:.4rem 0;padding-left:1.2rem;color:var(--mute);font-size:14px}
textarea{width:100%;font:inherit;border:1px solid var(--line);border-radius:6px;padding:.5rem;margin:.3rem 0}
.approve{background:var(--accent);border-color:var(--accent);color:#fff}
.note{margin-left:.6rem;font-size:13px;color:#8f1c13}
"""

SCRIPT = """
const cards = [...document.querySelectorAll('article')];
function show(route) {
  cards.forEach(c => c.hidden = route !== 'all' && c.dataset.route !== route);
  document.querySelectorAll('nav button').forEach(b => b.setAttribute('aria-pressed', b.dataset.filter === route));
  sessionStorage.setItem('filter', route);
}
show(sessionStorage.getItem('filter') || 'all');
document.addEventListener('input', ev => {
  const box = ev.target;
  box.closest('article').querySelector('.approve').textContent =
    box.value === box.defaultValue ? 'Approve' : 'Approve edited';
});
document.addEventListener('click', async ev => {
  if (ev.target.dataset.filter) return show(ev.target.dataset.filter);
  const action = ev.target.dataset.action; if (!action) return;
  const card = ev.target.closest('article'), note = card.querySelector('.note');
  try {
    const res = await fetch('/decide', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({id: card.dataset.id, action, seen: card.dataset.version,
                            text: card.querySelector('textarea').value})});
    if (res.ok) return location.reload();
    note.textContent = await res.text();
    if (res.status === 409) {
      const b = document.createElement('button');
      b.textContent = 'Load the new draft'; b.onclick = () => location.reload(); note.append(' ', b);
    }
  } catch (err) { note.textContent = 'Could not reach the queue. Is shadow.py still running?'; }
});
"""


def page(results, exported_at, log):
    e = html.escape
    done = latest_decisions(results, log)
    pending = [r for r in results if r["route"] != triage.NO_REPLY and r["id"] not in done]
    pending.sort(key=lambda r: (triage.PRIORITY_ORDER[r["priority"]], r["ticket"] or "~", r["id"]))
    cards = []
    for r in pending:
        why = "".join(f"<li>{e(x)}</li>" for x in r["reasons"])
        cards.append(
            f'<article class="p-{e(r["priority"])}" data-id="{e(r["id"])}" data-route="{e(r["route"])}" '
            f'data-version="{version(r["draft_reply"])}"><h2>{e(r["id"])} · {e(r["subject"])}</h2>'
            f'<p class="meta"><span class="tag">{e(triage.ROUTE_LABEL[r["route"]])}</span> {e(r["priority"])} · '
            f'received {e(r["received"][11:16])} · {e(r["ticket"] or "no ticket")} {e(r["ticket_status"] or "")}</p>'
            f'<blockquote>{e(r["body_redacted"])}</blockquote><ul>{why}</ul>'
            f'<textarea rows="7" aria-label="Reply to {e(r["id"])}" placeholder="No draft. Write the reply here.">'
            f'{e(r["draft_reply"] or "")}</textarea>'
            f'<button class="approve" data-action="approve">Approve</button> '
            f'<button data-action="reject">Reject draft</button><span class="note" role="status"></span></article>')
    stats = readiness(log)
    tiles = [(len(pending), "waiting for a person"),
             (sum(r["priority"] == "urgent" for r in pending), "urgent"),
             (len(done), "decided"),
             (f'{stats["unchanged"]}/{stats["decided"]}', "status replies approved unchanged"),
             ("Yes" if stats["ready"] else "Not yet", "ready to automate (7 clean days)")]
    filters = [("all", "All")] + [(k, triage.ROUTE_LABEL[k]) for k in (triage.ESCALATE, triage.REVIEW, triage.AUTO)]
    nav = "".join(
        f'<button data-filter="{k}">{e(label)} ({sum(k in ("all", r["route"]) for r in pending)})</button>'
        for k, label in filters)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Kelvin shadow queue</title>'
        f'<style>{STYLE}</style></head><body><header class="top"><div class="wrap"><h1>Kelvin support inbox</h1>'
        f'<p>Shadow mode: nothing is sent from this page. Ticket data exported {e(exported_at)}.</p></div></header>'
        '<main><section class="tiles">'
        + "".join(f'<div class="tile"><b>{e(str(v))}</b><span>{e(k)}</span></div>' for v, k in tiles)
        + f'</section><nav aria-label="Filter by route">{nav}</nav>'
        + ("".join(cards) or "<p>Queue is empty.</p>")
        + f'</main><script>{SCRIPT}</script></body></html>')


def make_server(load_state, log_path, port):
    """load_state() returns (results, exported_at) from the current data; it is called on every request."""
    class Handler(BaseHTTPRequestHandler):
        def send(self, code, body, kind="text/plain"):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def local_host(self):
            # Blocks DNS rebinding: another site's hostname pointed at 127.0.0.1.
            port = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            if not self.local_host() or self.path != "/":
                return self.send(404, "not found")
            try:
                results, exported_at = load_state()
            except (OSError, ValueError, KeyError):
                return self.send(503, "Could not read the inbox and ticket file.")
            self.send(200, page(results, exported_at, read_log(log_path)), "text/html")

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            # Read the body before any refusal: Windows resets the connection if it is left unread.
            body = self.rfile.read(length) if 0 < length <= MAX_BODY else b""
            # The JSON content type cannot be sent cross-site without a preflight, which we never grant.
            if not self.local_host() or self.path != "/decide" \
                    or self.headers.get("Content-Type") != "application/json":
                return self.send(403, "refused")
            try:
                if not body:
                    raise ValueError("request too large or empty")
                data = json.loads(body)
                if not isinstance(data, dict) or not isinstance(data.get("text", ""), str):
                    raise ValueError("bad request")
                try:
                    results, _ = load_state()
                except (OSError, ValueError, KeyError):
                    return self.send(503, "Could not read the ticket file. Nothing was logged.")
                record(results, log_path, data.get("id"), data.get("action"), data.get("text"),
                       seen=str(data.get("seen")))
            except Stale as err:
                return self.send(409, str(err))
            except ValueError as err:
                return self.send(400, str(err))
            self.send(200, "ok")

        def log_message(self, *args):
            pass

    return HTTPServer(("127.0.0.1", port), Handler)


def main():
    here = Path(__file__).parent
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--input", default=str(here / "data" / "client-inbox.json"))
    ap.add_argument("--log", default=str(here / "outputs" / "decisions.jsonl"))
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--contacts", help="ticket owners and senders; turns on the sender check")
    args = ap.parse_args()

    def load_state():
        inbox, tickets, exported_at = triage.load(args.input)
        return triage.run(inbox, tickets, triage.load_contacts(args.contacts)), exported_at

    load_state()  # fail at start-up, not on the first click, if a file is wrong
    server = make_server(load_state, args.log, args.port)
    print(f"Review queue on http://127.0.0.1:{server.server_address[1]}  (Ctrl+C to stop). Nothing is sent.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
