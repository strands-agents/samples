import { tool } from "@strands-agents/sdk";
import { z } from "zod";

import { createSupportCase as createCase, lookupOrder } from "./support.js";

export const getOrderStatus = tool({
  name: "get_order_status",
  description: "Look up the current status and recommended next action for an order.",
  inputSchema: z.object({
    orderId: z.string().describe("Customer-facing order id, for example ORD-123"),
  }),
  callback: ({ orderId }) => lookupOrder(orderId),
});

export const createSupportCase = tool({
  name: "create_support_case",
  description: "Escalate a known order to a human support queue.",
  inputSchema: z.object({
    orderId: z.string().describe("Customer-facing order id, for example ORD-123"),
    reason: z.string().describe("Short explanation of why the customer needs human support"),
  }),
  callback: ({ orderId, reason }) => createCase(orderId, reason),
});

