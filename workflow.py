"""Deterministic support routing and grounded draft generation."""
import re
from typing import Any

FLAGS = re.IGNORECASE | re.ASCII
TICKET_PATTERN = re.compile(r"\bSR[\s-]*(\d+)\b", FLAGS)
STATUS_INTENT = re.compile(
    r"\b(status|update|when|kab|hoga|confirm|confirmed|date|scheduled|technician|visit|come)\b", FLAGS
)


class InboxProcessor:
    """Process one ordered inbox against one validated ticket snapshot.

    The index and seen references belong to this instance, so separate requests
    cannot affect each other's repeat detection.
    """

    # Order matters: safety and privacy take priority over routine requests.
    RULES = (
        (re.compile(r"\b(aadhaar|aadhar|passport|social security)\b|\b\d{4}[ -]?\d{4}[ -]?\d{4}\b", FLAGS),
         "privacy", "Sensitive identity data: restrict access and follow the privacy process.", None),
        (re.compile(r"\b(burning|smoke|sparks|electric shock|fire|gas leak)\b", FLAGS),
         "urgent_safety", "Potential appliance hazard: urgent specialist review.",
         "Please keep the appliance unplugged and do not use it. Our service team should review this urgently."),
        (re.compile(r"\b(consumer forum|rude|rushed|extra in cash|third visit|leaking again)\b", FLAGS),
         "complaint", "Complaint or alleged misconduct: route to a supervisor.", None),
        (re.compile(r"\b(cancel|cancellation)\b", FLAGS),
         "service_change", "Cancellation requested: verify and action in the service system.", None),
        (re.compile(r"\b(refund|money back)\b", FLAGS),
         "billing", "Refund status requires the order and payments systems.", None),
        (re.compile(r"\b(invoice|payment reminder)\b", FLAGS),
         "accounts", "Possible supplier invoice: route to accounts.", None),
        (re.compile(r"\b(partnership|platform|demo)\b", FLAGS),
         "non_support", "Commercial outreach: route out of the support queue.", None),
        (re.compile(r"\b(installation|install)\b", FLAGS),
         "booking", "New installation: confirm the booking process with the team.", None),
    )

    def __init__(self, data: dict[str, Any]) -> None:
        snapshot = data["open_tickets_export"]
        self._tickets = {ticket["ticket"].upper(): ticket for ticket in snapshot["tickets"]}
        self._exported_at = snapshot["exported_at"]
        self._inbox = data["inbox"]
        self._seen: set[str] = set()

    def process(self) -> list[dict[str, Any]]:
        self._seen.clear()
        return [self._process_message(message) for message in self._inbox]

    def _process_message(self, message: dict[str, Any]) -> dict[str, Any]:
        text = message["subject"] + "\n" + message["body"]
        refs = list(dict.fromkeys("SR-" + m.group(1) for m in TICKET_PATTERN.finditer(text)))
        ref = refs[0] if len(refs) == 1 else None
        repeat = ref is not None and ref in self._seen
        if ref:
            self._seen.add(ref)

        def result(route: str, reason: str, draft: str | None = None,
                   evidence: dict[str, str] | None = None) -> dict[str, Any]:
            return {
                "id": message["id"], "route": route, "reason": reason,
                "ticket": ref, "draft": draft, "evidence": evidence,
                "requires_human_review": True,
            }

        for pattern, route, reason, draft in self.RULES:
            if pattern.search(text):
                return result(route, reason, draft)

        if len(refs) != 1 or not re.fullmatch(r"SR-\d{5}", ref or "", re.ASCII):
            return result("lookup_needed", "Missing, ambiguous or incomplete service reference; do not guess.")
        if not STATUS_INTENT.search(text):
            return result("manual_review", "Request intent needs human review.")
        if repeat:
            return result("repeat_followup", "Earlier message mentions the same ticket; check the conversation and current status.")
        ticket = self._tickets.get(ref)
        if ticket is None:
            return result("lookup_needed", "No exact ticket in the export.")

        evidence = {"source": "ticket_export", "exported_at": self._exported_at}
        status = ticket["status"]
        if status == "scheduled" and ticket.get("visit_date") and ticket.get("slot"):
            draft = (f"For {ref}, the service export lists a visit on {ticket['visit_date']} "
                     f"between {ticket['slot']}. This is the schedule on record; we can check for any changes.")
            return result("status_draft", "Scheduled in the snapshot; verify before sending.", draft, evidence)
        if status == "awaiting_part":
            return result("status_draft", "Awaiting a part; no visit time in the snapshot.",
                          f"For {ref}, the service export shows that a part is pending. No visit time is listed yet.",
                          evidence)
        if status == "unassigned":
            return result("status_draft", "Unassigned in the snapshot; no visit time is confirmed.",
                          f"For {ref}, the service export shows the request is awaiting assignment. No visit time is listed yet.",
                          evidence)
        return result("manual_review", "Ticket state needs a specialist or additional verification.", evidence=evidence)


def process_inbox(data: dict[str, Any]) -> list[dict[str, Any]]:
    return InboxProcessor(data).process()
