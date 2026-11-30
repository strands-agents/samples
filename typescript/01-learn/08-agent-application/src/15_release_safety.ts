import { pathToFileURL } from "node:url";

export interface ReleaseDecision {
  action: "promote" | "rollback";
  reason: string;
  cleanup: string[];
}

export function decideRelease(
  imageTag: string,
  smokeChecksPassed: boolean,
): ReleaseDecision {
  if (
    !/^[a-z0-9][a-z0-9./_-]{0,127}:[a-z0-9][a-z0-9._-]{0,127}$/i.test(
      imageTag,
    )
  ) {
    throw new Error("Use an explicit, immutable image tag.");
  }

  return smokeChecksPassed
    ? {
        action: "promote",
        reason: `Smoke checks passed for ${imageTag}.`,
        cleanup: ["Remove the superseded image after the rollback window."],
      }
    : {
        action: "rollback",
        reason: `Smoke checks failed for ${imageTag}.`,
        cleanup: [
          "Restore the previous image tag.",
          "Keep failed logs and traces for investigation.",
          "Delete temporary session and smoke-test data.",
        ],
      };
}

const isMain =
  process.argv[1] !== undefined &&
  import.meta.url === pathToFileURL(process.argv[1]).href;

if (isMain) {
  const imageTag = process.env.IMAGE_TAG ?? "support-app:workshop";
  const passed = process.env.SMOKE_CHECKS_PASSED !== "0";
  console.log(JSON.stringify(decideRelease(imageTag, passed), null, 2));
}
