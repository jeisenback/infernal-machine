# Commander deck builder: design

## Intent

A helper for building a Commander deck from scratch, card by card, for a real table. Building is the fun part, so the
helper never builds the deck for you: it shows good candidates and keeps count while you pick. The engine is a side check
("how does this play?"), not a filter.

Starting points the user named: an archetype, a commander, colors, mechanics.

## Goals

- Start from whatever you have: a commander, or colors and theme words with no commander yet.
- See the deck so far on one board, grouped by role, with each role's count against The Command Zone template
  (`composition.TEMPLATE`: 38 lands, 10 ramp, 12 card advantage, 12 targeted disruption, 6 mass disruption).
- Search any Commander-legal card in the deck's colors, and get suggestions for the role that is shortest.
- Every card is offered, playable by the engine or not. A card the engine can't play yet is marked, and the header keeps a
  count ("94 of 100 playable") so you know how far to trust an engine test.
- Every change is saved to a plain decklist file the existing tools read (`analyze`, `composition`, `manabase`,
  `brackets`) and that imports into Moxfield or similar.
- An optional "Test it in the engine" check on the deck so far.

## Non-goals

- Prices, owned-card tracking, accounts, sharing, deck hosting.
- Building a deck automatically.
- EDHREC commander pages or any other "what others play with this commander" data (possible later; see Approaches).
- Formats other than Commander.

## Anti-goals

- Hiding cards because the engine can't play them.
- Needing the network once the card data is cached.
- Adding a dependency (the project has none).

## Approaches considered

**Where it runs** (picked: 1)

1. **A local page served by the engine.** `python -m infernal_machine.deckbuilder` starts a standard-library HTTP server,
   as `web.py` does for games, and opens the page. Python does search, roles, playability and saving; the page only shows
   and sends picks. Reuses the most, and the test button can call the engine. Trade-off: started from a terminal.
2. One HTML file with all card data inside. No server, but tens of megabytes of precomputed data, no saving over the
   decklist, no engine check.
3. A page hosted on claude.ai. Can't reach the engine or the card cache. Dropped.

**How "fits my theme" is judged** (picked: 1)

1. **From card text, offline.** A card fits if its type line or rules text matches a theme word (the user's words, plus
   words taken from the commander). Ranked by EDHREC's overall rank. Simple, offline; misses cards that fit without saying so.
2. From EDHREC commander pages. Sharper, but needs network access to a site with no official API. Left for later.

**Layout** (picked: the one board). The step-by-step layout (one role per screen) was shown and not picked. The mockups are
in the artifact "Commander deck builder mockups" (layout B).

## What the user sees

### Start screen

A short form: commander (search box), colors (five toggles), theme words (free text). Any can be left empty.

- With a commander: colors come from its color identity, and the board opens.
- Without one: it lists commanders that fit the colors and theme words (legal commanders, `commander.can_be_commander`),
  ranked by EDHREC rank; picking one opens the board. A partner pair is out of scope for the first version (see Left to
  the builder).
- Opening an existing decklist file is the other way in (the start screen offers it; the command line takes a path).

### The board

As in mockup B:

- **Header**: commander, colors, theme words, "N / 100 cards", "M of N playable", and the "Test it in the engine" button.
- **Left, the deck**: groups for ramp, card advantage, targeted disruption, mass disruption, theme, lands, and other. Each
  group shows its count against the template and a progress bar (no target for theme and other). A card in several roles
  is listed in each, and counted once in the deck total. Clicking a card removes it (one click, with undo for the last
  removal).
- **Right, the side panel**: a search box over every legal card in the deck's colors, with quick filters (a role, "fits
  theme", a mana value cap). With no search typed it shows suggestions for one spell role, each with a one-line reason
  ("card advantage, fits theme: Goblin") and an add button. Cards already in the deck are not suggested.
  - **Which role** (user's pick): lands are left out of these suggestions. Of ramp, card advantage, targeted disruption and
    mass disruption, the one with the smallest share of its target (have / target) is suggested; on a tie, in that order.
    Once all four are at target, suggestions are for the theme.
  - **Lands** (user's pick): a separate "fill lands" button in the lands group suggests lands that make the deck's colors,
    nonbasic first by EDHREC rank, and offers to top up with basics split by the colors' share of mana symbols in the deck.
- Each card shows its name, mana cost, type line, and a "fits theme" tag and a "engine can't play yet" tag where they apply.
  Hovering or focusing a card shows its rules text. No card images (they would need Scryfall's image host at run time).

### The engine check

"Test it in the engine" runs on the saved decklist and shows the results in a panel: the composition summary, the mana
base report (`manabase`), the bracket floor (`brackets.analyze`), and a goldfish pace (`brackets.pace`, a few games). It
says how many cards the engine couldn't play, so the numbers are a floor. It runs in the background and the board stays
usable.

On an unfinished deck (user's pick): the composition summary and the bracket floor run at any size. The mana base report
and the goldfish pace run only once the deck has at least 90 cards; until then their places say they are waiting for 90
cards and how many are in.

## How it works

- **Card data.** The Commander pool already cached for the coverage tools (`.cache/commander_pool.json`, raw Scryfall
  cards, fetched by `tools/coverage_audit.py`'s `fetch_pool`). It carries `edhrec_rank`, which `Card` does not, so the
  builder reads rank from the raw data and builds `Card`s with `Card.from_scryfall`; no new `Card` field and no
  `CARD_FORMAT` bump. If the file is missing, the builder fetches it the same way once (network needed that one time) and
  says so. `fetch_pool` moves from `tools/` into the package so the package can call it (the tool keeps working). The
  builder uses a cached pool whatever its age (builder's call: `fetch_pool` refetches after 7 days, which would break
  offline use); a refresh is a command-line flag.
- **Load time** (builder's call). Roles and playability for the whole pool take about 25 seconds; they are worked out in
  the background (or across processes) while the start screen is up, and kept for the session.
- **Legal candidates.** Commander-legal (`card.legal_in("commander")`), color identity within the deck's, not banned, and
  not already in the deck unless the card allows any number of copies (`commander.copy_limit`; basics and "a deck can have
  any number").
- **Roles.** `composition.roles(card)`; lands by type line.
- **Playable.** `report.unsupported_lines(card)` is empty. Computed once per card at load and kept.
- **Theme fit.** A card fits if a theme word appears, as a whole word and case-insensitive, in its type line or rules
  text. Theme words are the user's, plus the creature types on the commander's type line. A plural in the user's words
  ("tokens") matches the singular too.
- **Ranking.** Suggestions and search results: cards that fit the theme first, then by EDHREC rank (unranked cards last).
- **Saving.** The decklist file is written after every change, in the format `parse_decklist` reads, with the commander
  under a `Commander` header. Theme words are kept in a `//` comment line at the top so reopening the file restores them.
  Default path: `decks/<commander name>.txt` under the working directory, or the path given on the command line.
- **Server.** Standard library (`http.server`, as `web.py`), bound to 127.0.0.1, JSON endpoints for: search, suggestions,
  add, remove, deck state, commander candidates, and running the engine check. The page is one static HTML file beside the
  module, as `web.html` is.

## Constraints

- Python 3.11+, no dependencies; the page is plain HTML, CSS and JavaScript with no build step.
- Works offline once the pool is cached.
- The project's checks apply (tests, pyright, CLAUDE.md's rules). Tests never use the network: they use a small pool of
  real cards from `tests/real_oracle_texts.json`, not the cache. That fixture has no rank, legality or color identity, so
  the tests supply those (builder's call).
- The engine check can take tens of seconds; it must not block the board.

## Left to the builder

- The exact JSON shapes of the endpoints, and the page's styling (follow mockup B's look: dark, one accent color).
- How many suggestions to show (mockup B shows five; about ten is fine) and how search results are paged.
- How many goldfish games the engine check runs, within "a few seconds to under a minute".
- Partner commanders and backgrounds: not in the first version; the start screen takes one commander. Adding a second is
  a later change.
- Where the module splits (one module for the logic, one for the server, or one for both), as long as the logic is
  testable without the server.
