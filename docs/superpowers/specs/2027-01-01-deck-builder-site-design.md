# Deck builder on GitHub Pages: design

## Intent

The deck builder (`docs/deck-builder.md`) runs today as a local server: `python -m infernal_machine.deckbuilder` or the Docker
image. The user wants a URL they can open with a start page, with nothing to install, hosted on GitHub Pages. The repository is
public, so Pages is free.

Pages serves fixed files only, so the Python behind the page has to run somewhere else. The user chose approach B (below): the
page runs the real Python builder and engine in the browser through Pyodide. The reason, from the conversation, is that the
engine is the reason this builder exists. "M of N playable" and the engine check must come from the same code that plays the
games, not from a copy in JavaScript.

This is the first of two pieces. The second, a richer board (card pictures and rules text on hover, a mana curve and color
counts, minus and plus on basics), comes after and is not part of this design.

## Goals

- A public URL on GitHub Pages opens to a start page with three choices:
  - pick a commander (colors, theme words, search), as today;
  - reopen a deck saved in this browser;
  - load a decklist `.txt` file.
- The board behaves as it does locally today: suggestions, search, fill lands, basics, undo, the 100-card limit, the playable
  count and marks, and the engine check (composition and Bracket floor at any size; mana base and goldfish pace at 90 cards).
- Decks are kept in the browser, saved after every change. A download button gives the same `.txt` decklist the local version
  writes.
- The card data behind the site follows the engine and Scryfall:
  - rebuilt on each merge to `main` that touches the engine, so "playable" matches the engine as merged;
  - rebuilt weekly, for new cards;
  - rebuilt on demand.
- Two sturdiness fixes, in both versions:
  - a loading screen that says what it is doing (downloading Python, downloading cards, reading cards);
  - buttons that lock while a request is being answered, so a double click cannot act twice.
- The local command and the Docker image keep working, serving the same page and running the same Python.

## Non-goals

- Accounts, syncing decks between devices, or sharing a deck by link.
- The richer board (piece 2).
- Working offline after the first visit (a service worker). The browser's ordinary cache is enough.
- Support for browsers without WebAssembly.
- A guarantee on phones. Phones are best effort (the user's answer): the card data ships as designed, with no slimmer format or memory budget. The hand check includes a phone-sized screen in Chromium.

## Anti-goals (failure even if it works)

- The builder's logic written a second time in JavaScript. Search, suggestions, roles, fits, the limits and the check stay in
  `deckbuilder.py`.
- The hosted page and the local page drifting apart. They are one HTML file; only the way it reaches the builder differs.
- A deploy that publishes a broken page. The deploy runs a browser smoke test first and stops if it fails.
- The page freezing while the engine check runs.

## Constraints

- The engine has no dependencies and needs Python 3.11 or later. The Pyodide release chosen must ship Python 3.11 or later.
  Pyodide is pinned to one version and loaded from `cdn.jsdelivr.net`, the distribution Pyodide documents.
- Measured on the current pool:
  - 32,653 Commander-legal cards;
  - card data as JSON (card, rank, roles, playable): 24 MB, 3 MB gzipped (Pages serves it compressed);
  - reading it back into the index: about 1 s in CPython, 62 MB held, 113 MB peak.
  - Expect several seconds and similar memory in Pyodide.
- Roles and playability for the whole pool take about 45 CPU-seconds, so the browser never computes them: CI does, and ships the
  results.
- The only parts of the builder a browser cannot run:
  - the process pool in `build_index`;
  - the threads and the HTTP server in `deckbuilder_web.py`.
  - Nothing else in `deckbuilder.py` or the engine uses processes, threads, sockets or files, except `save`/`default_path`,
    which the browser version doesn't call.
- The tests forbid the network, so nothing in `tests/` loads Pyodide. The browser test lives in the Pages workflow.
- Turning Pages on is a repository setting: Settings, Pages, source "GitHub Actions". The user does it once; it can't be done from
  the session.
- No card images in this piece, so the site only requests Scryfall's data at build time (in CI), never from visitors' browsers.

## Approaches

- **A. Static site, logic rewritten in JavaScript.** CI ships the card data; the page does everything in JavaScript.
  - Fast to load, but the logic exists twice.
  - The engine check at 90 cards is lost, since it needs the engine.
  - Rejected: it is the drift the user wants to avoid.
- **B. Static site running the Python builder in the browser with Pyodide (chosen).** CI ships the card data and the engine's
  source; the page runs them.
  - One copy of the logic; the check works.
  - Cost: about 10 MB of Python runtime on the first visit (then cached) and a few seconds to start. The goldfish check runs on
    the visitor's device, so it is slower on a phone.
- **C. Host the current server on a cloud service.**
  - Works unchanged, but it is one shared server with decks as files on it, needing a host account, money or a sleeping free
    tier.
  - Rejected: not a fit for a public URL.

## How it works

### One way in to the builder

The request handling in `deckbuilder_web.py` is split from HTTP:

- A transport-free function takes `(session, method, path, query, body)` and returns `(status, body)`, with the rules it has
  today:
  - 503 while loading;
  - 409 with no build;
  - 400 for a refused change;
  - 404 for an unknown path;
  - 500 with the error for anything else;
  - changes roll back if saving fails.
- The HTTP handler calls it.
- In the browser, a Web Worker calls it through Pyodide.
- The page's `api(method, path, body)` is the only place that knows which transport it uses.

Saving differs by version:

- **Local:** as today, a file, atomic, with a 409 if `/start` would overwrite one.
- **Browser:**
  - The session has no path, and the worker sends the decklist text back with each change.
  - The page stores it in `localStorage`, one entry per deck, keyed by commander name.
  - Because starting a deck for a commander that already has one would overwrite it, the start page asks first.
- `/open` takes either a `path` (local only) or the decklist `text` (both versions), so loading a `.txt` file and reopening a
  browser deck go through `from_decklist` as files do.

### The engine check without freezing

The worker runs Pyodide, so the page never blocks. The worker answers one call at a time:

- While the check runs, other calls wait for it. The page shows "Checking..." with its buttons locked.
- The check's result is read with the same `POST /check` and `GET /check` the page uses now.
- Locally the check still runs in a thread.

### The card data and the site

A build step (a `tools/` script, run by CI) writes the site into a directory:

- `index.html`: the same `deckbuilder.html`, with one marker setting the browser version.
- `cards.json`: the card data, one row per card: `Card.to_dict()`, rank, roles, playable. It is read back with a function in
  `deckbuilder.py` that is the inverse of writing it, and the round trip is tested.
- The engine's Python source (`infernal_machine/*.py` and its subpackages, nothing else).
- The worker script.
- Everything else (the Pyodide runtime) comes from the pinned CDN URL.

Reading the card data uses `Card.from_dict`, the format of `.cache/cards.json`. Its `CARD_FORMAT` goes into the file, and a page
loaded with an older file fails with a clear message.

### The Pages workflow

`.github/workflows/pages.yml`:

- **Runs on:**
  - pushes to `main` that touch `infernal_machine/**`, the build script or the workflow;
  - weekly;
  - `workflow_dispatch`.
- **Steps:**
  1. Fetch the Commander pool with `fetch_pool`, using the same weekly cache key as `coverage-audit.yml`.
  2. Build the site.
  3. Serve the site locally and run a Playwright smoke test in Chromium:
     - the page loads;
     - a commander starts a deck;
     - a suggestion adds a card, and the count moves;
     - the engine check returns a Bracket floor;
     - a reload finds the deck saved in the browser.
  4. Upload and deploy with `actions/upload-pages-artifact` and `actions/deploy-pages`.
  - A failed smoke test stops the deploy, so the last good site stays up.
- **Permissions:** `pages: write`, `id-token: write`, `contents: read`.

### The start page

The start page offers:

- **Pick a commander:** color buttons, theme words, Find commanders, as today.
- **Your decks:** the decks saved in this browser, each with its commander, size and when it was last changed. Each can be
  opened or deleted; delete asks first.
- **Load a decklist:** a file picker for a `.txt` decklist, through `/open` with its text.
- **Open by path:** locally only, as today.

Which sections appear where (my call):

- "Your decks" is browser-only; locally the decks are files under `decks/` and the section is hidden.
- "Load a decklist" shows in both. Locally a deck loaded from text has no path until its first save, which goes to `decks/<commander>.txt`.
  That save follows `/start`'s rule: it is refused with a 409 if the file already exists, never overwrites.
- In the browser, loading a decklist whose commander already has a saved deck asks before replacing it, as starting a deck does.

After a reload (my call): in the browser, the page reopens the deck that was open, as the local version does through its session.
The page records which deck was open last. Undo history is not stored (only the decklist text is), so undo starts empty after a
reload; `docs/deck-builder.md` says so.

The board gains a Download button (the `.txt`) and a way back to the start page.

### Loading and busy states

- **Loading:**
  - Locally, the loading screen polls `/status` as today.
  - In the browser, the worker reports each stage (Python runtime, engine, card data, reading cards), and the page shows the
    current one.
  - Any failure shows its message and a Reload button.
- **Busy:** while any call is being answered, the board's and start page's buttons are disabled and re-enabled when it returns.
  A typed search still runs after its pause; only the latest search's answer is drawn.

## Left to the builder

- The Pyodide version (newest stable that ships Python 3.11 or later), and how the engine source is shipped (a zip unpacked into
  Pyodide's file system, or files fetched one by one).
- The storage key scheme, and how a `localStorage` quota error is shown.
- The names of the build script, the worker file and the transport-free function.
- The page's layout for the new start-page sections, in the style of the current page.
- Whether the Playwright smoke script lives in `tools/` or the workflow.

## Verification

- **Python tests:**
  - the transport-free function (through the existing web tests, which keep going through HTTP, plus direct calls for the
    browser-only behavior: `/open` with text, decklist text in change replies, no saving when there is no path);
  - the card data round trip, and the format-mismatch refusal;
  - the build script's output (the files present, the marker set, no cache or test files in it).
  - Guards listed in `MUTATIONS`, as for the builder now.
- **In the browser:** the smoke test above, in the workflow, against the built site. Also run by hand in this session with the
  sandbox's Chromium before the pull request.
- **Local version:** the existing web tests, plus a hand check that the local page still works unchanged.
