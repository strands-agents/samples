"""Lesson 9: validate the message produced by a form or button."""

from ui_actions import format_ui_action, parse_ui_action


if __name__ == "__main__":
    message = format_ui_action(
        "create_support_case",
        {"order_id": "ORD-123", "reason": "The package has not moved since Monday."},
    )
    action = parse_ui_action(message)
    print(message)
    print(f"validated action={action.name} order_id={action.values['order_id']}")
