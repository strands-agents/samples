import assert from "node:assert/strict";
import test from "node:test";

import {
  loadRuntimeConfig,
  publicRuntimeConfig,
} from "../src/12_configure_runtime.js";
import { ReadinessGate } from "../src/13_health_and_readiness.js";
import { runSmokeChecks } from "../src/14_smoke_test.js";
import { decideRelease } from "../src/15_release_safety.js";
import { isToolAllowed } from "../src/20_authorize_tools.js";
import {
  evaluateTradeoffs,
  selectOperatingProfile,
} from "../src/25_optimize_tradeoffs.js";
import {
  normalizeAgentCoreSessionId,
  parseAgentCoreInvocation,
} from "../src/agentcore-http.js";

test("runtime configuration applies defaults and redacts the token", () => {
  const config = loadRuntimeConfig({
    SUPPORT_API_TOKEN: "a-secure-test-token",
  });

  assert.deepEqual(config, {
    host: "127.0.0.1",
    port: 8000,
    implementation: "harness",
    modelProvider: "bedrock",
    modelId: "global.anthropic.claude-sonnet-4-6",
    sessionDir: ".workshop-sessions",
    persistSessions: false,
    apiToken: "a-secure-test-token",
  });
  assert.deepEqual(publicRuntimeConfig(config), {
    host: "127.0.0.1",
    port: 8000,
    implementation: "harness",
    modelProvider: "bedrock",
    modelId: "global.anthropic.claude-sonnet-4-6",
    modelBaseUrl: undefined,
    sessionDir: ".workshop-sessions",
    persistSessions: false,
    apiTokenConfigured: true,
  });
});

test("runtime configuration rejects an invalid port", () => {
  assert.throws(() => loadRuntimeConfig({ PORT: "70000" }));
});

test("readiness changes from starting to ready to draining", () => {
  const gate = new ReadinessGate();

  assert.deepEqual(gate.agentCoreHealth(), { status: "Healthy" });
  assert.deepEqual(gate.readiness(), {
    status: "starting",
    ready: false,
  });
  gate.markReady();
  assert.deepEqual(gate.agentCoreHealth(), { status: "Healthy" });
  assert.deepEqual(gate.readiness(), {
    status: "ready",
    ready: true,
  });
  gate.beginDrain();
  gate.markReady();
  assert.deepEqual(gate.agentCoreHealth(), { status: "Healthy" });
  assert.deepEqual(gate.readiness(), {
    status: "draining",
    ready: false,
  });
  assert.deepEqual(gate.health(), { status: "ok" });
});

test("AgentCore requests accept runtime session ids without exposing them as paths", () => {
  const runtimeSessionId = "Runtime_SESSION/With:Characters";
  const normalized = normalizeAgentCoreSessionId(runtimeSessionId);

  assert.match(normalized, /^agentcore-[a-f0-9]{48}$/u);
  assert.equal(normalizeAgentCoreSessionId(runtimeSessionId), normalized);
  assert.deepEqual(
    parseAgentCoreInvocation({
      prompt: "Check ORD-123",
      sessionId: runtimeSessionId,
    }),
    {
      chat: normalized,
      message: "Check ORD-123",
    },
  );
  assert.deepEqual(
    parseAgentCoreInvocation(
      { prompt: "Check ORD-123", sessionId: "body-session" },
      "header-session",
    ),
    {
      chat: "header-session",
      message: "Check ORD-123",
    },
  );
  assert.equal(parseAgentCoreInvocation({ sessionId: "missing-message" }), undefined);
});

test("smoke checks validate probes and the chat response contract", async () => {
  const requests: Array<{ url: string; method: string }> = [];
  const request = async (
    input: string | URL | Request,
    init?: RequestInit,
  ) => {
    const url = String(input);
    requests.push({ url, method: init?.method ?? "GET" });
    if (url.endsWith("/api/chat")) {
      return Response.json({
        text: "ORD-123 is in transit.",
        ui: [],
      });
    }
    if (url.endsWith("/ping")) {
      return Response.json({ status: "Healthy" });
    }
    return new Response(null, { status: 200 });
  };

  const checks = await runSmokeChecks(
    "http://127.0.0.1:8000/",
    request as typeof fetch,
  );

  assert.deepEqual(requests, [
    { url: "http://127.0.0.1:8000/health", method: "GET" },
    { url: "http://127.0.0.1:8000/ready", method: "GET" },
    { url: "http://127.0.0.1:8000/ping", method: "GET" },
    { url: "http://127.0.0.1:8000/api/chat", method: "POST" },
  ]);
  assert.deepEqual(checks, [
    { path: "/health", ok: true, status: 200 },
    { path: "/ready", ok: true, status: 200 },
    { path: "/ping", ok: true, status: 200 },
    { path: "/api/chat", ok: true, status: 200 },
  ]);
});

test("smoke checks reject a malformed AgentCore health response", async () => {
  const request = async (input: string | URL | Request) => {
    const url = String(input);
    if (url.endsWith("/ping")) {
      return Response.json({ status: "starting" });
    }
    if (url.endsWith("/api/chat")) {
      return Response.json({
        text: "ORD-123 is in transit.",
        ui: [],
      });
    }
    return new Response(null, { status: 200 });
  };

  const checks = await runSmokeChecks(
    "http://127.0.0.1:8000",
    request as typeof fetch,
  );

  assert.deepEqual(checks.find(({ path }) => path === "/ping"), {
    path: "/ping",
    ok: false,
    status: 200,
  });
});

test("smoke checks reject a malformed chat response", async () => {
  const request = async (input: string | URL | Request) => {
    const url = String(input);
    if (url.endsWith("/api/chat")) {
      return Response.json({ text: "Missing the UI field." });
    }
    if (url.endsWith("/ping")) {
      return Response.json({ status: "Healthy" });
    }
    return new Response(null, { status: 200 });
  };

  const checks = await runSmokeChecks(
    "http://127.0.0.1:8000",
    request as typeof fetch,
  );

  assert.deepEqual(checks.at(-1), {
    path: "/api/chat",
    ok: false,
    status: 200,
  });
});

test("release decisions preserve a rollback path", () => {
  assert.equal(decideRelease("support-app:sha-123", true).action, "promote");
  assert.equal(decideRelease("support-app:sha-123", false).action, "rollback");
  assert.throws(() => decideRelease("invalid tag with spaces", true));
});

test("authorization grants reads and limits write actions by role", () => {
  assert.equal(isToolAllowed("viewer", "get_order_status"), true);
  assert.equal(isToolAllowed("viewer", "create_support_case"), false);
  assert.equal(isToolAllowed("support-agent", "create_support_case"), true);
  assert.equal(isToolAllowed("support-agent", "unknown_tool"), false);
});

test("operating profiles use task-specific budgets", () => {
  const statusEvaluation = evaluateTradeoffs("status");
  const escalationEvaluation = evaluateTradeoffs("escalation-summary");
  const status = selectOperatingProfile("status", {
    FAST_MODEL_ID: "fast-model",
  });
  const escalation = selectOperatingProfile("escalation-summary", {
    QUALITY_MODEL_ID: "quality-model",
  });

  assert.equal(
    statusEvaluation.evaluations.find(({ name }) => name === "fast")?.eligible,
    true,
  );
  assert.equal(
    statusEvaluation.evaluations.find(({ name }) => name === "quality")
      ?.passesLatency,
    false,
  );
  assert.equal(
    escalationEvaluation.evaluations.find(({ name }) => name === "fast")
      ?.passesQuality,
    false,
  );
  assert.equal(status.name, "fast");
  assert.equal(status.modelId, "fast-model");
  assert.equal(status.maxTokens, 256);
  assert.equal(status.evidence.estimatedCostUsd, 0.0015);
  assert.equal(escalation.name, "quality");
  assert.equal(escalation.modelId, "quality-model");
  assert.equal(escalation.maxTokens, 768);
  assert.equal(escalation.evidence.qualityScore, 0.97);
});
