import { fileURLToPath } from "node:url";

import express from "express";
import { z } from "zod";

import { loadRuntimeConfig } from "./12_configure_runtime.js";
import {
  ReadinessGate,
  registerHealthRoutes,
} from "./13_health_and_readiness.js";
import { SupportChat } from "./support-chat.js";

const app = express();
const chats = new Map<string, SupportChat>();
const runtime = loadRuntimeConfig();
const readiness = new ReadinessGate();
const requestSchema = z.object({
  chat: z.string().regex(/^[a-z0-9-]{1,64}$/),
  message: z.string().min(1).max(4_000),
});

app.use(express.json());
registerHealthRoutes(app, readiness);

app.use("/api", (request, response, next) => {
  if (
    runtime.apiToken !== undefined &&
    request.headers.authorization !== `Bearer ${runtime.apiToken}`
  ) {
    response.status(401).json({ error: "A valid bearer token is required." });
    return;
  }
  next();
});

app.post("/api/chat", async (request, response) => {
  const parsed = requestSchema.safeParse(request.body);
  if (!parsed.success) {
    response.status(400).json({ error: "Expected a valid { chat, message } request." });
    return;
  }

  const { chat, message } = parsed.data;
  if (!chats.has(chat)) {
    chats.set(
      chat,
      new SupportChat(
        runtime.persistSessions
          ? { sessionId: chat, storageDir: runtime.sessionDir }
          : {},
      ),
    );
  }

  try {
    response.json(await chats.get(chat)!.send(message));
  } catch (error) {
    chats.delete(chat);
    console.error("Support request failed; details intentionally omitted.");
    response.status(500).json({ error: "The agent hit an error. Please try that turn again." });
  }
});

app.use(express.static(fileURLToPath(new URL("../web", import.meta.url))));

const server = app.listen(runtime.port, runtime.host, () => {
  readiness.markReady();
  console.log("Support server is ready.");
  if (runtime.persistSessions) {
    console.log("Conversation snapshot persistence is enabled.");
  }
});

for (const signal of ["SIGINT", "SIGTERM"] as const) {
  process.once(signal, () => {
    readiness.beginDrain();
    server.close(() => process.exit(0));
  });
}
