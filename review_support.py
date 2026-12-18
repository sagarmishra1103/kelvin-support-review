"""Local helpers for the Streamlit review dashboard."""
import json
import re
from datetime import date, datetime
from pathlib import Path
from urllib import error, request

from workflow import process_inbox

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 2_000_000
DISPOSITIONS = ("Pending", "Reviewed", "Needs follow-up")


def validate_input(data):
    """Validate fields used by the workflow and drafts before processing."""
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")
    inbox = data.get("inbox")
    snapshot = data.get("open_tickets_export")
    if not isinstance(inbox, list) or not isinstance(snapshot, dict):
        raise ValueError("Expected inbox and open_tickets_export.")
    if len(inbox) > 5000 or not isinstance(snapshot.get("tickets"), list):
        raise ValueError("Invalid inbox size or ticket list.")
    if len(snapshot["tickets"]) > 10000:
        raise ValueError("Ticket list is too large.")
    try:
        stamp = datetime.fromisoformat(snapshot["exported_at"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError()
    except (KeyError, TypeError, AttributeError, ValueError):
        raise ValueError("Export timestamp must include a timezone.") from None
    ids = set()
    for message in inbox:
        if not isinstance(message, dict):
            raise ValueError("Invalid inbox message.")
        mid = message.get("id")
        if not isinstance(mid, str) or not re.fullmatch(r"[\w-]{1,80}", mid) or mid in ids:
            raise ValueError("Message IDs must be unique and contain only letters, numbers, _ or -.")
        ids.add(mid)
        if any(not isinstance(message.get(k), str) or len(message[k]) > 50000
               for k in ("subject", "body")):
            raise ValueError("Each message needs a subject and body of reasonable length.")
    refs = set()
    for ticket in snapshot["tickets"]:
        if not isinstance(ticket, dict):
            raise ValueError("Invalid ticket record.")
        ref = ticket.get("ticket")
        if not isinstance(ref, str) or not re.fullmatch(r"SR-\d+", ref, re.I) or ref.upper() in refs:
            raise ValueError("Ticket references must be valid and unique.")
        refs.add(ref.upper())
        if not isinstance(ticket.get("status"), str):
            raise ValueError("Each ticket needs a status.")
        if ticket["status"] == "scheduled":
            try:
                if not isinstance(ticket["visit_date"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", ticket["visit_date"]):
                    raise ValueError()
                date.fromisoformat(ticket["visit_date"])
                slot = ticket["slot"]
                if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d", slot):
                    raise ValueError()
            except (KeyError, TypeError, ValueError):
                raise ValueError("Scheduled tickets need an ISO date and HH:MM-HH:MM slot.") from None
    return data


def load_input(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("The JSON file exceeds the 2 MB limit.")
    try:
        data = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("The file must contain valid UTF-8 JSON.") from None
    return validate_input(data)


def run_workflow(data):
    return process_inbox(validate_input(data))


def request_workflow(data, port=8000):
    """Call the local FastAPI service without transmitting data off the PC."""
    import os
    port = int(os.environ.get("KELVIN_API_PORT", port))
    if not 1024 <= port <= 65535:
        raise ValueError("Invalid local API port.")
    payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        f"http://127.0.0.1:{port}/process", data=payload,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with request.urlopen(req, timeout=30) as response:
            return json.load(response)
    except (error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        raise ValueError("The local API could not process the request. Start the app with python run.py.") from None


def redact_source(message, route):
    """Best-effort masking for review display. Privacy cases are fully hidden."""
    if route == "privacy":
        return "Sensitive source hidden. Review in the approved inbox."
    text = message["subject"] + "\n\n" + message["body"]
    text = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "[EMAIL REDACTED]", text)
    text = re.sub(r"(?<!\w)\+?\d(?:[\d ()-]*\d){9,}(?!\w)", "[NUMBER REDACTED]", text)
    return text


def make_export(rows, reviews):
    """Export review decisions without copying original message bodies."""
    return [
        {
            **row,
            "review": {
                "disposition": reviews.get(row["id"], {}).get("disposition", "Pending"),
                "reviewed_draft": reviews.get(row["id"], {}).get("draft", row["draft"]),
                "note": reviews.get(row["id"], {}).get("note", ""),
            },
        }
        for row in rows
    ]
