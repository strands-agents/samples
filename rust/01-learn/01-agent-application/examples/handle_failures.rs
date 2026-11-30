use std::sync::Arc;
use std::time::Duration;

use strands::testing::{MockModel, MockTurn};
use strands::{
    Agent, ConstantBackoff, ConstantBackoffOptions, DefaultModelRetryStrategy,
    DefaultModelRetryStrategyOptions, RetryStrategy,
};

#[tokio::main]
async fn main() -> strands::Result<()> {
    let model = MockModel::new()
        .with_turn(MockTurn::throttled("temporary provider throttle"))
        .with_turn("The retry succeeded. ORD-123 is still in transit.");
    let observed_model = model.clone();
    let retry = DefaultModelRetryStrategy::new(DefaultModelRetryStrategyOptions {
        max_attempts: 2,
        backoff: Some(Arc::new(ConstantBackoff::new(ConstantBackoffOptions {
            delay: Duration::from_millis(10),
        }))),
        ..DefaultModelRetryStrategyOptions::default()
    })?;
    let mut agent = Agent::builder()
        .model(model)
        .retry_strategy(vec![RetryStrategy::model(retry)])
        .printer(false)
        .build()?;

    let result = agent.invoke("Check the order status.").await?;
    println!("{result}");
    println!("model attempts: {}", observed_model.call_count());
    println!("Only retry errors classified as transient, and keep an attempt limit.");

    agent.shutdown().await
}
