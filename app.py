"""Streamlit dashboard for supervised support review."""
import hashlib
import json
from collections import Counter

import streamlit as st

from review_support import (
    ROOT, DISPOSITIONS, MAX_BYTES, load_input, make_export, redact_source, run_workflow,
)

st.set_page_config(page_title="Kelvin Support Review", page_icon="📬", layout="wide")
st.title("Kelvin support review")
st.caption("Supervised review workspace · No email is sent from this dashboard.")

with st.sidebar:
    st.header("Data source")
    upload = st.file_uploader("Optional inbox JSON", type=["json"],
                              help="Use the same schema as data/sample.json. Avoid real customer data in this demo.")
    st.caption("Without a file, the fictional sample is used. Uploaded data stays in this app session.")
    st.divider()
    st.caption("Review decisions live in the current session. Export them before closing the tab.")

raw = upload.getvalue() if upload is not None else (ROOT / "data" / "sample.json").read_bytes()
fingerprint = hashlib.sha256(raw).hexdigest()
if st.session_state.get("source_fingerprint") != fingerprint:
    try:
        data = load_input(raw)
        rows = run_workflow(data)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    st.session_state["source_fingerprint"] = fingerprint
    st.session_state["review_rows"] = rows
    st.session_state["review_data"] = data
    st.session_state["reviews"] = {}

data = st.session_state["review_data"]
rows = st.session_state["review_rows"]
reviews = st.session_state["reviews"]
counts = Counter(row["route"] for row in rows)
reviewed = sum(v["disposition"] != "Pending" for v in reviews.values())
a, b, c, d = st.columns(4)
a.metric("Messages", len(rows))
b.metric("Status drafts", counts["status_draft"])
c.metric("Safety / privacy", counts["urgent_safety"] + counts["privacy"])
d.metric("Reviewed", f"{reviewed}/{len(rows)}")

st.subheader("Review queue")
st.caption("Drafts use the ticket export. Verify the live service record before sending through your inbox.")
routes = ["All"] + sorted(counts)
f1, f2 = st.columns([2, 1])
route = f1.selectbox("Route", routes, key="route_filter_" + fingerprint)
pending = f2.checkbox("Pending only", key="pending_filter_" + fingerprint)
visible = [
    r for r in rows
    if (route == "All" or r["route"] == route)
    and (not pending or reviews.get(r["id"], {}).get("disposition", "Pending") == "Pending")
]
if visible:
    st.dataframe(
        [{"Message": r["id"], "Route": r["route"], "Ticket": r["ticket"],
          "Review": reviews.get(r["id"], {}).get("disposition", "Pending")}
         for r in visible],
        hide_index=True,
    )
    ids = [r["id"] for r in visible]
    selected = st.selectbox("Open message", ids, key="selected_" + fingerprint + "_" + route + str(pending))
    row = next(r for r in visible if r["id"] == selected)
    message = next(m for m in data["inbox"] if m["id"] == selected)
    saved = reviews.get(selected, {})
    st.divider()
    st.subheader(f"{selected} · {row['route']}")
    st.write(row["reason"])
    if row["evidence"]:
        st.caption("Export timestamp: " + row["evidence"]["exported_at"])
    with st.expander("Source message (masked where possible)", expanded=True):
        st.text(redact_source(message, row["route"]))
        st.caption("Masking is best effort. Use the approved inbox for sensitive source material.")
    key = fingerprint + "_" + selected
    with st.form("review_" + key):
        if row["route"] == "privacy":
            draft = ""
            st.info("Draft editing is disabled for privacy cases. Escalate through the approved process.")
        else:
            draft = st.text_area("Draft for review", value=saved.get("draft") or row["draft"] or "",
                                 height=130, key="draft_" + key,
                                 help="Check facts against the live system before using this draft.")
        disposition = st.selectbox("Review disposition", DISPOSITIONS,
                                   index=DISPOSITIONS.index(saved.get("disposition", "Pending")),
                                   key="disposition_" + key)
        note = st.text_input("Reviewer note", value=saved.get("note", ""), key="note_" + key,
                             help="Do not include personal or sensitive information.")
        submitted = st.form_submit_button("Save review")
    if submitted:
        st.session_state["reviews"][selected] = {
            "draft": draft, "disposition": disposition, "note": note,
        }
        st.success("Review saved for this session.")
        st.rerun()
else:
    st.info("No messages match the current filters.")

st.divider()
st.download_button(
    "Export review queue (JSON)",
    json.dumps(make_export(rows, reviews), ensure_ascii=False, indent=2),
    file_name="review-queue-reviewed.json", mime="application/json",
    help="Includes drafts and reviewer notes. Check for sensitive information before sharing.",
)
