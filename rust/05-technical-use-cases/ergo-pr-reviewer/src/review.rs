use std::sync::Arc;

use strands::agent::{InvokeLimits, InvokeOptions};
use strands::types::StopReason;

use crate::repository::{self, Repository};
use crate::verification::Verification;

// --8<-- [start:reviewer_wiring]
use anyhow::{Context, Result, ensure};
use clap::ValueEnum;
use strands::Agent;
use strands::agent::ModelSource;
use strands::context_manager::ContextManagerStrategy;
use strands::models::bedrock::BedrockModel;
use strands::models::openai::{OpenAIApi, OpenAIClientConfig, OpenAIModel};
use strands::tools::FunctionTool;
use strands_harness::{BuiltinToolName, HarnessAgentOptions, create_harness};

// Ergo's reasoning and response share this per-call output budget.
const MAX_MODEL_OUTPUT_TOKENS: u64 = 8192;

#[derive(Clone, Debug, ValueEnum)]
pub enum Provider {
    Bedrock,
    Openrouter,
}

pub fn select_model(provider: Provider, region: String, openrouter_key: Option<String>) -> Result<ModelSource> {
    match provider {
        // Bedrock uses the AWS credential chain and a US cross-Region inference profile for Converse.
        Provider::Bedrock => Ok(BedrockModel::builder()
            .model_id("us.amazon.ergo-1.0")
            .region(region)
            .max_tokens(MAX_MODEL_OUTPUT_TOKENS)
            .build()
            .into()),
        Provider::Openrouter => {
            // OpenRouter uses the OpenAI-compatible Chat Completions API with its own endpoint and key.
            let key = openrouter_key.context("An OpenRouter API key is required")?;
            ensure!(!key.trim().is_empty(), "The OpenRouter API key is empty");
            Ok(OpenAIModel::builder()
                .api(OpenAIApi::Chat)
                .model_id("amazon/ergo-1.0")
                .max_tokens(MAX_MODEL_OUTPUT_TOKENS)
                .api_key(key)
                .client_config(
                    OpenAIClientConfig::builder()
                        .base_url("https://openrouter.ai/api/v1")
                        .build(),
                )
                .build()?
                .into())
        }
    }
}

async fn build_reviewer(
    model: ModelSource,
    tools: impl IntoIterator<Item = FunctionTool>,
    review_prompt: &str,
) -> strands::Result<Agent> {
    // Keep model tools limited to committed repository evidence and the recorded check.
    create_harness(
        HarnessAgentOptions::builder()
            .model(model)
            .system_prompt(review_prompt)
            .tools(tools)
            .builtin_tools(Vec::<BuiltinToolName>::new())
            .builtin_plugins([])
            .background_tasks(false)
            .context_manager(ContextManagerStrategy::Disabled)
            .caching(false)
            .memory(false)
            .session(false)
            .skills(false)
            // The caller handles the completed report.
            .printer(false)
            .build(),
    )
    .await
}
// --8<-- [end:reviewer_wiring]

const REVIEW_PROMPT: &str = include_str!("../review-prompt.md");

pub struct Report {
    pub text: String,
    pub stop_reason: StopReason,
}

pub async fn run(
    repository: Arc<Repository>,
    verification: Verification,
    model: ModelSource,
    prompt: String,
) -> Result<Report> {
    let tools = repository::tools(repository, verification);
    let mut reviewer = build_reviewer(model, tools, REVIEW_PROMPT).await?;
    let result = reviewer
        .invoke_with(
            prompt,
            InvokeOptions::builder()
                .limits(InvokeLimits {
                    turns: Some(40),
                    total_tokens: Some(250_000),
                    ..Default::default()
                })
                .build(),
        )
        .await;
    reviewer.shutdown().await?;
    let result = result?;
    Ok(Report {
        text: result.to_string(),
        stop_reason: result.stop_reason(),
    })
}
