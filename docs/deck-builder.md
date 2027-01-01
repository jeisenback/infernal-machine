# Build a Commander deck

A page in your browser for building a Commander deck from scratch, card by card, for a real table. It never builds the deck for you:
it shows candidates and keeps count while you pick. Every Commander-legal card is offered, whether or not this engine can play it.

**On the web** it is at <https://jeisenback.github.io/infernal-machine/>, with nothing to install (see "On the web" below). To run it
on your own machine instead:

```
python -m infernal_machine.deckbuilder                 # start a new deck
python -m infernal_machine.deckbuilder my_deck.txt     # open a deck and save to that file
```

The page opens at `http://127.0.0.1:8766/` (`--port` changes it, `--no-browser` leaves the browser alone).

The cards come from the Commander pool the coverage tools cache, `.cache/commander_pool.json` (`--pool` names another file). If it is
missing, the first run downloads it from Scryfall, which takes a few minutes and is the only time the builder uses the network. It is
then used whatever its age; `--refresh` downloads it again. Reading the roles and playability of every card takes about half a minute
at the start (`--workers` sets how many processes share it).

## Starting

Give a commander's exact name, or leave it empty, choose colors and theme words, and press **Find commanders** for the legendary
creatures (and cards that say they can be your commander) of exactly those colors, those that fit the theme words first, then the
most played. Theme words are matched as whole words, ignoring case, in a card's type line and rules text; a word ending in "s" also
matches without it ("tokens" finds "token"). The commander's creature types are added to your words.

You can also load a decklist file instead (**Load a decklist**), or, run locally, open one by its path.

## The board

The deck so far, in groups: ramp, card advantage, targeted disruption, mass disruption, theme, lands and other. Each role is counted
against The Command Zone's template (38 lands, 10 ramp, 12 card advantage, 12 targeted disruption, 6 mass disruption); the roles are
the ones [`composition`](simulation.md) reads from the engine's understanding of each card, so a card the engine can't read yet has no
role. A card in two roles is listed in both and counted once in the deck. Click a card to remove it; **Undo** puts back the last one
removed.

The header counts the cards and how many of them the engine can play ("13 of 13 playable by the engine"). A card it can't play yet is
tagged "engine can't play yet": it is still a card for your table, but the engine check reads it as doing nothing.

The side panel searches every card you may add (in the commander's color identity, one copy unless the card allows more, and none once the deck has 100 cards), by name or
rules text, with filters for a role, "fits theme" and a mana value cap. With nothing typed it suggests cards for the spell role furthest
under its target (the smallest share of its target; ramp, card advantage, targeted disruption, mass disruption break a tie), and for the
theme once all four are at target. Suggestions never include lands: **Fill lands** in the lands group lists the nonbasic lands that make
your colors, most played first, and adds basics split by your colors' share of the mana symbols in the deck.

Every change is saved to the decklist file (`decks/<commander>.txt` unless you named one), with your theme words in a comment on the first
line. Every deck tool reads it (`analyze`, `composition`, `manabase`, `brackets`), and Moxfield and Archidekt import it.

## The engine check

**Test it in the engine** runs in the background on the deck so far: the role counts and the Bracket floor at any size; the mana base
report and a goldfish pace (eight games) once the deck has 90 cards, since they mean nothing for a deck far short of 100. It says how
many cards the engine couldn't play, as its numbers are a floor.

## On the web

<https://jeisenback.github.io/infernal-machine/> is the same page running the same Python, in your browser: Pyodide runs this engine
there, so search, suggestions, the playable marks and the engine check are the local version's, not a copy. The first visit downloads
the Python runtime (about 10 MB) and the card data (about 3 MB), and takes a few seconds to start; the browser keeps them after that.
The engine check runs on your device, so it is slower on a phone. Phones are best effort: the card data takes about 110 MB of memory
while it loads.

- **Your decks stay in that browser** (its local storage), saved after every change, listed under **Your decks** on the start page.
  Nothing is sent anywhere. Another browser or device has its own list; **Download** gives the deck as a `.txt` decklist to keep or
  load elsewhere. Clearing the browser's site data deletes them.
- After a reload the page reopens the deck you had open. Undo starts empty then: only the decklist is stored, not its history.
- Two tabs on the same deck each save over the other: the last change wins.
- If the browser can't save (its storage is full), the board says so and the change still shows; use **Download**.
- A saved deck that no longer opens (a card has left the Commander pool since) says why, and stays in the list.

The site is rebuilt by the `pages` workflow (`.github/workflows/pages.yml`) whenever the engine changes on `main`, so "playable"
follows the engine, and weekly for new cards. `tools/build_site.py` writes it: the page, the worker that runs Pyodide
(`infernal_machine/deckbuilder_worker.js`), the engine's Python source, and every card's roles and playability worked out in advance
(`cards.json`). The workflow deploys only if `tools/site_smoke.js` passes on the built site in Chromium. To try a build locally:

```
python tools/build_site.py --out site && python -m http.server -d site 8800     # then open http://localhost:8800/
```

The repository's Pages setting must be on once, with "GitHub Actions" as its source (Settings, Pages).

## In a container

The repository's `Dockerfile` runs the builder with nothing installed but Docker. `tools/deckbuilder-docker.sh` does all of the following in one step (its arguments go to the builder); by hand:

```
docker build -t infernal-deckbuilder .
mkdir -p deckbuilder-data
docker run --rm -p 8766:8766 --user "$(id -u):$(id -g)" -v "$PWD/deckbuilder-data:/data" infernal-deckbuilder
```

Then open `http://localhost:8766/`. The mounted folder (`deckbuilder-data`; make it first, or Docker on Linux creates it owned by root and the builder can't write there) keeps the card pool and your decks in
`decks/`, so the first run's download happens once and the decks stay on your machine after the container stops. `--user` makes the
files yours on Linux (Docker Desktop on macOS and Windows does that by itself, and the flag does no harm there). Anything after the
image name goes to the builder: a deck to open, as its path inside the folder (`infernal-deckbuilder "decks/Krenko, Mob Boss.txt"`),
or `--refresh` to download the card pool again. The `--host 0.0.0.0` the image passes is what lets your browser reach the page from
outside the container; run directly, the builder serves only your own machine.
