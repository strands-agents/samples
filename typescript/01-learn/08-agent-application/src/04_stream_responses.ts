import { Agent, BedrockModel } from "@strands-agents/sdk";

import { getOrderStatus } from "./tools.js";

async function main(): Promise<void> {
  const agent = new Agent({
    model: new BedrockModel({
      modelId: process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
    }),
    systemPrompt:
      "You are a concise support-triage assistant. Use get_order_status before discussing an order.",
    tools: [getOrderStatus],
    printer: false,
  });

  for await (const event of agent.stream(
    "Give Riley a two-sentence update for order ORD-123 and the next action.",
  )) {
    if (
      event.type === "modelStreamUpdateEvent" &&
      event.event.type === "modelContentBlockDeltaEvent" &&
      event.event.delta.type === "textDelta"
    ) {
      process.stdout.write(event.event.delta.text);
    }
  }
  process.stdout.write("\n");
}

main().catch((error: unknown) => {
  console.error(error);
  process.exitCode = 1;
});

