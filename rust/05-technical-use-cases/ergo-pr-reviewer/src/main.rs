use std::path::PathBuf;
use std::sync::Arc;
use std::time::Duration;

use anyhow::{Result, ensure};
use clap::Parser;
use serde_json::json;
use strands::types::StopReason;

use ergo_pr_reviewer::repository::Repository;
use ergo_pr_reviewer::review::{self, Provider};
use ergo_pr_reviewer::verification;

#[derive(Parser)]
#[command(about = "Review committed changes with Amazon Ergo-1.0")]
struct Args {
    /// Local checkout containing both review refs.
    #[arg(long, default_value = ".")]
    repo: PathBuf,
    /// Base branch, tag, or commit. Review starts at its merge base with head.
    #[arg(long)]
    base: String,
    /// Proposed branch, tag, or commit.
    #[arg(long, default_value = "HEAD")]
    head: String,
    #[arg(long, value_enum, default_value = "bedrock")]
    provider: Provider,
    /// Source Region for the US Amazon Bedrock inference profile.
    #[arg(long, default_value = "us-east-1")]
    region: String,
    /// The proposed behavior or acceptance criteria to verify.
    #[arg(long)]
    instructions: Option<String>,
    /// Print local review inputs and verification evidence without calling a model.
    #[arg(long)]
    dry_run: bool,
    /// Time limit for the optional local check.
    #[arg(long, default_value_t = 300, value_parser = clap::value_parser!(u64).range(1..))]
    check_timeout_seconds: u64,
    /// Optional executable and arguments to run on the proposed commit.
    #[arg(last = true)]
    check: Vec<String>,
}

#[tokio::main]
async fn main() -> Result<()> {
    let args = Args::parse();
    let repository = Arc::new(Repository::open(&args.repo, &args.base, &args.head)?);
    let model = if args.dry_run {
        None
    } else {
        let key = if matches!(args.provider, Provider::Openrouter) {
            Some(
                std::env::var("OPENROUTER_API_KEY")
                    .map_err(|_| anyhow::anyhow!("Set OPENROUTER_API_KEY to use OpenRouter"))?,
            )
        } else {
            None
        };
        Some(review::select_model(args.provider, args.region, key)?)
    };
    // A dry run still executes the chosen check and includes its result in the JSON output.
    let verification = verification::run(
        &repository,
        &args.check,
        Duration::from_secs(args.check_timeout_seconds),
    )
    .await?;

    let Some(model) = model else {
        println!(
            "{}",
            serde_json::to_string_pretty(&json!({
                "base": repository.base(),
                "head": repository.head(),
                "changed_files": repository.changed_files(),
                "verification": verification,
            }))?
        );
        return Ok(());
    };

    let prompt = match args.instructions {
        Some(instructions) => {
            format!("Review the proposed commit. Operator acceptance criteria:\n{instructions}")
        }
        None => "Review the proposed commit.".to_owned(),
    };
    let report = review::run(repository, verification, model, prompt).await?;
    if report.stop_reason != StopReason::EndTurn {
        println!(
            "**Incomplete review.** The agent stopped with {:?}.\n",
            report.stop_reason
        );
    }
    ensure!(!report.text.trim().is_empty(), "The reviewer returned no report");
    println!("{}", report.text);
    ensure!(
        report.stop_reason == StopReason::EndTurn,
        "Review ended before completion"
    );
    Ok(())
}
