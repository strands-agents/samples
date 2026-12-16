"""AgentCore CLI v1 project setup shared by the runtime deployment notebooks."""

import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import boto3

# `agentcore add runtime --build-config` first shipped in CLI 1.2.0.
MIN_CLI_VERSION = (1, 2, 0)


def check_cli_version():
    """Fail before creating anything if the installed AgentCore CLI is too old."""
    output = subprocess.run(
        ["agentcore", "--version"], check=True, capture_output=True, text=True
    ).stdout.strip()
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", output)
    if not match or tuple(map(int, match.groups())) < MIN_CLI_VERSION:
        required = ".".join(map(str, MIN_CLI_VERSION))
        raise RuntimeError(
            f"AgentCore CLI {required} or later is required (found {output!r}). "
            f"Run: npm install -g @aws/agentcore@^{required}"
        )


def prepare_project(
    project,
    runtime_name,
    *,
    entrypoint,
    requirements,
    modules=(),
    protocol="HTTP",
    role_arn=None,
):
    """Stage only the runtime's source files in this notebook's dedicated project."""
    check_cli_version()
    project = Path(project).resolve()
    if not project.exists():
        subprocess.run(
            [
                "agentcore",
                "create",
                "--name",
                project.name,
                "--skip-git",
                "--skip-install",
            ],
            cwd=project.parent,
            check=True,
        )
    spec_path = project / "agentcore" / "agentcore.json"
    spec = json.loads(spec_path.read_text())
    runtime = next(
        (item for item in spec.get("runtimes", []) if item["name"] == runtime_name),
        None,
    )
    dockerfile = Path(__file__).with_name("agentcore-notebook.Dockerfile").resolve()
    if runtime is None:
        args = [
            "agentcore",
            "add",
            "runtime",
            "--name",
            runtime_name,
            "--language",
            "python",
            "--protocol",
            protocol,
            "--build-config",
            json.dumps({"build": "Container", "dockerfile": str(dockerfile)}),
        ]
        if role_arn:
            args.extend(["--role-arn", role_arn])
        subprocess.run(args, cwd=project, check=True)
    elif (
        runtime.get("protocol", "HTTP") != protocol
        or runtime.get("executionRoleArn") != role_arn
    ):
        raise ValueError(
            f"Check the protocol and execution role for {runtime_name} in {spec_path}"
        )

    app = project / "app" / runtime_name
    shutil.copyfile(dockerfile, app / "Dockerfile")
    shutil.copyfile(entrypoint, app / "main.py")
    shutil.copyfile(requirements, app / "requirements.txt")
    for module in modules:
        shutil.copy(module, app)
    return project


def deploy_runtime(project, runtime_name, region):
    """Deploy the project and return the named runtime ARN reported by CLI v1."""
    subprocess.run(["agentcore", "deploy", "--region", region], cwd=project, check=True)
    result = subprocess.check_output(
        ["agentcore", "status", "--region", region, "--json"], cwd=project, text=True
    )
    for resource in json.loads(result)["resources"]:
        if (
            resource["resourceType"] == "runtime"
            and resource["name"] == runtime_name
            and resource.get("arn")
        ):
            return resource["arn"]
    raise RuntimeError(f"No deployed runtime ARN for {runtime_name} in {project}")


def wait_for_endpoint(runtime_arn, region):
    """Wait for the DEFAULT endpoint before sending the first invocation."""
    client = boto3.client("bedrock-agentcore-control", region_name=region)
    runtime_id = runtime_arn.rsplit("/", 1)[-1]
    for _ in range(60):
        try:
            endpoint = client.get_agent_runtime_endpoint(
                agentRuntimeId=runtime_id, endpointName="DEFAULT"
            )
        except client.exceptions.ResourceNotFoundException:
            time.sleep(10)
            continue
        status = endpoint["status"]
        if status == "READY":
            return status
        if status not in {"CREATING", "UPDATING"}:
            raise RuntimeError(
                f"Endpoint for {runtime_id} is {status}: {endpoint.get('failureReason', '')}"
            )
        time.sleep(10)
    raise TimeoutError(
        f"Endpoint for {runtime_id} did not become ready within ten minutes"
    )


def remove_runtime(project, runtime_name, region):
    """Remove the named runtime, then apply the changed project to its AWS target."""
    spec = json.loads((project / "agentcore" / "agentcore.json").read_text())
    if any(runtime["name"] == runtime_name for runtime in spec.get("runtimes", [])):
        subprocess.run(
            ["agentcore", "remove", "runtime", "--name", runtime_name],
            cwd=project,
            check=True,
        )
    subprocess.run(
        ["agentcore", "deploy", "--yes", "--region", region], cwd=project, check=True
    )
