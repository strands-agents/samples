import { pathToFileURL } from "node:url";

import type { Express } from "express";

export type ServicePhase = "starting" | "ready" | "draining";

export class ReadinessGate {
  private phase: ServicePhase = "starting";

  markReady(): void {
    if (this.phase !== "draining") {
      this.phase = "ready";
    }
  }

  beginDrain(): void {
    this.phase = "draining";
  }

  health(): { status: "ok" } {
    return { status: "ok" };
  }

  agentCoreHealth(): { status: "Healthy" } {
    return { status: "Healthy" };
  }

  readiness(): { status: ServicePhase; ready: boolean } {
    return {
      status: this.phase,
      ready: this.phase === "ready",
    };
  }
}

export function registerHealthRoutes(
  app: Express,
  gate: ReadinessGate,
): void {
  app.get("/health", (_request, response) => {
    response.json(gate.health());
  });

  app.get("/ready", (_request, response) => {
    const readiness = gate.readiness();
    response.status(readiness.ready ? 200 : 503).json(readiness);
  });
}

const isMain =
  process.argv[1] !== undefined &&
  import.meta.url === pathToFileURL(process.argv[1]).href;

if (isMain) {
  const gate = new ReadinessGate();
  console.log("Starting:", gate.readiness());
  gate.markReady();
  console.log("Ready:", gate.readiness());
  gate.beginDrain();
  console.log("Draining:", gate.readiness());
}
