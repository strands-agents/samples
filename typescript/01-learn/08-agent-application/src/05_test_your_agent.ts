import assert from "node:assert/strict";

import { checkpointSummary, lookupOrder, normalizeOrderId } from "./support.js";

assert.equal(normalizeOrderId("ord 123"), "ORD-123");
assert.equal(lookupOrder("ORD-123").status, "in transit");
assert.equal(
  checkpointSummary("ORD-123"),
  "ORD-123 is in transit and is expected Friday.",
);

console.log("All deterministic Build a Support Agent, End to End checks passed.");
