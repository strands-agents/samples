import { Agent, BedrockModel } from "@strands-agents/sdk";
import { HumanInTheLoop } from "@strands-agents/sdk/vended-interventions/hitl";

import { createSupportCase, getOrderStatus } from "./tools.js";

const approval = new HumanInTheLoop({
  allowedTools: ["get_order_status"],
  ask: async (prompt) => {
    console.log(`Approval requested:\n${prompt}`);
    return process.env.APPROVE_SUPPORT_CASE === "1" ? "yes" : "no";
  },
});

const agent = new Agent({
  model: new BedrockModel({
    modelId:
      process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
  }),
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
