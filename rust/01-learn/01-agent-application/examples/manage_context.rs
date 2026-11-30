use strands::context_manager::ContextManagerStrategy;
use strands::testing::{MockModel, MockTurn};
use strands::{Agent, Usage};

#[tokio::main]
async fn main() -> strands::Result<()> {
    let model = MockModel::from_turns([
        MockTurn::text("I will keep the order facts in the conversation.")
            .with_usage(Usage::new(20, 10, 30)),
        MockTurn::text("ORD-123 is the order we discussed.").with_usage(Usage::new(35, 9, 44)),
    ]);
    let mut agent = Agent::builder()
        .model(model)
        .context_manager(ContextManagerStrategy::Auto)
        .printer(false)
        .build()?;

    agent
        .invoke("Remember that Riley is asking about ORD-123.")
        .await?;
    let result = agent.invoke("Which order are we discussing?").await?;

    println!("{result}");
    println!(
        "history_messages={} context_size={:?} projected_context_size={:?}",
        agent.messages().len(),
        result.context_size(),
        result.projected_context_size()
    );
    println!("The auto strategy can reduce and archive context as utilization grows.");

    agent.shutdown().await
}
