# Deck builder on GitHub Pages Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The deck builder at a GitHub Pages URL, running the real Python builder and engine in the browser through Pyodide, with the
local server and Docker image unchanged in behavior.

**Architecture:**

- `deckbuilder_web.py` gains one transport-free entry point, `answer`. The HTTP handler calls it, and in the browser a Web Worker
  running Pyodide calls it.
- CI precomputes the card index as `cards.json`, and `tools/build_site.py` writes the static site.
- `.github/workflows/pages.yml` builds the site, smoke-tests it in Chromium and deploys it.

**Tech Stack:**

- Python 3.11+ standard library, with the engine unchanged.
- Pyodide `314.0.8` (Python 3.14) from `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/`.
- Plain JavaScript (no framework, no build step).
- Playwright (Node) for the smoke test.
- GitHub Actions Pages deploy.

**Spec:** `docs/superpowers/specs/2027-01-01-deck-builder-site-design.md`

## Global Constraints

- No Python dependencies; the engine stays standard-library only.
- Pyodide is pinned to `v314.0.8` in one place (the worker) and loaded from `cdn.jsdelivr.net`.
- The page builds DOM with `createElement` (`el(...)`), never `innerHTML`.
- One HTML file (`infernal_machine/deckbuilder.html`) serves both versions. The only difference is the line
  `const IN_BROWSER = false;`, which the site build turns into `true`.
- No builder logic in JavaScript: roles, fits, search, suggestions, limits and the check stay in `deckbuilder.py`.
- The tests never touch the network or Pyodide.
- Shared fixtures come from `tests/helpers.py` only. Each test module lists its guards in `MUTATIONS`, checked with
  `python tools/mutate.py tests.test_x`.
- No emojis anywhere.
- Commits end with the session's two attribution lines. Work on branch `ccr-bb49b78f-g2j00s`.
- Local behavior that must not change: files saved atomically; `/start` refuses with 409 over an existing file; changes roll back
  if a save fails; 503 while loading; 409 with no build; 400 for a refused change; 404 for an unknown path; 500 with the error
  otherwise.

## Review Focus

1. **Too many decks for browser storage** (`localStorage` full): the change still applies on the board, and the page says the
   browser copy wasn't saved and offers Download. It never fails silently.
2. **A saved browser deck that no longer loads** (a card left the pool after a rebuild): opening it shows the error and keeps the
   stored deck. It is never deleted automatically.
3. **Typing fast in search**: only the newest search's answer is drawn.
4. **The engine raising during the check in the browser**: the check shows the error, and the board keeps working.
5. **Two tabs on the same deck**: the last save wins. This is accepted, not handled, and noted in `docs/deck-builder.md`.

---

### Task 1: Prove the engine runs in Pyodide (throwaway)

This task commits nothing; it checks the design's one unproven assumption before anything is built on it.

**Files:**
- Create (scratchpad, not the repo): `spike/run.js`, `spike/package.json`

- [ ] **Step 1: Install Pyodide for Node in the scratchpad.**
  Run: `npm install pyodide@314.0.8` in a new scratchpad directory.
  Expected: installs with no error.

- [ ] **Step 2: Write `run.js`.**
  It should:
  1. load Pyodide;
  2. write every `infernal_machine/**/*.py` file into Pyodide's file system under `/engine/infernal_machine/`, and add
     `/engine` to `sys.path`;
  3. build a 200-card index with `build_index` from `.cache/commander_pool.json` (the first 200 legal rows plus Krenko, Mob Boss
     and 99 Mountains' worth of basics);
  4. start a Krenko `Build`, add cards up to 90, and call `engine_check`.
  It prints the result's `bracket` and `pace` keys.

- [ ] **Step 3: Run it.**
  Run: `node run.js`
  Expected: it prints a Bracket floor (an int) and a pace (an int or `None`), with no exception.
  - If it raises because a thread or process is started, the design's constraint list is wrong. Stop and record a ruling
    before Task 2.

---

### Task 2: Card data file round trip

**Files:**
- Modify: `infernal_machine/deckbuilder.py`
- Test: `tests/test_deckbuilder.py`

**Interfaces:**
- Produces:
  - `index_rows(index: dict[str, Entry]) -> dict` returns `{"format": CARD_FORMAT, "cards": [{"card": Card.to_dict(), "rank":
    int | None, "roles": [str, ...] (sorted), "playable": bool}, ...]}`.
  - `index_from_rows(data: dict) -> dict[str, Entry]` is its inverse. It raises `ValueError("The card data is in format X; this
    engine reads format Y. Rebuild the site.")` when `data.get("format") != CARD_FORMAT`.

- [ ] **Step 1: Write the failing tests.**
  - `test_card_data_round_trips`: for `build_index(deckbuilder_pool())`, the result of `index_from_rows(json.loads(json.dumps(
    index_rows(index))))` has the same names, and for each name the same `card`, `rank`, `roles` and `playable`.
  - `test_card_data_in_another_format_is_refused`: `index_from_rows({"format": CARD_FORMAT - 1, "cards": []})` raises
    `ValueError` whose message contains "Rebuild the site".

- [ ] **Step 2: Run them and watch them fail.**
  Run: `python -m unittest tests.test_deckbuilder -k card_data`
  Expected: ImportError or AttributeError on `index_rows`.

- [ ] **Step 3: Implement `index_rows` and `index_from_rows` in `deckbuilder.py`.**

- [ ] **Step 4: Run them and watch them pass, then add guards.**
  Run: `python -m unittest tests.test_deckbuilder`
  Expected: OK.
  Add a guard to `MUTATIONS` for the format check, then run `python tools/mutate.py tests.test_deckbuilder`.
  Expected: every guard caught.

- [ ] **Step 5: Commit.**
  Message: "Deck builder: card data file for the site".

---

### Task 3: One transport-free entry point, and the browser session

**Files:**
- Modify: `infernal_machine/deckbuilder_web.py`
- Test: `tests/test_deckbuilder_web.py`

**Interfaces:**
- Consumes: `index_from_rows` (Task 2).
- Produces:
  - `answer(session: Session, method: str, path: str, query: dict[str, str], body: dict) -> tuple[int, object]`:
    - takes over the routing now in `_Handler._get`/`_post`/`_change` and `/status`, with the same status codes;
    - an unknown path gives `(404, {"error": "Not found"})`.
  - `_Handler` keeps only `/`, `/favicon.ico`, reading the request, and writing `answer`'s result as JSON. The 404 body
    becomes JSON; the page never reads it.
  - `Session(load, path=None, in_browser=False)`. With `in_browser=True`:
    - `load` runs inline (no thread);
    - `/check` runs inline inside the POST, and returns `{"running": True}` as now; the next `GET /check` has the result;
    - nothing is saved to a file;
    - every reply that carries a deck state (`/start`, `/open`, `/add`, `/remove`, `/undo`, `/basics`, `/deck`) also has
      `"decklist": to_decklist(build)`.
  - `/open` accepts `{"text": str}` in both versions. The session path becomes `None`.
  - Locally, the first save of a deck with no path goes to `default_path(build)`. If that file exists, the change is refused
    with 409 ("... already exists ...") and rolled back, as `/start` does.
  - `answer_json(session: Session, request: str) -> str` is for the worker. Its `request` is
    `{"method", "path", "query", "body"}` as JSON, and it returns `{"status": int, "body": ...}` as JSON.
  - `browser_session(cards_json: str) -> Session` is `Session(lambda: index_from_rows(json.loads(cards_json)),
    in_browser=True)`.

- [ ] **Step 1: Write the failing tests.** Call `answer` directly, with a `deckbuilder_pool()` index.
  - `test_browser_session_saves_no_file`: in a temp cwd, `/start` then `/add` on an `in_browser=True` session leaves no
    `decks/` directory. Each reply has `"decklist"` starting with `// theme:` or `Commander`.
  - `test_open_from_text`: `/open` with the text of a Krenko decklist gives 200, the right size, and session path `None`.
  - `test_open_from_text_with_an_unknown_card_is_refused`: 400, and the session's build is unchanged (Review Focus 2).
  - `test_local_text_deck_never_overwrites_a_file`: locally, `/open` text, with `decks/Krenko, Mob Boss.txt` already present;
    `/add` gives 409, the build is unchanged, and the file is unchanged.
  - `test_browser_check_runs_inline`: POST `/check` then GET `/check` gives `running` False and a result with `bracket`.
  - `test_browser_check_error_keeps_the_board`: with `engine_check` patched to raise, GET `/check` has `result.error`, and
    `/deck` still gives 200 (Review Focus 4).
  - `test_unknown_path_is_404`, and `test_answer_json_round_trips` (a `/status` request as JSON text).
  - The existing HTTP tests stay as they are and must still pass.

- [ ] **Step 2: Run them and watch them fail.**
  Run: `python -m unittest tests.test_deckbuilder_web`
  Expected: the new tests fail (no `answer`, no `in_browser`); the old ones pass.

- [ ] **Step 3: Implement.**
  - Move the routing into `answer`, raising and catching `_Refused` inside it.
  - Keep `session.lock` around each call.

- [ ] **Step 4: Run, then add guards.**
  Run: `python -m unittest tests.test_deckbuilder_web tests.test_deckbuilder`
  Expected: OK.
  Add `MUTATIONS` for:
  - no save in the browser;
  - decklist in replies;
  - the 409 on a text deck's first save;
  - the inline check.
  Run `python tools/mutate.py tests.test_deckbuilder_web`.
  Expected: all caught.

- [ ] **Step 5: Type check, then commit.**
  Run: `python -m pyright infernal_machine/deckbuilder_web.py`
  Expected: 0 errors.
  Message: "Deck builder: one transport-free entry point; a browser session".

---

### Task 4: The page: one transport, start page, busy lock, download

**Files:**
- Modify: `infernal_machine/deckbuilder.html`
- Create: `infernal_machine/deckbuilder_worker.js`

**Interfaces:**
- Consumes: `answer_json` and `browser_session` (Task 3); the `/open` text body; `"decklist"` in replies.
- Produces:
  - The worker protocol:
    - the page posts `{id, method, path, query, body}`;
    - the worker replies `{id, status, body}`;
    - while loading, the worker posts `{stage: "Downloading Python" | "Loading the engine" | "Downloading cards" | "Reading
      cards"}`, then `{ready: true}` or `{fatal: message}`.
  - The worker takes `engine.zip` and `cards.json` from its own directory, and unpacks the zip with
    `pyodide.unpackArchive(buffer, "zip")`.
  - Local page behavior is unchanged except for the file picker, the busy lock, Download and back-to-start.

The page work, step by step:

- [ ] **Step 1: `api` and the busy lock.**
  - `api(method, path, body)` checks `IN_BROWSER`:
    - if true, it sends the request to the worker and resolves with the body, or throws `body.error` for a status of 400 or
      more;
    - otherwise it uses `fetch`, as now.
  - A counter of calls in flight disables every `button` in `#start` and `#board` while it is above zero.
  - Each search carries a sequence number, and an answer older than the newest search is dropped (Review Focus 3).

- [ ] **Step 2: Loading.**
  - In the browser, the loading screen shows each `stage` message.
  - A `fatal` message shows its text and a Reload button.
  - Locally, `/status` polling is unchanged.

- [ ] **Step 3: Start page.**
  - Add "Load a decklist", in both versions: a file input that reads the file as text and calls `/open` with `{text}`.
  - Add "Your decks", browser only:
    - it lists the `localStorage` keys `deck:<commander>`, each holding `{text, size, changed}`;
    - each deck has Open (`/open` with its text) and Delete (asks with `confirm`);
    - an open that fails shows the error and keeps the entry.
  - "Open by path" is shown only when `!IN_BROWSER`.
  - In the browser, `/start` or a loaded file whose commander already has a `deck:` entry asks with `confirm` before going on.

- [ ] **Step 4: Saving, reload, download, back.**
  - In the browser, after every reply that has `decklist`, the page writes `deck:<commander>` and `last:` (the commander's name).
    A failed write (quota) shows "This browser couldn't save the deck; use Download" on the board and keeps the board state
    (Review Focus 1).
  - On load, if `last:` names a stored deck, the page opens it.
  - Add a Download button: it saves the current decklist text as `<commander>.txt` through a Blob link. Locally, it uses
    `GET /deck`'s decklist, so add `"decklist"` to `/deck` in both versions; that is a Task 3 follow-up in the same file, with
    its own test, `test_deck_state_has_the_decklist`.
  - Add a "Start page" button on the board that shows `#start`.

- [ ] **Step 5: Hand check, locally.**
  Run `python -m infernal_machine.deckbuilder --no-browser --port 8799` and drive it with Playwright from the scratchpad:
  - start Krenko, add a card, load a decklist file, download, use the start page button;
  - press "+" twice quickly: only one card is added.
  Expected: no page errors; the size goes up by one per intended add.

- [ ] **Step 6: Commit.**
  Message: "Deck builder page: one transport for server and browser; start page, busy lock, download".

---

### Task 5: The site build

**Files:**
- Create: `tools/build_site.py`
- Test: `tests/test_build_site.py`

**Interfaces:**
- Consumes: `build_index`, `index_rows` (Task 2); the page and worker (Task 4).
- Produces:
  - `build_site(raw: list[dict], out: Path, workers: int = 1) -> None` writes:
    - `out/index.html` (the page, with `const IN_BROWSER = false;` turned into `true`; it raises if the line doesn't occur
      exactly once);
    - `out/deckbuilder_worker.js`;
    - `out/engine.zip` (every `infernal_machine/**/*.py`, stored under `infernal_machine/`, nothing else);
    - `out/cards.json` (`index_rows`, compact).
  - The command line: `python tools/build_site.py --pool .cache/commander_pool.json --out site`.

- [ ] **Step 1: Write the failing tests** (with `deckbuilder_pool()` and a temp dir).
  - `test_site_has_its_files`: the four files exist.
  - `test_site_page_runs_in_the_browser`: `index.html` contains `const IN_BROWSER = true;` and not `= false;`.
  - `test_engine_zip_holds_only_the_engine_source`: every member ends in `.py` and starts with `infernal_machine/`; there is
    no `__pycache__`; `infernal_machine/deckbuilder.py` is there.
  - `test_card_data_reads_back`: `index_from_rows(json.load(cards.json))` has the pool's card names.

- [ ] **Step 2: Run them and watch them fail.**
  Run: `python -m unittest tests.test_build_site`
  Expected: ImportError.

- [ ] **Step 3: Implement `tools/build_site.py`.**

- [ ] **Step 4: Run, then add guards.**
  Run: `python -m unittest tests.test_build_site`
  Expected: OK.
  Add `MUTATIONS` for the marker swap and the `.py` filter, and run `python tools/mutate.py tests.test_build_site`.
  Expected: all caught.

- [ ] **Step 5: Build the real site and check it by hand.**
  1. Run `python tools/build_site.py --pool .cache/commander_pool.json --out <scratchpad>/site`.
  2. Serve it with `python -m http.server -d <scratchpad>/site 8800`.
  3. Drive it in Chromium: it loads with its stages; start Krenko; add a suggestion; Check with 90 or more cards gives a mana
     base and a pace; reload reopens the deck; Download works.
  4. Repeat once at a phone size (the `iPhone 13` device).
  Expected: no page errors. Record the load time in the ledger.

- [ ] **Step 6: Commit.**
  Message: "tools/build_site.py: the deck builder as a static site".

---

### Task 6: The smoke test and the Pages workflow

**Files:**
- Create: `tools/site_smoke.js`
- Create: `.github/workflows/pages.yml`

**Interfaces:**
- Consumes: `tools/build_site.py` (Task 5).
- Produces:
  - `node tools/site_smoke.js URL` exits 0 only if, in Chromium:
    - the page reaches the start page within 120 s;
    - Krenko, Mob Boss starts a deck;
    - the first suggestion's "+" raises the size by one;
    - Check shows "Bracket floor";
    - a reload lands on the board with the same size.
  - It prints each step, and it fails on any `pageerror`.

- [ ] **Step 1: Write `tools/site_smoke.js`** (it uses `require('playwright')`).

- [ ] **Step 2: Run it against the Task 5 site.**
  Run: `node tools/site_smoke.js http://localhost:8800/`
  Expected: exit 0, printing each step.
  Then break the page on purpose (rename `cards.json`) and run it again.
  Expected: exit 1.

- [ ] **Step 3: Write `.github/workflows/pages.yml`.**
  - **Triggers:**
    - `push` to `main` with paths `infernal_machine/**`, `tools/build_site.py`, `tools/site_smoke.js` and
      `.github/workflows/pages.yml`;
    - `schedule` `"13 7 * * 2"`;
    - `workflow_dispatch`.
  - **Permissions:** `contents: read`, `pages: write`, `id-token: write`.
  - **Concurrency:** group `pages`, with `cancel-in-progress: false`.
  - **The `build` job:**
    1. checkout, then setup-python 3.13;
    2. cache `.cache/commander_pool.json` with the key `pools-<ISO week>`, as `coverage-audit.yml` does;
    3. `python tools/build_site.py --pool .cache/commander_pool.json --out site --workers 4`;
    4. setup-node, then `npm install --no-save playwright` and `npx playwright install --with-deps chromium`;
    5. start `python -m http.server -d site 8800 &`;
    6. `node tools/site_smoke.js http://localhost:8800/`;
    7. `actions/upload-pages-artifact` with path `site`.
  - **The `deploy` job:** `needs: build`, environment `github-pages`, `actions/deploy-pages`.

- [ ] **Step 4: Check the workflow's syntax.**
  Run: `python -c "import yaml" 2>/dev/null || pip install pyyaml -q; python -c "import yaml; yaml.safe_load(open('.github/workflows/pages.yml'))"`
  Expected: no error. This only checks the YAML; the first real run happens after merge.

- [ ] **Step 5: Commit.**
  Message: "Pages workflow: build, smoke-test and deploy the deck builder site".

---

### Task 7: Docs and the branch checks

**Files:**
- Modify: `docs/deck-builder.md` (a section "On the web": the URL `https://jeisenback.github.io/infernal-machine/`; decks
  stay in that browser; Download; undo doesn't survive a reload; two tabs on one deck, the last save wins; the one-time Pages
  setting)
- Modify: `README.md` (the docs table row mentions the web version)

- [ ] **Step 1: Write the docs.**

- [ ] **Step 2: Run the full checks.**
  Run: `python tools/run_tests.py`, `python -m pyright`, `python tools/mutate.py` on each touched test module, and
  `python tools/branch_report.py`.
  Expected:
  - the tests OK;
  - pyright 0 errors;
  - every guard caught;
  - `branch_report` exit 0, replay identical, no audit line changed.

- [ ] **Step 3: Commit.**
  Message: "Deck builder docs: the web version".
