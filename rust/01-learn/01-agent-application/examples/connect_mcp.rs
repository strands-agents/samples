use std::sync::Arc;

use rmcp::model::{
    CallToolRequestParams, CallToolResponse, CallToolResult, ContentBlock as McpContent, ErrorData,
    ListToolsResult, PaginatedRequestParams, ServerCapabilities, ServerConfig,
    Tool as McpServerTool,
};
use rmcp::service::{RequestContext, RoleServer};
use rmcp::{ServerHandler, ServiceExt};
use serde_json::json;
use strands::mcp::{McpClient, McpClientConfig, McpClientOptions, McpToolFilters, McpTransport};
use strands::testing::{MockModel, MockTurn};
use strands::{Agent, BoxError, ContentBlock, ToolUseBlock};

#[derive(Clone)]
struct ShippingPolicyServer;

impl ServerHandler for ShippingPolicyServer {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_tools().build())
    }

    async fn list_tools(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> Result<ListToolsResult, ErrorData> {
        let mut schema = rmcp::model::JsonObject::new();
        schema.insert("type".to_owned(), json!("object"));
        schema.insert(
            "properties".to_owned(),
            json!({"status": {"type": "string"}}),
        );
        schema.insert("required".to_owned(), json!(["status"]));

        Ok(ListToolsResult::with_all_items(vec![McpServerTool::new(
            "shipping_policy",
            "Return the approved next step for an order status.",
            Arc::new(schema),
        )]))
    }

    async fn call_tool(
        &self,
        request: CallToolRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> Result<CallToolResponse, ErrorData> {
        let arguments = request.arguments.unwrap_or_default();
        let status = arguments
            .get("status")
            .and_then(serde_json::Value::as_str)
            .unwrap_or_default();
        let policy = if status.eq_ignore_ascii_case("in transit") {
            "Wait through the expected delivery date, then offer support escalation."
        } else {
            "Confirm the order record before recommending a next action."
        };
        Ok(CallToolResult::success(vec![McpContent::text(policy)]).into())
    }
}

fn local_policy_server() -> McpTransport {
    McpTransport::from_fn(|| async {
        let (client, server) = tokio::io::duplex(1 << 16);
        tokio::spawn(async move {
            if let Ok(running) = ShippingPolicyServer.serve(server).await {
                let _ = running.waiting().await;
            }
        });
        Ok::<_, BoxError>(client)
    })
}

#[tokio::main]
async fn main() -> strands::Result<()> {
    let client = McpClient::new(McpClientConfig {
        transport: Some(local_policy_server()),
        options: McpClientOptions {
            application_name: Some("strands-support-workshop".to_owned()),
            prefix: Some("support".to_owned()),
            tool_filters: Some(McpToolFilters {
                allowed: Some(vec!["shipping_policy".into()]),
                ..McpToolFilters::default()
            }),
            ..McpClientOptions::default()
        },
        ..McpClientConfig::default()
    })?;
    let model = MockModel::from_turns([
        MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "support_shipping_policy",
            "policy-1",
            json!({"status": "in transit"}),
        ))]),
        MockTurn::text("Wait through the expected delivery date, then offer support escalation."),
    ]);
    let mut agent = Agent::builder()
        .model(model)
        .tools([client.clone()])
        .printer(false)
        .build()?;
    let result = agent
        .invoke("Use the connected shipping policy for an order that is in transit.")
        .await?;
    println!("{result}");
    println!("The agent discovered and called support_shipping_policy over MCP.");

    agent.shutdown().await?;
    client.disconnect().await
}
