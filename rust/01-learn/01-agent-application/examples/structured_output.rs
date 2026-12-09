use strands::InvokeOptions;
use strands_rust_agent_application::assembly::{WorkshopAgentOptions, create_workshop_agent};
use strands_rust_agent_application::{LookupOrder, MODEL_HELP, SYSTEM_PROMPT, TriageSummary};

#[tokio::main]
async fn main() {
    if let Err(error) = run().await {
        eprintln!("error: {error}\n\n{MODEL_HELP}");
        std::process::exit(1);
    }
}

async fn run() -> strands::Result<()> {
    let mut agent =
        create_workshop_agent(WorkshopAgentOptions::new(SYSTEM_PROMPT).tools([LookupOrder]))
            .await?;

    let summary: TriageSummary = agent
        .invoke_with(
            "Use the order tool, then return a concise support triage record \
             for Riley and order ORD-123.",
            InvokeOptions::default().structured_output_schema::<TriageSummary>(),
        )
        .await?
        .structured_output()?;

    println!("{}", serde_json::to_string_pretty(&summary)?);
    agent.shutdown().await
}
