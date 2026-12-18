# Kelvin Support Review

A Python support-review prototype with a FastAPI service and Streamlit dashboard. It processes the fictional 24-message inbox, routes exceptions and drafts routine status replies from the ticket snapshot. Nothing sends email.

## Run locally

Use Python 3.11 or newer. Create and activate a virtual environment, then install the dependencies.

~~~sh
python -m venv .venv
~~~

On Windows PowerShell, activate it with `.\.venv\Scripts\Activate.ps1`. On macOS or Linux, use `source .venv/bin/activate`. You can also invoke the virtual environment's Python directly.

~~~sh
python -m pip install -r requirements.txt
python run.py
~~~

The launcher starts FastAPI at http://127.0.0.1:8000 and Streamlit at http://127.0.0.1:8501, then opens the dashboard. Press Ctrl+C to stop both. Use `python run.py --help` for port options and `--no-browser` for a headless launch.

## Review and verify

Filter the queue by route, open a message, check its source and export timestamp, edit the draft and save a review decision. Export the JSON before closing the session. Decisions are held in memory and are not shared between sessions. Use fictional data only. Source masking is best effort.

The API's interactive documentation is at http://127.0.0.1:8000/docs. `GET /health` checks the service, `GET /sample` returns the fictional input, and `POST /process` accepts the same JSON schema as [data/sample.json](data/sample.json). Both services bind to loopback.

~~~sh
python demo.py
python -m unittest discover -s test -p "test_*.py"
~~~

The demo regenerates [all 24 results](output/review-queue.json). Tests cover the API, routing, privacy, repeat handling, snapshot parity and Streamlit interactions.

## Design and limits

- `workflow.py` contains a request-scoped `InboxProcessor`. It indexes tickets once, uses precompiled routing patterns and tracks repeated references in inbox order.
- `review_support.py` validates input, masks source previews and builds review exports. `api.py` exposes the workflow. `app.py` calls the local API for review results.
- Only exact five-digit service references can produce status drafts. Repeated references require thread review. Safety, privacy, complaints, billing and changes go to people.
- The export is a 07:00 snapshot from 11 December. A slot is not a live technician confirmation. Sender identity, payment data and live service access are unavailable.
- No model API, credentials, email integration or automatic sending is included. The supplied phone and identity numbers were replaced with placeholders in the fixture.
- This local prototype has no authentication or durable review storage. Add access controls, audit logging and retention controls before handling real customer data.

[Client note](CLIENT_NOTE.md) describes the supervised pilot and next steps.

## One thing I would change

Replace the static export with an authenticated, read-only live ticket lookup and record its freshness. Evaluate routing and draft corrections with the team's labels before enabling any narrowly scoped automatic sending.
