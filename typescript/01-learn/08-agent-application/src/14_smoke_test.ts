import { pathToFileURL } from "node:url";

import { z } from "zod";

import { componentList } from "./ui.js";

export interface SmokeCheck {
  path: string;
  ok: boolean;
  status: number;
}

const chatReplySchema = z.object({
  text: z.string().min(1),
  ui: componentList,
});

const agentCorePingSchema = z.object({
  status: z.literal("Healthy"),
});

export async function runSmokeChecks(
  baseUrl: string,
  request: typeof fetch = fetch,
  apiToken: string | undefined = process.env.SUPPORT_API_TOKEN,
): Promise<SmokeCheck[]> {
  const origin = baseUrl.replace(/\/+$/, "");
  const paths = ["/health", "/ready"];
  const checks: SmokeCheck[] = [];

  for (const path of paths) {
    const response = await request(`${origin}${path}`, {
      signal: AbortSignal.timeout(5_000),
    });
    checks.push({ path, ok: response.ok, status: response.status });
  }

  const pingResponse = await request(`${origin}/ping`, {
    signal: AbortSignal.timeout(5_000),
  });
  const pingPayload: unknown = await pingResponse.json().catch(() => undefined);
  checks.push({
    path: "/ping",
    ok: pingResponse.ok && agentCorePingSchema.safeParse(pingPayload).success,
    status: pingResponse.status,
  });

  const chatResponse = await request(`${origin}/api/chat`, {
    method: "POST",
    headers: {
      "content-type": "application/json",
      ...(apiToken ? { authorization: `Bearer ${apiToken}` } : {}),
    },
    body: JSON.stringify({
      chat: "release-smoke-test",
      message: "Use trusted data to check ORD-123.",
    }),
    signal: AbortSignal.timeout(30_000),
  });
  const payload: unknown = await chatResponse.json().catch(() => undefined);
  checks.push({
    path: "/api/chat",
    ok: chatResponse.ok && chatReplySchema.safeParse(payload).success,
    status: chatResponse.status,
  });

  return checks;
}

const isMain =
  process.argv[1] !== undefined &&
  import.meta.url === pathToFileURL(process.argv[1]).href;

if (isMain) {
  const baseUrl = process.env.APP_URL ?? "http://127.0.0.1:8000";
  const checks = await runSmokeChecks(baseUrl);
  console.table(checks);
  if (checks.some((check) => !check.ok)) {
    process.exitCode = 1;
  }
}
