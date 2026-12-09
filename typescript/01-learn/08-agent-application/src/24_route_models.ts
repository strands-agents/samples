import {
  FallbackStrategy,
  ModelRouter,
  RoutingCandidate,
} from "@strands-agents/sdk";

import {
  createWorkshopAgent,
  createWorkshopModel,
  workshopModelSettings,
} from "./agent-factory.js";

const defaultModelId = workshopModelSettings().modelId;
const primary = new RoutingCandidate({
  name: "primary",
  description: "The preferred support model.",
  model: createWorkshopModel(
    workshopModelSettings(
      process.env,
      process.env.PRIMARY_MODEL_ID ??
      process.env.MODEL_ID ??
      defaultModelId,
    ),
  ),
});
const fallback = new RoutingCandidate({
  name: "fallback",
  description: "A second model used when the primary model fails.",
  model: createWorkshopModel(
    workshopModelSettings(
      process.env,
      process.env.FALLBACK_MODEL_ID ??
      process.env.MODEL_ID ??
      defaultModelId,
    ),
  ),
});
const router = new ModelRouter([primary, fallback], {
  strategy: new FallbackStrategy(),
  maxSwitches: 1,
});
const agent = await createWorkshopAgent({
  model: router,
  printer: false,
});

const result = await agent.invoke(
  "Give Riley a concise explanation of what support can do for a late order.",
);
console.log(result.toString());
