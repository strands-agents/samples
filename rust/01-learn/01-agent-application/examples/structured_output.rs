use strands::{Agent, InvokeOptions};
use strands_rust_agent_application::{
    AWS_HELP, LookupOrder, SYSTEM_PROMPT, TriageSummary, bedrock_model,
};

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
