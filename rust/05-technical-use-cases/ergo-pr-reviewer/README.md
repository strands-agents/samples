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
