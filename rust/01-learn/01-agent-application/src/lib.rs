use schemars::JsonSchema;
use serde::{Deserialize, Serialize};
#[cfg(feature = "bedrock")]
use strands::models::bedrock::BedrockModel;
use strands::{ToolError, tool};

pub mod application;
pub mod production;

pub const CUSTOMER_NAME: &str = "Riley";
pub const ORDER_ID: &str = "ORD-123";
pub const SYSTEM_PROMPT: &str = "You are a concise support-triage assistant. \
Use available tools instead of guessing order details. Explain the next action clearly.";
pub const AWS_HELP: &str = "This example calls Amazon Bedrock. Configure AWS \
credentials, model access, and optionally AWS_REGION and MODEL_ID.";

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

/// Build the workshop's Amazon Bedrock model.
#[cfg(feature = "bedrock")]
pub fn bedrock_model() -> BedrockModel {
    let model_id = std::env::var("MODEL_ID")
        .or_else(|_| std::env::var("BEDROCK_MODEL_ID"))
        .unwrap_or_else(|_| "global.anthropic.claude-sonnet-4-6".to_owned());

    BedrockModel::builder()
        .model_id(model_id)
        .max_tokens(1024)
        .temperature(0.2)
        .maybe_region(std::env::var("AWS_REGION").ok())
        .build()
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
