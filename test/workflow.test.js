import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { processInbox } from "../src/workflow.js";

const sample = JSON.parse(await readFile(new URL("../data/sample.json", import.meta.url), "utf8"));
const rows = processInbox(sample);
const byId = Object.fromEntries(rows.map(row => [row.id, row]));

test("all 24 messages receive a review route with no sensitive text echoed", () => {
  assert.equal(rows.length, 24);
  assert.equal(new Set(rows.map(r => r.id)).size, 24);
  assert.ok(rows.every(r => r.requires_human_review));
  assert.equal(byId.m08.route, "privacy");
  assert.equal(byId.m08.draft, null);
  assert.equal(byId.m11.route, "urgent_safety");
  assert.equal(byId.m03.route, "complaint");
  assert.equal(byId.m20.route, "complaint");
  assert.doesNotMatch(JSON.stringify(rows), /4521|8890|1234|\+91|90000/);
});

test("status drafts use exact matches and never invent dates or merge repeats", () => {
  assert.equal(byId.m14.route, "lookup_needed");
  assert.equal(byId.m14.draft, null);
  assert.equal(byId.m07.route, "repeat_followup");
  assert.equal(byId.m15.route, "repeat_followup");
  assert.equal(byId.m22.route, "repeat_followup");
  assert.match(byId.m10.draft, /No visit time/);
  assert.match(byId.m04.draft, /No visit time/);
  assert.match(byId.m17.draft, /2026-12-12/);
  assert.equal(byId.m13.draft, null);
  assert.equal(byId.m02.route, "billing");
});

test("safety overrides a valid scheduled ticket and ambiguous references fail closed", () => {
  const messages = [
    { id: "a", subject: "SR-40144", body: "Burning smell" },
    { id: "b", subject: "Status", body: "SR-40112 or SR-40144?" }
  ];
  const result = processInbox({ ...sample, inbox: messages });
  assert.equal(result[0].route, "urgent_safety");
  assert.equal(result[1].route, "lookup_needed");
  assert.equal(result[1].draft, null);
});
