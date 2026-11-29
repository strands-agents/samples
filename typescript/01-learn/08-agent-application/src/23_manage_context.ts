import {
  Agent,
  BedrockModel,
  SlidingWindowConversationManager,
} from "@strands-agents/sdk";

const agent = new Agent({
  model: new BedrockModel({
    modelId:
      process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
  }),
  systemPrompt:
    "You are a concise support assistant. Keep each reply to one sentence.",
  conversationManager: new SlidingWindowConversationManager({
    windowSize: 6,
    shouldTruncateResults: true,
  }),
  printer: false,
});

for (const message of [
  "My name is Riley.",
  "My order is ORD-123.",
  "The package has not arrived.",
  "Summarize the customer and order context you still have.",
]) {
  const result = await agent.invoke(message);
  console.log(`User: ${message}`);
  console.log(`Assistant: ${result.toString()}`);
  console.log(`Messages retained: ${agent.messages.length}\n`);
}
