// Local bridge for the Streamlit dashboard. Read JSON from stdin, write JSON to stdout.
import { processInbox } from "./workflow.js";

try {
  process.stdin.setEncoding("utf8");
  let input = "";
  for await (const chunk of process.stdin) {
    input += chunk;
    if (input.length > 5_000_000) throw new Error("Input too large");
  }
  const results = processInbox(JSON.parse(input));
  process.stdout.write(JSON.stringify(results));
} catch {
  // Do not print input or exception details, which could contain customer data.
  process.stderr.write("Invalid inbox or ticket export.\n");
  process.exitCode = 1;
}
