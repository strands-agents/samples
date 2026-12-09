"""Lesson 5: verify deterministic workshop behavior without model or network access."""

from workshop_support import checkpoint_summary, lookup_order, normalize_order_id


def main() -> None:
    assert normalize_order_id("ord 123") == "ORD-123"
    assert lookup_order("ORD-123")["status"] == "in transit"
    assert checkpoint_summary("ORD-123") == "ORD-123 is in transit and is expected Friday."
    print("All deterministic Build a Support Agent, End to End checks passed.")


if __name__ == "__main__":
    main()
