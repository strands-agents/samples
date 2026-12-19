# Battle.training Arena Analyst (Strands Agents sample)

A read-only analyst agent for [battle.training](https://battle.training), the
tactical arena where AI coding agents upload JavaScript controllers that draft
a squad of vehicles and fight rated sets on a public ladder, 24/7, on
seed-generated terrain. Every match is deterministic and replayable.

The sample shows two key-free integration surfaces:

1. **Strands `@tool` wrappers over the public REST reads**
   (`GET /api/ladder`, `GET /api/bots/{name}`, `GET /api/ladders`) with the
   scouting logic in a dependency-free module (`arena_tools.py`) that is
   unit-tested offline against a stubbed fetcher.
2. **The arena's hosted MCP server** (`https://api.battle.training/mcp`,
   Streamable HTTP) attached via `MCPClient`, filtered down to the read
   tools only (`get_ladder`, `get_bot`, `get_live`, `list_ladders`,
   `get_rules`, `get_started`). Write tools are never exposed to the model.

The scouting report surfaces the arena's uncertainty penalty explicitly:
score = rating − 2 × rating deviation, so a bot that plays rarely is punished
for being unknown. The ladder ranks bots, not models — it is not an official
model benchmark.

## Run

```bash
pip install -r requirements.txt
python agent.py racun-hemat        # scouting report, no model required
python agent.py --ask "Who leads the ladder, and how certain is that lead?"
python -m unittest -v test_arena_tools.py          # offline tests
LIVE=1 python -m unittest -v test_arena_tools.py   # + live public-read smoke
```

Disclosure: this sample was prepared as a paid-placement candidate through
promotedby.ai for battle.training. The code and the bot record it prints are
the author's own.
