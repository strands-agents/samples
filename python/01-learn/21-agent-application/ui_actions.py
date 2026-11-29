"""Encode and validate browser interactions before sending them to the agent."""

from __future__ import annotations

import json
from dataclasses import dataclass


PREFIX = "[ui action] "
ALLOWED_ACTIONS = frozenset({"request_support", "create_support_case"})


@dataclass(frozen=True)
class UiAction:
    name: str
    values: dict[str, str]


def format_ui_action(name: str, values: dict[str, str]) -> str:
    """Build the plain chat message used for a UI interaction."""

    if not name or any(character.isspace() for character in name):
        raise ValueError("UI action names must be non-empty and contain no spaces.")
    if name not in ALLOWED_ACTIONS:
        raise ValueError(f"Unsupported UI action: {name}.")
    return f"{PREFIX}{name} {json.dumps(values, separators=(',', ':'), sort_keys=True)}"


def parse_ui_action(message: str) -> UiAction:
    """Parse and validate ``[ui action] <name> <object>``."""

    if not message.startswith(PREFIX):
        raise ValueError("The message is not a UI action.")

    payload = message[len(PREFIX) :]
    try:
        name, encoded_values = payload.split(" ", 1)
        raw_values = json.loads(encoded_values)
    except (ValueError, json.JSONDecodeError) as error:
        raise ValueError("Expected '[ui action] <name> <json object>'.") from error

    if not name or any(character.isspace() for character in name):
        raise ValueError("UI action names must be non-empty and contain no spaces.")
    if name not in ALLOWED_ACTIONS:
        raise ValueError(f"Unsupported UI action: {name}.")
    if not isinstance(raw_values, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in raw_values.items()
    ):
        raise ValueError("UI action values must be a JSON object containing strings.")

    return UiAction(name=name, values=raw_values)
