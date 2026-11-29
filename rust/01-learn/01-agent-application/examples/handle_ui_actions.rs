use std::collections::BTreeMap;

use strands_rust_agent_application::application::{
    escalation_form, format_ui_action, parse_ui_action,
};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let values = BTreeMap::from([
        ("order_id".to_owned(), "ORD-123".to_owned()),
        (
            "reason".to_owned(),
            "The package has not moved since Monday.".to_owned(),
        ),
    ]);
    let message = format_ui_action("create_support_case", &values)?;
    let action = parse_ui_action(&message)?.expect("the example is a UI action");

    println!("{message}");
    println!(
        "validated action={} order_id={}",
        action.name, action.values["order_id"]
    );
    println!("\nForm the agent can render:");
    println!(
        "{}",
        serde_json::to_string_pretty(&escalation_form("ORD-123"))?
    );
    Ok(())
}
