use strands::Agent;
use strands_rust_agent_application::{AWS_HELP, LookupOrder, SYSTEM_PROMPT, bedrock_model};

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
        .tools([LookupOrder])
        .printer(false)
        .build()?;

    let result = agent
        .invoke(
            "Look up ORD-123 and tell Riley the status, expected delivery, and exact next action.",
        )
        .await?;
    println!("{result}");

    agent.shutdown().await
}
