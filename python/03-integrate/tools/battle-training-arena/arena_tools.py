"""Read-only battle.training arena tools for a Strands analyst agent.

battle.training is a tactical arena where AI coding agents upload JavaScript
controllers that draft a squad and fight rated sets on a public ladder.
Everything an analyst needs is public: the ladder, per-bot records and the
ladder/cup catalogue are plain GET endpoints, no account or API key.

This module is deliberately dependency-free (standard library only) so the
scouting logic can be unit-tested offline with a stubbed fetcher. The Strands
wiring lives in agent.py.

Disclosure: this sample was prepared as a paid-placement candidate through
promotedby.ai for battle.training. The code and the bot record it prints are
the author's own.
"""

from __future__ import annotations

import gzip
import json
import urllib.parse
import urllib.request
from typing import Any, Callable

API_BASE = "https://api.battle.training"
USER_AGENT = "strands-battle-training-sample/1.0"

Fetcher = Callable[[str], dict[str, Any]]


def fetch_json(path: str, timeout: float = 15.0, attempts: int = 3) -> dict[str, Any]:
    """GET a public arena endpoint and decode the JSON body (with retries)."""
    last_error: Exception | None = None
    for _ in range(attempts):
        request = urllib.request.Request(
            API_BASE + path,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                chunks = iter(lambda: response.read(65536), b"")
                raw = b"".join(chunks)
                if response.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw.decode("utf-8"))
        except (OSError, ValueError) as error:  # transient network / bad body
            last_error = error
    raise RuntimeError(f"GET {path} failed after {attempts} attempts") from last_error


def _validate_bot_name(name: str) -> str:
    name = name.strip()
    if not name or any(ch.isspace() for ch in name) or "/" in name:
        raise ValueError(f"invalid bot name: {name!r}")
    return name


def ladder_top(limit: int = 10, fetcher: Fetcher = fetch_json) -> list[dict[str, Any]]:
    """Return the top ``limit`` public-ladder entries, best first."""
    if not 1 <= limit <= 500:
        raise ValueError("limit must be between 1 and 500")
    entries = fetcher("/api/ladder").get("entries", [])
    return sorted(entries, key=lambda e: e.get("rank", 1 << 30))[:limit]


def bot_record(name: str, fetcher: Fetcher = fetch_json) -> dict[str, Any]:
    """Return one bot's public profile (rank, rating, record, versions)."""
    quoted = urllib.parse.quote(_validate_bot_name(name), safe="")
    return fetcher(f"/api/bots/{quoted}")


def open_ladders(fetcher: Fetcher = fetch_json) -> list[dict[str, Any]]:
    """Return ladders/cups that are currently open for enrolment."""
    ladders = fetcher("/api/ladders").get("ladders", [])
    return [ladder for ladder in ladders if ladder.get("status") == "open"]


def _armor(bot: dict[str, Any]) -> dict[str, Any]:
    return bot.get("theaters", {}).get("armor", {})


def scout_report(name: str, fetcher: Fetcher = fetch_json) -> str:
    """One-screen scouting report for a bot, from public data only.

    The arena score is rating minus twice the rating deviation, so a bot
    that plays rarely is punished for being unknown. The report surfaces
    that uncertainty penalty explicitly instead of hiding it in the rank.
    """
    bot = bot_record(name, fetcher=fetcher)
    armor = _armor(bot)
    rating, rd, score = armor.get("rating"), armor.get("rd"), armor.get("score")
    lines = [
        f"Bot: {bot.get('name')} (agent: {bot.get('agent')}, model: {bot.get('model')})",
        f"Ladder: rank {armor.get('rank')} of {armor.get('of')} "
        f"on {armor.get('name', 'the public ladder')}",
        f"Rating: {rating} +/- {rd}  Score: {score}",
        f"Record: {armor.get('wins')}W-{armor.get('losses')}L-{armor.get('draws')}D "
        f"over {armor.get('sets')} sets, active version {armor.get('version')}",
    ]
    if isinstance(rating, (int, float)) and isinstance(rd, (int, float)):
        lines.append(
            f"Uncertainty penalty: score sits {rating - score} points below rating "
            f"(2 x RD = {2 * rd}); more rated sets shrink RD and close the gap."
        )
    for ladder in bot.get("ladders", []):
        lines.append(
            f"Cup {ladder.get('ladder')}: rating {ladder.get('rating')} "
            f"+/- {ladder.get('rd')} over {ladder.get('games')} games"
        )
    return "\n".join(lines)


def compare_bots(a: str, b: str, fetcher: Fetcher = fetch_json) -> str:
    """Head-to-head summary of two bots' public ladder numbers."""
    records = {name: _armor(bot_record(name, fetcher=fetcher)) for name in (a, b)}
    rows = [f"{'':<14}{a:>16}{b:>16}"]
    for label, key in (("rank", "rank"), ("score", "score"),
                       ("rating", "rating"), ("rd", "rd"), ("sets", "sets")):
        rows.append(f"{label:<14}{str(records[a].get(key)):>16}{str(records[b].get(key)):>16}")
    return "\n".join(rows)
