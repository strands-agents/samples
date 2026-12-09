"""Offline tests for the deterministic parts of the workshop."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch


WORKSHOP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSHOP_ROOT))

import server  # noqa: E402
import support_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pydantic import ValidationError  # noqa: E402
from strands.session import SnapshotSessionManager  # noqa: E402
from strands.storage import LocalFileStorage  # noqa: E402
from ui_actions import format_ui_action, parse_ui_action  # noqa: E402
from workshop_support import checkpoint_summary, create_support_case, lookup_order, normalize_order_id  # noqa: E402


class WorkshopSupportTests(unittest.TestCase):
    def test_normalizes_order_ids(self) -> None:
        self.assertEqual(normalize_order_id("ord 123"), "ORD-123")
        self.assertEqual(normalize_order_id(" ORD_123 "), "ORD-123")

    def test_returns_known_order(self) -> None:
        record = lookup_order("ORD-123")
        self.assertEqual(record["customer"], "Riley")
        self.assertEqual(record["status"], "in transit")
        self.assertEqual(record["expected_delivery"], "Friday")
        self.assertEqual(
            record["next_action"],
            "Wait for the carrier update; contact support if it has not arrived by Saturday.",
        )

    def test_returns_stable_not_found_result(self) -> None:
        self.assertEqual(
            lookup_order("ORD-999"),
            {
                "order_id": "ORD-999",
                "status": "not found",
                "next_action": "Ask the customer to confirm the order id.",
            },
        )

    def test_builds_checkpoint_summary(self) -> None:
        self.assertEqual(
            checkpoint_summary("ord 123"),
            "ORD-123 is in transit and is expected Friday.",
        )

    def test_creates_a_deterministic_support_case(self) -> None:
        self.assertEqual(
            create_support_case("ord 123", "Package has not moved"),
            {
                "case_id": "CASE-123",
                "order_id": "ORD-123",
                "status": "open",
                "reason": "Package has not moved",
            },
        )

    def test_round_trips_ui_actions(self) -> None:
        message = format_ui_action(
            "create_support_case",
            {"order_id": "ORD-123", "reason": "Package has not moved"},
        )
        action = parse_ui_action(message)
        self.assertEqual(action.name, "create_support_case")
        self.assertEqual(action.values["order_id"], "ORD-123")

    def test_rejects_malformed_ui_actions(self) -> None:
        with self.assertRaises(ValueError):
            parse_ui_action("[ui action] create_support_case []")
        with self.assertRaises(ValueError):
            parse_ui_action("[ui action] delete_everything {}")

    def test_reuses_the_existing_chat_session(self) -> None:
        server.chats.clear()
        with (
            patch.object(server, "PERSIST_SESSIONS", False),
            patch.object(server, "Chat") as chat_factory,
        ):
            session = chat_factory.return_value
            self.assertIs(server.get_or_create_chat("chat-123"), session)
            self.assertIs(server.get_or_create_chat("chat-123"), session)
            chat_factory.assert_called_once_with()
        server.chats.clear()

    def test_persisted_chats_use_snapshot_sessions_with_local_storage(self) -> None:
        agent = Mock()
        with (
            tempfile.TemporaryDirectory() as storage_dir,
            patch.object(support_app, "build_agent", return_value=agent) as build_agent,
        ):
            chat = support_app.Chat(
                session_id="chat-123",
                storage_dir=storage_dir,
            )

            self.assertIs(chat.agent, agent)
            session_manager = build_agent.call_args.kwargs["session_manager"]
            self.assertIsInstance(session_manager, SnapshotSessionManager)
            self.assertEqual(session_manager.session_id, "chat-123")
            self.assertIsInstance(session_manager._raw_storage, LocalFileStorage)
            self.assertEqual(
                Path(session_manager._raw_storage.base_dir),
                Path(storage_dir),
            )

    def test_ephemeral_chats_do_not_create_a_session_manager(self) -> None:
        with patch.object(support_app, "build_agent", return_value=Mock()) as build_agent:
            support_app.Chat()

        self.assertIsNone(build_agent.call_args.kwargs["session_manager"])

    def test_exposes_agentcore_health_and_decodes_invocations(self) -> None:
        self.assertEqual(server.ping(), {"status": "Healthy"})
        self.assertEqual(
            server.decode_invocation_payload(b"Where is ORD-123?"),
            "Where is ORD-123?",
        )
        self.assertEqual(
            server.decode_invocation_payload(b'{"prompt":"Where is ORD-123?"}'),
            "Where is ORD-123?",
        )
        self.assertEqual(server.agentcore_chat_id(None), "agentcore-local")
        self.assertEqual(
            server.agentcore_chat_id("session-a"),
            server.agentcore_chat_id("session-a"),
        )
        self.assertNotEqual(
            server.agentcore_chat_id("session-a"),
            server.agentcore_chat_id("session-b"),
        )
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            server.decode_invocation_payload(b"")
        with self.assertRaisesRegex(ValueError, "valid UTF-8"):
            server.decode_invocation_payload(b"\xff")
        with self.assertRaisesRegex(ValueError, "at most 4000"):
            server.decode_invocation_payload(b"x" * 4_001)
        with self.assertRaisesRegex(ValueError, "at most 4000"):
            server.decode_invocation_payload(
                json.dumps({"prompt": "x" * 4_001}).encode("utf-8")
            )

    def test_agentcore_routes_use_the_runtime_session(self) -> None:
        session_id = "session-a"
        session = Mock()
        session.send.return_value = {"text": "In transit.", "ui": []}
        try:
            with (
                patch.object(server, "get_or_create_chat", return_value=session) as get_chat,
                TestClient(server.app) as client,
            ):
                self.assertEqual(client.get("/ping").json(), {"status": "Healthy"})
                response = client.post(
                    "/invocations",
                    headers={
                        "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id": session_id,
                    },
                    content=b'{"prompt":"Where is ORD-123?"}',
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"text": "In transit.", "ui": []})
            get_chat.assert_called_once_with(server.agentcore_chat_id(session_id))
        finally:
            server.HEALTH.shutting_down = False

    def test_rejects_chat_ids_the_session_manager_cannot_persist(self) -> None:
        with self.assertRaises(ValidationError):
            server.ChatRequest(chat="ABC", message="Where is my order?")


if __name__ == "__main__":
    unittest.main()
