# Rust samples

The Rust samples favor small, reviewable programs and deterministic tests built
on the published Strands Agents SDK crate.

## Learn

| Workshop | What you will build |
| --- | --- |
| [Build a Support Agent, End to End](01-learn/01-agent-application/) | Build, deploy, operate, and extend a support application through 25 progressive lessons |

## Technical use cases

| Sample | What you will build |
| --- | --- |
| [Amazon Ergo PR reviewer](05-technical-use-cases/ergo-pr-reviewer/) | Review a Git change against the result of a local check using Amazon Bedrock or OpenRouter |

The Rust samples require Rust 1.96 or newer. Workshops that call Amazon Bedrock
also require AWS credentials and model access; each workshop identifies which
steps can run entirely offline.
