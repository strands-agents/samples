import { ConstantBackoff, DefaultModelRetryStrategy } from "@strands-agents/sdk";

import { createWorkshopAgent } from "./agent-factory.js";
import { getOrderStatus } from "./tools.js";

const retryStrategy = new DefaultModelRetryStrategy({
  maxAttempts: 3,
  backoff: new ConstantBackoff({ delayMs: 250 }),
});

const agent = await createWorkshopAgent({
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
