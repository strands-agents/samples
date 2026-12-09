import { pathToFileURL } from "node:url";

import {
  createWorkshopAgent,
  workshopModelSettings,
} from "./agent-factory.js";

export type SupportTask = "status" | "escalation-summary";
export type ProfileName = "fast" | "quality";

export interface EvaluationCriteria {
  minimumQualityScore: number;
  maximumP95LatencyMs: number;
  maximumEstimatedCostUsd: number;
}

export interface BenchmarkObservation {
  name: ProfileName;
  qualityScore: number;
  p95LatencyMs: number;
  estimatedCostUsd: number;
}

export interface ProfileEvaluation extends BenchmarkObservation {
  passesQuality: boolean;
  passesLatency: boolean;
  passesCost: boolean;
  eligible: boolean;
}

export interface OperatingProfile {
  name: ProfileName;
  modelId: string;
  maxTokens: number;
  reason: string;
  criteria: EvaluationCriteria;
  evidence: ProfileEvaluation;
}

export const benchmarkFixture: readonly BenchmarkObservation[] = [
  {
    name: "fast",
    qualityScore: 0.89,
    p95LatencyMs: 700,
    estimatedCostUsd: 0.0015,
  },
  {
    name: "quality",
    qualityScore: 0.97,
    p95LatencyMs: 1_800,
    estimatedCostUsd: 0.008,
  },
];

const criteriaByTask: Record<SupportTask, EvaluationCriteria> = {
  status: {
    minimumQualityScore: 0.85,
    maximumP95LatencyMs: 1_000,
    maximumEstimatedCostUsd: 0.003,
  },
  "escalation-summary": {
    minimumQualityScore: 0.95,
    maximumP95LatencyMs: 2_500,
    maximumEstimatedCostUsd: 0.01,
  },
};

export function evaluateTradeoffs(
  task: SupportTask,
  observations: readonly BenchmarkObservation[] = benchmarkFixture,
): {
  criteria: EvaluationCriteria;
  evaluations: ProfileEvaluation[];
} {
  const criteria = criteriaByTask[task];
  const evaluations = observations.map((observation) => {
    const passesQuality =
      observation.qualityScore >= criteria.minimumQualityScore;
    const passesLatency =
      observation.p95LatencyMs <= criteria.maximumP95LatencyMs;
    const passesCost =
      observation.estimatedCostUsd <= criteria.maximumEstimatedCostUsd;
    return {
      ...observation,
      passesQuality,
      passesLatency,
      passesCost,
      eligible: passesQuality && passesLatency && passesCost,
    };
  });
  return { criteria, evaluations };
}

export function selectOperatingProfile(
  task: SupportTask,
  environment: NodeJS.ProcessEnv = process.env,
  observations: readonly BenchmarkObservation[] = benchmarkFixture,
): OperatingProfile {
  const { criteria, evaluations } = evaluateTradeoffs(task, observations);
  const eligible = evaluations
    .filter((evaluation) => evaluation.eligible)
    .sort(
      (left, right) =>
        left.estimatedCostUsd - right.estimatedCostUsd ||
        left.p95LatencyMs - right.p95LatencyMs ||
        right.qualityScore - left.qualityScore,
    );
  const selected = eligible[0];
  if (!selected) {
    throw new Error(`No operating profile meets the ${task} criteria.`);
  }

  const modelId = selected.name === "fast"
    ? environment.FAST_MODEL_ID ??
      environment.MODEL_ID ??
      workshopModelSettings(environment).modelId
    : environment.QUALITY_MODEL_ID ??
      environment.MODEL_ID ??
      workshopModelSettings(environment).modelId;

  return {
    name: selected.name,
    modelId,
    maxTokens: selected.name === "fast" ? 256 : 768,
    reason:
      `${selected.name} met the quality threshold and stayed within the ` +
      "latency and cost limits in the benchmark fixture.",
    criteria,
    evidence: selected,
  };
}

const isMain =
  process.argv[1] !== undefined &&
  import.meta.url === pathToFileURL(process.argv[1]).href;

if (isMain) {
  const task: SupportTask =
    process.env.SUPPORT_TASK === "escalation-summary"
      ? "escalation-summary"
      : "status";
  const { criteria, evaluations } = evaluateTradeoffs(task);
  const profile = selectOperatingProfile(task);
  const agent = await createWorkshopAgent({
    modelId: profile.modelId,
    maxTokens: profile.maxTokens,
    printer: false,
  });

  console.log("Criteria:", criteria);
  console.table(evaluations);
  console.log("Selected profile:", profile);

  const started = performance.now();
  const result = await agent.invoke(
    task === "status"
      ? "Explain that ORD-123 needs a trusted status lookup before making a claim."
      : "Draft a concise escalation summary for a late order without inventing details.",
  );
  console.log(result.toString());
  console.log({
    observedElapsedMs: Math.round(performance.now() - started),
    observedMetrics: result.metrics?.toJSON() ?? {},
  });
}
