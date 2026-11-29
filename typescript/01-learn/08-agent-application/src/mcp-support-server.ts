import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const server = new McpServer({
  name: "workshop-support-policy",
  version: "1.0.0",
});

server.registerTool(
  "get_support_policy",
  {
    title: "Get support policy",
    description: "Return the approved next step for a known support issue.",
    inputSchema: {
      issue: z.enum(["late_delivery", "damaged_item"]),
    },
  },
  async ({ issue }) => {
    const policy = issue === "late_delivery"
      ? "Check the carrier status. Open a case if the package is still missing after the delivery window."
      : "Collect a photo of the damage and open a replacement case.";

    return {
      content: [{ type: "text", text: policy }],
      structuredContent: { issue, policy },
    };
  },
);

await server.connect(new StdioServerTransport());
