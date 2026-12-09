import { tool } from "@strands-agents/sdk";
import { z } from "zod";

import { createWorkshopAgent } from "./agent-factory.js";

const loadSupportHistory = tool({
  name: "load_support_history",
  description: "Load the complete support history for an order.",
  inputSchema: z.object({ orderId: z.string() }),
  callback: ({ orderId }) => ({
    orderId,
    events: Array.from(
      { length: 120 },
      (_, index) =>
        `Event ${index + 1}: carrier scan recorded for ${orderId} at checkpoint ${index + 1}.`,
    ),
  }),
});

const agent = await createWorkshopAgent({
  systemPrompt:
    "Always call load_support_history before summarizing an order. Keep the final reply to one sentence.",
  tools: [loadSupportHistory],
  contextManager: "auto",
  printer: false,
});

const result = await agent.invoke(
  "Load the full history for ORD-123 and summarize the latest state.",
);
const serializedMessages = JSON.stringify(
  agent.messages.map((message) => message.toJSON()),
);
const offloaded = serializedMessages.includes('"offloaded":');

console.log(result.toString());
console.log(`Messages retained: ${agent.messages.length}`);
console.log("Large tool result offloaded:", offloaded);
