import { createWorkshopAgent } from "./agent-factory.js";
import { getOrderStatus } from "./tools.js";

async function main(): Promise<void> {
  const agent = await createWorkshopAgent({
    systemPrompt:
      "You are a concise support-triage assistant. Always use get_order_status before discussing an order.",
    tools: [getOrderStatus],
    printer: false,
  });

  const result = await agent.invoke(
    "Riley asks: where is order ORD-123, and what should I do next?",
  );
  console.log(result.toString());
}

main().catch((error: unknown) => {
  console.error(error);
  process.exitCode = 1;
});
