use strands::hooks::BeforeToolCallEvent;
use strands::testing::{MockModel, MockTurn};
use strands::{
    Agent, ContentBlock, InterventionAction, InterventionHandler, InterventionResult, ToolUseBlock,
};
use strands_rust_agent_application::CreateSupportCase;
use strands_rust_agent_application::production::{SupportRole, tool_allowed};

struct ToolAuthorization {
    role: SupportRole,
}

#[strands::async_trait]
impl InterventionHandler for ToolAuthorization {
    fn name(&self) -> &str {
        "tool-authorization"
    }

    async fn before_tool_call(
        &self,
        event: &mut BeforeToolCallEvent,
    ) -> InterventionResult<BeforeToolCallEvent> {
        if tool_allowed(self.role, &event.tool_use().name) {
            Ok(InterventionAction::proceed())
        } else {
            Ok(InterventionAction::deny(format!(
                "{:?} is not authorized to call {}",
                self.role,
                event.tool_use().name
            )))
        }
    }
}

#[tokio::main]
async fn main() -> strands::Result<()> {
    let model = MockModel::from_turns([
        MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "create_support_case",
            "tool-use-1",
            serde_json::json!({
                "order_id": "ORD-123",
                "reason": "The package has not moved."
            }),
        ))]),
        MockTurn::text("The viewer role cannot open a support case."),
    ]);
    let mut agent = Agent::builder()
        .model(model)
        .tools([CreateSupportCase])
        .intervention(ToolAuthorization {
            role: SupportRole::Viewer,
        })
        .printer(false)
        .build()?;

    let result = agent.invoke("Open a support case for ORD-123.").await?;
    println!("{result}");
    println!("Authorization is enforced before the tool runs, not only in the prompt.");

    agent.shutdown().await
}
