"""Local FastAPI service for the support review workflow."""
import json

from fastapi import FastAPI, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from review_support import MAX_BYTES, ROOT, load_input, run_workflow

app = FastAPI(title="Kelvin Support Review API", version="1.0.0")


@app.get("/health")
def health():
    return {"service": "kelvin-support-review", "status": "ok"}


@app.get("/sample")
def sample():
    return json.loads((ROOT / "data" / "sample.json").read_text(encoding="utf-8"))


@app.post("/process", openapi_extra={
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "required": ["inbox", "open_tickets_export"],
                    "properties": {
                        "inbox": {"type": "array", "items": {"type": "object", "properties": {
                            "id": {"type": "string"}, "subject": {"type": "string"},
                            "body": {"type": "string"},
                        }, "required": ["id", "subject", "body"]}},
                        "open_tickets_export": {"type": "object", "properties": {
                            "exported_at": {"type": "string", "format": "date-time"},
                            "tickets": {"type": "array", "items": {"type": "object"}},
                        }, "required": ["exported_at", "tickets"]},
                    },
                },
                "example": {
                    "inbox": [{"id": "demo1", "subject": "Service status", "body": "Status of SR-40112?"}],
                    "open_tickets_export": {
                        "exported_at": "2026-12-11T07:00:00+05:30",
                        "tickets": [{"ticket": "SR-40112", "status": "scheduled",
                                     "visit_date": "2026-12-11", "slot": "10:00-13:00"}],
                    },
                },
            },
        },
    },
})
async def process(request: Request):
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > MAX_BYTES:
            raise HTTPException(status_code=413, detail="JSON exceeds the 2 MB limit.")
        chunks.extend(chunk)
    try:
        data = load_input(bytes(chunks))
        return await run_in_threadpool(run_workflow, data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
