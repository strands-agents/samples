import { createHash } from "node:crypto";

import { z } from "zod";

const invocationSchema = z
  .object({
    prompt: z.string().trim().min(1).max(4_000).optional(),
    message: z.string().trim().min(1).max(4_000).optional(),
    sessionId: z.string().trim().min(1).max(1_024).optional(),
  })
  .refine(
    ({ prompt, message }) => prompt !== undefined || message !== undefined,
  );

export interface AgentCoreInvocation {
  chat: string;
  message: string;
}

export function normalizeAgentCoreSessionId(value: string): string {
  if (/^[a-z0-9-]{1,64}$/u.test(value)) {
    return value;
  }

  const digest = createHash("sha256").update(value).digest("hex").slice(0, 48);
  return `agentcore-${digest}`;
}

export function parseAgentCoreInvocation(
  body: unknown,
  runtimeSessionId?: string,
): AgentCoreInvocation | undefined {
  const parsed = invocationSchema.safeParse(body);
  if (!parsed.success) {
    return undefined;
  }

  return {
    chat: normalizeAgentCoreSessionId(
      runtimeSessionId ?? parsed.data.sessionId ?? "agentcore",
    ),
    message: parsed.data.prompt ?? parsed.data.message!,
  };
}
