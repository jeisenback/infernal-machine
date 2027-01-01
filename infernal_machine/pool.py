"""The cards legal in a format, as Scryfall's JSON, fetched once and cached (the coverage tools and the deck builder read it)."""

from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.request

SEARCH = "legal:{format} game:paper -t:token -is:funny"  # Scryfall's search for the cards legal in a format


def fetch_pool(path: str, max_age_days: float = 7.0, pause: float = 0.11, format: str = "commander") -> list[dict]:
    """The paper cards legal in `format` as Scryfall's JSON, from `path` if it is fresh, else from the search API. Raises ValueError,
    saving nothing, when Scryfall ignored part of the search: it does that with a format name it doesn't know (`legal:nosuchformat`)
    and returns every paper card instead, which would read as that format's pool."""
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_days * 86400:
        with open(path) as f:
            return json.load(f)
    url = "https://api.scryfall.com/cards/search?" + urllib.parse.urlencode({"q": SEARCH.format(format=format), "unique": "cards"})
    cards: list[dict] = []
    while url:
        request = urllib.request.Request(url, headers={"User-Agent": "infernal-machine/0.1", "Accept": "application/json"})
        page: dict = {}
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=90) as response:
                    page = json.load(response)
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        if page.get("warnings"):
            raise ValueError(f"Scryfall did not search for the {format!r} format: {' '.join(page['warnings'])}")
        cards += page["data"]
        url = page.get("next_page")
        time.sleep(pause)  # Scryfall asks for at most ten requests a second
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(cards, f)
    return cards
