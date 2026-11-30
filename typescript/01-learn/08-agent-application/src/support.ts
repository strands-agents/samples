export interface OrderRecord {
  orderId: string;
  customer: string;
  status: string;
  expectedDelivery: string;
  nextAction: string;
}

export interface SupportCase {
  caseId: string;
  orderId: string;
  status: "open";
  reason: string;
}

const orders: Record<string, OrderRecord> = {
  "ORD-123": {
    orderId: "ORD-123",
    customer: "Riley",
    status: "in transit",
    expectedDelivery: "Friday",
    nextAction: "Wait for the carrier update; contact support if it has not arrived by Saturday.",
  },
};

export function normalizeOrderId(orderId: string): string {
  const compact = orderId.trim().toUpperCase().replaceAll("_", "-").replaceAll(" ", "-");
  if (compact.startsWith("ORD") && !compact.startsWith("ORD-")) {
    return `ORD-${compact.slice(3).replace(/^-+/, "")}`;
  }
  return compact;
}

export function lookupOrder(orderId: string): OrderRecord | {
  orderId: string;
  status: "not found";
  nextAction: string;
} {
  const normalized = normalizeOrderId(orderId);
  return orders[normalized] ?? {
    orderId: normalized,
    status: "not found",
    nextAction: "Ask the customer to confirm the order id.",
  };
}

export function checkpointSummary(orderId: string): string {
  const record = lookupOrder(orderId);
  const expectedDelivery = "expectedDelivery" in record ? record.expectedDelivery : "on an unknown date";
  return `${record.orderId} is ${record.status} and is expected ${expectedDelivery}.`;
}

export function createSupportCase(orderId: string, reason: string): SupportCase {
  const record = lookupOrder(orderId);
  if (record.status === "not found") {
    throw new Error("Confirm the order id before creating a support case.");
  }
  const cleanReason = reason.trim();
  if (!cleanReason) {
    throw new Error("A support case needs a reason.");
  }
  return {
    caseId: "CASE-123",
    orderId: record.orderId,
    status: "open",
    reason: cleanReason,
  };
}

