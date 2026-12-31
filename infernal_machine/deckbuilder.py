"""A helper for building a Commander deck card by card (docs/deck-builder.md).

    python -m infernal_machine.deckbuilder [DECKFILE]

This module is the logic, testable without a server: the card index, the build, theme fit, search and suggestions, the
decklist file and the engine check. `deckbuilder_web.py` serves it to the page `deckbuilder.html`.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

from .cards import Card
from .composition import roles
from .report import unsupported_lines

_NOT_CARDS = ("token", "double_faced_token", "emblem", "art_series")


@dataclass(frozen=True)
class Entry:
    """A Commander-legal card, with what the builder needs to know about it."""

    card: Card
    rank: int | None  # Scryfall's edhrec_rank: lower is more played
    roles: frozenset[str]  # composition roles
    playable: bool  # every line of its text is understood by the engine

    @property
    def land(self) -> bool:
        return "Land" in self.card.type_line


def _entries(raw: list[dict]) -> list[Entry]:
    out = []
    for data in raw:
        if data.get("layout") in _NOT_CARDS:
            continue
        card = Card.from_scryfall(data)
        if not card.legal_in("commander"):
            continue
        out.append(Entry(card, data.get("edhrec_rank"), frozenset(roles(card)), not unsupported_lines(card)))
    return out


def build_index(raw: list[dict], workers: int = 1) -> dict[str, Entry]:
    """The Commander-legal cards of Scryfall JSON `raw`, by name. Roles and playability for the whole pool take tens of seconds
    in one process, so `workers` > 1 splits the work across processes."""
    if workers <= 1:
        entries = _entries(raw)
    else:
        size = -(-len(raw) // workers)
        with ProcessPoolExecutor(workers) as pool:
            entries = [e for chunk in pool.map(_entries, [raw[i:i + size] for i in range(0, len(raw), size)]) for e in chunk]
    return {e.card.name: e for e in entries}
