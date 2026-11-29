use strands_rust_agent_application::application::{UiComponent, example_status_components};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let schema = schemars::schema_for!(Vec<UiComponent>);
    println!("Component JSON Schema:");
    println!("{}", serde_json::to_string_pretty(&schema)?);
    println!("\nExample response:");
    println!(
        "{}",
        serde_json::to_string_pretty(&example_status_components())?
    );
    Ok(())
}
