use std::path::Path;
use std::process::Stdio;
use std::sync::Arc;
use std::time::Duration;

use anyhow::{Context, Result, anyhow, bail, ensure};
use aws_sdk_secretsmanager::Client;
use base64::{Engine, engine::general_purpose::STANDARD};
use ergo_pr_reviewer::repository::Repository;
use ergo_pr_reviewer::review::{self, Provider};
use ergo_pr_reviewer::verification::{GithubActions, Verification};
use strands::types::StopReason;
use tokio::process::Command;

use super::github::{Github, PullRequest, WorkflowRun};
use super::{ReviewJob, secret_value};

pub(super) async fn worker(job: ReviewJob, secrets: &Client) -> Result<()> {
    ensure!(
        valid_commit(&job.head_sha),
        "The review job needs a full Git commit SHA"
    );
    let workflow_id = numeric_env("GITHUB_WORKFLOW_ID")?;
    let app_key = secret_from_env(secrets, "GITHUB_PRIVATE_KEY_SECRET_ARN").await?;
    let github = Github::connect(
        required_env("GITHUB_REPOSITORY")?,
        numeric_env("GITHUB_APP_ID")?,
        job.installation_id,
        &app_key,
    )
    .await?;
    let run = github.workflow_run(job.run_id).await?;
    if !matches_job(&run, &job, workflow_id, github.repository()) {
        return Ok(());
    }
    let mut associations = run
        .pull_requests
        .iter()
        .filter(|pr| same_repo_pr(pr, run.repository.id, &job.head_sha));
    let Some(association) = associations.next() else {
        return Ok(());
    };
    if associations.next().is_some() || !pr_still_current(&github, association, run.repository.id).await? {
        return Ok(());
    }

    let existing = github.check_run(&job.head_sha).await?;
    if existing
        .as_ref()
        .is_some_and(|check| check.covers(job.run_id, job.run_attempt))
    {
        return Ok(());
    }
    let (provider, key) = match required_env("REVIEW_PROVIDER")?.as_str() {
        "bedrock" => (Provider::Bedrock, None),
        "openrouter" => (
            Provider::Openrouter,
            Some(secret_from_env(secrets, "OPENROUTER_KEY_SECRET_ARN").await?),
        ),
        _ => bail!("Set REVIEW_PROVIDER to bedrock or openrouter"),
    };
    let model = review::select_model(
        provider,
        std::env::var("REVIEW_BEDROCK_REGION")
            .or_else(|_| std::env::var("AWS_REGION"))
            .unwrap_or_else(|_| "us-east-1".to_owned()),
        key,
    )
    .map_err(|_| anyhow!("Configure the Ergo model"))?;

    let scratch = tempfile::tempdir().context("Create the Git review directory")?;
    let repository = fetch_repository(scratch.path(), &github, &association.base.sha, &job.head_sha).await?;
    let attempt_url = github.attempt_url(job.run_id, job.run_attempt);
    let verification = Verification::github_actions(GithubActions {
        workflow: run.name.clone(),
        run_id: job.run_id,
        run_attempt: job.run_attempt,
        head_sha: job.head_sha.clone(),
        conclusion: job.conclusion.clone(),
        url: attempt_url.clone(),
    });
    let report = review::run(
        Arc::new(repository),
        verification,
        model,
        "Review the proposed commit for this pull request using the recorded GitHub Actions evidence.".to_owned(),
    )
    .await
    .map_err(|_| anyhow!("Run the Ergo review"))?;
    ensure!(
        report.stop_reason == StopReason::EndTurn && !report.text.trim().is_empty(),
        "Ergo did not finish the review: {:?}",
        report.stop_reason
    );

    // Superseded attempts and earlier PR revisions can become stale while Ergo is running.
    let current_run = github.workflow_run(job.run_id).await?;
    if matches_job(&current_run, &job, workflow_id, github.repository())
        && pr_still_current(&github, association, run.repository.id).await?
    {
        github
            .publish(&job.head_sha, existing, &attempt_url, report.text)
            .await?;
    }
    Ok(())
}

fn matches_job(run: &WorkflowRun, job: &ReviewJob, workflow_id: u64, repository: &str) -> bool {
    run.id == job.run_id
        && run.workflow_id == workflow_id
        && run.event == "pull_request"
        && run.status == "completed"
        && run.run_attempt == job.run_attempt
        && run.conclusion.as_deref() == Some(job.conclusion.as_str())
        && run.head_sha == job.head_sha
        && run
            .head_repository
            .as_ref()
            .is_some_and(|repo| repo.id == run.repository.id)
        && run
            .repository
            .full_name
            .as_deref()
            .is_some_and(|name| name.eq_ignore_ascii_case(repository))
}

fn same_repo_pr(pr: &PullRequest, repo_id: u64, head_sha: &str) -> bool {
    pr.head.sha == head_sha
        && [pr.base.repo.as_ref(), pr.head.repo.as_ref()]
            .into_iter()
            .all(|repo| repo.is_some_and(|repo| repo.id == repo_id))
}

async fn pr_still_current(github: &Github, association: &PullRequest, repo_id: u64) -> Result<bool> {
    let pr = github.pull_request(association.number).await?;
    let base_matches = match &association.base.reference {
        Some(reference) => pr.base.reference.as_ref() == Some(reference),
        None => pr.base.sha == association.base.sha,
    };
    Ok(pr.state.as_deref() == Some("open") && same_repo_pr(&pr, repo_id, &association.head.sha) && base_matches)
}

async fn fetch_repository(directory: &Path, github: &Github, base: &str, head: &str) -> Result<Repository> {
    ensure!(
        valid_commit(base) && valid_commit(head),
        "GitHub must provide full base and head commit SHAs"
    );
    run_git(
        git(directory).args(["init", "--quiet", "--template="]),
        "initialize the temporary review repository",
    )
    .await?;
    let authorization = STANDARD.encode(format!("x-access-token:{}", github.installation_token()));
    run_git(
        git(directory)
            .env("GIT_CONFIG_COUNT", "1")
            .env("GIT_CONFIG_KEY_0", "http.https://github.com/.extraHeader")
            .env("GIT_CONFIG_VALUE_0", format!("Authorization: Basic {authorization}"))
            .args(["-c", "http.followRedirects=false"])
            .args([
                "fetch",
                "--quiet",
                "--no-tags",
                "--no-recurse-submodules",
                "--no-auto-maintenance",
            ])
            .arg(format!("https://github.com/{}.git", github.repository()))
            .args([base, head]),
        "fetch the base and head commits",
    )
    .await?;

    let directory = directory.to_owned();
    let base = base.to_owned();
    let head = head.to_owned();
    tokio::task::spawn_blocking(move || Repository::open(&directory, &base, &head))
        .await
        .context("Join the Git repository read")?
}

fn valid_commit(value: &str) -> bool {
    value.len() == 40 && value.bytes().all(|byte| byte.is_ascii_hexdigit())
}

fn git(directory: &Path) -> Command {
    let mut command = Command::new("git");
    command
        .current_dir(directory)
        .env_clear()
        .env("PATH", std::env::var_os("PATH").unwrap_or_default())
        .env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_CONFIG_GLOBAL", "/dev/null")
        .env("GIT_TERMINAL_PROMPT", "0")
        .env("GIT_ALLOW_PROTOCOL", "https")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .kill_on_drop(true);
    command
}

async fn run_git(command: &mut Command, operation: &str) -> Result<()> {
    let status = tokio::time::timeout(Duration::from_secs(180), command.status())
        .await
        .with_context(|| format!("Git timed out while trying to {operation}"))?
        .with_context(|| format!("Could not run Git to {operation}"))?;
    ensure!(status.success(), "Could not {operation}: Git returned {status}");
    Ok(())
}

fn required_env(name: &str) -> Result<String> {
    let value = std::env::var(name).with_context(|| format!("Set {name}"))?;
    ensure!(!value.trim().is_empty(), "Set {name}");
    Ok(value)
}

fn numeric_env(name: &str) -> Result<u64> {
    let value = required_env(name)?
        .parse()
        .with_context(|| format!("Set {name} to a positive number"))?;
    ensure!(value > 0, "Set {name} to a positive number");
    Ok(value)
}

async fn secret_from_env(secrets: &Client, env_var: &str) -> Result<String> {
    let value = secret_value(secrets, &required_env(env_var)?)
        .await
        .map_err(|_| anyhow!("Read the secret configured by {env_var}"))?;
    ensure!(!value.trim().is_empty(), "The secret configured by {env_var} is empty");
    Ok(value)
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;

    #[test]
    fn accepts_only_the_queued_same_repository_run_attempt() {
        let sha = "af043e23a7bf8706b8c35a7459a6170f549a1538";
        let job = ReviewJob {
            installation_id: 1,
            head_sha: sha.to_owned(),
            run_id: 2,
            conclusion: "success".to_owned(),
            run_attempt: 3,
        };
        let run = json!({
            "id": 2,
            "workflow_id": 4,
            "run_attempt": 3,
            "name": "PR CI",
            "event": "pull_request",
            "status": "completed",
            "conclusion": "success",
            "head_sha": sha,
            "repository": {"id": 5, "full_name": "owner/project"},
            "head_repository": {"id": 5},
            "pull_requests": []
        });
        let parsed: WorkflowRun = serde_json::from_value(run.clone()).unwrap();
        assert!(matches_job(&parsed, &job, 4, "owner/project"));

        for (field, value) in [
            ("run_attempt", json!(4)),
            ("workflow_id", json!(6)),
            ("conclusion", json!("failure")),
            ("head_repository", json!({"id": 7})),
            ("status", json!("in_progress")),
            ("event", json!("push")),
            ("head_sha", json!("other SHA")),
            ("repository", json!({"id": 5, "full_name": "owner/other"})),
        ] {
            let mut variant = run.clone();
            variant[field] = value;
            let parsed: WorkflowRun = serde_json::from_value(variant).unwrap();
            assert!(!matches_job(&parsed, &job, 4, "owner/project"), "{field}");
        }
    }
}
