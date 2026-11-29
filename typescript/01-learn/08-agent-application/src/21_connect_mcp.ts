import { fileURLToPath } from "node:url";

import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { Agent, BedrockModel, McpClient } from "@strands-agents/sdk";

const sourceMode = import.meta.url.endsWith(".ts");
const serverPath = fileURLToPath(
  new URL(
    sourceMode ? "./mcp-support-server.ts" : "./mcp-support-server.js",
    import.meta.url,
  ),
);
const client = new McpClient({
  applicationName: "Strands support workshop",
  transport: new StdioClientTransport({
    command: process.execPath,
    args: sourceMode ? ["--import", "tsx", serverPath] : [serverPath],
  }),
  prefix: "workshop",
  toolFilters: { allowed: ["get_support_policy"] },
});
const agent = new Agent({
  model: new BedrockModel({
    modelId:
      process.env.MODEL_ID ?? "global.anthropic.claude-sonnet-4-6",
  }),
  systemPrompt:
    "Use the workshop_get_support_policy tool before answering a support-policy question.",
  tools: [client],
  printer: false,
});

try {
  await agent.initialize();
  console.log(
    "Agent MCP tools:",
    agent.toolRegistry.list().map((tool) => tool.name),
  );

  const directResult = await agent.tool.workshop_get_support_policy!.invoke({
    issue: "late_delivery",
  });
  console.log("Deterministic tool check:", directResult.content);

  if (process.env.MCP_TOOL_ONLY !== "1") {
    const result = await agent.invoke(
      "Use the connected policy tool to explain the next step for a late delivery.",
    );
    console.log("Agent response:", result.toString());
  }
} finally {
  await client.disconnect();
}
