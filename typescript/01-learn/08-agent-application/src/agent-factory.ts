import { createHarness } from "@strands-agents/harness";
import {
  Agent,
  BedrockModel,
  type AgentConfig,
  type Model,
  type ModelRouter,
} from "@strands-agents/sdk";
import { AnthropicModel } from "@strands-agents/sdk/models/anthropic";
import { OpenAIModel } from "@strands-agents/sdk/models/openai";

export type WorkshopImplementation = "harness" | "sdk";
export type WorkshopModelProvider =
  | "bedrock"
  | "anthropic"
  | "openai"
  | "openrouter"
  | "ollama";

const defaultModelIds: Record<WorkshopModelProvider, string> = {
  bedrock: "global.anthropic.claude-sonnet-4-6",
  anthropic: "claude-sonnet-4-6",
  openai: "gpt-5.2",
  openrouter: "openai/gpt-5.2",
  ollama: "llama3.2",
};

export interface WorkshopModelSettings {
  provider: WorkshopModelProvider;
  modelId: string;
  baseUrl?: string;
}

export interface WorkshopAgentOptions extends Omit<AgentConfig, "model"> {
  model?: Model | ModelRouter;
  modelId?: string;
  maxTokens?: number;
}

function openRouterApiKey(): string {
  const apiKey = process.env.OPENROUTER_API_KEY;
  if (!apiKey) {
    throw new Error(
      "OPENROUTER_API_KEY is required when MODEL_PROVIDER=openrouter.",
    );
  }
  return apiKey;
}

function normalizedBaseUrl(
  provider: WorkshopModelProvider,
  value: string,
): string {
  const baseUrl = value.replace(/\/+$/u, "");
  if (provider === "anthropic") {
    return baseUrl;
  }
  return baseUrl.endsWith("/v1") ? baseUrl : `${baseUrl}/v1`;
}

export function workshopImplementation(
  environment: NodeJS.ProcessEnv = process.env,
): WorkshopImplementation {
  const value = environment.STRANDS_IMPLEMENTATION?.toLowerCase() ?? "harness";
  if (value !== "harness" && value !== "sdk") {
    throw new Error(
      `STRANDS_IMPLEMENTATION must be "harness" or "sdk", received ${JSON.stringify(value)}.`,
    );
  }
  return value;
}

export function workshopModelSettings(
  environment: NodeJS.ProcessEnv = process.env,
  modelIdOverride?: string,
): WorkshopModelSettings {
  const provider =
    (environment.MODEL_PROVIDER?.toLowerCase() ??
      "bedrock") as WorkshopModelProvider;
  if (!Object.hasOwn(defaultModelIds, provider)) {
    throw new Error(
      `MODEL_PROVIDER must be one of ${Object.keys(defaultModelIds).join(", ")}.`,
    );
  }

  const configuredBaseUrl = environment.MODEL_BASE_URL;
  if (provider === "bedrock" && configuredBaseUrl) {
    throw new Error(
      "MODEL_BASE_URL is not supported for Bedrock. Use the AWS endpoint configuration variables instead.",
    );
  }
  const defaultBaseUrl =
    provider === "openrouter" ? "https://openrouter.ai/api/v1" : undefined;

  return {
    provider,
    modelId:
      modelIdOverride ?? environment.MODEL_ID ?? defaultModelIds[provider],
    ...(configuredBaseUrl || defaultBaseUrl
      ? {
          baseUrl: normalizedBaseUrl(
            provider,
            configuredBaseUrl ?? defaultBaseUrl!,
          ),
        }
      : {}),
  };
}

export function createWorkshopModel(
  settings: WorkshopModelSettings = workshopModelSettings(),
  maxTokens?: number,
): Model {
  if (settings.provider === "bedrock") {
    return new BedrockModel({
      modelId: settings.modelId,
      ...(maxTokens !== undefined ? { maxTokens } : {}),
    });
  }
  if (settings.provider === "anthropic") {
    return new AnthropicModel({
      modelId: settings.modelId,
      ...(maxTokens !== undefined ? { maxTokens } : {}),
      ...(settings.baseUrl
        ? { clientConfig: { baseURL: settings.baseUrl } }
        : {}),
    });
  }

  const compatibleBaseUrl = settings.provider === "ollama"
    ? settings.baseUrl ??
      normalizedBaseUrl(
        "ollama",
        process.env.OLLAMA_HOST ?? "http://127.0.0.1:11434",
      )
    : settings.baseUrl;
  const compatibleProvider =
    settings.provider === "openrouter" ||
    settings.provider === "ollama" ||
    compatibleBaseUrl !== undefined;
  return new OpenAIModel({
    ...(compatibleProvider ? { api: "chat" as const } : {}),
    modelId: settings.modelId,
    ...(maxTokens !== undefined ? { maxTokens } : {}),
    ...(compatibleProvider
      ? {
          apiKey: settings.provider === "openrouter"
            ? openRouterApiKey()
            : settings.provider === "ollama"
            ? process.env.OLLAMA_API_KEY ?? "ollama"
            : process.env.OPENAI_API_KEY,
          clientConfig: { baseURL: compatibleBaseUrl },
        }
      : {}),
  });
}

function harnessModel(
  settings: WorkshopModelSettings,
  maxTokens?: number,
): Model | string {
  if (
    maxTokens !== undefined ||
    settings.provider === "openrouter" ||
    settings.baseUrl
  ) {
    return createWorkshopModel(settings, maxTokens);
  }
  return `${settings.provider}/${settings.modelId}`;
}

export async function createWorkshopAgent(
  options: WorkshopAgentOptions = {},
): Promise<Agent> {
  const { model, modelId, maxTokens, ...agentOptions } = options;
  const settings = workshopModelSettings(process.env, modelId);
  const contextManager = agentOptions.contextManager ?? "auto";
  const backgroundTasks = agentOptions.backgroundTasks ?? false;

  // workshop-region harness-assembly:start
  if (workshopImplementation() === "harness") {
    return createHarness({
      ...agentOptions,
      model: model ?? harnessModel(settings, maxTokens),
      // This support application grants only the tools taught in each lesson.
      // Shell, file, web, delegation, and background execution remain opt-in.
      builtinTools: [],
      builtinPlugins: [],
      skills: false,
      memory: false,
      session: false,
      contextManager,
      backgroundTasks,
    });
  }
  // workshop-region harness-assembly:end

  // workshop-region sdk-assembly:start
  return new Agent({
    ...agentOptions,
    model: model ?? createWorkshopModel(settings, maxTokens),
    // Keep the direct SDK path on the current strategy API instead of
    // inheriting the deprecated sliding-window compatibility default.
    contextManager,
    backgroundTasks,
  });
  // workshop-region sdk-assembly:end
}
