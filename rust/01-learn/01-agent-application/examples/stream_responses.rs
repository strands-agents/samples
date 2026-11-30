use std::io::Write;

use futures::StreamExt;
use strands::{Agent, AgentStreamEvent};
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

    {
        let mut stream = agent
            .stream("Look up ORD-123 and update Riley with the delivery date and next action.");
        while let Some(event) = stream.next().await {
            match event? {
                AgentStreamEvent::ModelStreamUpdate(update) => {
                    if let Some(text) = update.text_delta() {
                        print!("{text}");
                        let _ = std::io::stdout().flush();
                    }
                }
                AgentStreamEvent::BeforeToolCall(call) => {
                    println!("\n[calling {}]", call.tool_use.name);
                }
                AgentStreamEvent::AgentResult(result) => {
                    println!("\n[done: {}]", result.stop_reason());
                }
                _ => {}
            }
        }
    }

    agent.shutdown().await
}
