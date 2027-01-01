"""A helper for building a Commander deck card by card (docs/deck-builder.md).

    python -m infernal_machine.deckbuilder [DECKFILE]

This module is the logic, testable without a server: the card index, the build, theme fit, search and suggestions, the
decklist file and the engine check. `deckbuilder_web.py` serves it to the page `deckbuilder.html`.
"""

from __future__ import annotations

import os
import sys
import re
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import brackets
from .cards import CARD_FORMAT, Card, Deck, parse_decklist
from .commander import DECK_SIZE, can_be_commander, copy_limit
from .composition import DRAW, MASS, RAMP, TARGETED, TEMPLATE, analyze_composition, format_composition, roles
from .creature_types import CREATURE_TYPES
from .filters import subtypes_of
from .manabase import analyze_mana_base, format_mana_base, pips
from .report import unsupported_lines

THEME, LANDS, OTHER = "theme", "lands", "other"
GROUPS = (RAMP, DRAW, TARGETED, MASS, THEME, LANDS, OTHER)
_CREATURE_TYPES = frozenset(CREATURE_TYPES)
SPELL_ROLES = (RAMP, DRAW, TARGETED, MASS)  # also the order suggestions break a tie in
BASICS = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest"}
COLORLESS_BASIC = "Wastes"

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


def index_rows(index: dict[str, Entry]) -> dict:
    """The index as JSON-ready data, for the site (docs/deck-builder.md): each card with its rank, roles and playability, worked out
    once so a browser never has to."""
    return {"format": CARD_FORMAT, "cards": [{"card": e.card.to_dict(), "rank": e.rank, "roles": sorted(e.roles), "playable": e.playable}
                                             for e in index.values()]}


def index_from_rows(data: dict) -> dict[str, Entry]:
    """The index back from `index_rows`. Card data written by an engine with another card format is refused, not misread."""
    if data.get("format") != CARD_FORMAT:
        raise ValueError(f"The card data is in format {data.get('format')}; this engine reads format {CARD_FORMAT}. Rebuild the site.")
    entries = (Entry(Card.from_dict(r["card"]), r["rank"], frozenset(r["roles"]), r["playable"]) for r in data["cards"])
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
        if self.size() >= DECK_SIZE:  # CR 903.5a: exactly 100 cards, the commander included
            return f"The deck already has {DECK_SIZE} cards"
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
        if entry.card.name in self._removed:  # so an undo can't bring back a copy that was just added again
            self._removed.reverse()
            self._removed.remove(entry.card.name)
            self._removed.reverse()

    def remove(self, name: str) -> None:
        if name not in self.cards:
            raise KeyError(name)
        index = len(self.cards) - 1 - self.cards[::-1].index(name)
        del self.cards[index]
        self._removed.append(name)

    def undo(self) -> bool:
        """Puts back the card removed last; False when there is none."""
        if not self._removed or self.size() >= DECK_SIZE:
            return False
        self.cards.append(self._removed.pop())
        return True

    def can_undo(self) -> bool:
        return bool(self._removed)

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


@dataclass(frozen=True)
class Suggestion:
    name: str
    reason: str  # "card advantage, fits theme: goblin"


def _rank_key(entry: Entry, words: Sequence[str]) -> tuple:
    """Cards that fit the theme first, then the most played (EDHREC rank), unranked cards last."""
    return (fits(entry.card, words) is None, entry.rank is None, entry.rank or 0, entry.card.name)


def candidates(build: Build, index: dict[str, Entry]) -> list[Entry]:
    """Every card that may be added now, best first."""
    words = build.words()
    return sorted((e for e in index.values() if build.why_not(e) is None), key=lambda e: _rank_key(e, words))


def search(build: Build, index: dict[str, Entry], text: str = "", role: str | None = None, fits_theme: bool = False,
           max_mana_value: float | None = None, limit: int = 50) -> list[Entry]:
    """The cards that may be added whose name or rules text holds `text` (ignoring case), in `role`, fitting the theme, at most
    `max_mana_value`; best first."""
    words, needle = build.words(), text.strip().lower()
    found = []
    for entry in candidates(build, index):
        card = entry.card
        if needle and needle not in card.name.lower() and needle not in card.oracle_text.lower():
            continue
        if role is not None and role not in entry.roles:
            continue
        if fits_theme and fits(card, words) is None:
            continue
        if max_mana_value is not None and card.cmc > max_mana_value:
            continue
        found.append(entry)
        if len(found) == limit:
            break
    return found


def suggest_role(build: Build, index: dict[str, Entry], targets: Mapping[str, int] = TEMPLATE) -> str:
    """The spell role with the smallest share of its target (ties in SPELL_ROLES order); THEME once every one is at target."""
    groups = build.groups(index)
    shares = [(len(groups[role]) / targets[role], role) for role in SPELL_ROLES]
    share, role = min(shares, key=lambda pair: pair[0])  # min keeps the first of equal shares
    return THEME if share >= 1 else role


def suggest(build: Build, index: dict[str, Entry], limit: int = 10, targets: Mapping[str, int] = TEMPLATE) -> list[Suggestion]:
    """Nonland cards for the role `suggest_role` picks, best first, each with a one-line reason."""
    role, words = suggest_role(build, index, targets), build.words()
    found = []
    for entry in candidates(build, index):
        if entry.land:
            continue
        fit = fits(entry.card, words)
        if role == THEME:
            if fit is None:
                continue
            reason = f"fits theme: {fit}"
        else:
            if role not in entry.roles:
                continue
            reason = role + (f", fits theme: {fit}" if fit else "")
        found.append(Suggestion(entry.card.name, reason))
        if len(found) == limit:
            break
    return found


def commanders(index: dict[str, Entry], colors: str = "", words: Sequence[str] = (), limit: int = 20) -> list[Entry]:
    """Cards that can lead a deck, of exactly `colors`' identity when any are given, fitting `words` first, then by rank."""
    wanted = set(colors.upper())
    found = [e for e in index.values() if can_be_commander(e.card) and (not wanted or set(e.card.color_identity) == wanted)]
    return sorted(found, key=lambda e: _rank_key(e, words))[:limit]


def land_suggestions(build: Build, index: dict[str, Entry], limit: int = 10) -> list[Entry]:
    """Nonbasic lands that may be added and make one of the deck's colors (any, for a colorless deck), by rank."""
    identity = set(build.commander.card.color_identity)
    found = [e for e in candidates(build, index) if e.land and "Basic" not in e.card.type_line
             and (not identity or identity & set(e.card.produced_mana))]
    return sorted(found, key=lambda e: (e.rank is None, e.rank or 0, e.card.name))[:limit]


def basics_split(build: Build, index: dict[str, Entry], count: int) -> dict[str, int]:
    """`count` basic lands split by each color's share of the mana symbols in the commander's and the nonland cards' costs
    (largest remainder, so the counts add up to `count`); Wastes for a colorless deck."""
    if count <= 0:
        return {}
    identity = [c for c in "WUBRG" if c in build.commander.card.color_identity]
    if not identity:
        return {COLORLESS_BASIC: count}
    totals = dict.fromkeys(identity, 0)
    for card in [build.commander.card] + [index[n].card for n in build.cards if not index[n].land]:
        for color, n in pips(card).items():
            if color in totals:
                totals[color] += n
    if not any(totals.values()):
        totals = dict.fromkeys(identity, 1)
    whole = sum(totals.values())
    exact = {c: count * n / whole for c, n in totals.items()}
    split = {c: int(x) for c, x in exact.items()}
    for c in sorted(exact, key=lambda c: exact[c] - split[c], reverse=True)[:count - sum(split.values())]:
        split[c] += 1
    return {BASICS[c]: n for c, n in split.items() if n}


THEME_PREFIX = "// theme: "


def to_decklist(build: Build) -> str:
    """The build as a decklist `parse_decklist` reads, the theme words kept in a comment on the first line."""
    counts = dict.fromkeys(build.cards, 0)
    for name in build.cards:
        counts[name] += 1
    lines = [THEME_PREFIX + ", ".join(build.theme)] if build.theme else []
    lines += ["Commander", f"1 {build.commander.card.name}", "", "Deck"] + [f"{n} {name}" for name, n in counts.items()]
    return "\n".join(lines) + "\n"


def from_decklist(text: str, index: dict[str, Entry]) -> Build:
    """The build a decklist file holds. ValueError, naming them, for cards the pool doesn't have, and for a file without a commander."""
    text = text.lstrip("\ufeff")  # a byte order mark, as some Windows editors save
    first = text.lstrip().splitlines()[0] if text.strip() else ""
    theme = tuple(w.strip() for w in first[len(THEME_PREFIX):].split(",") if w.strip()) if first.startswith(THEME_PREFIX) else ()
    parsed = parse_decklist(text)
    lower = {name.lower(): name for name in index}
    unknown = [n for n in [*parsed.commanders, *parsed.main] if n not in index and n.lower() not in lower]
    if unknown:
        raise ValueError("Not Commander-legal cards the builder knows: " + ", ".join(unknown))
    outside = [*parsed.sideboard, *parsed.companion, *parsed.signature]
    if outside:  # a blank line inside the Deck section starts a sideboard in parse_decklist; dropping those cards would lose them
        raise ValueError("The builder reads only the Commander and Deck sections, with no blank line inside Deck. Cards outside them: "
                         + ", ".join(outside))
    if len(parsed.commanders) != 1:
        raise ValueError("The file needs one card under a Commander header")
    find = lambda n: index[n] if n in index else index[lower[n.lower()]]  # noqa: E731
    build = Build(find(next(iter(parsed.commanders))), theme)
    build.cards = [find(name).card.name for name, n in parsed.main.items() for _ in range(n)]
    return build


def save(build: Build, path: Path) -> None:
    """Writes the decklist to `path` (and its folder), through a temporary file so a half-written file never replaces it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as f:
            f.write(to_decklist(build))
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(temporary, 0o666 & ~umask)  # mkstemp makes it owner-only; a decklist is an ordinary file
        os.replace(temporary, path)
    except OSError:
        os.unlink(temporary)
        raise


def default_path(build: Build) -> Path:
    return Path("decks") / (re.sub(r'[\\/:*?"<>|]', "-", build.commander.card.name) + ".txt")


FULL_CHECK_AT = 90  # the mana base and the goldfish pace mean nothing for a deck much short of 100 cards


def to_deck(build: Build, index: dict[str, Entry]) -> Deck:
    return Deck([build.commander.card], [index[name].card for name in build.cards], [], format="commander")


def engine_check(build: Build, index: dict[str, Entry], games: int = 8) -> dict:
    """The engine's look at the deck so far: its composition and Bracket floor at any size; its mana base and goldfish pace once it
    has FULL_CHECK_AT cards. The cards the engine can't play are counted, as its numbers are a floor."""
    deck, size = to_deck(build, index), build.size()
    result: dict = {"composition": format_composition(analyze_composition(deck)), "bracket": brackets.analyze(deck).floor,
                    "unplayable": sum(1 for e in [build.commander, *(index[n] for n in build.cards)] if not e.playable),
                    "cards": size, "mana_base": None, "pace": None, "waiting": None}
    if size < FULL_CHECK_AT:
        result["waiting"] = f"Waiting for {FULL_CHECK_AT} cards ({size} in)."
        return result
    base = analyze_mana_base(deck)
    result["mana_base"] = format_mana_base(base) if base else "Mana base: the deck has no colored mana symbols."
    result["pace"] = brackets.pace(deck, games).kill_turn
    return result


def card_json(entry: Entry, words: Sequence[str]) -> dict:
    card = entry.card
    return {"name": card.name, "mana_cost": card.mana_cost, "type_line": card.type_line, "oracle_text": card.oracle_text,
            "rank": entry.rank, "playable": entry.playable, "fit": fits(card, words), "land": entry.land}


def deck_state(build: Build, index: dict[str, Entry]) -> dict:
    """What the board shows: the commander, the theme, the counts and each group's cards against its template target."""
    words = build.words()
    targets = {**TEMPLATE, LANDS: TEMPLATE["lands"]}
    groups = build.groups(index)
    return {"commander": card_json(build.commander, words), "theme": list(build.theme), "words": list(words), "size": build.size(),
            "playable": sum(1 for e in [build.commander, *(index[n] for n in build.cards)] if e.playable),
            "groups": {g: {"target": targets.get(g), "cards": [card_json(index[n], words) for n in groups[g]]} for g in GROUPS},
            "suggest_role": suggest_role(build, index), "can_undo": build.can_undo()}


def main(argv: list[str] | None = None) -> int:
    import argparse
    import webbrowser

    from .deckbuilder_web import BuilderServer, Session
    from .pool import fetch_pool

    parser = argparse.ArgumentParser(prog="python -m infernal_machine.deckbuilder", description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("deck", nargs="?", metavar="DECKFILE", help="a decklist to open and save to (default: decks/<commander>.txt)")
    parser.add_argument("--pool", default=".cache/commander_pool.json", help="the cached Commander card pool (Scryfall JSON)")
    parser.add_argument("--refresh", action="store_true", help="download the card pool again (it is otherwise used whatever its age)")
    parser.add_argument("--port", type=int, default=8766, help="the local port the page is served on")
    parser.add_argument("--host", default="127.0.0.1",
                        help="the address the page is served on (0.0.0.0 inside a container, so the host's browser can reach it)")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="processes that read the cards at the start")
    parser.add_argument("--no-browser", action="store_true", help="don't open the page in your browser")
    args = parser.parse_args(argv)
    if args.refresh or not os.path.exists(args.pool):
        print(f"Downloading the Commander card pool from Scryfall to {args.pool} (a few minutes, once)...")
    path = Path(args.deck) if args.deck else None

    def load() -> dict[str, Entry]:
        return build_index(fetch_pool(args.pool, max_age_days=0 if args.refresh else float("inf")), args.workers)

    session = Session(load, path)
    try:
        server = BuilderServer(session, host=args.host, port=args.port)
    except OSError as err:
        print(f"Couldn't serve the page on port {args.port}: {err}", file=sys.stderr)
        return 1
    url = f"http://localhost:{args.port}/" if args.host == "0.0.0.0" else server.url  # every address: name one a browser opens
    print(f"The deck builder is at {url} (Ctrl-C to quit)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
