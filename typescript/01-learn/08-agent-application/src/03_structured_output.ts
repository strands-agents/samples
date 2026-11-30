import { Agent, BedrockModel } from "@strands-agents/sdk";
import { z } from "zod";

import { getOrderStatus } from "./tools.js";

const supportTriageSchema = z.object({
  customer: z.string().describe("Customer name"),
  orderId: z.string().describe("Normalized order id"),
  status: z.string().describe("Current order status"),
  nextAction: z.string().describe("Recommended customer action"),
});

async function main(): Promise<void> {
  const agent = new Agent({
    model: new BedrockModel({
      modelId: process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
    }),
    systemPrompt: "Use the order tool, then return a concise support triage record.",
    tools: [getOrderStatus],
    printer: false,
  });

  const result = await agent.invoke(
    "Create a support triage record for Riley and order ORD-123.",
    { structuredOutputSchema: supportTriageSchema },
  );
  if (!result.structuredOutput) {
    throw new Error("The model did not return structured output");
  }
  console.log(JSON.stringify(result.structuredOutput, null, 2));
}

main().catch((error: unknown) => {
  console.error(error);
  process.exitCode = 1;
});

