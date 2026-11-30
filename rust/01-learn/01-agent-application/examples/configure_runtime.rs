use strands_rust_agent_application::production::RuntimeConfig;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let config = RuntimeConfig::from_env()?;

    println!("Validated runtime configuration:");
    println!("{}", serde_json::to_string_pretty(&config)?);
    println!("\nThe process will listen on http://{}", config.address());
    println!("Credentials stay in the AWS default credential chain and are not printed.");
    Ok(())
}
