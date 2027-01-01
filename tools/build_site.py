"""The deck builder as a static site, for GitHub Pages (docs/deck-builder.md, "On the web").

    python tools/build_site.py --pool .cache/commander_pool.json --out site [--workers 4]

The site runs the builder's own Python in the visitor's browser with Pyodide, so it needs the engine's source and the card index.
Working out every card's roles and whether the engine can play it takes tens of CPU-seconds, so it is done here, once, and shipped
as `cards.json`; the browser only reads it. The files written:

- `index.html`: the builder's page, set to talk to the worker instead of a server;
- `deckbuilder_worker.js`: the Web Worker that runs Pyodide and `deckbuilder_web.answer`;
- `engine.zip`: the `infernal_machine` package's Python source, nothing else;
- `cards.json`: the card index (`deckbuilder.index_rows`).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from infernal_machine.deckbuilder import build_index, index_rows  # noqa: E402

PACKAGE = ROOT / "infernal_machine"
MARKER = "const IN_BROWSER = false;"


def browser_page(page: str) -> str:
    """The page, set to run the builder in the browser. Refuses a page whose marker is missing or doubled, rather than publish a
    site that would look for a server."""
    if page.count(MARKER) != 1:
        raise ValueError(f"The page should have the line {MARKER!r} exactly once")
    page = page.replace(MARKER, MARKER.replace("false", "true"))
    return page


def engine_zip(out: Path) -> None:
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(PACKAGE.rglob("*")):
            if path.suffix == ".py" and "__pycache__" not in path.parts:
                z.write(path, path.relative_to(ROOT).as_posix())


def build_site(raw: list[dict], out: Path, workers: int = 1) -> None:
    """The site for Scryfall JSON `raw` (the Commander pool), written to `out`."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(browser_page((PACKAGE / "deckbuilder.html").read_text(encoding="utf-8")), encoding="utf-8")
    shutil.copyfile(PACKAGE / "deckbuilder_worker.js", out / "deckbuilder_worker.js")
    engine_zip(out / "engine.zip")
    with open(out / "cards.json", "w", encoding="utf-8") as f:
        json.dump(index_rows(build_index(raw, workers)), f, separators=(",", ":"))


def main(argv: list[str] | None = None) -> int:
    from infernal_machine.pool import fetch_pool

    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--pool", default=".cache/commander_pool.json", help="the Commander card pool (fetched if missing or a week old)")
    parser.add_argument("--out", default="site", help="the directory to write the site to")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="processes that read the cards")
    args = parser.parse_args(argv)
    build_site(fetch_pool(args.pool), Path(args.out), args.workers)
    print(f"The site is in {args.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
