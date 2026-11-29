import {
  Agent,
  BedrockModel,
  FallbackStrategy,
  ModelRouter,
  RoutingCandidate,
} from "@strands-agents/sdk";

const primary = new RoutingCandidate({
  name: "primary",
  description: "The preferred support model.",
  model: new BedrockModel({
    modelId:
      process.env.PRIMARY_MODEL_ID ??
      process.env.MODEL_ID ??
      "global.anthropic.claude-sonnet-4-6",
  }),
});
const fallback = new RoutingCandidate({
  name: "fallback",
  description: "A second model used when the primary model fails.",
  model: new BedrockModel({
    modelId:
      process.env.FALLBACK_MODEL_ID ??
      process.env.MODEL_ID ??
      "global.anthropic.claude-sonnet-4-6",
  }),
});
const router = new ModelRouter([primary, fallback], {
  strategy: new FallbackStrategy(),
  maxSwitches: 1,
});
const agent = new Agent({
  model: router,
  printer: false,
});

const result = await agent.invoke(
  "Give Riley a concise explanation of what support can do for a late order.",
);
console.log(result.toString());
