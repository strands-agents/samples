use strands_rust_agent_application::MODEL_HELP;
use strands_rust_agent_application::application::serve_support_app;

#[tokio::main]
async fn main() {
    if let Err(error) = serve_support_app(false).await {
        eprintln!("error: {error}\n\n{MODEL_HELP}");
        std::process::exit(1);
    }
}
