# Strands Agents SDK Fundamentals (Python)

Step-by-step guides from basic agent creation to multi-agent orchestration.

## Index

| Folder | SDK Feature | Description |
|--------|-------------|-------------|
| [`01-first-agent`](./01-first-agent/) | `Agent` class | Create your first agent with system prompts |
| [`02-tools-and-mcp`](./02-tools-and-mcp/) | `@tool` decorator, MCP | Build custom tools and connect MCP servers |
| [`03-model-providers`](./03-model-providers/) | `OllamaModel`, `LiteLLMModel`, `OpenAIResponsesModel` | Run a local Ollama model, reach Azure OpenAI via LiteLLM, and call OpenAI on Amazon Bedrock |
| [`04-streaming`](./04-streaming/) | `stream_async`, callbacks | Stream responses in async/FastAPI apps |
| [`05-guardrails`](./05-guardrails/) | `guardrails` parameter | Add content filtering with Bedrock Guardrails |
| [`06-memory`](./06-memory/) | Memory tools | Persist agent memory across sessions |
| [`07-aws-services`](./07-aws-services/) | `retrieve` tool, `BedrockModel` | Connect to Knowledge Bases and DynamoDB |
| [`08-observability`](./08-observability/) | Tracing, evaluation | Trace with Langfuse, evaluate with RAGAS |
| [`09-bidi-streaming`](./09-bidi-streaming/) | `BidiAgent` | Build real-time voice agents |
| [`10-agents-as-tools`](./10-agents-as-tools/) | Hierarchical agents | Compose agents as callable tools |
| [`11-swarm`](./11-swarm/) | `Swarm` class | Build self-organizing agent teams |
| [`12-graph`](./12-graph/) | `GraphBuilder` | Create deterministic agent workflows |
| [`13-human-in-the-loop`](./13-human-in-the-loop/) | Interrupts, hooks | Implement approval workflows with human oversight |
| [`14-plugins`](./14-plugins/) | `Plugin`, `@hook` | Build reusable plugins that bundle hooks, tools, and state |
| [`15-skills`](./15-skills/) | AgentSkills plugin, Skill dataclass | Load specialized instructions on demand with skills |
| [`16-hooks-lifecycle`](./16-hooks-lifecycle/) | `HookProvider`, lifecycle events, `cancel_tool`, `retry`, `resume` | Tour the full hook lifecycle and use writable fields to control agent behavior |
| [`17-conversation-management`](./17-conversation-management/) | `SlidingWindowConversationManager`, `NullConversationManager`, `SummarizingConversationManager` | Control agent message history with sliding window, null, and summarizing strategies |
| [`18-self-improving-agents`](./18-self-improving-agents/) | `load_tools_from_directory`, dynamic system prompt, AgentCore Memory + Runtime | Build a self-extending, self-modifying, autonomous agent and deploy it (6 steps, AIM308) |
| [`19-structured-output`](./19-structured-output/) | Structured Output, Pydantic validation, `structured_output_model`, `field_validator` | Get validated, typed Pydantic objects back from agents instead of free-form text |
| [`20-session-management`](./20-session-management/) | `SessionManager`, `FileSessionManager`, `S3SessionManager`, `SessionRepository` | Persist agent state across restarts with pluggable backends |
| [`21-agent-application`](./21-agent-application/) | Agent loop, deployment, hooks, MCP tools, memory, model routing | Build Riley's support agent across 25 progressive lessons, from its first prompt and trusted tools to a typed application you can deploy, operate, and extend. |

## Getting Started

Start with [`01-first-agent`](./01-first-agent/) if you're new to Strands Agents, then progress in order.

Prefer a guided project? [`Build a Support Agent, End to End`](./21-agent-application/)
progresses from a first agent to a deployed and observable support application
with advanced integrations.

[Strands Agents Documentation](https://strandsagents.com/)
