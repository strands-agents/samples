import { Agent, BedrockModel } from "@strands-agents/sdk";

import { getOrderStatus } from "./tools.js";

const agent = new Agent({
  model: new BedrockModel({
    modelId:
      process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
  }),
  tools: [getOrderStatus],
  printer: false,
});

const result = await agent.invoke("Check ORD-123 and give the next action.");

console.log("Response:", result.toString());
console.log(
  "Metrics:",
  JSON.stringify(result.metrics?.toJSON() ?? {}, null, 2),
);
console.log(
  "Traces:",
  JSON.stringify(result.traces?.map((trace) => trace.toJSON()) ?? [], null, 2),
);
