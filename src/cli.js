import { readFile, writeFile, mkdir } from "node:fs/promises";
import { processInbox } from "./workflow.js";

const input = new URL("../data/sample.json", import.meta.url);
const output = new URL("../output/review-queue.json", import.meta.url);
const data = JSON.parse(await readFile(input, "utf8"));
const results = processInbox(data);
await mkdir(new URL("../output/", import.meta.url), { recursive: true });
await writeFile(output, JSON.stringify(results, null, 2) + "\n", "utf8");
const counts = Object.create(null);
for (const row of results) counts[row.route] = (counts[row.route] ?? 0) + 1;
console.log("Reviewed " + results.length + " messages. Output: output/review-queue.json");
console.log(JSON.stringify(counts, null, 2));
