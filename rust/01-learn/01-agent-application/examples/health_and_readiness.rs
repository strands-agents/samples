use strands_rust_agent_application::production::{HealthReport, RuntimeConfig};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let config = RuntimeConfig::from_env()?;
    let health = HealthReport::live();
    let readiness = HealthReport::ready(!config.model_id.is_empty(), true);

    println!("GET /health");
    println!("{}", serde_json::to_string_pretty(&health)?);
    println!("\nGET /ready");
    println!("{}", serde_json::to_string_pretty(&readiness)?);
    println!("\nGET /ping");
    println!(r#"{{"status":"Healthy"}}"#);
    println!(
        "\nThe server also exposes POST /invocations for Amazon Bedrock AgentCore. Readiness can fail without marking the process dead."
    );
    Ok(())
}
