use strands::testing::{HookRecorder, MockModel, MockTurn};
use strands::{Agent, ContentBlock, ToolUseBlock};
use strands_rust_agent_application::LookupOrder;

#[tokio::main]
async fn main() -> strands::Result<()> {
    let model = MockModel::from_turns([
        MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "lookup_order",
            "tool-use-1",
            serde_json::json!({"order_id": "ORD-123"}),
        ))]),
        MockTurn::text("ORD-123 is in transit and expected Friday."),
    ]);
    let recorder = HookRecorder::new();
    let mut agent = Agent::builder()
        .model(model)
        .tools([LookupOrder])
        .plugins([recorder.clone()])
        .printer(false)
        .build()?;

    let result = agent.invoke("Check ORD-123.").await?;
    println!("{result}\n");
    println!("Observed lifecycle events:");
    for event in recorder.events() {
        println!("- {event}");
    }

    agent.shutdown().await
}
