mod github;
mod webhook;
mod worker;

use std::sync::Arc;

use anyhow::{Context, Result, anyhow, bail};
use lambda_runtime::{Error, LambdaEvent, service_fn};
use serde::{Deserialize, Serialize};

#[derive(Debug, Deserialize, PartialEq, Serialize)]
struct ReviewJob {
    installation_id: u64,
    head_sha: String,
    run_id: u64,
    conclusion: String,
    run_attempt: u64,
}

#[derive(Deserialize)]
struct QueueEvent {
    #[serde(rename = "Records")]
    records: Vec<QueueRecord>,
}

#[derive(Deserialize)]
struct QueueRecord {
    body: String,
}

pub async fn run() -> Result<(), Error> {
    let mode = std::env::args()
        .nth(1)
        .context("Set the Lambda image command to webhook or worker")?;
    let aws = aws_config::load_defaults(aws_config::BehaviorVersion::latest()).await;
    let secrets = aws_sdk_secretsmanager::Client::new(&aws);

    match mode.as_str() {
        "webhook" => {
            let ingress = Arc::new(webhook::Ingress::new(&secrets, aws_sdk_sqs::Client::new(&aws)).await?);
            lambda_http::run(service_fn(move |request| {
                let ingress = ingress.clone();
                async move { ingress.handle(request).await.map_err(Error::from) }
            }))
            .await
        }
        "worker" => {
            lambda_runtime::run(service_fn(move |event: LambdaEvent<QueueEvent>| {
                let secrets = secrets.clone();
                async move {
                    for record in event.payload.records {
                        let job = serde_json::from_str(&record.body).context("Read queued review job")?;
                        worker::worker(job, &secrets).await?;
                    }
                    Ok::<(), Error>(())
                }
            }))
            .await
        }
        _ => Err(anyhow!("Unknown Lambda image command {mode:?}. Use webhook or worker.").into()),
    }
}

async fn secret_value(secrets: &aws_sdk_secretsmanager::Client, arn: &str) -> Result<String> {
    let secret = secrets
        .get_secret_value()
        .secret_id(arn)
        .send()
        .await
        .context("Read configured secret")?;
    match secret.secret_string {
        Some(value) if !value.trim().is_empty() => Ok(value),
        _ => bail!("The configured secret must contain a nonempty secret string"),
    }
}
