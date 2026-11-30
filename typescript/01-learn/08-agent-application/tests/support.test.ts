import assert from "node:assert/strict";
import test from "node:test";

import {
  checkpointSummary,
  createSupportCase,
  lookupOrder,
  normalizeOrderId,
} from "../src/support.js";
import { formatUiAction, parseUiAction } from "../src/ui-actions.js";
import { component } from "../src/ui.js";

test("normalizes order ids", () => {
  assert.equal(normalizeOrderId("ord 123"), "ORD-123");
  assert.equal(normalizeOrderId(" ORD_123 "), "ORD-123");
});

test("returns the known workshop order", () => {
  const record = lookupOrder("ORD-123");
  assert.equal("customer" in record ? record.customer : undefined, "Riley");
  assert.equal(record.status, "in transit");
  assert.equal(
    "expectedDelivery" in record ? record.expectedDelivery : undefined,
    "Friday",
  );
  assert.equal(
    record.nextAction,
    "Wait for the carrier update; contact support if it has not arrived by Saturday.",
  );
});

test("returns a stable not-found result", () => {
  assert.deepEqual(lookupOrder("ORD-999"), {
    orderId: "ORD-999",
    status: "not found",
    nextAction: "Ask the customer to confirm the order id.",
  });
});

test("builds the checkpoint summary", () => {
  assert.equal(
    checkpointSummary("ord 123"),
    "ORD-123 is in transit and is expected Friday.",
  );
});

test("creates a deterministic support case", () => {
  assert.deepEqual(createSupportCase("ord 123", "Package has not moved"), {
    caseId: "CASE-123",
    orderId: "ORD-123",
    status: "open",
    reason: "Package has not moved",
  });
});

test("round trips UI actions", () => {
  const action = parseUiAction(
    formatUiAction("create_support_case", {
      orderId: "ORD-123",
      reason: "Package has not moved",
    }),
  );
  assert.equal(action.name, "create_support_case");
  assert.equal(action.values.orderId, "ORD-123");
});

test("rejects malformed UI actions", () => {
  assert.throws(() => parseUiAction("[ui action] create_support_case []"));
  assert.throws(() => parseUiAction("[ui action] delete_everything {}"));
});

test("validates a status component", () => {
  assert.equal(
    component.parse({
      type: "status",
      orderId: "ORD-123",
      status: "in transit",
      expectedDelivery: "Friday",
      nextAction: "Wait for the carrier update.",
    }).type,
    "status",
  );
});

