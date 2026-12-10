use strands::context_manager::ContextManagerStrategy;
use strands::testing::{MockModel, MockTurn};
use strands::{ContentBlock, ToolError, ToolUseBlock, tool};
use strands_rust_agent_application::assembly::{WorkshopAgentOptions, create_workshop_agent};

#[tool(description = "Load a deliberately large support-history export.")]
async fn load_support_history() -> Result<String, ToolError> {
    Ok("support-event: ORD-123 remained in transit\n".repeat(2_000))
}

#[tokio::main]
async fn main() -> strands::Result<()> {
    let model = MockModel::from_turns([
        MockTurn::content([ContentBlock::from(ToolUseBlock::new(
            "load_support_history",
            "history-1",
            serde_json::json!({}),
        ))]),
        MockTurn::text("The history was loaded without keeping the full export in the prompt."),
    ]);
    let mut agent = create_workshop_agent(
        WorkshopAgentOptions::new(
            "Summarize support history without keeping oversized tool results in active context.",
        )
        .model(model)
        .tools([LoadSupportHistory])
        .context_manager(ContextManagerStrategy::Auto),
    )
    .await?;

    let result = agent
        .invoke("Load the support history and summarize what happened to ORD-123.")
        .await?;
    let history = serde_json::to_string(&agent.messages())?;

    println!("{result}");
    println!(
        "history_messages={} context_size={:?} projected_context_size={:?} truncated={}",
        agent.messages().len(),
        result.context_size(),
        result.projected_context_size(),
        history.contains("[Truncated:")
    );
    assert!(
        history.contains("[Truncated:"),
        "the auto strategy should offload the oversized tool result"
    );
    println!("The auto strategy replaced the oversized tool result with a retrievable preview.");

    agent.shutdown().await
}
