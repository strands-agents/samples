import { HumanInTheLoop } from "@strands-agents/sdk/vended-interventions/hitl";

import { createWorkshopAgent } from "./agent-factory.js";
import { createSupportCase, getOrderStatus } from "./tools.js";

const approval = new HumanInTheLoop({
  allowedTools: ["get_order_status"],
  ask: async (prompt) => {
    console.log(`Approval requested:\n${prompt}`);
    return process.env.APPROVE_SUPPORT_CASE === "1" ? "yes" : "no";
  },
});

const agent = await createWorkshopAgent({
  tools: [getOrderStatus, createSupportCase],
  interventions: [approval],
  printer: false,
});

const result = await agent.invoke(
  "Check ORD-123, then create a support case because the package is late.",
);

console.log(result.toString());
console.log(
  process.env.APPROVE_SUPPORT_CASE === "1"
    ? "The operator approved the write action."
    : "The operator denied the write action. Set APPROVE_SUPPORT_CASE=1 to approve it.",
);
