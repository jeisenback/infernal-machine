"""The deck builder's local server: the page `deckbuilder.html` and the JSON endpoints it calls (docs/deck-builder.md).

Standard library only, as `web.py`. The logic is in `deckbuilder.py`; this module holds the session (the card index, loaded in the
background, and the build) and turns requests into calls.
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
                          land_suggestions, save, search, suggest)

PAGE = Path(__file__).with_name("deckbuilder.html")


class Session:
    """The card index (loaded by `load` in a thread, so the page can show "loading"), the build, and the file it is saved to."""

    def __init__(self, load: Callable[[], dict[str, Entry]], path: Path | None = None):
        self.ready = threading.Event()
        self.index: dict[str, Entry] | None = None
        self.error: str | None = None
        self.build: Build | None = None
        self.path = path
        self.lock = threading.Lock()
        self.check_running = False
        self.check_result: dict | None = None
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
        build = cast(Build, self.build)
        if self.path is None:
            self.path = default_path(build)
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


class _Handler(BaseHTTPRequestHandler):
    @property
    def session(self) -> Session:
        return cast(BuilderServer, self.server).session

    def do_GET(self) -> None:
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            self._reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/favicon.ico":
            self._reply(204, b"", "image/x-icon")
        elif url.path == "/status":
            s = self.session
            self._json(200, {"ready": s.ready.is_set() and s.error is None, "error": s.error, "path": str(s.path) if s.path else None,
                             "started": s.build is not None})
        else:
            self._answer(lambda: self._get(url.path, query))

    def do_POST(self) -> None:
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
        except ValueError:
            body = {}
        self._answer(lambda: self._post(urlparse(self.path).path, body if isinstance(body, dict) else {}))

    def _answer(self, handle: Callable[[], dict | list | None]) -> None:
        try:
            if not self.session.ready.is_set() or self.session.error:
                raise _Refused(503, {"ready": False})
            with self.session.lock:
                result = handle()
            if result is None:
                self._reply(404, b"Not found", "text/plain")
            else:
                self._json(200, result)
        except _Refused as refused:
            self._json(refused.status, refused.body)
        except Exception as err:  # always answer: a page left with no reply shows only "Failed to fetch"
            self._json(500, {"error": f"{type(err).__name__}: {err}"})

    def _index(self) -> dict[str, Entry]:
        return cast("dict[str, Entry]", self.session.index)

    def _build(self) -> Build:
        if self.session.build is None:
            raise _Refused(409, {"error": "Choose a commander first"})
        return self.session.build

    def _entry(self, name: object) -> Entry:
        entry = self._index().get(str(name))
        if entry is None:
            raise _Refused(400, {"error": f"No Commander-legal card named {name!r}"})
        return entry

    def _get(self, path: str, query: dict[str, str]) -> dict | list | None:
        index = self._index()
        if path == "/commanders":
            words = [w.strip() for w in query.get("theme", "").split(",") if w.strip()]
            return [card_json(e, words) for e in commanders(index, query.get("colors", ""), words)]
        if path == "/check":
            return {"running": self.session.check_running, "result": self.session.check_result}
        if path not in ("/deck", "/search", "/suggest", "/lands"):
            return None
        build = self._build()
        words = build.words()
        if path == "/deck":
            return deck_state(build, index)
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

    def _post(self, path: str, body: dict) -> dict | list | None:
        session, index = self.session, self._index()
        if path == "/start":
            theme = tuple(str(w).strip() for w in body.get("theme") or [] if str(w).strip())
            entry = self._entry(body.get("commander"))
            if not can_be_commander(entry.card):
                raise _Refused(400, {"error": f"{entry.card.name} can't be a commander"})
            build = Build(entry, theme)
            # a file named on the command line is this deck's; otherwise a new one, never over a deck already saved
            target = session.path if session.path is not None and session.build is None else default_path(build)
            if target.exists():
                raise _Refused(409, {"error": f"{target} already exists: open it, or move it away to start over"})
            save(build, target)
            session.build, session.path, session.check_result = build, target, None
            return deck_state(build, index)
        if path == "/open":
            try:
                path_given = Path(str(body.get("path", "")))
                build = from_decklist(path_given.read_text(encoding="utf-8"), index)
            except (OSError, ValueError) as err:
                raise _Refused(400, {"error": str(err)})
            session.build, session.path, session.check_result = build, path_given, None
            return deck_state(build, index)
        if path == "/check":
            self._build()
            if not session.check_running:
                session.check_running, session.check_result = True, None
                threading.Thread(target=session.check, daemon=True).start()
            return {"running": True}
        if path not in ("/add", "/remove", "/undo", "/basics"):
            return None
        build = self._build()
        before, removed = list(build.cards), list(build._removed)
        try:
            self._change(path, body, build, index)
            session.save()
        except BaseException:
            build.cards, build._removed = before, removed  # the board and the file stay the same
            raise
        return deck_state(build, index)

    def _change(self, path: str, body: dict, build: Build, index: dict[str, Entry]) -> None:
        if path == "/add":
            try:
                build.add(self._entry(body.get("name")))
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
                    build.add(self._entry(name))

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
