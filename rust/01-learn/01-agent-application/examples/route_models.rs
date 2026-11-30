use std::sync::Arc;

use strands::testing::{MockModel, MockTurn};
use strands::{Agent, Error, ModelRouter, ModelRouterOptions, RetryStrategy};

#[tokio::main]
async fn main() -> strands::Result<()> {
    let primary = Arc::new(
        MockModel::new().with_turn(MockTurn::error(|| Error::other("primary unavailable"))),
    );
    let backup =
        Arc::new(MockModel::new().with_turn("The backup model completed the support turn."));
    let router = ModelRouter::new(
        [primary.clone(), backup.clone()],
        ModelRouterOptions::default(),
    )?;
    let mut agent = Agent::builder()
        .model(router)
        .retry_strategy(Vec::<RetryStrategy>::new())
        .printer(false)
        .build()?;

    let result = agent.invoke("Give Riley a concise support update.").await?;
    println!("{result}");
    println!(
        "primary_calls={} backup_calls={}",
        primary.requests().len(),
        backup.requests().len()
    );

    agent.shutdown().await
}
