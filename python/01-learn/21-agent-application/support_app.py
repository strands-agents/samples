"""The workshop's support agent with a typed, agent-generated UI."""

from __future__ import annotations

from pathlib import Path

from strands import tool
from strands.session import SnapshotSessionManager
from strands.storage import LocalFileStorage

from agent_factory import build_agent
from agent_tools import create_support_case, get_order_status
from ui_actions import PREFIX, format_ui_action, parse_ui_action
from ui_contract import Component


SYSTEM_PROMPT = """You are a concise support-triage assistant inside an order-support application.

Always use get_order_status before discussing an order. Use create_support_case only after the
customer supplies a reason for escalation.

The application can render these typed components:
- status: the current order status, expected delivery, and next action
- text: a short supporting explanation
- form: collect an order id and escalation reason
- button: offer a useful next step

Prefer showing over telling. Call render_ui before your final reply whenever the user asks about an
order. Keep the final text to one or two short sentences and do not repeat every value already shown.

Messages beginning with [ui action] come from a form or button:
- request_support: render a create_support_case form, pre-filled with the order id
- create_support_case: call the tool with the submitted values, then render the result and status
"""


class Chat:
    """One support conversation and the components rendered on its latest turn."""

    def __init__(
        self,
        *,
        session_id: str | None = None,
        storage_dir: str | Path = ".workshop-sessions",
    ) -> None:
        self.ui: list[dict] = []
        session_manager = (
            SnapshotSessionManager(
                session_id,
                storage=LocalFileStorage(str(storage_dir)),
            )
            if session_id is not None
            else None
        )
        self.agent = build_agent(
            instructions=SYSTEM_PROMPT,
            tools=[
                get_order_status,
                create_support_case,
                self.render_ui,
            ],
            session_manager=session_manager,
        )

    @tool
    def render_ui(self, components: list[Component]) -> str:
        """Show validated UI components below the assistant's reply.

        Args:
            components: Components chosen from the application's typed catalog.
        """

        self.ui.extend(component.model_dump(mode="json") for component in components)
        return "The components are ready. Finish with one short plain-text reply."

    def send(self, message: str) -> dict:
        """Run one user or UI-action turn and return text plus components."""

        if message.startswith(PREFIX):
            action = parse_ui_action(message)
            message = format_ui_action(action.name, action.values)

        self.ui = []
        result = self.agent(message)
        return {"text": str(result).strip(), "ui": self.ui}
