use strands::testing::{MockModel, MockTurn};
use strands::{Agent, ContentBlock, ToolUseBlock};
use strands_rust_agent_application::{LookupOrder, SYSTEM_PROMPT};

const EXPECTED_REPLY: &str = "Riley, ORD-123 is in transit and expected Friday. Wait for the \
carrier update; contact support if it has not arrived by Saturday.";

#[tokio::main]
async fn main() -> strands::Result<()> {
    let model = MockModel::from_turns([
        MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "lookup_order",
            "tool-use-1",
            serde_json::json!({"order_id": "ORD-123"}),
        ))]),
        MockTurn::text(EXPECTED_REPLY),
    ]);
    let observed_model = model.clone();

    let mut agent = Agent::builder()
        .model(model)
        .system_prompt(SYSTEM_PROMPT)
        .tools([LookupOrder])
        .printer(false)
        .build()?;

    let result = agent
        .invoke("Look up ORD-123 and give Riley the delivery date and next action.")
        .await?;

    assert_eq!(result.to_string(), EXPECTED_REPLY);
    assert_eq!(observed_model.requests().len(), 2);
    println!("{result}");
    println!(
        "verified {} model requests without AWS",
        observed_model.requests().len()
    );

    agent.shutdown().await
}
