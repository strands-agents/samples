use strands_rust_agent_application::assembly::{WorkshopAgentOptions, create_workshop_agent};
use strands_rust_agent_application::{MODEL_HELP, SYSTEM_PROMPT};

#[tokio::main]
async fn main() {
    if let Err(error) = run().await {
        eprintln!("error: {error}\n\n{MODEL_HELP}");
        std::process::exit(1);
    }
}

async fn run() -> strands::Result<()> {
    let mut agent = create_workshop_agent(WorkshopAgentOptions::new(SYSTEM_PROMPT)).await?;

    let result = agent
        .invoke("Riley says order ORD-123 is late. Ask one useful triage question.")
        .await?;
    println!("{result}");

    agent.shutdown().await
}
