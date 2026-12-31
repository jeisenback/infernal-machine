"""A helper for building a Commander deck card by card (docs/deck-builder.md).

    python -m infernal_machine.deckbuilder [DECKFILE]

This module is the logic, testable without a server: the card index, the build, theme fit, search and suggestions, the
decklist file and the engine check. `deckbuilder_web.py` serves it to the page `deckbuilder.html`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

from .cards import Card
from .commander import copy_limit
from .composition import DRAW, MASS, RAMP, TARGETED, roles
from .creature_types import CREATURE_TYPES
from .filters import subtypes_of
from .report import unsupported_lines

THEME, LANDS, OTHER = "theme", "lands", "other"
GROUPS = (RAMP, DRAW, TARGETED, MASS, THEME, LANDS, OTHER)
_CREATURE_TYPES = frozenset(CREATURE_TYPES)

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


def theme_words(user: Iterable[str], commander: Card) -> tuple[str, ...]:
    """The words a card is matched against: the user's, then the commander's creature types, lowercased, without repeats."""
    words = [w.strip().lower() for w in user if w.strip()]
    words += [t.lower() for t in subtypes_of(commander) if t in _CREATURE_TYPES]
    return tuple(dict.fromkeys(words))


def fits(card: Card, words: Sequence[str]) -> str | None:
    """The first of `words` found as a whole word, ignoring case, in the card's type line or rules text; a word ending in "s" also
    matches without it ("tokens" finds "token")."""
    text = f"{card.type_line}\n{card.oracle_text}"
    for word in words:
        forms = {word.lower()} | ({word.lower()[:-1]} if len(word) > 1 and word.lower().endswith("s") else set())
        if any(re.search(rf"\b{re.escape(form)}\b", text, re.IGNORECASE) for form in forms):
            return word
    return None


@dataclass
class Build:
    """A deck being built: its commander, the user's theme words and the main deck's card names in the order they were added."""

    commander: Entry
    theme: tuple[str, ...] = ()
    cards: list[str] = field(default_factory=list)
    _removed: list[str] = field(default_factory=list, repr=False)

    def words(self) -> tuple[str, ...]:
        return theme_words(self.theme, self.commander.card)

    def why_not(self, entry: Entry) -> str | None:
        """Why the card can't be added, or None when it can."""
        card = entry.card
        if card.name == self.commander.card.name:
            return f"{card.name} is the commander"
        if not set(card.color_identity) <= set(self.commander.card.color_identity):  # CR 903.4: within the commander's color identity
            return f"{card.name} is outside the commander's color identity"
        limit = copy_limit(card)  # CR 903.5b: one copy of each card but basic lands, unless its text says otherwise
        if limit is not None and self.cards.count(card.name) >= limit:
            return f"{card.name}: the deck may have only {'one copy' if limit == 1 else f'{limit} copies'}"
        return None

    def add(self, entry: Entry) -> None:
        reason = self.why_not(entry)
        if reason:
            raise ValueError(reason)
        self.cards.append(entry.card.name)

    def remove(self, name: str) -> None:
        if name not in self.cards:
            raise KeyError(name)
        index = len(self.cards) - 1 - self.cards[::-1].index(name)
        del self.cards[index]
        self._removed.append(name)

    def undo(self) -> bool:
        """Puts back the card removed last; False when there is none."""
        if not self._removed:
            return False
        self.cards.append(self._removed.pop())
        return True

    def size(self) -> int:
        return len(self.cards) + 1

    def groups(self, index: dict[str, Entry]) -> dict[str, list[str]]:
        """The main deck's names in each of GROUPS: a card in each of its roles, nonland cards that fit the theme in THEME, lands in
        LANDS, and the nonland cards in no role and no fit in OTHER."""
        words = self.words()
        out: dict[str, list[str]] = {group: [] for group in GROUPS}
        for name in self.cards:
            entry = index[name]
            if entry.land:
                out[LANDS].append(name)
                continue
            for role in (RAMP, DRAW, TARGETED, MASS):
                if role in entry.roles:
                    out[role].append(name)
            fit = fits(entry.card, words) is not None
            if fit:
                out[THEME].append(name)
            if not fit and not entry.roles:
                out[OTHER].append(name)
        return out
