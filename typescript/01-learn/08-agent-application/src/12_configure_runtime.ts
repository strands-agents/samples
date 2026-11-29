import { pathToFileURL } from "node:url";

import { z } from "zod";

const runtimeSchema = z.object({
  HOST: z.string().min(1).default("127.0.0.1"),
  PORT: z.coerce.number().int().min(1).max(65_535).default(8000),
  MODEL_ID: z.string().min(1).default("global.anthropic.claude-sonnet-4-6"),
  SESSION_DIR: z.string().min(1).default(".workshop-sessions"),
  PERSIST_SESSIONS: z.enum(["0", "1"]).default("0"),
  SUPPORT_API_TOKEN: z.string().min(16).optional(),
});

export interface RuntimeConfig {
  host: string;
  port: number;
  modelId: string;
  sessionDir: string;
  persistSessions: boolean;
  apiToken?: string;
}

export function loadRuntimeConfig(
  environment: NodeJS.ProcessEnv = process.env,
): RuntimeConfig {
  const parsed = runtimeSchema.parse(environment);
  return {
    host: parsed.HOST,
    port: parsed.PORT,
    modelId: parsed.MODEL_ID,
    sessionDir: parsed.SESSION_DIR,
    persistSessions: parsed.PERSIST_SESSIONS === "1",
    ...(parsed.SUPPORT_API_TOKEN ? { apiToken: parsed.SUPPORT_API_TOKEN } : {}),
  };
}

export function publicRuntimeConfig(config: RuntimeConfig): Record<string, unknown> {
  return {
    host: config.host,
    port: config.port,
    modelId: config.modelId,
    sessionDir: config.sessionDir,
    persistSessions: config.persistSessions,
    apiTokenConfigured: config.apiToken !== undefined,
  };
}

const isMain =
  process.argv[1] !== undefined &&
  import.meta.url === pathToFileURL(process.argv[1]).href;

if (isMain) {
  const config = loadRuntimeConfig();
  console.log(JSON.stringify(publicRuntimeConfig(config), null, 2));
}
