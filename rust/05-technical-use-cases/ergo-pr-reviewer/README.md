# Amazon Ergo PR reviewer

Review a proposed Git change with Amazon Ergo-1.0. This Rust CLI inspects committed code and reports its findings
alongside the result of a check you choose.

## Overview

One Strands Harness agent reads the diff from the merge base to the proposed commit, opens surrounding code, and
searches for callers. The CLI runs the command you supply in a temporary checkout of the proposed commit and gives its
result to the reviewer. The reviewer prints Markdown with findings, verification, and a verdict.

## Prerequisites

- Rust 1.96 or later and Git.
- A local Git checkout with the base and head refs you intend to review.
- A check command you can run with your local permissions on the branch under review.
- AWS credentials with access to Amazon Ergo-1.0 on Amazon Bedrock or an OpenRouter API key for a review using a model.

## Setup

If you downloaded the project, extract it and open a shell in the project directory. To get it from GitHub, run the
following commands.

```sh
git clone https://github.com/strands-agents/samples.git
cd samples/rust/05-technical-use-cases/ergo-pr-reviewer
```

## Usage

### Check the inputs locally

Set the repository path and refs. The example uses `cargo test` as the check. Put your project's test or lint command
after the last `--`. The first build may download Rust dependencies.

```sh
REVIEW_REPO="/path/to/your/checkout"
REVIEW_BASE=origin/main
REVIEW_HEAD=HEAD

cargo run --locked -- --repo "$REVIEW_REPO" --base "$REVIEW_BASE" --head "$REVIEW_HEAD" \
  --dry-run -- cargo test
```

The dry run prints the changed paths and the check result as JSON and skips the model call. Run checks on branches you
trust to execute locally.

### Review with Amazon Bedrock

The CLI uses the AWS credential chain and the US cross-Region inference profile `us.amazon.ergo-1.0`. The caller needs
`bedrock:InvokeModelWithResponseStream` access to the inference profile and the foundation model in its destination
Regions. [Amazon Bedrock inference profile prerequisites](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-prereq.html)

```sh
cargo run --locked -- --provider bedrock --region us-east-1 \
  --repo "$REVIEW_REPO" --base "$REVIEW_BASE" --head "$REVIEW_HEAD" -- cargo test
```

### Review with OpenRouter

Set `OPENROUTER_API_KEY` in your environment. The CLI requests `amazon/ergo-1.0` through Chat Completions.
[Amazon Ergo on OpenRouter](https://openrouter.ai/amazon/ergo-1.0)

```sh
cargo run --locked -- --provider openrouter \
  --repo "$REVIEW_REPO" --base "$REVIEW_BASE" --head "$REVIEW_HEAD" -- cargo test
```

The diff, source, and test evidence the model requests go to the provider you choose. Add `--instructions` with the
change's intent or acceptance criteria to focus the review. Run `cargo run --locked -- --help` for all options.

## Deploy to AWS Lambda

The hosted reviewer uses one arm64 Amazon Linux 2023 image for two Lambda functions. An API Gateway HTTP API receives
GitHub webhooks at `POST /github`. The ingress verifies the signature and confirms the repository and workflow ID
before it queues the completed run in Amazon SQS. The worker verifies the run against GitHub, fetches the pinned Git
commits, and publishes an advisory **Amazon Ergo review** check on that head SHA. Your Actions workflow runs the
tests, and the review cites that run's conclusion and URL.

### Prepare one GitHub repository and App

1. Copy [`deploy/review-ci.yml`](deploy/review-ci.yml) to `.github/workflows/ergo-review-ci.yml` in the target repository.
   Replace `cargo +1.96.0 test --locked` and the preceding toolchain step with your existing test setup and command.
   Keep the `pull_request` trigger, same-repository job condition, and explicit checkout of the PR head SHA. Put the
   workflow on the default branch before testing the integration.
2. Look up the numeric workflow ID with `gh api repos/OWNER/REPO/actions/workflows/ergo-review-ci.yml --jq .id`.
3. Create a private GitHub App and record its numeric App ID. Give it **Actions** read, **Contents** read,
   **Pull requests** read, and **Checks** write repository permissions. GitHub supplies **Metadata** read. Generate a
   private key and install the App on just the target repository. Leave the webhook inactive while you deploy.
   [GitHub App setup](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app)

The reviewer handles a completed run when it identifies exactly one open pull request in the configured repository.
It skips forks and superseded commits. Keep the check advisory in your branch rules.

### Create deployment secrets

Create separate Secrets Manager secrets in `us-east-1` with the default Secrets Manager encryption key. Select
**Other type of secret** and enter each value as plaintext. The stack parameters take the complete secret ARNs.

| Parameter | Secret value |
| --- | --- |
| `GitHubWebhookSecretArn` | A random signing secret, such as the output of `openssl rand -hex 32` with no trailing newline |
| `GitHubPrivateKeySecretArn` | The complete downloaded GitHub App private key PEM |
| `OpenRouterKeySecretArn` | The OpenRouter API key for `ReviewProvider=openrouter`. Keep the default parameter for Amazon Bedrock |

### Build and deploy

Install Docker, the AWS SAM CLI, and the AWS CLI. Use an arm64 Docker host or enable Linux arm64 emulation on x86.
Validate and build from the sample directory before deploying the stack.

```sh
sam validate --lint --template-file deploy/template.yaml --region us-east-1
sam build --template-file deploy/template.yaml
sam deploy --guided --region us-east-1
sam list stack-outputs --stack-name ergo-pr-reviewer --region us-east-1
```

In guided deploy, use `ergo-pr-reviewer` for the stack name, enter the repository as `OWNER/REPO`, and supply the
numeric workflow ID, numeric App ID, provider, and secret ARNs. Let SAM create IAM roles and choose or create the ECR
image repositories. The webhook route is public so GitHub can deliver to it. Its handler authenticates the body with
the webhook signing secret. The worker uses 2 GB of scratch storage to fetch Git history. Adjust `EphemeralStorage`
in the template if your repository needs more room.

In the GitHub App settings, activate the webhook and set the URL to the `WebhookUrl` output. Use the same signing
secret you saved in Secrets Manager, enable SSL verification, and subscribe only to the **Workflow run** event.

### Verify and clean up

Open or update a same-repository PR. When the configured Actions workflow finishes, look for **Amazon Ergo review** under
Checks on the PR's head commit. The GitHub App's webhook deliveries show `202` for a queued review and `204` for an
ignored event. `WebhookLogGroup` and `ReviewWorkerLogGroup` are CloudWatch Logs group names in the stack outputs.
Failed jobs retry and then move to the queue at `ReviewDeadLetterQueueUrl`.

Deactivate the App webhook before tearing down the stack. Run `sam delete --stack-name ergo-pr-reviewer --region us-east-1`,
then remove the App installation, workflow, and any secrets you created for this deployment.
