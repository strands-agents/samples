use strands::Agent;
use strands_rust_agent_application::{AWS_HELP, SYSTEM_PROMPT, bedrock_model};

#[tokio::main]
async fn main() {
    if let Err(error) = run().await {
        eprintln!("error: {error}\n\n{AWS_HELP}");
        std::process::exit(1);
    }
}

async fn run() -> strands::Result<()> {
    let mut agent = Agent::builder()
        .model(bedrock_model())
        .system_prompt(SYSTEM_PROMPT)
        .printer(false)
        .build()?;

    let result = agent
        .invoke("Riley says order ORD-123 is late. Ask one useful triage question.")
        .await?;
    println!("{result}");

    agent.shutdown().await
}
