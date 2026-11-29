import { pathToFileURL } from "node:url";

import {
  Agent,
  BedrockModel,
  InterventionActions,
  InterventionHandler,
  type BeforeToolCallEvent,
} from "@strands-agents/sdk";

import { createSupportCase, getOrderStatus } from "./tools.js";

export type SupportRole = "viewer" | "support-agent";

export function isToolAllowed(role: SupportRole, toolName: string): boolean {
  if (toolName === "get_order_status") {
    return true;
  }
  return role === "support-agent" && toolName === "create_support_case";
}

class RoleAuthorization extends InterventionHandler {
  readonly name = "workshop:role-authorization";

  constructor(private readonly role: SupportRole) {
    super();
  }

  override beforeToolCall(event: BeforeToolCallEvent) {
    if (!isToolAllowed(this.role, event.toolUse.name)) {
      return InterventionActions.deny(
        `${this.role} cannot use ${event.toolUse.name}`,
      );
    }
    return InterventionActions.proceed();
  }
}

const isMain =
  process.argv[1] !== undefined &&
  import.meta.url === pathToFileURL(process.argv[1]).href;

if (isMain) {
  const role = process.env.SUPPORT_ROLE === "support-agent"
    ? "support-agent"
    : "viewer";
  const agent = new Agent({
    model: new BedrockModel({
      modelId:
        process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
    }),
    tools: [getOrderStatus, createSupportCase],
    interventions: [new RoleAuthorization(role)],
    printer: false,
  });

  const result = await agent.invoke(
    "Check ORD-123 and create a support case because it is late.",
  );
  console.log(`Role: ${role}`);
  console.log(result.toString());
}
