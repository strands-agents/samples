use std::io::Write;

use futures::StreamExt;
use strands::AgentStreamEvent;
use strands_rust_agent_application::assembly::{WorkshopAgentOptions, create_workshop_agent};
use strands_rust_agent_application::{LookupOrder, MODEL_HELP, SYSTEM_PROMPT};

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
