# Model-Agnostic Guardrails with Interventions

Screen a Strands agent's input, tool calls, tool results, and output with a second model from any provider. The guardrail is one `InterventionHandler`, so it works the same whether the agent runs on Amazon Bedrock, OpenAI, Anthropic, or a local model.

## Tutorial Details

| Information | Details |
|---|---|
| **Strands Features** | Interventions, structured output, LiteLLM model provider |
| **Agent Pattern** | Single agent with a separate classifier model |
| **Tools** | One custom tool with synthetic bank transactions |
| **Model** | Amazon Nova 2 Lite on Amazon Bedrock by default; any LiteLLM model |

## How It Works

```mermaid
flowchart LR
    U[User] --> I{{before_invocation}} --> M[Agent model]
    M --> T{{before_tool_call}} --> F[Tool]
    F --> R{{after_tool_call}} --> M
    M --> O{{after_model_call}} --> A[Answer]
```

At each step, `ModelGuardrail` in [`guardrail.py`](./guardrail.py) asks the classifier for a category and acts on it:

| Step | Protects against | When content is blocked |
|---|---|---|
| `before_invocation` | Unsafe or off-topic requests | `Deny`: the agent model is never called |
| `before_tool_call` | Unsafe tool arguments | `Deny`: the tool never runs |
| `after_tool_call` | Instructions planted in tool data | `Transform`: the model sees a "withheld" notice |
| `after_model_call` | Sensitive data in the answer | `Transform`: the text is replaced |

### Failing closed

`Deny` has no effect on the two `after_*` events. That includes the `Deny` created by `on_error = "deny"`: if a handler raises there, Strands logs a warning and the unscreened content continues. This sample catches classifier errors and timeouts itself, then blocks the content as `guardrail_unavailable`.

## Prerequisites

- Python 3.10 or higher
- For the default models: AWS credentials with permission to invoke Amazon Nova 2 Lite in a US Region

## Getting Started

```bash
pip install -r requirements.txt
export AWS_REGION=us-east-1
python main.py
```

The demo sends three requests: a normal question, a harmful one, and a question about a transaction whose memo contains planted instructions.

To use other models, set [LiteLLM model names](https://docs.litellm.ai/docs/providers) and that provider's credentials. The agent and the guardrail can use different providers:

```bash
export AGENT_MODEL="openai/<model>"
export GUARDRAIL_MODEL="anthropic/<model>"
```

The guardrail model must support tool calling, which Strands uses for structured output.

Run the tests offline, without credentials:

```bash
python -m pytest
```

## Before You Use This in Production

- **Measure the classifier.** A model-based guardrail misses some attacks and blocks some valid requests. Test it on labeled examples from your domain, and keep authorization checks in your tools.
- **Plan for cost and latency.** A turn with one tool call adds at least four classifier calls.
- **Hold back streamed output.** Tokens reach a streaming callback before `after_model_call` runs. This sample sets `callback_handler=None` and prints only the final result.
- **Text only.** Images, documents, and other content that cannot be screened are blocked.
- **History.** A blocked tool call's arguments stay in the conversation history, although the tool does not run.

## Cleanup

This sample creates no AWS resources.

## Additional Resources

- [Amazon Bedrock Guardrails sample](../../../01-learn/05-guardrails)
- [Guardrail integrations](../../../03-integrate/guardrails)
- [Strands Agents documentation](https://strandsagents.com/)
