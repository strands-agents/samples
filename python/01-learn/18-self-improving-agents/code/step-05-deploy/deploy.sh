#!/usr/bin/env bash
# Deploy the workshop agent with AgentCore CLI v1.
set -euo pipefail

PROJECT_NAME="${AIM308_PROJECT_NAME:-Aim308Deploy}"
AGENT_NAME="${AIM308_AGENT_NAME:-aim308_research_agent}"
PROJECT_DIR="${AIM308_PROJECT_DIR:-./$PROJECT_NAME}"
REGION="${AWS_REGION:-us-east-1}"
export BEDROCK_AGENTCORE_MODEL_ID="${BEDROCK_AGENTCORE_MODEL_ID:-global.anthropic.claude-opus-4-8}"
: "${BEDROCK_AGENTCORE_MEMORY_ID:?Set the memory ID from step 3 before deploying}"
CODE_DIR="$(cd "$(dirname "$0")" && pwd)"

if [[ ! -d "$PROJECT_DIR" ]]; then
    mkdir -p "$(dirname "$PROJECT_DIR")"
    (cd "$(dirname "$PROJECT_DIR")" && agentcore create --name "$(basename "$PROJECT_DIR")" --skip-git --skip-install)
fi
cd "$PROJECT_DIR"

# Existing CLI v0 projects must be migrated in place to keep their deployed resources.
if ! python3 -c 'import json; assert json.load(open("agentcore/agentcore.json")).get("version") == 2'; then
    echo "Migrate the existing project with agentcore migrate before rerunning deploy.sh." >&2
    exit 1
fi
if ! python3 - "$AGENT_NAME" <<'PYTHON'
import json, sys
with open("agentcore/agentcore.json") as source:
    runtimes = json.load(source).get("runtimes", [])
sys.exit(0 if any(runtime["name"] == sys.argv[1] for runtime in runtimes) else 1)
PYTHON
then
    role_args=()
    if [[ -n "${RUNTIME_ROLE_ARN:-}" ]]; then role_args=(--role-arn "$RUNTIME_ROLE_ARN"); fi
    agentcore add runtime --name "$AGENT_NAME" --language python --protocol HTTP ${role_args[@]+"${role_args[@]}"}
fi

# Update only this runtime's workshop settings, preserving any other environment variables.
app_dir=$(python3 - "$AGENT_NAME" <<'PYTHON'
import json, os, sys
from pathlib import Path
spec = Path("agentcore/agentcore.json")
project = json.loads(spec.read_text())
runtime = next(item for item in project["runtimes"] if item["name"] == sys.argv[1])
keys = ("BEDROCK_AGENTCORE_MEMORY_ID", "BEDROCK_AGENTCORE_MODEL_ID")
other = [item for item in runtime.get("envVars", []) if item["name"] not in keys]
runtime["envVars"] = other + [{"name": key, "value": os.environ[key]} for key in keys]
if os.environ.get("RUNTIME_ROLE_ARN"):
    runtime["executionRoleArn"] = os.environ["RUNTIME_ROLE_ARN"]
spec.write_text(json.dumps(project, indent=2) + "\n")
print(runtime["codeLocation"])
PYTHON
)
# A migrated project may already point to this source directory.
if [[ "$(cd "$app_dir" && pwd)" != "$CODE_DIR" ]]; then
    cp "$CODE_DIR/agent.py" "$CODE_DIR/pyproject.toml" "$app_dir/"
    mkdir -p "$app_dir/tools"
    cp "$CODE_DIR"/tools/*.py "$app_dir/tools/"
fi
agentcore deploy --region "$REGION"
