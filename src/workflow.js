// Deterministic, local review support. Nothing in this module sends mail.
const ticketPattern = /\bSR[\s-]*(\d+)\b/gi;

export function processInbox({ inbox, open_tickets_export: snapshot }) {
  if (!Array.isArray(inbox) || !Array.isArray(snapshot?.tickets) || !snapshot.exported_at) {
    throw new Error("Expected inbox and a timestamped ticket export");
  }
  const tickets = new Map();
  for (const ticket of snapshot.tickets) {
    const key = ticket.ticket?.toUpperCase();
    if (!/^SR-\d+$/.test(key ?? "") || tickets.has(key)) {
      throw new Error("Invalid or duplicate ticket in export");
    }
    tickets.set(key, ticket);
  }
  const seen = new Set();
  const messageIds = new Set();
  return inbox.map(message => {
    if (!message.id || messageIds.has(message.id) ||
        typeof message.subject !== "string" || typeof message.body !== "string") {
      throw new Error("Invalid or duplicate inbox message");
    }
    messageIds.add(message.id);
    const text = message.subject + "\n" + message.body;
    const refs = [...new Set([...text.matchAll(ticketPattern)].map(m => "SR-" + m[1]))];
    const ref = refs.length === 1 ? refs[0] : null;
    const repeat = ref !== null && seen.has(ref);
    if (ref) seen.add(ref);
    const result = (route, reason, draft = null, evidence = null) => ({
      id: message.id, route, reason, ticket: ref,
      draft, evidence, requires_human_review: true
    });

    // Inspect content before looking up tickets. Never copy free text into drafts.
    if (/\b(aadhaar|aadhar|passport|social security)\b|\b\d{4}[ -]?\d{4}[ -]?\d{4}\b/i.test(text)) {
      return result("privacy", "Sensitive identity data: restrict access and follow the privacy process.");
    }
    if (/\b(burning|smoke|sparks|electric shock|fire|gas leak)\b/i.test(text)) {
      return result("urgent_safety", "Potential appliance hazard: urgent specialist review.",
        "Please keep the appliance unplugged and do not use it. Our service team should review this urgently.");
    }
    if (/\b(consumer forum|rude|rushed|extra in cash|third visit|leaking again)\b/i.test(text)) {
      return result("complaint", "Complaint or alleged misconduct: route to a supervisor.");
    }
    if (/\b(cancel|cancellation)\b/i.test(text)) {
      return result("service_change", "Cancellation requested: verify and action in the service system.");
    }
    if (/\b(refund|money back)\b/i.test(text)) {
      return result("billing", "Refund status requires the order and payments systems.");
    }
    if (/\b(invoice|payment reminder)\b/i.test(text)) {
      return result("accounts", "Possible supplier invoice: route to accounts.");
    }
    if (/\b(partnership|platform|demo)\b/i.test(text)) {
      return result("non_support", "Commercial outreach: route out of the support queue.");
    }
    if (/\b(installation|install)\b/i.test(text)) {
      return result("booking", "New installation: confirm the booking process with the team.");
    }
    if (refs.length !== 1 || !/^SR-\d{5}$/.test(ref ?? "")) {
      return result("lookup_needed", "Missing, ambiguous or incomplete service reference; do not guess.");
    }
    if (!/\b(status|update|when|kab|hoga|confirm|confirmed|date|scheduled|technician|visit|come)\b/i.test(text)) {
      return result("manual_review", "Request intent needs human review.");
    }
    if (repeat) {
      return result("repeat_followup", "Earlier message mentions the same ticket; check the conversation and current status.");
    }
    const ticket = tickets.get(ref);
    if (!ticket) return result("lookup_needed", "No exact ticket in the export.");
    const evidence = { source: "ticket_export", exported_at: snapshot.exported_at };
    if (ticket.status === "scheduled" && ticket.visit_date && ticket.slot) {
      return result("status_draft", "Scheduled in the snapshot; verify before sending.",
        "For " + ref + ", the service export lists a visit on " + ticket.visit_date +
        " between " + ticket.slot + ". This is the schedule on record; we can check for any changes.",
        evidence);
    }
    if (ticket.status === "awaiting_part") {
      return result("status_draft", "Awaiting a part; no visit time in the snapshot.",
        "For " + ref + ", the service export shows that a part is pending. No visit time is listed yet.",
        evidence);
    }
    if (ticket.status === "unassigned") {
      return result("status_draft", "Unassigned in the snapshot; no visit time is confirmed.",
        "For " + ref + ", the service export shows the request is awaiting assignment. No visit time is listed yet.",
        evidence);
    }
    return result("manual_review", "Ticket state needs a specialist or additional verification.", null, evidence);
  });
}
