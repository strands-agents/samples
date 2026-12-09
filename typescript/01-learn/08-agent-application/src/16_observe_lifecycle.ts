import {
  AfterInvocationEvent,
  AfterToolCallEvent,
  BeforeInvocationEvent,
  BeforeToolCallEvent,
  InitializedEvent,
} from "@strands-agents/sdk";

import { createWorkshopAgent } from "./agent-factory.js";
import { getOrderStatus } from "./tools.js";

const events: string[] = [];
const agent = await createWorkshopAgent({
  tools: [getOrderStatus],
  printer: false,
});

agent.addHook(InitializedEvent, () => {
  events.push("agent initialized");
});
agent.addHook(BeforeInvocationEvent, () => {
  events.push("invocation started");
});
agent.addHook(BeforeToolCallEvent, (event) => {
  events.push(`tool started: ${event.toolUse.name}`);
});
agent.addHook(AfterToolCallEvent, (event) => {
  events.push(`tool finished: ${event.toolUse.name}`);
});
agent.addHook(AfterInvocationEvent, () => {
  events.push("invocation finished");
});

const result = await agent.invoke("Use trusted data to check ORD-123.");
console.log(result.toString());
console.log(events.join("\n"));
