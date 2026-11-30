"""Lesson 12: load runtime configuration without exposing secrets."""

import json

from production_support import RuntimeConfig

config = RuntimeConfig.from_environment()
print(json.dumps(config.safe_summary(), indent=2))

if config.support_api_key is None:
    print("Set SUPPORT_API_KEY through your deployment secret store before public access.")
