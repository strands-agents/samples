import {
  Agent,
  SessionManager,
  tool,
} from "@strands-agents/sdk";
import { LocalFileStorage } from "@strands-agents/sdk/storage";
import { z } from "zod";

import { createWorkshopAgent } from "./agent-factory.js";
import { createSupportCase, getOrderStatus } from "./tools.js";
import { formatUiAction, isUiAction, parseUiAction } from "./ui-actions.js";
import { component, type Component } from "./ui.js";

const systemPrompt = `You are a concise support-triage assistant inside an order-support application.

Always use get_order_status before discussing an order. Use create_support_case only after the
customer supplies a reason for escalation.

The application can render these typed components:
- status: the current order status, expected delivery, and next action
- text: a short supporting explanation
- form: collect an order id and escalation reason
- button: offer a useful next step

Prefer showing over telling. Call render_ui before your final reply whenever the user asks about an
order. Keep the final text to one or two short sentences and do not repeat every value already shown.

Messages beginning with [ui action] come from a form or button:
- request_support: render a create_support_case form, pre-filled with the order id
- create_support_case: call the tool with the submitted values, then render the result and status`;

export interface Reply {
  text: string;
  ui: Component[];
}

export interface SupportChatOptions {
  sessionId?: string;
  storageDir?: string;
}

export class SupportChat {
  private readonly ui: Component[];

  private constructor(
    private readonly agent: Agent,
    ui: Component[],
  ) {
    this.ui = ui;
  }

  static async create(options: SupportChatOptions = {}): Promise<SupportChat> {
    const sessionManager = options.sessionId
      ? new SessionManager({
          sessionId: options.sessionId,
          storage: new LocalFileStorage(options.storageDir ?? ".workshop-sessions"),
        })
      : undefined;

    const ui: Component[] = [];
    const agent = await createWorkshopAgent({
      systemPrompt,
      tools: [
        getOrderStatus,
        createSupportCase,
        tool({
          name: "render_ui",
          description: "Show validated UI components below the assistant's reply.",
          inputSchema: z.object({
            components: z.array(component).describe("Components chosen from the typed catalog."),
          }),
          callback: ({ components }) => {
            ui.push(...components);
            return "The components are ready. Finish with one short plain-text reply.";
          },
        }),
      ],
      sessionManager,
      printer: false,
    });
    return new SupportChat(agent, ui);
  }

  async send(message: string): Promise<Reply> {
    if (isUiAction(message)) {
      const action = parseUiAction(message);
      message = formatUiAction(action.name, action.values);
    }

    this.ui.length = 0;
    const result = await this.agent.invoke(message);
    return { text: result.toString().trim(), ui: this.ui };
  }
}
