# Deploy the research agent to Amazon Bedrock AgentCore Runtime

Install Node.js 20.12 or later, `uv`, the AWS CLI, and AgentCore CLI v1. Configure AWS credentials and the Region containing the memory you created in step 3.

```bash
npm install -g @aws/agentcore@1
export BEDROCK_AGENTCORE_MEMORY_ID="your-memory-id"
export RUNTIME_ROLE_ARN="your-workshop-runtime-role-arn"
./deploy.sh
```

The workshop runtime role needs permission to use that memory and invoke the model. `deploy.sh` creates an `Aim308Deploy` project, adds an HTTP runtime, copies the agent and its tools, sets the model and memory ID, and runs `agentcore deploy`. Rerun the script after editing the source. To change the model, set `BEDROCK_AGENTCORE_MODEL_ID` before running the script.

```bash
cd Aim308Deploy
agentcore status
agentcore invoke --runtime aim308_research_agent --payload '{"prompt":"What can you do?"}'
agentcore logs runtime --name aim308_research_agent --since 5m
agentcore traces runtime list --name aim308_research_agent
```

To run locally, start `agentcore dev --agent aim308_research_agent` and add `--local` to the invocation from another terminal. For the Boto3 example, set `AGENT_ARN` to the ARN shown by `agentcore status` and run `python ../invoke.py "What can you do?"`.

## Cleanup

```bash
agentcore remove runtime --name aim308_research_agent
agentcore deploy --yes
```
