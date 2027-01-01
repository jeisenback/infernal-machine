"""The site build (tools/build_site.py): the deck builder as static files for GitHub Pages."""

import importlib.util
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from infernal_machine.deckbuilder import index_from_rows
from tests.helpers import deckbuilder_pool

_spec = importlib.util.spec_from_file_location("build_site", os.path.join(os.path.dirname(__file__), "..", "tools", "build_site.py"))
site = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(site)

B = "tools/build_site.py"

MUTATIONS = [
    (B, '    page = page.replace(MARKER, MARKER.replace("false", "true"))', "    pass", "the page runs in the browser"),
    (B, '        if path.suffix == ".py" and "__pycache__" not in path.parts', "        if True", "only the engine's Python"),
]


class BuildSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.out = Path(cls.directory.name) / "site"
        site.build_site(deckbuilder_pool(), cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_site_has_its_files(self):
        for name in ("index.html", "deckbuilder_worker.js", "engine.zip", "cards.json"):
            self.assertTrue((self.out / name).is_file(), name)

    def test_site_page_runs_in_the_browser(self):
        page = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn("const IN_BROWSER = true;", page)
        self.assertNotIn("const IN_BROWSER = false;", page)

    def test_engine_zip_holds_only_the_engine_source(self):
        with zipfile.ZipFile(self.out / "engine.zip") as z:
            names = z.namelist()
        self.assertIn("infernal_machine/deckbuilder.py", names)
        self.assertIn("infernal_machine/effects/outcomes.py", names)  # subpackages too
        for name in names:
            self.assertTrue(name.startswith("infernal_machine/") and name.endswith(".py"), name)
            self.assertNotIn("__pycache__", name)

    def test_card_data_reads_back(self):
        index = index_from_rows(json.loads((self.out / "cards.json").read_text(encoding="utf-8")))
        self.assertIn("Krenko, Mob Boss", index)
        self.assertIn("Sol Ring", index)

    def test_a_page_without_the_marker_is_refused(self):
        with self.assertRaisesRegex(ValueError, "IN_BROWSER"):
            site.browser_page("<html>no marker</html>")


if __name__ == "__main__":
    unittest.main()
