use strands_rust_agent_application::MODEL_HELP;
use strands_rust_agent_application::application::SupportChat;

#[tokio::main]
async fn main() {
    if let Err(error) = run().await {
        eprintln!("error: {error}\n\n{MODEL_HELP}");
        std::process::exit(1);
    }
}

async fn run() -> strands::Result<()> {
    let mut chat = SupportChat::new(None, None).await?;
    let reply = chat
        .send("Show Riley the latest status for order ORD-123 and the next step.")
        .await?;
    println!("{}", serde_json::to_string_pretty(&reply)?);
    chat.shutdown().await
}
