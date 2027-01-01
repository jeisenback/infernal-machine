"""The deck builder's local server: the page `deckbuilder.html` and the JSON endpoints it calls (docs/deck-builder.md).

Standard library only, as `web.py`. The logic is in `deckbuilder.py`; this module holds the session (the card index and the build) and
turns requests into calls: `answer`, which the local HTTP server and the site's browser worker both use.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import cast
from urllib.parse import parse_qs, urlparse

from .commander import can_be_commander
from .deckbuilder import (Build, Entry, basics_split, card_json, commanders, deck_state, default_path, engine_check, from_decklist,
                          index_from_rows, land_suggestions, save, search, suggest, to_decklist)

PAGE = Path(__file__).with_name("deckbuilder.html")


class Session:
    """The card index (loaded by `load`), the build, and the file it is saved to.

    Locally the index loads in a thread, so the page can show "loading", and the deck is saved to a file after every change. In the
    browser (`in_browser`, the site's Pyodide worker) there are no threads and no files: the index loads at once, the check runs inside
    its request, and each deck state carries the decklist text for the page to keep."""

    def __init__(self, load: Callable[[], dict[str, Entry]], path: Path | None = None, in_browser: bool = False):
        self.ready = threading.Event()
        self.index: dict[str, Entry] | None = None
        self.error: str | None = None
        self.build: Build | None = None
        self.path = path
        self.in_browser = in_browser
        self.lock = threading.Lock()
        self.check_running = False
        self.check_result: dict | None = None
        if in_browser:
            self._load(load)
        else:
            threading.Thread(target=self._load, args=(load,), daemon=True).start()

    def _load(self, load: Callable[[], dict[str, Entry]]) -> None:
        try:
            self.index = load()
        except Exception as err:  # shown on the page: a first run with no network, a broken cache file
            self.error = f"Couldn't load the cards: {err}"
        try:
            if self.index is not None and self.path is not None and self.path.exists():  # the file given on the command line
                self.build = from_decklist(self.path.read_text(encoding="utf-8"), self.index)
        except (OSError, ValueError) as err:
            self.error = f"Couldn't open {self.path}: {err}"
        finally:
            self.ready.set()

    def save(self) -> None:
        if self.in_browser:
            return
        build = cast(Build, self.build)
        if self.path is None:  # a deck opened from text: saved where a new deck would be, never over one
            target = default_path(build)
            if target.exists():
                raise _Refused(409, {"error": f"{target} already exists: open it, or move it away to keep this deck"})
            self.path = target
        save(build, self.path)

    def check(self) -> None:
        build, index = cast(Build, self.build), cast("dict[str, Entry]", self.index)
        with self.lock:
            snapshot = Build(build.commander, build.theme, list(build.cards))
        try:
            result = engine_check(snapshot, index)
        except Exception as err:  # the engine raising on some card: shown, the board goes on
            result = {"error": f"The engine check failed: {err}"}
        with self.lock:
            self.check_result, self.check_running = result, False


class _Refused(Exception):
    def __init__(self, status: int, body: dict):
        super().__init__(body)
        self.status, self.body = status, body


def answer(session: Session, method: str, path: str, query: dict[str, str], body: dict) -> tuple[int, object]:
    """A request to the builder, as (status, JSON body): the HTTP server's and the browser worker's one way in."""
    if path == "/status":
        return 200, {"ready": session.ready.is_set() and session.error is None, "error": session.error,
                     "path": str(session.path) if session.path else None, "started": session.build is not None}
    try:
        if not session.ready.is_set() or session.error:
            raise _Refused(503, {"ready": False})
        start_check = False
        with session.lock:
            if method == "GET":
                result = _get(session, path, query)
            else:
                result, start_check = _post(session, path, body)
        if start_check:
            if session.in_browser:
                session.check()  # no threads in the browser: the check runs in its request, the worker keeps the page responsive
            else:
                threading.Thread(target=session.check, daemon=True).start()
        if result is None:
            return 404, {"error": "Not found"}
        return 200, result
    except _Refused as refused:
        return refused.status, refused.body
    except Exception as err:  # always answer: a page left with no reply shows only "Failed to fetch"
        return 500, {"error": f"{type(err).__name__}: {err}"}


def answer_json(session: Session, request: str) -> str:
    """`answer` for the browser worker: the request and the reply as JSON text, {"method", "path", "query", "body"} and
    {"status", "body"}, so nothing but strings crosses between JavaScript and Python."""
    data = json.loads(request)
    status, reply = answer(session, data["method"], data["path"], data.get("query") or {}, data.get("body") or {})
    return json.dumps({"status": status, "body": reply})


def browser_session(cards_json: str) -> Session:
    """The browser's session, from the site's card data (`index_rows` as JSON)."""
    return Session(lambda: index_from_rows(json.loads(cards_json)), in_browser=True)


def _index(session: Session) -> dict[str, Entry]:
    return cast("dict[str, Entry]", session.index)


def _build(session: Session) -> Build:
    if session.build is None:
        raise _Refused(409, {"error": "Choose a commander first"})
    return session.build


def _entry(session: Session, name: object) -> Entry:
    entry = _index(session).get(str(name))
    if entry is None:
        raise _Refused(400, {"error": f"No Commander-legal card named {name!r}"})
    return entry


def _state(session: Session) -> dict:
    build = cast(Build, session.build)
    return {**deck_state(build, _index(session)), "decklist": to_decklist(build)}


def _get(session: Session, path: str, query: dict[str, str]) -> dict | list | None:
    index = _index(session)
    if path == "/commanders":
        words = [w.strip() for w in query.get("theme", "").split(",") if w.strip()]
        return [card_json(e, words) for e in commanders(index, query.get("colors", ""), words)]
    if path == "/check":
        return {"running": session.check_running, "result": session.check_result}
    if path not in ("/deck", "/search", "/suggest", "/lands"):
        return None
    build = _build(session)
    words = build.words()
    if path == "/deck":
        return _state(session)
    if path == "/search":
        try:
            mv = float(query["mv"]) if query.get("mv") else None
        except ValueError:
            raise _Refused(400, {"error": "mv must be a number"})
        found = search(build, index, query.get("q", ""), query.get("role") or None, query.get("fits") == "1", mv)
        return [card_json(e, words) for e in found]
    if path == "/suggest":
        return [{"card": card_json(index[s.name], words), "reason": s.reason} for s in suggest(build, index)]
    return [card_json(e, words) for e in land_suggestions(build, index)]


def _post(session: Session, path: str, body: dict) -> tuple[dict | list | None, bool]:
    """The answer, and whether to start the engine check (outside the lock, so the check can take its snapshot)."""
    index = _index(session)
    if path == "/start":
        theme = tuple(str(w).strip() for w in body.get("theme") or [] if str(w).strip())
        entry = _entry(session, body.get("commander"))
        if not can_be_commander(entry.card):
            raise _Refused(400, {"error": f"{entry.card.name} can't be a commander"})
        build = Build(entry, theme)
        if not session.in_browser:
            # a file named on the command line is this deck's; otherwise a new one, never over a deck already saved
            target = session.path if session.path is not None and session.build is None else default_path(build)
            if target.exists():
                raise _Refused(409, {"error": f"{target} already exists: open it, or move it away to start over"})
            save(build, target)
            session.path = target
        session.build, session.check_result = build, None
        return _state(session), False
    if path == "/open":
        try:
            if "text" in body:
                text, path_given = str(body["text"]), None
            elif session.in_browser:
                raise _Refused(400, {"error": "The browser opens decks from their text"})
            else:
                path_given = Path(str(body.get("path", "")))
                text = path_given.read_text(encoding="utf-8")
            build = from_decklist(text, index)
        except (OSError, ValueError) as err:
            raise _Refused(400, {"error": str(err)})
        session.build, session.path, session.check_result = build, path_given, None
        return _state(session), False
    if path == "/check":
        _build(session)
        if session.check_running:
            return {"running": True}, False
        session.check_running, session.check_result = True, None
        return {"running": True}, True
    if path not in ("/add", "/remove", "/undo", "/basics"):
        return None, False
    build = _build(session)
    before, removed, path_before = list(build.cards), list(build._removed), session.path
    try:
        _change(session, path, body, build, index)
        session.save()
    except BaseException:
        build.cards, build._removed, session.path = before, removed, path_before  # the board and the file stay the same
        raise
    return _state(session), False


def _change(session: Session, path: str, body: dict, build: Build, index: dict[str, Entry]) -> None:
    if path == "/add":
        try:
            build.add(_entry(session, body.get("name")))
        except ValueError as err:
            raise _Refused(400, {"error": str(err)})
    elif path == "/remove":
        try:
            build.remove(str(body.get("name")))
        except KeyError:
            raise _Refused(400, {"error": f"{body.get('name')!r} is not in the deck"})
    elif path == "/undo":
        build.undo()
    elif path == "/basics":
        try:
            count = int(body.get("count", 0))
        except (TypeError, ValueError):
            raise _Refused(400, {"error": "count must be a number"})
        count = min(count, 100 - build.size())  # a slip of the keyboard (100000) stops at a full deck
        for name, n in basics_split(build, index, count).items():
            for _ in range(n):
                build.add(_entry(session, name))


class _Handler(BaseHTTPRequestHandler):
    """HTTP for the local version: the page itself, and everything else through `answer`."""

    @property
    def session(self) -> Session:
        return cast(BuilderServer, self.server).session

    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/":
            self._reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/favicon.ico":
            self._reply(204, b"", "image/x-icon")
        else:
            self._json(*answer(self.session, "GET", url.path, {k: v[0] for k, v in parse_qs(url.query).items()}, {}))

    def do_POST(self) -> None:
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
        except ValueError:
            body = {}
        self._json(*answer(self.session, "POST", urlparse(self.path).path, {}, body if isinstance(body, dict) else {}))

    def _json(self, status: int, body: object) -> None:
        self._reply(status, json.dumps(body).encode("utf-8"), "application/json")

    def _reply(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


class BuilderServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, session: Session, host: str = "127.0.0.1", port: int = 8766):
        super().__init__((host, port), _Handler)
        self.session = session

    @property
    def url(self) -> str:
        host, port = self.server_address[:2]
        return f"http://{host}:{port}/"
