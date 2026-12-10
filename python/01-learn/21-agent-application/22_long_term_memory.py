"""Lesson 22: store and retrieve durable customer preferences."""

import asyncio

from strands.memory import MemoryManager
from strands.storage import LocalFileStorage
from strands.vended_memory_stores import FileMemoryStore


async def main() -> None:
    storage = LocalFileStorage(".workshop-memory")
    store = FileMemoryStore(
        name="support-preferences",
        description="Durable customer communication preferences.",
        storage=storage,
        extraction=False,
    )
    memory = MemoryManager(
        stores=[store],
        search_tool_config=True,
        add_tool_config=True,
        injection=False,
    )

    await memory.add("# Riley preferences\nSend shipment updates by SMS.")
    matches = await memory.search("How should Riley receive shipment updates?")

    for match in matches:
        print(f"{match.store_name}: {match.content}")


if __name__ == "__main__":
    asyncio.run(main())
