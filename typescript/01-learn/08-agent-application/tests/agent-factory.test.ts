import assert from "node:assert/strict";
import test from "node:test";

import { BedrockModel } from "@strands-agents/sdk";

import {
  createWorkshopAgent,
  createWorkshopModel,
  workshopImplementation,
  workshopModelSettings,
} from "../src/agent-factory.js";

test("Harness is the default assembly path", () => {
  assert.equal(workshopImplementation({}), "harness");
  assert.equal(
    workshopImplementation({ STRANDS_IMPLEMENTATION: "sdk" }),
    "sdk",
  );
  assert.throws(
    () => workshopImplementation({ STRANDS_IMPLEMENTATION: "other" }),
    /must be "harness" or "sdk"/,
  );
});

test(
  "both assembly paths use current context management and Harness stays least privilege",
  async () => {
    const previousImplementation = process.env.STRANDS_IMPLEMENTATION;
    const model = new BedrockModel({
      modelId: "global.anthropic.claude-sonnet-4-6",
      maxTokens: 128,
    });

    try {
      delete process.env.STRANDS_IMPLEMENTATION;
      const harnessAgent = await createWorkshopAgent({ model, printer: false });
      assert.ok(harnessAgent.contextManager);
      for (
        const toolName of [
          "shell",
          "read",
          "write",
          "edit",
          "web_fetch",
          "web_search",
          "programmatic_tool_caller",
          "subagent",
          "manage_background_task",
          "strands_manage_background_task",
        ]
      ) {
        assert.equal(harnessAgent.toolRegistry.get(toolName), undefined);
      }

      process.env.STRANDS_IMPLEMENTATION = "sdk";
      const sdkAgent = await createWorkshopAgent({ model, printer: false });
      assert.ok(sdkAgent.contextManager);
    } finally {
      if (previousImplementation === undefined) {
        delete process.env.STRANDS_IMPLEMENTATION;
      } else {
        process.env.STRANDS_IMPLEMENTATION = previousImplementation;
      }
    }
  },
);

test("model settings support hosted and local providers", () => {
  assert.deepEqual(workshopModelSettings({}), {
    provider: "bedrock",
    modelId: "global.anthropic.claude-sonnet-4-6",
  });
  assert.deepEqual(
    workshopModelSettings({
      MODEL_PROVIDER: "openrouter",
      MODEL_ID: "anthropic/claude-sonnet-4.6",
    }),
    {
      provider: "openrouter",
      modelId: "anthropic/claude-sonnet-4.6",
      baseUrl: "https://openrouter.ai/api/v1",
    },
  );
  assert.deepEqual(
    workshopModelSettings({
      MODEL_PROVIDER: "anthropic",
      MODEL_BASE_URL: "https://anthropic-gateway.example.test/",
    }),
    {
      provider: "anthropic",
      modelId: "claude-sonnet-4-6",
      baseUrl: "https://anthropic-gateway.example.test",
    },
  );
  assert.deepEqual(
    workshopModelSettings({
      MODEL_PROVIDER: "ollama",
    }),
    {
      provider: "ollama",
      modelId: "llama3.2",
    },
  );
  assert.deepEqual(
    workshopModelSettings({
      MODEL_PROVIDER: "ollama",
      MODEL_BASE_URL: "http://localhost:11434",
    }),
    {
      provider: "ollama",
      modelId: "llama3.2",
      baseUrl: "http://localhost:11434/v1",
    },
  );
  assert.throws(
    () =>
      workshopModelSettings({
        MODEL_PROVIDER: "bedrock",
        MODEL_BASE_URL: "https://example.test",
      }),
    /not supported for Bedrock/,
  );
});

test("OpenRouter never falls back to an unrelated OpenAI credential", () => {
  const previousOpenRouterKey = process.env.OPENROUTER_API_KEY;
  const previousOpenAIKey = process.env.OPENAI_API_KEY;
  try {
    delete process.env.OPENROUTER_API_KEY;
    process.env.OPENAI_API_KEY = "openai-key-that-must-not-be-forwarded";
    assert.throws(
      () =>
        createWorkshopModel({
          provider: "openrouter",
          modelId: "anthropic/claude-sonnet-4.6",
          baseUrl: "https://openrouter.ai/api/v1",
        }),
      /OPENROUTER_API_KEY is required/,
    );
  } finally {
    if (previousOpenRouterKey === undefined) {
      delete process.env.OPENROUTER_API_KEY;
    } else {
      process.env.OPENROUTER_API_KEY = previousOpenRouterKey;
    }
    if (previousOpenAIKey === undefined) {
      delete process.env.OPENAI_API_KEY;
    } else {
      process.env.OPENAI_API_KEY = previousOpenAIKey;
    }
  }
});
