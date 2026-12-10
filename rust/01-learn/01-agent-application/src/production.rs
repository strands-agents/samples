use std::fmt;
use std::path::PathBuf;

use serde::Serialize;

use crate::assembly::{Implementation, ModelProvider, ModelSettings};

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct RuntimeConfig {
    pub host: String,
    pub port: u16,
    pub implementation: Implementation,
    pub model_provider: ModelProvider,
    pub model_id: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub model_base_url: Option<String>,
    pub session_dir: PathBuf,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConfigError(String);

impl fmt::Display for ConfigError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

impl std::error::Error for ConfigError {}

impl RuntimeConfig {
    pub fn from_env() -> Result<Self, ConfigError> {
        Self::from_lookup(|name| std::env::var(name).ok())
    }

    pub fn from_lookup(
        mut lookup: impl FnMut(&str) -> Option<String>,
    ) -> Result<Self, ConfigError> {
        let host = lookup("HOST").unwrap_or_else(|| "127.0.0.1".to_owned());
        if host.trim().is_empty() {
            return Err(ConfigError("HOST cannot be empty".to_owned()));
        }

        let port = match lookup("PORT") {
            Some(value) => value
                .parse::<u16>()
                .ok()
                .filter(|port| *port > 0)
                .ok_or_else(|| ConfigError("PORT must be an integer from 1 to 65535".to_owned()))?,
            None => 8000,
        };
        let implementation = Implementation::from_lookup(|name| lookup(name))
            .map_err(|error| ConfigError(error.to_string()))?;
        let model = ModelSettings::from_lookup(|name| lookup(name))
            .map_err(|error| ConfigError(error.to_string()))?;
        let session_dir = lookup("SESSION_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|| PathBuf::from(".workshop-sessions"));

        Ok(Self {
            host,
            port,
            implementation,
            model_provider: model.provider,
            model_id: model.model_id,
            model_base_url: model.base_url,
            session_dir,
        })
    }

    pub fn address(&self) -> String {
        format!("{}:{}", self.host, self.port)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct HealthReport {
    pub status: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub model_configured: Option<bool>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub storage_ready: Option<bool>,
}

impl HealthReport {
    pub fn live() -> Self {
        Self {
            status: "ok",
            model_configured: None,
            storage_ready: None,
        }
    }

    pub fn ready(model_configured: bool, storage_ready: bool) -> Self {
        Self {
            status: if model_configured && storage_ready {
                "ready"
            } else {
                "not_ready"
            },
            model_configured: Some(model_configured),
            storage_ready: Some(storage_ready),
        }
    }

    pub fn is_ready(self) -> bool {
        self.model_configured == Some(true) && self.storage_ready == Some(true)
    }
}

pub fn validate_health_response(status_line: &str, body: &str) -> Result<(), String> {
    if !status_line.contains(" 200 ") {
        return Err(format!("health endpoint returned {status_line}"));
    }
    let value: serde_json::Value =
        serde_json::from_str(body).map_err(|error| format!("invalid JSON body: {error}"))?;
    if value.get("status").and_then(serde_json::Value::as_str) != Some("ok") {
        return Err("health body did not report status=ok".to_owned());
    }
    Ok(())
}

pub fn validate_readiness_response(status_line: &str, body: &str) -> Result<(), String> {
    if !status_line.contains(" 200 ") {
        return Err(format!("readiness endpoint returned {status_line}"));
    }
    let value: serde_json::Value =
        serde_json::from_str(body).map_err(|error| format!("invalid JSON body: {error}"))?;
    if value.get("status").and_then(serde_json::Value::as_str) != Some("ready")
        || value
            .get("model_configured")
            .and_then(serde_json::Value::as_bool)
            != Some(true)
        || value
            .get("storage_ready")
            .and_then(serde_json::Value::as_bool)
            != Some(true)
    {
        return Err("readiness body did not report configured dependencies".to_owned());
    }
    Ok(())
}

pub fn validate_agentcore_ping_response(status_line: &str, body: &str) -> Result<(), String> {
    if !status_line.contains(" 200 ") {
        return Err(format!("AgentCore ping endpoint returned {status_line}"));
    }
    let value: serde_json::Value =
        serde_json::from_str(body).map_err(|error| format!("invalid JSON body: {error}"))?;
    if value.get("status").and_then(serde_json::Value::as_str) != Some("Healthy") {
        return Err("AgentCore ping body did not report status=Healthy".to_owned());
    }
    Ok(())
}

pub fn validate_chat_response(status_line: &str, body: &str) -> Result<(), String> {
    if !status_line.contains(" 200 ") {
        return Err(format!("chat endpoint returned {status_line}"));
    }
    let value: serde_json::Value =
        serde_json::from_str(body).map_err(|error| format!("invalid JSON body: {error}"))?;
    if !value.get("text").is_some_and(serde_json::Value::is_string) {
        return Err("chat response is missing a string text field".to_owned());
    }
    let Some(components) = value.get("ui").and_then(serde_json::Value::as_array) else {
        return Err("chat response is missing an array ui field".to_owned());
    };
    if components.iter().any(|component| {
        !component.is_object()
            || !component
                .get("type")
                .is_some_and(serde_json::Value::is_string)
    }) {
        return Err("each UI component must be an object with a string type".to_owned());
    }
    Ok(())
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReleaseEvidence {
    pub image_digest: String,
    pub previous_image: String,
    pub tests_passed: bool,
    pub smoke_passed: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ReleaseDecision {
    Promote {
        image_digest: String,
        rollback_image: String,
    },
    Hold {
        reasons: Vec<String>,
    },
}

pub fn evaluate_release(evidence: &ReleaseEvidence) -> ReleaseDecision {
    let mut reasons = Vec::new();
    let digest = evidence.image_digest.strip_prefix("sha256:");
    if !digest.is_some_and(|digest| {
        digest.len() == 64 && digest.bytes().all(|byte| byte.is_ascii_hexdigit())
    }) {
        reasons.push("candidate image is not pinned by digest".to_owned());
    }
    if evidence.previous_image.trim().is_empty() {
        reasons.push("rollback image is missing".to_owned());
    }
    if !evidence.tests_passed {
        reasons.push("test gate failed".to_owned());
    }
    if !evidence.smoke_passed {
        reasons.push("smoke gate failed".to_owned());
    }

    if reasons.is_empty() {
        ReleaseDecision::Promote {
            image_digest: evidence.image_digest.clone(),
            rollback_image: evidence.previous_image.clone(),
        }
    } else {
        ReleaseDecision::Hold { reasons }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SupportRole {
    Viewer,
    Operator,
}

pub fn tool_allowed(role: SupportRole, tool_name: &str) -> bool {
    match role {
        SupportRole::Viewer => tool_name == "lookup_order",
        SupportRole::Operator => matches!(tool_name, "lookup_order" | "create_support_case"),
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ModelProfile {
    pub name: &'static str,
    pub quality: u8,
    pub latency_ms: u32,
    pub input_cost_per_million: f64,
    pub output_cost_per_million: f64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum OptimizationGoal {
    LowestCost,
    LowestLatency,
    HighestQuality,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ProfileCriteria {
    pub minimum_quality: u8,
    pub maximum_latency_ms: u32,
    pub maximum_estimated_cost: f64,
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ProfileEvaluation {
    pub estimated_cost: f64,
    pub quality_ok: bool,
    pub latency_ok: bool,
    pub cost_ok: bool,
}

impl ProfileEvaluation {
    pub fn qualifies(self) -> bool {
        self.quality_ok && self.latency_ok && self.cost_ok
    }
}

pub fn choose_profile(profiles: &[ModelProfile], goal: OptimizationGoal) -> Option<&ModelProfile> {
    profiles.iter().min_by(|left, right| match goal {
        OptimizationGoal::LowestCost => {
            let left_cost = left.input_cost_per_million + left.output_cost_per_million;
            let right_cost = right.input_cost_per_million + right.output_cost_per_million;
            left_cost.total_cmp(&right_cost)
        }
        OptimizationGoal::LowestLatency => left.latency_ms.cmp(&right.latency_ms),
        OptimizationGoal::HighestQuality => right.quality.cmp(&left.quality),
    })
}

pub fn estimated_cost(profile: &ModelProfile, input_tokens: u64, output_tokens: u64) -> f64 {
    (input_tokens as f64 / 1_000_000.0) * profile.input_cost_per_million
        + (output_tokens as f64 / 1_000_000.0) * profile.output_cost_per_million
}

pub fn evaluate_profile(
    profile: &ModelProfile,
    criteria: ProfileCriteria,
    input_tokens: u64,
    output_tokens: u64,
) -> ProfileEvaluation {
    let estimated_cost = estimated_cost(profile, input_tokens, output_tokens);
    ProfileEvaluation {
        estimated_cost,
        quality_ok: profile.quality >= criteria.minimum_quality,
        latency_ok: profile.latency_ms <= criteria.maximum_latency_ms,
        cost_ok: estimated_cost <= criteria.maximum_estimated_cost,
    }
}

pub fn choose_qualified_profile(
    profiles: &[ModelProfile],
    criteria: ProfileCriteria,
    input_tokens: u64,
    output_tokens: u64,
) -> Option<&ModelProfile> {
    profiles
        .iter()
        .filter(|profile| {
            evaluate_profile(profile, criteria, input_tokens, output_tokens).qualifies()
        })
        .min_by(|left, right| {
            estimated_cost(left, input_tokens, output_tokens).total_cmp(&estimated_cost(
                right,
                input_tokens,
                output_tokens,
            ))
        })
}
