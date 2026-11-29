use strands::testing::{MockModel, MockTurn};
use strands::{Agent, Usage};

#[tokio::main]
async fn main() -> strands::Result<()> {
    let model = MockModel::new()
        .with_turn(MockTurn::text("ORD-123 is in transit.").with_usage(Usage::new(42, 8, 50)));
    let mut agent = Agent::builder().model(model).printer(false).build()?;

    let result = agent.invoke("Summarize the order status.").await?;
    let metrics = result.metrics().expect("the agent records loop metrics");
    println!("{result}");
    println!(
        "cycles={} input_tokens={} output_tokens={} total_tokens={}",
        metrics.cycle_count,
        metrics.accumulated_usage.input_tokens,
        metrics.accumulated_usage.output_tokens,
        metrics.accumulated_usage.total_tokens
    );
    println!(
        "context_size={:?} projected_context_size={:?}",
        result.context_size(),
        result.projected_context_size()
    );

    agent.shutdown().await
}
