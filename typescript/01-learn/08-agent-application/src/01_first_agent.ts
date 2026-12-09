import { createWorkshopAgent } from "./agent-factory.js";

async function main(): Promise<void> {
  const agent = await createWorkshopAgent({
    systemPrompt:
      "You are a concise support-triage assistant. Be clear about what you know, and never invent an order status.",
    printer: false,
  });

  const result = await agent.invoke(
    "Riley needs help with order ORD-123. Greet Riley and explain how you can help.",
  );
  console.log(result.toString());
}

main().catch((error: unknown) => {
  console.error(error);
  process.exitCode = 1;
});
