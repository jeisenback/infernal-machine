"""The deck builder's server (infernal_machine/deckbuilder_web.py): the JSON endpoints the page calls."""

import http.client
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from infernal_machine.deckbuilder import Build, build_index, index_rows, main, to_decklist
from infernal_machine.deckbuilder_web import BuilderServer, Session, answer, answer_json, browser_session
from tests.helpers import deckbuilder_pool

INDEX = build_index(deckbuilder_pool())
W = "infernal_machine/deckbuilder_web.py"

MUTATIONS = [
    (W, "        if session.check_running:\n            return {\"running\": True}, False", "        if False:\n            pass",
     "one check at a time"),
    (W, "            if self.index is not None and self.path is not None and self.path.exists():", "            if False:",
     "open the file given at the start"),
    (W, "        if not session.ready.is_set() or session.error:", "        if not session.ready.is_set():", "a failed load answers 503"),
    (W, "            if target.exists():\n                raise _Refused(409, {\"error\": f\"{target} already exists: open it, or move it away to start over\"})",
     "            if False:\n                pass", "never over a saved deck"),
    (W, "        if not can_be_commander(entry.card):", "        if False:", "only a commander leads"),
    (W, "        build.cards, build._removed, session.path = before, removed, path_before", "        pass", "a failed save changes nothing"),
    (W, "        count = min(count, 100 - build.size())", "        pass", "basics stop at 100"),
    (W, "        if self.in_browser:\n            return", "        if False:\n            return", "no files in the browser"),
    (W, '    return {**deck_state(build, _index(session)), "decklist": to_decklist(build)}', "    return deck_state(build, _index(session))",
     "the decklist in each deck state"),
    (W, "            if target.exists():\n                raise _Refused(409, {\"error\": f\"{target} already exists: open it, or move it away to keep this deck\"})",
     "            if False:\n                pass", "a text deck never over a saved deck"),
    (W, "            if session.in_browser:\n                session.check()", "            if False:\n                session.check()",
     "the check runs inline in the browser"),
    (W, "        if not session.in_browser:\n            # a file named", "        if True:\n            # a file named", "no start file in the browser"),
]


class ServerTests(unittest.TestCase):
    def setUp(self):  # a deck started with no file named is saved under decks/ here, never in the checkout (as under a mutation)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        here = os.getcwd()
        os.chdir(directory.name)
        self.addCleanup(os.chdir, here)

    def serve(self, load=lambda: INDEX, path=None):
        self.session = Session(load, path)
        self.httpd = BuilderServer(self.session, port=0)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection(*self.httpd.server_address[:2], timeout=10)
        conn.request(method, path, body=json.dumps(body) if body is not None else None,
                     headers={"Content-Type": "application/json"} if body is not None else {})
        response = conn.getresponse()
        data = response.read()
        conn.close()
        return response.status, json.loads(data) if response.getheader("Content-Type", "").startswith("application/json") else data

    def ready(self):
        self.assertTrue(self.session.ready.wait(10))

    def start(self, path):
        self.serve(path=path)
        self.ready()
        status, state = self.request("POST", "/start", {"commander": "Krenko, Mob Boss", "theme": ["tokens"]})
        self.assertEqual(status, 200)
        return state

    def test_the_page_is_served(self):
        self.serve()
        status, data = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"<title>Deck builder</title>", data)
        self.assertEqual(self.request("GET", "/nothing")[0], 404)

    def test_not_ready_answers_503(self):
        gate = threading.Event()
        self.serve(load=lambda: (gate.wait(10), INDEX)[1])
        self.addCleanup(gate.set)
        self.assertEqual(self.request("GET", "/deck"), (503, {"ready": False}))
        self.assertEqual(self.request("GET", "/status")[1]["ready"], False)
        gate.set()
        self.ready()
        self.assertEqual(self.request("GET", "/status")[1]["ready"], True)

    def test_a_failed_load_is_reported(self):
        def broken():
            raise OSError("no network")
        self.serve(load=broken)
        self.ready()
        status, body = self.request("GET", "/status")
        self.assertIn("no network", body["error"])
        self.assertEqual(self.request("GET", "/deck")[0], 503)

    def test_a_file_given_at_the_start_is_opened(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "k.txt"
            path.write_text("Commander\n1 Krenko, Mob Boss\nDeck\n1 Sol Ring\n")
            self.serve(path=path)
            self.ready()
            self.assertTrue(self.request("GET", "/status")[1]["started"])
            self.assertEqual(self.request("GET", "/deck")[1]["size"], 2)

    def test_a_broken_file_given_at_the_start_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "k.txt"
            path.write_text("1 Sol Ring\n")
            self.serve(path=path)
            self.ready()
            self.assertIn("Commander", self.request("GET", "/status")[1]["error"])

    def test_no_build_yet_is_409(self):
        self.serve()
        self.ready()
        self.assertEqual(self.request("GET", "/deck")[0], 409)
        self.assertEqual(self.request("POST", "/add", {"name": "Sol Ring"})[0], 409)

    def test_start_add_remove_undo_and_save(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "krenko.txt"
            state = self.start(path)
            self.assertEqual(state["commander"]["name"], "Krenko, Mob Boss")
            status, state = self.request("POST", "/add", {"name": "Sol Ring"})
            self.assertEqual(status, 200)
            self.assertEqual([c["name"] for c in state["groups"]["ramp"]["cards"]], ["Sol Ring"])
            self.assertIn("1 Sol Ring", path.read_text())
            self.assertIn("// theme: tokens", path.read_text())
            state = self.request("POST", "/remove", {"name": "Sol Ring"})[1]
            self.assertEqual(state["size"], 1)
            self.assertNotIn("Sol Ring", path.read_text())
            state = self.request("POST", "/undo")[1]
            self.assertEqual(state["size"], 2)
            self.assertEqual(self.request("GET", "/status")[1]["path"], str(path))

    def test_search_suggest_lands_basics_and_commanders(self):
        with tempfile.TemporaryDirectory() as directory:
            self.start(Path(directory) / "k.txt")
            found = self.request("GET", "/search?q=ring")[1]
            self.assertEqual([c["name"] for c in found], ["Sol Ring"])
            self.assertEqual([c["name"] for c in self.request("GET", "/search?fits=1")[1]][0], "Skirk Prospector")
            self.assertNotIn("Blasphemous Act", [c["name"] for c in self.request("GET", "/search?mv=1")[1]])
            self.assertEqual([c["name"] for c in self.request("GET", "/search?role=ramp")[1]], ["Sol Ring", "Arcane Signet"])
            suggestion = self.request("GET", "/suggest")[1][0]
            self.assertEqual((suggestion["card"]["name"], suggestion["reason"]), ("Sol Ring", "ramp"))
            self.assertEqual([c["name"] for c in self.request("GET", "/lands")[1]], ["Command Tower"])
            state = self.request("POST", "/basics", {"count": 3})[1]
            self.assertEqual(len(state["groups"]["lands"]["cards"]), 3)
            leaders = self.request("GET", "/commanders?colors=R&theme=goblin")[1]
            self.assertEqual(leaders[0]["name"], "Krenko, Mob Boss")

    def test_start_does_not_overwrite_an_existing_deck(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch("os.getcwd", return_value=directory):
            old = Path(directory) / "decks" / "Krenko, Mob Boss.txt"
            old.parent.mkdir()
            old.write_text("Commander\n1 Krenko, Mob Boss\nDeck\n1 Sol Ring\n")
            self.serve()
            self.ready()
            with mock.patch("infernal_machine.deckbuilder_web.default_path", return_value=old):
                status, body = self.request("POST", "/start", {"commander": "Krenko, Mob Boss"})
            self.assertEqual(status, 409)
            self.assertIn("already exists", body["error"])
            self.assertIn("1 Sol Ring", old.read_text())

    def test_start_refuses_a_card_that_cant_be_a_commander(self):
        self.serve()
        self.ready()
        status, body = self.request("POST", "/start", {"commander": "Sol Ring"})
        self.assertEqual(status, 400)
        self.assertIn("commander", body["error"])

    def test_a_failed_save_answers_and_leaves_the_deck_as_it_was(self):
        with tempfile.TemporaryDirectory() as directory:
            self.start(Path(directory) / "k.txt")
            with mock.patch("infernal_machine.deckbuilder_web.save", side_effect=OSError("disk full")):
                status, body = self.request("POST", "/add", {"name": "Sol Ring"})
            self.assertEqual(status, 500)
            self.assertIn("disk full", body["error"])
            self.assertEqual(self.request("GET", "/deck")[1]["size"], 1)

    def test_bad_numbers_are_400(self):
        with tempfile.TemporaryDirectory() as directory:
            self.start(Path(directory) / "k.txt")
            self.assertEqual(self.request("GET", "/search?mv=abc")[0], 400)
            self.assertEqual(self.request("POST", "/basics", {"count": "many"})[0], 400)

    def test_basics_stop_at_100_cards(self):
        with tempfile.TemporaryDirectory() as directory:
            self.start(Path(directory) / "k.txt")
            state = self.request("POST", "/basics", {"count": 100000})[1]
            self.assertEqual(state["size"], 100)

    def test_refused_add_is_400_with_the_reason(self):
        with tempfile.TemporaryDirectory() as directory:
            self.start(Path(directory) / "k.txt")
            status, body = self.request("POST", "/add", {"name": "Divination"})
            self.assertEqual(status, 400)
            self.assertIn("color identity", body["error"])
            self.assertEqual(self.request("POST", "/add", {"name": "No Such Card"})[0], 400)
            self.assertEqual(self.request("POST", "/start", {"commander": "No Such Card"})[0], 400)
            self.assertEqual(self.request("POST", "/remove", {"name": "Sol Ring"})[0], 400)

    def test_open_reports_unknown_cards(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "typo.txt"
            path.write_text("Commander\n1 Krenko, Mob Boss\nDeck\n1 Sol Rnig\n")
            self.serve()
            self.ready()
            status, body = self.request("POST", "/open", {"path": str(path)})
            self.assertEqual(status, 400)
            self.assertIn("Sol Rnig", body["error"])
            self.assertEqual(self.request("POST", "/open", {"path": str(path) + ".missing"})[0], 400)
            path.write_text("// theme: tokens\nCommander\n1 Krenko, Mob Boss\nDeck\n1 Sol Ring\n")
            status, state = self.request("POST", "/open", {"path": str(path)})
            self.assertEqual((status, state["size"], state["theme"]), (200, 2, ["tokens"]))

    def test_check_runs_once_at_a_time(self):
        gate, calls = threading.Event(), []

        def slow_check(build, index):
            calls.append(build)
            gate.wait(10)
            return {"composition": "ok"}

        with tempfile.TemporaryDirectory() as directory, mock.patch("infernal_machine.deckbuilder_web.engine_check", slow_check):
            self.start(Path(directory) / "k.txt")
            self.assertEqual(self.request("POST", "/check")[1], {"running": True})
            self.assertEqual(self.request("POST", "/check")[1], {"running": True})
            self.assertEqual(self.request("GET", "/check")[1], {"running": True, "result": None})
            gate.set()
            for _ in range(100):
                body = self.request("GET", "/check")[1]
                if not body["running"]:
                    break
                threading.Event().wait(0.05)
            self.assertEqual(body, {"running": False, "result": {"composition": "ok"}})
            self.assertEqual(len(calls), 1)


KRENKO_LIST = "Commander\n1 Krenko, Mob Boss\n\nDeck\n1 Sol Ring\n"


class AnswerTests(unittest.TestCase):
    """The transport-free entry point, as the browser's worker calls it."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        here = os.getcwd()
        os.chdir(directory.name)
        self.addCleanup(os.chdir, here)

    def call(self, session, method, path, body=None, query=None):
        return answer(session, method, path, query or {}, body or {})

    def browser(self):
        session = Session(lambda: INDEX, in_browser=True)
        self.assertTrue(session.ready.is_set())  # loaded inline: a browser has no threads
        return session

    def test_browser_session_saves_no_file(self):
        session = self.browser()
        status, state = self.call(session, "POST", "/start", {"commander": "Krenko, Mob Boss", "theme": ["tokens"]})
        self.assertEqual(status, 200)
        self.assertTrue(state["decklist"].startswith("// theme: tokens"))
        status, state = self.call(session, "POST", "/add", {"name": "Sol Ring"})
        self.assertEqual(status, 200)
        self.assertIn("1 Sol Ring", state["decklist"])
        self.assertFalse(Path("decks").exists())

    def test_the_deck_state_has_the_decklist(self):
        session = self.browser()
        self.call(session, "POST", "/start", {"commander": "Krenko, Mob Boss"})
        self.assertIn("1 Krenko, Mob Boss", self.call(session, "GET", "/deck")[1]["decklist"])

    def test_open_from_text(self):
        session = self.browser()
        status, state = self.call(session, "POST", "/open", {"text": KRENKO_LIST})
        self.assertEqual((status, state["size"], session.path), (200, 2, None))

    def test_open_from_text_with_an_unknown_card_is_refused(self):
        session = self.browser()
        self.call(session, "POST", "/open", {"text": KRENKO_LIST})
        status, body = self.call(session, "POST", "/open", {"text": KRENKO_LIST + "1 No Such Card\n"})
        self.assertEqual(status, 400)
        self.assertIn("No Such Card", body["error"])
        self.assertEqual(self.call(session, "GET", "/deck")[1]["size"], 2)  # the deck open before is still open

    def test_local_text_deck_never_overwrites_a_file(self):
        session = Session(lambda: INDEX)
        self.assertTrue(session.ready.wait(10))
        self.assertEqual(self.call(session, "POST", "/open", {"text": KRENKO_LIST})[0], 200)
        saved = Path("decks/Krenko, Mob Boss.txt")
        saved.parent.mkdir()
        saved.write_text("mine", encoding="utf-8")
        status, body = self.call(session, "POST", "/add", {"name": "Arcane Signet"})
        self.assertEqual(status, 409)
        self.assertIn("already exists", body["error"])
        self.assertEqual(saved.read_text(encoding="utf-8"), "mine")
        self.assertEqual(self.call(session, "GET", "/deck")[1]["size"], 2)

    def test_local_text_deck_saves_where_no_file_is(self):
        session = Session(lambda: INDEX)
        self.assertTrue(session.ready.wait(10))
        self.call(session, "POST", "/open", {"text": KRENKO_LIST})
        self.assertEqual(self.call(session, "POST", "/add", {"name": "Arcane Signet"})[0], 200)
        self.assertIn("1 Arcane Signet", Path("decks/Krenko, Mob Boss.txt").read_text(encoding="utf-8"))

    def test_browser_check_runs_inline(self):
        session = self.browser()
        self.call(session, "POST", "/start", {"commander": "Krenko, Mob Boss"})
        with mock.patch("infernal_machine.deckbuilder_web.threading.Thread", side_effect=RuntimeError("can't start new thread")):  # as Pyodide
            self.assertEqual(self.call(session, "POST", "/check"), (200, {"running": True}))
        status, body = self.call(session, "GET", "/check")
        self.assertEqual((status, body["running"]), (200, False))
        self.assertIn("bracket", body["result"])

    def test_browser_check_error_keeps_the_board(self):
        session = self.browser()
        self.call(session, "POST", "/start", {"commander": "Krenko, Mob Boss"})
        with mock.patch("infernal_machine.deckbuilder_web.engine_check", side_effect=RuntimeError("boom")):
            self.call(session, "POST", "/check")
        self.assertIn("boom", self.call(session, "GET", "/check")[1]["result"]["error"])
        self.assertEqual(self.call(session, "GET", "/deck")[0], 200)

    def test_unknown_path_is_404(self):
        self.assertEqual(self.call(self.browser(), "GET", "/nothing")[0], 404)

    def test_answer_json_round_trips(self):
        session = browser_session(json.dumps(index_rows(INDEX)))
        reply = json.loads(answer_json(session, json.dumps({"method": "GET", "path": "/status", "query": {}, "body": {}})))
        self.assertEqual(reply["status"], 200)
        self.assertTrue(reply["body"]["ready"])


class CommandTests(unittest.TestCase):
    def serve_with(self, *argv):
        served = {}

        class FakeServer:
            def __init__(self, session, host="127.0.0.1", port=8766):
                served.update(host=host, port=port)
                self.url = f"http://{host}:{port}/"

            def serve_forever(self):
                pass

            def server_close(self):
                pass

        with mock.patch("infernal_machine.deckbuilder_web.BuilderServer", FakeServer), \
                mock.patch("infernal_machine.deckbuilder_web.Session"), mock.patch("builtins.print") as shown:
            self.assertEqual(main(["--no-browser", "--pool", "/nonexistent.json", *argv]), 0)
        self.printed = " ".join(str(call.args[0]) for call in shown.call_args_list)
        return served

    def test_the_page_is_local_by_default(self):
        self.assertEqual(self.serve_with(), {"host": "127.0.0.1", "port": 8766})

    def test_host_lets_a_container_serve_the_page(self):
        self.assertEqual(self.serve_with("--host", "0.0.0.0", "--port", "9000"), {"host": "0.0.0.0", "port": 9000})
        self.assertIn("http://localhost:9000/", self.printed)  # 0.0.0.0 is no address to open in a browser
        self.assertNotIn("0.0.0.0", self.printed)


if __name__ == "__main__":
    unittest.main()
