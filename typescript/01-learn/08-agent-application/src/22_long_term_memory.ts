import { MemoryManager } from "@strands-agents/sdk";
import { FileMemoryStore } from "@strands-agents/sdk/vended-memory-stores/file-memory-store";

const store = new FileMemoryStore({
  name: "support-preferences",
  description: "Durable customer support preferences",
});
const memory = new MemoryManager({
  stores: [store],
  injection: false,
  searchToolConfig: false,
  addToolConfig: false,
});

await memory.add(
  "Riley prefers delivery updates by email and concise status summaries.",
  {
    metadata: {
      customer: "Riley",
      source: "support-workshop",
    },
  },
);

const matches = await memory.search("How should Riley receive updates?");
console.log(
  JSON.stringify(
    matches.map((entry) => ({
      content: entry.content,
      metadata: entry.metadata,
    })),
    null,
    2,
  ),
);
