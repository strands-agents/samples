import { createWorkshopAgent } from "./agent-factory.js";
import { getOrderStatus } from "./tools.js";

async function main(): Promise<void> {
  const agent = await createWorkshopAgent({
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
