# Commander Deck Builder Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local browser page, `python -m infernal_machine.deckbuilder`, for building a Commander deck card by card on one board, with role counts, suggestions, playability marks, a saved decklist and an optional engine check.

**Architecture:** The logic (card index, the build, theme fit, suggestions, decklist I/O, engine check) is one plain module, `infernal_machine/deckbuilder.py`, testable without a server. A thin standard-library HTTP server, `infernal_machine/deckbuilder_web.py`, serves one static page, `infernal_machine/deckbuilder.html`, and JSON endpoints that call the logic, as `web.py` and `web.html` do for games.

**Tech Stack:** Python 3.11+, standard library only (`http.server`, `concurrent.futures`, `json`); plain HTML, CSS and JavaScript with no build step; `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-31-deck-builder-design.md`

## Global Constraints

- Python 3.11 and up; no dependencies; the page has no build step.
- Works offline once `.cache/commander_pool.json` exists; uses it whatever its age; `--refresh` fetches it again.
- Every Commander-legal card is offered; a card the engine can't play is marked, never hidden.
- Template targets are `composition.TEMPLATE`: 38 lands, 10 ramp, 12 card advantage, 12 targeted disruption, 6 mass disruption.
- Suggestions never include lands; lands come from "fill lands".
- The mana base report and the goldfish pace run only at 90 cards or more (commander included).
- Server bound to 127.0.0.1.
- Tests never use the network. Test from real Oracle text (`tests/real.py`'s `REAL`); shared fixtures only from `tests/helpers.py`.
- CLAUDE.md's checks apply: `python -m pyright` clean, the `MUTATIONS` list run with `python tools/mutate.py`, `.heartbeat` kept current.

## Review Focus

1. A card outside the commander's color identity, a second copy of a singleton, or a banned card added by name (search box, hand-made request): refused with a reason, deck unchanged. Test in Task 3.
2. A decklist file edited by hand with a misspelled name or a card not in the pool: opening it fails with a message naming those cards, no traceback. Test in Task 5.
3. A commander with no creature type and no theme words (a "can be your commander" planeswalker, a legendary artifact creature with no subtype): theme words are empty, nothing is tagged as a fit, suggestions still come by rank. Test in Task 4.
4. "Test it in the engine" pressed again while a check runs: the second press reports "running" and starts nothing. Test in Task 7.
5. A request before the card index has finished loading: answered 503 with `{"ready": false}`, never a crash; the page shows "loading". Test in Task 7.

---

### Task 1: The pool in the package, and the real cards for the tests

**Files:**
- Create: `infernal_machine/pool.py`
- Modify: `tools/coverage_audit.py`, `tools/template_audit.py`, `tests/test_coverage_formats.py`, `tests/test_coverage_audit.py`
- Modify: `tests/real_oracle_texts.json` (by the tool, not by hand)

**Interfaces:**
- Produces: `infernal_machine.pool.SEARCH: str` and `infernal_machine.pool.fetch_pool(path: str, max_age_days: float = 7.0, pause: float = 0.11, format: str = "commander") -> list[dict]`, moved unchanged. `REAL` gains the cards listed in Step 4.

- [ ] **Step 1: Move `SEARCH` and `fetch_pool` verbatim** from `tools/coverage_audit.py` to `infernal_machine/pool.py`, with its imports (`json`, `os`, `time`, `urllib.parse`, `urllib.request`). `tools/coverage_audit.py` does `from infernal_machine.pool import SEARCH, fetch_pool`; `tools/template_audit.py` imports it from `infernal_machine.pool` too.
- [ ] **Step 2: Repoint the tests' patches.** In `tests/test_coverage_formats.py` and `tests/test_coverage_audit.py`, calls and `mock.patch.object` targets that name `audit.fetch_pool`, `audit.urllib.request`, `audit.open`, `audit.os` name the `infernal_machine.pool` module instead.
- [ ] **Step 3: Run** `python -m unittest tests.test_coverage_formats tests.test_coverage_audit`. Expected: OK.
- [ ] **Step 4: Fetch the pool and add the real cards.** `python tools/coverage_audit.py --top 1` (fetches `.cache/commander_pool.json`; network to api.scryfall.com), then
  `python tools/add_real_cards.py "Krenko, Mob Boss" "Sol Ring" "Arcane Signet" "Mountain" "Wastes" "Command Tower" "Goblin Chieftain" "Skirk Prospector" "Faithless Looting" "Divination" "Relentless Rats" "Wrath of God" "Daretti, Scrap Savant"`.
  Expected: each name reported added (or already present). `Forked Lightning` (red, unsupported) is already in the fixture's `unsupported_cards`.
- [ ] **Step 5: Commit** `infernal_machine/pool.py`, the two tools, the two test files and `tests/real_oracle_texts.json`: "Move fetch_pool into the package; real cards for the deck builder".

### Task 2: The card index

**Files:**
- Create: `infernal_machine/deckbuilder.py`
- Test: `tests/test_deckbuilder.py`

**Interfaces:**
- Consumes: `composition.roles(card) -> set[str]`, `report.unsupported_lines(card)`, `Card.from_scryfall(dict)`.
- Produces:
  ```python
  @dataclass(frozen=True)
  class Entry:
      card: Card
      rank: int | None          # Scryfall's edhrec_rank
      roles: frozenset[str]     # composition roles
      playable: bool            # unsupported_lines(card) is empty
      @property
      def land(self) -> bool    # "Land" in the front face's type line
  def build_index(raw: list[dict], workers: int = 1) -> dict[str, Entry]   # keyed by card name
  ```

- [ ] **Step 1: Write the test module's fixture and the failing tests.** In `tests/test_deckbuilder.py`, a module-level `IDENTITY = {"Krenko, Mob Boss": "R", "Sol Ring": "", ...}` and `RANK = {...}` table for every card used, and `_raw(name, banned=False) -> dict` turning `REAL[name]` into a Scryfall-shaped dict (`name`, `mana_cost`, `type_line`, `oracle_text`, `colors`, `color_identity`, `produced_mana`, `power`, `toughness`, `edhrec_rank`, `legalities: {"commander": "banned" if banned else "legal"}`). `POOL = [_raw(n) for n in IDENTITY]`.
  - `test_index_keeps_rank_roles_and_playability`: `build_index(POOL)["Sol Ring"]` has `RAMP in roles`, `playable` True, `rank == RANK["Sol Ring"]`; `"Forked Lightning"` has `playable` False; `"Mountain"` has `land` True.
  - `test_index_leaves_out_banned_and_illegal_cards`: a `_raw("Divination", banned=True)` and a dict with `legalities: {"commander": "not_legal"}` are absent; a `layout: "token"` dict is absent.
  - `test_workers_give_the_same_index`: `build_index(POOL, workers=2) == build_index(POOL)`.
- [ ] **Step 2: Run** `python -m unittest tests.test_deckbuilder`. Expected: FAIL, `ImportError`.
- [ ] **Step 3: Implement `Entry` and `build_index`.** Skip layouts `token`, `double_faced_token`, `emblem`, `art_series`, and cards for which `card.legal_in("commander")` is false. With `workers > 1`, split `raw` into chunks over a `ProcessPoolExecutor` (roles and playability for the full pool take about 25 s in one process).
- [ ] **Step 4: Run** the module. Expected: OK.
- [ ] **Step 5: Commit**: "Deck builder: the card index".

### Task 3: The build

**Files:**
- Modify: `infernal_machine/deckbuilder.py`
- Test: `tests/test_deckbuilder.py`

**Interfaces:**
- Consumes: `Entry`, `build_index`; `commander.copy_limit(card) -> int | None`; `filters.subtypes_of(card)`.
- Produces:
  ```python
  THEME, LANDS, OTHER = "theme", "lands", "other"
  GROUPS = (RAMP, DRAW, TARGETED, MASS, THEME, LANDS, OTHER)
  def theme_words(user: Iterable[str], commander: Card) -> tuple[str, ...]   # user words, then the commander's subtypes that are creature types (creature_types.CREATURE_TYPES)
  def fits(card: Card, words: Sequence[str]) -> str | None
  @dataclass
  class Build:
      commander: Entry
      theme: tuple[str, ...]            # the user's words only, lowercased
      cards: list[str] = field(default_factory=list)   # main deck names in add order, repeats allowed
      def words(self) -> tuple[str, ...]               # theme_words(self.theme, self.commander.card)
      def why_not(self, entry: Entry) -> str | None    # None when it may be added
      def add(self, entry: Entry) -> None              # ValueError(why_not) when refused
      def remove(self, name: str) -> None              # removes one copy; KeyError if absent
      def undo(self) -> bool                           # puts back the last removed card; False when nothing to undo
      def size(self) -> int                            # len(cards) + 1
      def groups(self, index: dict[str, Entry]) -> dict[str, list[str]]
  ```

- [ ] **Step 1: Write the failing tests.**
  - `test_theme_words_add_the_commanders_creature_types`: `theme_words(["Tokens"], krenko) == ("tokens", "goblin", "warrior")`, the user's words first, then the commander's creature types lowercased, no repeats; for `Daretti, Scrap Savant` (a planeswalker that can be a commander) the subtype "Daretti" is not a creature type, so `theme_words([], daretti) == ()`.
  - `test_fits_matches_whole_words_and_a_dropped_plural`: `fits(goblin_chieftain, ("goblin",)) == "goblin"`; `fits(krenko, ("tokens",)) == "tokens"` (text says "token"); `fits(sol_ring, ("goblin",)) is None`; `fits(card_with_text "Goblinoid", ("goblin",)) is None` using `REAL["Raging Goblinoids"]`.
  - `test_add_refuses_off_color_singleton_and_commander`: with commander Krenko, `why_not(Divination)` mentions "color identity"; after adding Sol Ring, `why_not(Sol Ring)` mentions "one copy"; `why_not(Krenko)` mentions "commander"; `add` of each raises `ValueError` and leaves `cards` unchanged. (Review Focus 1.)
  - `test_unlimited_copies_and_basics_may_repeat`: two `Mountain` adds pass; under Krenko, `Relentless Rats` (black) is refused for color identity, not for copies.
  - `test_remove_and_undo`: add Sol Ring, remove it, `undo()` is True and Sol Ring is back; a second `undo()` is False.
  - `test_groups_list_a_card_in_each_role_and_theme`: `groups` puts Sol Ring in `RAMP`, Goblin Chieftain in `THEME`, Mountain in `LANDS`, a card with no role and no fit in `OTHER`; a card with two roles appears in both lists.
- [ ] **Step 2: Run** the module. Expected: the new tests FAIL with `ImportError`/`AttributeError`.
- [ ] **Step 3: Implement.** `fits`: whole word, case-insensitive, over the type line and rules text; a word ending in "s" also matches without it; returns the user-facing word that matched. `why_not` reasons, in this order: is the commander; color identity not within the commander's; `copy_limit(card)` reached (`None` is unlimited). `groups`: role groups from `entry.roles`; `THEME` = nonland cards with a fit; `LANDS` = lands; `OTHER` = nonland cards in no role and no fit. Cite CR 903.4 (color identity) and CR 903.5b (singleton) in comments.
- [ ] **Step 4: Run** the module. Expected: OK.
- [ ] **Step 5: Commit**: "Deck builder: the build".

### Task 4: Search, suggestions, commanders and lands

**Files:**
- Modify: `infernal_machine/deckbuilder.py`
- Test: `tests/test_deckbuilder.py`

**Interfaces:**
- Consumes: `Build`, `Entry`, `fits`, `commander.can_be_commander`, `manabase.pips(card) -> dict[str, int]`, `composition.TEMPLATE`.
- Produces:
  ```python
  BASICS = {"W": "Plains", "U": "Island", "B": "Swamp", "R": "Mountain", "G": "Forest"}   # colorless: "Wastes"
  @dataclass(frozen=True)
  class Suggestion:
      name: str
      reason: str          # e.g. "card advantage, fits theme: goblin"
  def candidates(build: Build, index: dict[str, Entry]) -> list[Entry]          # why_not is None; ranked
  def search(build: Build, index: dict[str, Entry], text: str = "", role: str | None = None,
             fits_theme: bool = False, max_mana_value: float | None = None, limit: int = 50) -> list[Entry]
  def suggest_role(build: Build, index: dict[str, Entry], targets: Mapping[str, int] = TEMPLATE) -> str   # RAMP, DRAW, TARGETED, MASS or THEME
  def suggest(build: Build, index: dict[str, Entry], limit: int = 10) -> list[Suggestion]
  def commanders(index: dict[str, Entry], colors: str = "", words: Sequence[str] = (), limit: int = 20) -> list[Entry]
  def land_suggestions(build: Build, index: dict[str, Entry], limit: int = 10) -> list[Entry]
  def basics_split(build: Build, index: dict[str, Entry], count: int) -> dict[str, int]
  ```

- [ ] **Step 1: Write the failing tests.**
  - `test_ranking_puts_theme_fits_first_then_rank`: for Krenko, `search(build, index)` lists Goblin Chieftain and Skirk Prospector before Sol Ring even though Sol Ring's rank is better; among fits, lower rank first; unranked last.
  - `test_search_filters`: `text="ring"` finds Sol Ring (name, case-insensitive; also matches rules text); `role=RAMP` excludes Lightning Bolt; `max_mana_value=1` excludes Blasphemous Act; nothing off-color (Divination) or already in the deck (singleton) is returned.
  - `test_suggest_role_takes_the_smallest_share_with_ties_in_order`: empty deck → `RAMP` (all 0, tie order); after enough ramp to pass the others' shares (add Sol Ring and Arcane Signet; 2/10 vs 0/12) → `DRAW`; with `targets={RAMP: 1, DRAW: 1, TARGETED: 1, MASS: 1}` and a build holding Sol Ring, Faithless Looting, Lightning Bolt and Blasphemous Act → `THEME`.
  - `test_suggestions_never_include_lands`: `suggest` on an empty Krenko deck has no land names and each `reason` starts with the role name; a fit adds ", fits theme: <word>".
  - `test_suggestions_without_any_theme_words` (Review Focus 3): a build led by `Daretti, Scrap Savant` with `theme=()`: `words() == ()`, no reason mentions "fits theme", and `suggest` still returns cards in rank order.
  - `test_commanders_fit_colors_and_words`: `commanders(index, colors="R", words=("goblin",))[0].card.name == "Krenko, Mob Boss"`; a non-legendary card never appears; `colors` matches identity exactly.
  - `test_land_suggestions_make_the_decks_colors`: Command Tower is suggested for Krenko; basics are not in `land_suggestions`.
  - `test_basics_split_follows_mana_symbols`: a build with only red pips → `{"Mountain": 10}` for `count=10`; the counts always sum to `count` (largest remainder); a build with no colored pips in the deck or the commander → `{"Wastes": count}` (test it by building a `Build` whose commander entry is made from Krenko with `color_identity=()` via `dataclasses.replace`).
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** One rank key used everywhere: `(fits(card, words) is None, rank is None, rank or 0, name)`. `suggest_role` shares are `have / TEMPLATE[role]` over `RAMP, DRAW, TARGETED, MASS` in that order, `have` counting cards in that role group; all `>= 1` → `THEME`. `suggest` takes `candidates` that are nonland and in that role (for `THEME`: that fit). `land_suggestions`: nonbasic lands among `candidates` whose `produced_mana` meets the deck's identity (any land for a colorless deck). `basics_split`: sum `pips` over the deck's nonland cards and the commander, per color of the identity.
- [ ] **Step 4: Run.** Expected: OK.
- [ ] **Step 5: Commit**: "Deck builder: search, suggestions, commanders and lands".

### Task 5: The decklist file

**Files:**
- Modify: `infernal_machine/deckbuilder.py`
- Test: `tests/test_deckbuilder.py`

**Interfaces:**
- Consumes: `Build`; `cards.parse_decklist(text) -> Decklist`.
- Produces:
  ```python
  THEME_PREFIX = "// theme: "
  def to_decklist(build: Build) -> str
  def from_decklist(text: str, index: dict[str, Entry]) -> Build   # ValueError naming unknown cards
  def save(build: Build, path: Path) -> None                       # writes atomically (temp file, then replace)
  def default_path(build: Build) -> Path                           # Path("decks") / f"{commander name}.txt", unsafe characters replaced
  ```

- [ ] **Step 1: Write the failing tests.**
  - `test_decklist_round_trips`: a Krenko build with theme `("tokens",)`, Sol Ring and two Mountains; `to_decklist` starts with `"// theme: tokens\n"`, has `"Commander\n1 Krenko, Mob Boss"` and `"2 Mountain"`; `from_decklist(to_decklist(b), index)` gives equal `commander`, `theme` and sorted `cards`.
  - `test_the_existing_tools_read_it`: `parse_decklist(to_decklist(b))` has Krenko in `commanders` and Sol Ring in `main`.
  - `test_unknown_cards_are_named` (Review Focus 2): a file with `1 Sol Rnig` and `1 Not A Card` raises `ValueError` whose message contains both names.
  - `test_a_file_without_a_commander_is_refused`: `ValueError` mentioning "Commander".
  - `test_default_path_is_safe`: a name with `/` or `:` gives a file name without them, under `decks/`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** Main-deck counts in add order of first appearance.
- [ ] **Step 4: Run.** Expected: OK.
- [ ] **Step 5: Commit**: "Deck builder: the decklist file".

### Task 6: The engine check and the deck state

**Files:**
- Modify: `infernal_machine/deckbuilder.py`
- Test: `tests/test_deckbuilder.py`

**Interfaces:**
- Consumes: `Build`, `Entry`; `cards.Deck`; `composition.analyze_composition`, `format_composition`; `brackets.analyze(deck).floor`, `brackets.pace(deck, games).kill_turn`; `manabase.analyze_mana_base`, `format_mana_base`.
- Produces:
  ```python
  FULL_CHECK_AT = 90
  def to_deck(build: Build, index: dict[str, Entry]) -> Deck
  def engine_check(build: Build, index: dict[str, Entry], games: int = 8) -> dict
      # {"composition": str, "bracket": int, "unplayable": int, "cards": int,
      #  "mana_base": str | None, "pace": int | None, "waiting": str | None}
  def deck_state(build: Build, index: dict[str, Entry]) -> dict
      # {"commander": card_json, "theme": [...], "words": [...], "size": int, "playable": int,
      #  "groups": {group: {"target": int | None, "cards": [card_json, ...]}}, "suggest_role": str, "can_undo": bool}
  def card_json(entry: Entry, words: Sequence[str]) -> dict
      # {"name", "mana_cost", "type_line", "oracle_text", "rank", "playable": bool, "fit": str | None, "land": bool}
  ```

- [ ] **Step 1: Write the failing tests.**
  - `test_a_short_deck_skips_mana_base_and_pace`: a 5-card build: `mana_base` and `pace` are None, `waiting == "Waiting for 90 cards (5 in)."`, `composition` is non-empty, `bracket` is an int.
  - `test_a_90_card_deck_runs_everything`: commander plus Sol Ring plus 88 Mountains (`games=2`): `mana_base` is a str, `pace` is an int or None (a goldfish that never kills), `waiting` is None.
  - `test_unplayable_cards_are_counted`: a build holding Forked Lightning has `unplayable == 1` in the check and `playable == size - 1` in `deck_state`.
  - `test_deck_state_targets`: `groups[LANDS]["target"] == 38`, `groups[RAMP]["target"] == 10`, `groups[THEME]["target"] is None`; Sol Ring's `card_json` has `"playable": True` and `"fit": None`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** `waiting` copy is exactly `f"Waiting for {FULL_CHECK_AT} cards ({size} in)."`. `deck_state["playable"]` counts the commander and each copy.
- [ ] **Step 4: Run.** Expected: OK.
- [ ] **Step 5: Commit**: "Deck builder: engine check and deck state".

### Task 7: The server, the page and the command

**Files:**
- Create: `infernal_machine/deckbuilder_web.py`, `infernal_machine/deckbuilder.html`
- Modify: `infernal_machine/deckbuilder.py` (add `main`), `README.md` (one line under the tools), new `docs/deck-builder.md`
- Test: `tests/test_deckbuilder_web.py`

**Interfaces:**
- Consumes: everything above; `pool.fetch_pool`.
- Produces:
  ```python
  class Session:                       # deckbuilder_web.py
      def __init__(self, load: Callable[[], dict[str, Entry]], path: Path | None = None): ...  # starts load in a thread
      ready: threading.Event
      index: dict[str, Entry] | None
      build: Build | None
      path: Path | None
  class BuilderServer(ThreadingHTTPServer):
      def __init__(self, session: Session, host: str = "127.0.0.1", port: int = 8766): ...
      url: str                          # property
  def main(argv: list[str] | None = None) -> int      # in deckbuilder.py
  ```
  Endpoints (JSON; every one but `/` and `/status` answers `503 {"ready": false}` until `session.ready` is set, and `409 {"error": ...}` for a deck action with no build):
  - `GET /` the page; `GET /status` → `{"ready": bool, "path": str | None}`
  - `GET /commanders?colors=WR&theme=goblin,tokens` → `[card_json]`
  - `POST /start {"commander": name, "theme": [words]}`; `POST /open {"path": str}` → deck state, or `400 {"error"}` with `from_decklist`'s message
  - `GET /deck` → `deck_state`
  - `GET /search?q=&role=&fits=1&mv=3` → `[card_json]`; `GET /suggest` → `[{"card": card_json, "reason": str}]`; `GET /lands` → `[card_json]`
  - `POST /add {"name"}`, `POST /remove {"name"}`, `POST /undo`, `POST /basics {"count": int}` → deck state; a refused add is `400 {"error": why_not}`. Every change saves the file (`session.path or default_path(build)`).
  - `POST /check` → `{"running": true}` (starts one background check; a second while running starts nothing); `GET /check` → `{"running": bool, "result": dict | None}`

- [ ] **Step 1: Write the failing tests** in `tests/test_deckbuilder_web.py`, serving on `port=0` with `Session(load=lambda: build_index(POOL))` (import `POOL` by building it the same way: move `_raw`, `IDENTITY`, `RANK` and `POOL` into `tests/helpers.py` as `deckbuilder_pool()` so both test modules import it from there), as `tests/test_web.py` drives `WebServer`:
  - `test_not_ready_answers_503` (Review Focus 5): with a `load` that waits on an `Event`, `GET /deck` is 503 with `{"ready": false}` and `GET /status` is 200 with `"ready": false`.
  - `test_start_add_remove_undo_and_save`: `POST /start` Krenko, `POST /add` Sol Ring → its name in `groups.ramp.cards`; the saved file (a temp `path`) contains `1 Sol Ring`; `POST /remove` then `POST /undo` restores it.
  - `test_refused_add_is_400_with_the_reason`: `POST /add` Divination → 400, error mentions "color identity".
  - `test_open_reports_unknown_cards`: a temp file with `1 Sol Rnig` → 400 naming it.
  - `test_check_runs_once_at_a_time` (Review Focus 4): with `engine_check` patched to wait on an `Event`, two `POST /check` start one call; `GET /check` is `running` until released, then has `result`.
- [ ] **Step 2: Run** `python -m unittest tests.test_deckbuilder_web`. Expected: FAIL, `ImportError`.
- [ ] **Step 3: Implement the server** in `deckbuilder_web.py`, shaped like `web.py`'s `_Handler`/`WebServer` (`_reply`, `Cache-Control: no-store`, quiet `log_message`). One lock around the build.
- [ ] **Step 4: Run.** Expected: OK.
- [ ] **Step 5: Write the page** `deckbuilder.html` after mockup B (artifact "Commander deck builder mockups"): start screen (commander search, five color toggles, theme words, "open a decklist" path field, commander list when no commander is chosen); the board (header with commander, colors, theme, `size / 100`, `playable of size`, test button; groups with target and progress bar; click a card to remove, an Undo button; side panel with search, quick filters role / fits theme / mana value, suggestions with reasons and + buttons; "fill lands" in the lands group showing `/lands` and a basics count field); the check panel polling `GET /check` every 2 s while running. Tags "fits theme" and "engine can't play yet"; rules text on hover and focus (`title` plus a focusable element). Real `<button>`s, labelled inputs, no emoji.
- [ ] **Step 6: Add `main`** to `deckbuilder.py`: `python -m infernal_machine.deckbuilder [DECKFILE] [--pool .cache/commander_pool.json] [--refresh] [--port 8766] [--no-browser] [--workers N]`. Loads with `fetch_pool(pool, max_age_days=0 if refresh else float("inf"))` then `build_index(raw, workers)`; prints that a first run downloads the pool; opens the page unless `--no-browser`; a given DECKFILE is opened once ready and is the save path.
- [ ] **Step 7: Check by hand.** `python -m infernal_machine.deckbuilder --no-browser`, then drive the page with Playwright (chromium is installed): start with Krenko and "tokens", add a suggestion, fill lands with basics, remove and undo, open the saved file with `python -m infernal_machine.composition decks/Krenko*.txt`. Expected: no errors in the page console; the file reads.
- [ ] **Step 8: Docs.** `docs/deck-builder.md`: how to start it, what the board shows, the 90-card rule, where the file goes, that the first run needs the network once. One line in `README.md` linking it.
- [ ] **Step 9: Commit**: "Deck builder: server, page and command".

### Task 8: Checks and pull request

- [ ] **Step 1: `MUTATIONS`** in `tests/test_deckbuilder.py` for the guards: the color identity check in `why_not`, the copy limit check, the dropped-plural match in `fits`, lands left out of `suggest`, the `FULL_CHECK_AT` comparison, the tie order in `suggest_role`. Run `python tools/mutate.py tests.test_deckbuilder`. Expected: every mutation caught.
- [ ] **Step 2: Run** `python tools/run_tests.py` and `python -m pyright`. Expected: OK, 0 errors.
- [ ] **Step 3: Run** `python tools/branch_report.py > report.md` (no engine change, so the replay must be identical). Expected: exit 0.
- [ ] **Step 4:** Push the branch and open the pull request (body: What changed, Tests, Branch report; "Part of" no issue unless one is made), delete `.heartbeat`.
