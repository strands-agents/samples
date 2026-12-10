use schemars::JsonSchema;
use serde::{Deserialize, Serialize};
use strands::{ToolError, tool};

pub mod application;
pub mod assembly;
pub mod production;

pub const CUSTOMER_NAME: &str = "Riley";
pub const ORDER_ID: &str = "ORD-123";
pub const SYSTEM_PROMPT: &str = "You are a concise support-triage assistant. \
Use available tools instead of guessing order details. Explain the next action clearly.";
pub const MODEL_HELP: &str = "Choose a provider with MODEL_PROVIDER=bedrock|anthropic|openai|openrouter|ollama, \
set MODEL_ID when you want to override its default, and provide that provider's credentials. \
Use MODEL_BASE_URL for OpenAI-compatible or Anthropic-compatible endpoints. \
The matching Cargo feature must be enabled: bedrock, anthropic, or openai.";

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct OrderRecord {
    pub order_id: String,
    pub customer: String,
    pub status: String,
    pub expected_delivery: String,
    pub next_action: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct TriageSummary {
    pub customer: String,
    pub order_id: String,
    pub status: String,
    pub next_action: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, JsonSchema)]
pub struct SupportCase {
    pub case_id: String,
    pub order_id: String,
    pub status: String,
    pub reason: String,
}

/// Normalize friendly inputs such as `ord 123` to `ORD-123`.
pub fn normalize_order_id(order_id: &str) -> String {
    let compact = order_id.trim().to_uppercase().replace(['_', ' '], "-");

    if let Some(suffix) = compact.strip_prefix("ORD") {
        format!("ORD-{}", suffix.trim_start_matches('-'))
    } else {
        compact
    }
}

#[tool(description = "Look up the current support record for an order ID.")]
pub async fn lookup_order(
    /// Order ID in the form ORD-123.
    order_id: String,
) -> Result<OrderRecord, ToolError> {
    let order_id = normalize_order_id(&order_id);
    if order_id != ORDER_ID {
        return Err(ToolError::msg(format!("order {order_id} was not found")));
    }

    Ok(OrderRecord {
        order_id,
        customer: CUSTOMER_NAME.to_owned(),
        status: "in transit".to_owned(),
        expected_delivery: "Friday".to_owned(),
        next_action:
            "Wait for the carrier update; contact support if it has not arrived by Saturday."
                .to_owned(),
    })
}

/// Build the stable workshop checkpoint from trusted order data.
pub async fn checkpoint_summary(order_id: &str) -> Result<String, ToolError> {
    let order = lookup_order(order_id.to_owned()).await?;
    Ok(format!(
        "{} is {} and is expected {}.",
        order.order_id, order.status, order.expected_delivery
    ))
}

#[tool(description = "Escalate a known order to a human support queue.")]
pub async fn create_support_case(
    /// Customer-facing order ID, for example ORD-123.
    order_id: String,
    /// Short explanation of why the customer needs human support.
    reason: String,
) -> Result<SupportCase, ToolError> {
    let order = lookup_order(order_id)
        .await
        .map_err(|_| ToolError::msg("Confirm the order id before creating a support case."))?;
    let reason = reason.trim();
    if reason.is_empty() {
        return Err(ToolError::msg("A support case needs a reason."));
    }

    Ok(SupportCase {
        case_id: "CASE-123".to_owned(),
        order_id: order.order_id,
        status: "open".to_owned(),
        reason: reason.to_owned(),
    })
}
