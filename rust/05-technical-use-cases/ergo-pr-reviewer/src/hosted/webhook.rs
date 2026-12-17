use anyhow::{Context, Result};
use hmac::{Hmac, KeyInit, Mac};
use lambda_http::{Body, Request, Response, http::StatusCode};
use serde::Deserialize;
use sha2::Sha256;

use super::{ReviewJob, secret_value};

pub(super) struct Ingress {
    repository: String,
    workflow_id: u64,
    signing_secret: String,
    queue: aws_sdk_sqs::Client,
    queue_url: String,
}

#[derive(Deserialize)]
struct Delivery {
    action: String,
    repository: Repository,
    installation: Option<Installation>,
    workflow_run: WorkflowRun,
}

#[derive(Deserialize)]
struct Repository {
    full_name: String,
}

#[derive(Deserialize)]
struct Installation {
    id: u64,
}

#[derive(Deserialize)]
struct WorkflowRun {
    id: u64,
    workflow_id: u64,
    event: String,
    status: String,
    conclusion: Option<String>,
    head_sha: String,
    run_attempt: u64,
}

impl Ingress {
    pub(super) async fn new(secrets: &aws_sdk_secretsmanager::Client, queue: aws_sdk_sqs::Client) -> Result<Self> {
        let secret_arn = std::env::var("GITHUB_WEBHOOK_SECRET_ARN").context("Set GITHUB_WEBHOOK_SECRET_ARN")?;
        Ok(Self {
            repository: std::env::var("GITHUB_REPOSITORY").context("Set GITHUB_REPOSITORY")?,
            workflow_id: std::env::var("GITHUB_WORKFLOW_ID")?
                .parse()
                .context("GITHUB_WORKFLOW_ID must be numeric")?,
            signing_secret: secret_value(secrets, &secret_arn).await?,
            queue,
            queue_url: std::env::var("REVIEW_QUEUE_URL").context("Set REVIEW_QUEUE_URL")?,
        })
    }

    // --8<-- [start:queue_review]
    pub(super) async fn handle(&self, request: Request) -> Result<Response<Body>> {
        // Verify GitHub's signature on the raw bytes before interpreting the event.
        let signature = request
            .headers()
            .get("x-hub-signature-256")
            .and_then(|value| value.to_str().ok());
        if !valid_signature(self.signing_secret.as_bytes(), request.body().as_ref(), signature) {
            return response(StatusCode::UNAUTHORIZED);
        }
        if request
            .headers()
            .get("x-github-event")
            .is_none_or(|event| event != "workflow_run")
        {
            return response(StatusCode::NO_CONTENT);
        }
        let Ok(delivery) = serde_json::from_slice(request.body().as_ref()) else {
            return response(StatusCode::BAD_REQUEST);
        };
        let Some(job) = matching_job(delivery, &self.repository, self.workflow_id) else {
            return response(StatusCode::NO_CONTENT);
        };

        // Acknowledge only after SQS accepts the job. The worker does the model calls.
        self.queue
            .send_message()
            .queue_url(&self.queue_url)
            .message_body(serde_json::to_string(&job)?)
            .send()
            .await
            .context("Queue the review job")?;
        response(StatusCode::ACCEPTED)
    }
    // --8<-- [end:queue_review]
}

fn valid_signature(secret: &[u8], body: &[u8], signature: Option<&str>) -> bool {
    let Some(signature) = signature.and_then(|value| value.strip_prefix("sha256=")) else {
        return false;
    };
    let mut expected = [0; 32];
    if hex::decode_to_slice(signature, &mut expected).is_err() {
        return false;
    }
    let Ok(mut mac) = Hmac::<Sha256>::new_from_slice(secret) else {
        return false;
    };
    mac.update(body);
    mac.verify_slice(&expected).is_ok()
}

fn matching_job(delivery: Delivery, repository: &str, workflow_id: u64) -> Option<ReviewJob> {
    let run = delivery.workflow_run;
    if delivery.action != "completed"
        || !delivery.repository.full_name.eq_ignore_ascii_case(repository)
        || run.workflow_id != workflow_id
        || run.event != "pull_request"
        || run.status != "completed"
    {
        return None;
    }
    Some(ReviewJob {
        installation_id: delivery.installation?.id,
        head_sha: run.head_sha,
        run_id: run.id,
        conclusion: run.conclusion?,
        run_attempt: run.run_attempt,
    })
}

fn response(status: StatusCode) -> Result<Response<Body>> {
    Ok(Response::builder().status(status).body(Body::Empty)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn verifies_raw_webhook_bytes() {
        let secret = b"another test signing secret";
        let body = br#"{"action":"completed"}"#;
        let mut mac = Hmac::<Sha256>::new_from_slice(secret).unwrap();
        mac.update(body);
        let signature = format!("sha256={}", hex::encode(mac.finalize().into_bytes()));

        assert!(valid_signature(secret, body, Some(&signature)));
        assert!(!valid_signature(secret, b"{}", Some(&signature)));
        assert!(!valid_signature(secret, body, None));
    }

    #[test]
    fn queues_only_the_configured_completed_pr_workflow() {
        let fixture = r#"{
            "action":"completed", "repository":{"full_name":"owner/project"}, "installation":{"id":7},
            "workflow_run":{"id":11,"workflow_id":5,"event":"pull_request","status":"completed",
            "head_sha":"1234567890123456789012345678901234567890","conclusion":"failure","run_attempt":2}
        }"#;
        let job = matching_job(serde_json::from_str(fixture).unwrap(), "owner/project", 5).unwrap();
        assert_eq!((job.installation_id, job.run_id, job.run_attempt), (7, 11, 2));
        assert_eq!(job.conclusion, "failure");
        assert!(matching_job(serde_json::from_str(fixture).unwrap(), "owner/unrelated", 5).is_none());
        assert!(matching_job(serde_json::from_str(fixture).unwrap(), "owner/project", 6).is_none());
    }
}
