# Kelvin support review queue

A local, deterministic first pass for the fictional Kelvin Home Appliances inbox. It routes each message and drafts a response for routine service-status questions using only an exact ticket match. Every row requires human review. Nothing connects to or sends email.

## Streamlit review dashboard

The dashboard runs the same JavaScript workflow through a local Node.js bridge. It provides route filters, masked source previews, editable drafts, review dispositions and a JSON export. It never sends email.

Requirements are Node.js 20+ and Python 3.11+. In a Python virtual environment, run

~~~sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
~~~

Open the local URL printed by Streamlit. The fictional sample loads by default. An optional JSON upload must follow the schema in [data/sample.json](data/sample.json). Use fictional data only for this demo. Masking is best effort and the app is not a production privacy boundary.

Reviews are held in the current Streamlit session. Export the queue before closing the tab. The export includes edited drafts and notes, so check it before sharing. There is no durable storage, authentication or live ticket connection.

Run the additional Python checks from the repository root

~~~sh
python -m unittest discover -s test -p "test_*.py"
~~~

## Command-line workflow

Install Node.js 20 or newer. No API key or dependencies are required.

~~~sh
npm run demo
npm test
~~~

The first command writes [all 24 results](output/review-queue.json). The second runs the tests. You can inspect the input in [data/sample.json](data/sample.json). The supplied example's identity number and phone number were replaced with placeholders before committing.

## How to review

Open the queue and check each row's route, reason and draft. For status drafts, compare the cited export timestamp and ticket reference with the live service system before sending. A scheduled slot is a snapshot, not a guarantee. A repeated reference is a possible follow-up, not proof of a shared sender. Check the actual email thread. Rows without drafts go to the relevant team. Safety and privacy rows need priority handling.

Routes cover status drafts, repeat follow-ups, complaints, safety, privacy, service changes, billing, accounts, commercial outreach, booking and lookup failures. Unrecognized requests go to manual review. The workflow never cancels a booking, promises a refund or sends a reply.

## Design and limits

- Rules recognize a small set of English and Hinglish phrases. They are deliberately narrow and need evaluation on a larger, labeled sample.
- Only a full five-digit SR reference can match. Partial or multiple references are never guessed. Duplicate ticket records and duplicate message IDs stop the run.
- Drafts use structured export fields and fixed text. Raw email bodies are never copied into output. The local fixture still contains fictional message text and should not be used as a pattern for storing real inboxes.
- The export is dated 11 December at 07:00. Its slot times are shown as recorded; the export does not specify a slot timezone. There is no sender identity, live availability, order or payment feed.
- No model API is used. There are no credentials, external calls or mail-sending capabilities.

## Files

- `src/workflow.js` contains routing and draft generation.
- `src/cli.js` reads the fixture and writes the queue.
- `test/workflow.test.js` checks sensitive cases, exact matching and repeat handling.
- [Client note](CLIENT_NOTE.md) explains the proposed rollout.

## One thing I would change

Replace the static export with an authenticated, read-only live ticket lookup and record its freshness. Then evaluate the draft and routing decisions against reviewer labels before considering any narrowly scoped automatic sending.
