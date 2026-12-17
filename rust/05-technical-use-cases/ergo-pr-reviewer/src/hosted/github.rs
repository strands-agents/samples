use std::time::{Duration, SystemTime, UNIX_EPOCH};

use anyhow::{Context, Result, anyhow, ensure};
use jsonwebtoken::{Algorithm, EncodingKey, Header};
use reqwest::{Client, Method, RequestBuilder, Response, redirect::Policy};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use serde_json::json;

const API: &str = "https://api.github.com";
const CHECK_NAME: &str = "Amazon Ergo review";
const MAX_REPORT_BYTES: usize = 60_000;

pub(super) struct Github {
    client: Client,
    repository: String,
    app_id: u64,
    token: String,
}

#[derive(Serialize)]
struct AppClaims {
    iat: u64,
    exp: u64,
    iss: String,
}

#[derive(Deserialize)]
struct InstallationToken {
    token: String,
}

#[derive(Deserialize)]
pub(super) struct WorkflowRun {
    pub id: u64,
    pub workflow_id: u64,
    pub run_attempt: u64,
    pub name: String,
    pub event: String,
    pub status: String,
    pub conclusion: Option<String>,
    pub head_sha: String,
    pub repository: RepositoryIdentity,
    pub head_repository: Option<RepositoryIdentity>,
    pub pull_requests: Vec<PullRequest>,
}

#[derive(Deserialize)]
pub(super) struct RepositoryIdentity {
    pub id: u64,
    pub full_name: Option<String>,
}

#[derive(Deserialize)]
pub(super) struct PullRequest {
    pub number: u64,
    pub state: Option<String>,
    pub base: PullRequestRef,
    pub head: PullRequestRef,
}

#[derive(Deserialize)]
pub(super) struct PullRequestRef {
    #[serde(rename = "ref")]
    pub reference: Option<String>,
    pub sha: String,
    pub repo: Option<RepositoryIdentity>,
}

#[derive(Deserialize)]
struct CheckRuns {
    check_runs: Vec<CheckRun>,
}

#[derive(Deserialize)]
pub(super) struct CheckRun {
    id: u64,
    external_id: Option<String>,
    details_url: Option<String>,
}

impl CheckRun {
    pub(super) fn covers(&self, run_id: u64, run_attempt: u64) -> bool {
        self.details_url
            .as_deref()
            .and_then(|url| url.split_once("/actions/runs/"))
            .and_then(|(_, suffix)| suffix.split_once("/attempts/"))
            .and_then(|(id, attempt)| Some((id.parse::<u64>().ok()?, attempt.parse::<u64>().ok()?)))
            .is_some_and(|published| published >= (run_id, run_attempt))
    }
}

impl Github {
    pub(super) async fn connect(
        repository: String,
        app_id: u64,
        installation_id: u64,
        private_key: &str,
    ) -> Result<Self> {
        ensure!(
            app_id > 0 && installation_id > 0,
            "GitHub App and installation IDs must be positive"
        );
        let (owner, name) = repository
            .split_once('/')
            .context("Set GITHUB_REPOSITORY to owner/name")?;
        ensure!(
            [owner, name].into_iter().all(valid_name),
            "Set GITHUB_REPOSITORY to owner/name"
        );
        let client = Client::builder()
            .https_only(true)
            .redirect(Policy::none())
            .user_agent("strands-ergo-pr-reviewer")
            .timeout(Duration::from_secs(30))
            .build()
            .map_err(|_| anyhow!("Create the GitHub API client"))?;
        let jwt = app_jwt(app_id, private_key)?;
        let token: InstallationToken = send_json(
            client
                .post(format!("{API}/app/installations/{installation_id}/access_tokens"))
                .bearer_auth(jwt)
                .json(&json!({
                    "repositories": [name],
                    "permissions": {
                        "actions": "read",
                        "checks": "write",
                        "contents": "read",
                        "pull_requests": "read",
                    },
                })),
            "create the GitHub App installation token",
        )
        .await?;
        ensure!(
            !token.token.trim().is_empty(),
            "GitHub returned an empty installation token"
        );
        Ok(Self {
            client,
            repository,
            app_id,
            token: token.token,
        })
    }

    pub(super) fn repository(&self) -> &str {
        &self.repository
    }

    pub(super) fn installation_token(&self) -> &str {
        &self.token
    }

    pub(super) fn attempt_url(&self, run_id: u64, run_attempt: u64) -> String {
        format!(
            "https://github.com/{}/actions/runs/{run_id}/attempts/{run_attempt}",
            self.repository
        )
    }

    pub(super) async fn workflow_run(&self, run_id: u64) -> Result<WorkflowRun> {
        send_json(
            self.request(Method::GET, &format!("actions/runs/{run_id}")),
            "read the GitHub Actions run",
        )
        .await
    }

    pub(super) async fn pull_request(&self, number: u64) -> Result<PullRequest> {
        send_json(
            self.request(Method::GET, &format!("pulls/{number}")),
            "read the GitHub pull request",
        )
        .await
    }

    pub(super) async fn check_run(&self, head_sha: &str) -> Result<Option<CheckRun>> {
        let checks: CheckRuns = send_json(
            self.request(Method::GET, &format!("commits/{head_sha}/check-runs"))
                .query(&[
                    ("check_name", CHECK_NAME),
                    ("app_id", &self.app_id.to_string()),
                    ("filter", "all"),
                    ("per_page", "100"),
                ]),
            "find the existing Ergo check run",
        )
        .await?;
        let external_id = external_id(head_sha);
        Ok(checks
            .check_runs
            .into_iter()
            .find(|run| run.external_id.as_deref() == Some(&external_id)))
    }

    pub(super) async fn publish(
        &self,
        head_sha: &str,
        existing: Option<CheckRun>,
        details_url: &str,
        mut report: String,
    ) -> Result<()> {
        if report.len() > MAX_REPORT_BYTES {
            report.truncate(report.floor_char_boundary(MAX_REPORT_BYTES));
            report.push_str("\n\n[Review exceeded the check output limit.]");
        }
        let mut body = json!({
            "name": CHECK_NAME,
            "external_id": external_id(head_sha),
            "details_url": details_url,
            "status": "completed",
            "conclusion": "neutral",
            "output": {
                "title": "Amazon Ergo advisory review",
                "summary": report,
            },
        });
        let request = if let Some(check) = existing {
            self.request(Method::PATCH, &format!("check-runs/{}", check.id))
        } else {
            body["head_sha"] = json!(head_sha);
            self.request(Method::POST, "check-runs")
        };
        send(request.json(&body), "publish the Ergo check run").await?;
        Ok(())
    }

    fn request(&self, method: Method, path: &str) -> RequestBuilder {
        self.client
            .request(method, format!("{API}/repos/{}/{path}", self.repository))
            .bearer_auth(&self.token)
    }
}

fn valid_name(value: &str) -> bool {
    !value.is_empty()
        && value != "."
        && value != ".."
        && value.bytes().all(|b| b.is_ascii_alphanumeric() || b"._-".contains(&b))
}

fn external_id(head_sha: &str) -> String {
    format!("ergo-pr-reviewer:{head_sha}")
}

fn app_jwt(app_id: u64, private_key: &str) -> Result<String> {
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs();
    let key = EncodingKey::from_rsa_pem(private_key.as_bytes())
        .map_err(|_| anyhow!("Read the GitHub App RSA private key"))?;
    jsonwebtoken::encode(
        &Header::new(Algorithm::RS256),
        &AppClaims {
            iat: now.saturating_sub(60),
            exp: now + 9 * 60,
            iss: app_id.to_string(),
        },
        &key,
    )
    .map_err(|_| anyhow!("Sign the GitHub App JWT"))
}

async fn send_json<T: DeserializeOwned>(request: RequestBuilder, operation: &str) -> Result<T> {
    send(request, operation)
        .await?
        .json()
        .await
        .map_err(|_| anyhow!("GitHub returned an invalid response while trying to {operation}"))
}

async fn send(request: RequestBuilder, operation: &str) -> Result<Response> {
    let response = request
        .header("Accept", "application/vnd.github+json")
        .header("X-GitHub-Api-Version", "2022-11-28")
        .send()
        .await
        .map_err(|_| anyhow!("Could not {operation}"))?;
    let status = response.status();
    ensure!(
        status.is_success(),
        "Could not {operation}: GitHub returned HTTP {status}"
    );
    Ok(response)
}
