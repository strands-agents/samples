"""Lesson 6: inspect the typed component catalog shared with the model."""

import json

from ui_contract import component_schema


if __name__ == "__main__":
    print(json.dumps(component_schema(), indent=2))
