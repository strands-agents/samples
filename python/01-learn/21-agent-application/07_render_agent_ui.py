"""Lesson 7: let the support agent choose validated UI components."""

import json

from support_app import Chat


if __name__ == "__main__":
    reply = Chat().send("Show Riley the latest status for order ORD-123 and the next step.")
    print(json.dumps(reply, indent=2))
