import {
  Agent,
  BedrockModel,
  ConstantBackoff,
  DefaultModelRetryStrategy,
} from "@strands-agents/sdk";

import { getOrderStatus } from "./tools.js";

const retryStrategy = new DefaultModelRetryStrategy({
  maxAttempts: 3,
  backoff: new ConstantBackoff({ delayMs: 250 }),
});

const agent = new Agent({
  model: new BedrockModel({
    modelId:
      process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
  }),
  tools: [getOrderStatus],
  retryStrategy,
  printer: false,
});

try {
  const result = await agent.invoke("Check ORD-123 using trusted order data.");
  console.log(result.toString());
} catch (error) {
  const reason = error instanceof Error ? error.message : String(error);
  console.error(`The request failed after the retry budget: ${reason}`);
  process.exitCode = 1;
}
