use strands::hooks::BeforeToolCallEvent;
use strands::interventions::Confirm;
use strands::testing::{MockModel, MockTurn};
use strands::{
    Agent, ContentBlock, InterruptResponse, InterventionHandler, InterventionResult, ToolUseBlock,
};
use strands_rust_agent_application::CreateSupportCase;

struct SupportCaseApproval;

#[strands::async_trait]
impl InterventionHandler for SupportCaseApproval {
    fn name(&self) -> &str {
        "support-case-approval"
    }

    async fn before_tool_call(
        &self,
        event: &mut BeforeToolCallEvent,
    ) -> InterventionResult<BeforeToolCallEvent> {
        if event.tool_use().name == "create_support_case" {
            return Ok(Confirm::new("Approve creation of a human support case?").into());
        }
        Ok(strands::InterventionAction::proceed())
    }
}

#[tokio::main]
async fn main() -> strands::Result<()> {
    let approved = std::env::var("APPROVE_SUPPORT_CASE").is_ok_and(|value| value == "1");
    let final_reply = if approved {
        "Support case CASE-123 is open."
    } else {
        "The support case was not created because approval was denied."
    };
    let model = MockModel::from_turns([
        MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "create_support_case",
            "tool-use-1",
            serde_json::json!({
                "order_id": "ORD-123",
                "reason": "The package has not moved."
            }),
        ))]),
        MockTurn::text(final_reply),
    ]);
    let mut agent = Agent::builder()
        .model(model)
        .tools([CreateSupportCase])
        .intervention(SupportCaseApproval)
        .printer(false)
        .build()?;

    let paused = agent.invoke("Open a support case for ORD-123.").await?;
    let approval = paused
        .interrupts()
        .first()
        .expect("the tool call pauses for approval");
    println!("paused: {}", approval.reason.as_ref().unwrap());
    println!(
        "resume decision: {}",
        if approved { "approved" } else { "denied" }
    );

    let result = agent
        .invoke(vec![InterruptResponse::new(approval.id.clone(), approved)])
        .await?;
    println!("{result}");

    agent.shutdown().await
}
