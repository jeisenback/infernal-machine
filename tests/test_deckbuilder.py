"""The deck builder's logic (docs/deck-builder.md): the card index, the build, suggestions, the decklist file, the engine check."""

import unittest

from infernal_machine.cards import CARD_FORMAT, parse_decklist
import json
from infernal_machine.composition import DRAW, MASS, RAMP, TARGETED
import dataclasses
import os
import tempfile
from pathlib import Path

from infernal_machine.deckbuilder import (LANDS, OTHER, THEME, Build, basics_split, build_index, commanders, fits, land_suggestions,
                                       FULL_CHECK_AT, card_json, deck_state, default_path, engine_check, from_decklist, save, search, suggest, suggest_role, theme_words, to_decklist,
                                       index_from_rows, index_rows)
from tests.helpers import deckbuilder_pool, deckbuilder_raw

POOL = deckbuilder_pool()
D = "infernal_machine/deckbuilder.py"

MUTATIONS = [
    (D, "        if not set(card.color_identity) <= set(self.commander.card.color_identity):", "        if False:", "color identity"),
    (D, "        if limit is not None and self.cards.count(card.name) >= limit:", "        if False:", "copy limit"),
    (D, "        if card.name == self.commander.card.name:", "        if False:", "not the commander"),
    (D, '        forms = {word.lower()} | ({word.lower()[:-1]} if len(word) > 1 and word.lower().endswith("s") else set())',
     "        forms = {word.lower()}", "dropped plural"),
    (D, '        if any(re.search(rf"\\b{re.escape(form)}\\b", text, re.IGNORECASE) for form in forms):',
     "        if any(form in text.lower() for form in forms):", "whole words"),
    (D, "        if entry.land:\n            continue\n        fit = fits(entry.card, words)", "        fit = fits(entry.card, words)",
     "no lands in suggestions"),
    (D, "    if size < FULL_CHECK_AT:", "    if False:", "the 90-card wait"),
    (D, "    share, role = min(shares, key=lambda pair: pair[0])", "    share, role = max(shares, key=lambda pair: pair[0])", "smallest share"),
    (D, "    return THEME if share >= 1 else role", "    return role", "theme once at target"),
    (D, "    return (fits(entry.card, words) is None, entry.rank is None, entry.rank or 0, entry.card.name)",
     "    return (entry.rank is None, entry.rank or 0, entry.card.name)", "theme fits first"),
    (D, "    words += [t.lower() for t in subtypes_of(commander) if t in _CREATURE_TYPES]",
     "    words += [t.lower() for t in subtypes_of(commander)]", "creature types only"),
    (D, "        return {COLORLESS_BASIC: count}", "        return {}", "Wastes for a colorless deck"),
    (D, "    if unknown:\n        raise", "    if False:\n        raise", "unknown cards named"),
    (D, "    if outside:", "    if False:", "cards outside the Deck section"),
    (D, "        if entry.card.name in self._removed:", "        if False:", "undo after adding again"),
    (D, "        if self.size() >= DECK_SIZE:", "        if False:", "100 cards at most"),
    (D, "    if data.get(\"format\") != CARD_FORMAT:", "    if False:", "card data format checked"),
    (D, "        if not self._removed or self.size() >= DECK_SIZE:", "        if not self._removed:", "undo stops at 100"),
    (D, '    text = text.lstrip("\\ufeff")', "    text = text", "byte order mark"),
    (D, "        os.unlink(temporary)\n", "", "no temporary file left"),
    (D, "        os.chmod(temporary, 0o666 & ~umask)", "        pass", "ordinary file permissions"),
]
INDEX = build_index(POOL)


class IndexTests(unittest.TestCase):
    def test_index_keeps_rank_roles_and_playability(self):
        sol = INDEX["Sol Ring"]
        self.assertIn(RAMP, sol.roles)
        self.assertTrue(sol.playable)
        self.assertEqual(sol.rank, 1)
        self.assertFalse(INDEX["Forked Lightning"].playable)
        self.assertTrue(INDEX["Mountain"].land)
        self.assertFalse(sol.land)

    def test_index_leaves_out_banned_and_illegal_cards(self):
        index = build_index([deckbuilder_raw("Divination", "banned"), deckbuilder_raw("Wrath of God", "not_legal"),
                             deckbuilder_raw("Sol Ring", layout="token"), deckbuilder_raw("Lightning Bolt")])
        self.assertEqual(list(index), ["Lightning Bolt"])

    def test_workers_give_the_same_index(self):
        self.assertEqual(build_index(POOL, workers=2), INDEX)


def krenko(*theme, cards=()):
    build = Build(INDEX["Krenko, Mob Boss"], tuple(theme))
    for name in cards:
        build.add(INDEX[name])
    return build


def card(name):
    return INDEX[name].card


class CardDataTests(unittest.TestCase):
    def test_card_data_round_trips(self):
        index = build_index(POOL)
        back = index_from_rows(json.loads(json.dumps(index_rows(index))))
        self.assertEqual(set(back), set(index))
        for name, entry in index.items():
            self.assertEqual((back[name].card, back[name].rank, back[name].roles, back[name].playable),
                             (entry.card, entry.rank, entry.roles, entry.playable), name)

    def test_card_data_in_another_format_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Rebuild the site"):
            index_from_rows({"format": CARD_FORMAT - 1, "cards": []})


class BuildTests(unittest.TestCase):
    def test_theme_words_add_the_commanders_creature_types(self):
        self.assertEqual(theme_words(["Tokens"], card("Krenko, Mob Boss")), ("tokens", "goblin", "warrior"))
        self.assertEqual(theme_words(["goblin"], card("Krenko, Mob Boss")), ("goblin", "warrior"))
        self.assertEqual(theme_words([], card("Daretti, Scrap Savant")), ())  # "Daretti" is a planeswalker type

    def test_fits_matches_whole_words_and_a_dropped_plural(self):
        self.assertEqual(fits(card("Goblin Chieftain"), ("goblin",)), "goblin")
        self.assertEqual(fits(card("Krenko, Mob Boss"), ("tokens",)), "tokens")  # its text says "token"
        self.assertIsNone(fits(card("Sol Ring"), ("goblin",)))
        self.assertIsNone(fits(card("Krenko, Mob Boss"), ("gob",)))
        self.assertEqual(fits(card("Sol Ring"), ("ARTIFACT",)), "ARTIFACT")
        self.assertEqual(fits(card("Goblin Chieftain"), ("goblins",)), "goblins")  # it says "Goblin" only

    def test_add_refuses_off_color_singleton_and_commander(self):
        build = krenko(cards=["Sol Ring"])
        for name, reason in (("Divination", "color identity"), ("Sol Ring", "one copy"), ("Krenko, Mob Boss", "commander")):
            self.assertIn(reason, build.why_not(INDEX[name]) or "")
            with self.assertRaises(ValueError):
                build.add(INDEX[name])
        self.assertEqual(build.cards, ["Sol Ring"])
        self.assertIsNone(build.why_not(INDEX["Lightning Bolt"]))

    def test_unlimited_copies_and_basics_may_repeat(self):
        build = krenko(cards=["Mountain", "Mountain"])
        self.assertEqual(build.cards, ["Mountain", "Mountain"])
        self.assertIn("color identity", build.why_not(INDEX["Relentless Rats"]) or "")
        self.assertEqual(build.size(), 3)

    def test_a_full_deck_takes_no_more_cards(self):
        build = krenko(cards=["Mountain"] * 98)
        self.assertEqual(build.size(), 99)
        build.add(INDEX["Sol Ring"])
        self.assertIn("100 cards", build.why_not(INDEX["Mountain"]) or "")
        with self.assertRaises(ValueError):
            build.add(INDEX["Lightning Bolt"])
        self.assertEqual(build.size(), 100)

    def test_undo_never_passes_100_cards(self):
        build = krenko(cards=["Mountain"] * 98 + ["Sol Ring"])
        build.remove("Sol Ring")
        build.add(INDEX["Lightning Bolt"])
        self.assertFalse(build.undo())
        self.assertEqual(build.size(), 100)

    def test_remove_and_undo(self):
        build = krenko(cards=["Sol Ring"])
        build.remove("Sol Ring")
        self.assertEqual(build.cards, [])
        self.assertTrue(build.undo())
        self.assertEqual(build.cards, ["Sol Ring"])
        self.assertFalse(build.undo())
        with self.assertRaises(KeyError):
            build.remove("Lightning Bolt")

    def test_undo_never_brings_back_a_second_copy(self):
        build = krenko(cards=["Sol Ring"])
        build.remove("Sol Ring")
        build.add(INDEX["Sol Ring"])
        self.assertFalse(build.undo())
        self.assertEqual(build.cards, ["Sol Ring"])

    def test_groups_list_a_card_in_its_role_and_theme(self):
        build = krenko("artifact", cards=["Sol Ring", "Goblin Chieftain", "Mountain", "Forked Lightning", "Faithless Looting"])
        groups = build.groups(INDEX)
        self.assertEqual(groups[RAMP], ["Sol Ring"])
        self.assertEqual(groups[THEME], ["Sol Ring", "Goblin Chieftain"])
        self.assertEqual(groups[LANDS], ["Mountain"])
        self.assertEqual(groups[OTHER], ["Forked Lightning"])
        self.assertEqual(groups[DRAW], ["Faithless Looting"])


def names(entries):
    return [e.card.name for e in entries]


class SuggestionTests(unittest.TestCase):
    def test_ranking_puts_theme_fits_first_then_rank(self):
        found = names(search(krenko(), INDEX))
        self.assertEqual(found[:3], ["Skirk Prospector", "Goblin Chieftain", "Raging Goblinoids"])  # fits, by rank
        self.assertEqual(found[3:5], ["Sol Ring", "Command Tower"])
        self.assertEqual(found[-2:], ["Mountain", "Wastes"])  # unranked last (Wastes is colorless, so legal here)
        self.assertNotIn("Krenko, Mob Boss", found)

    def test_search_filters(self):
        build = krenko(cards=["Arcane Signet"])
        self.assertEqual(names(search(build, INDEX, "RING")), ["Sol Ring"])
        self.assertIn("Goblin Chieftain", names(search(build, INDEX, "other goblin")))  # rules text
        ramp = names(search(build, INDEX, role=RAMP))
        self.assertIn("Sol Ring", ramp)
        self.assertNotIn("Lightning Bolt", ramp)
        cheap = names(search(build, INDEX, max_mana_value=1))
        self.assertIn("Lightning Bolt", cheap)
        self.assertNotIn("Blasphemous Act", cheap)
        everything = names(search(build, INDEX, limit=100))
        self.assertNotIn("Divination", everything)
        self.assertNotIn("Arcane Signet", everything)
        self.assertEqual(names(search(build, INDEX, fits_theme=True)), ["Skirk Prospector", "Goblin Chieftain", "Raging Goblinoids"])
        self.assertEqual(len(search(build, INDEX, limit=2)), 2)

    def test_suggest_role_takes_the_smallest_share_with_ties_in_order(self):
        self.assertEqual(suggest_role(krenko(), INDEX), RAMP)
        self.assertEqual(suggest_role(krenko(cards=["Sol Ring", "Arcane Signet"]), INDEX), DRAW)
        self.assertEqual(suggest_role(krenko(cards=["Sol Ring", "Faithless Looting"]), INDEX), TARGETED)
        done = krenko(cards=["Sol Ring", "Faithless Looting", "Lightning Bolt", "Blasphemous Act"])
        self.assertEqual(suggest_role(done, INDEX, {RAMP: 1, DRAW: 1, TARGETED: 1, MASS: 1}), THEME)

    def test_suggestions_never_include_lands(self):
        found = suggest(krenko(), INDEX)
        self.assertEqual([s.name for s in found], ["Sol Ring", "Arcane Signet"])
        self.assertTrue(all(s.reason.startswith(RAMP) for s in found))
        theme = suggest(krenko(cards=["Sol Ring", "Faithless Looting", "Lightning Bolt", "Blasphemous Act"]), INDEX, targets={RAMP: 1, DRAW: 1, TARGETED: 1, MASS: 1})
        self.assertEqual(theme[0].name, "Skirk Prospector")
        self.assertEqual(theme[0].reason, "fits theme: goblin")
        self.assertFalse(any(INDEX[s.name].land for s in theme))

    def test_a_land_that_fits_the_theme_is_not_suggested(self):
        build = krenko("identity", cards=["Sol Ring", "Faithless Looting", "Lightning Bolt", "Blasphemous Act"])
        self.assertIsNotNone(fits(card("Command Tower"), build.words()))  # "commander's color identity"
        found = suggest(build, INDEX, targets={RAMP: 1, DRAW: 1, TARGETED: 1, MASS: 1})
        self.assertEqual(found[0].name, "Arcane Signet")
        self.assertNotIn("Command Tower", [s.name for s in found])

    def test_a_fit_is_named_in_the_reason(self):
        found = suggest(krenko("artifact"), INDEX)
        self.assertEqual(found[0].reason, "ramp, fits theme: artifact")

    def test_suggestions_without_any_theme_words(self):
        build = Build(INDEX["Daretti, Scrap Savant"])
        self.assertEqual(build.words(), ())
        found = suggest(build, INDEX)
        self.assertEqual([s.name for s in found], ["Sol Ring", "Arcane Signet"])
        self.assertFalse(any("fits theme" in s.reason for s in found))

    def test_commanders_fit_colors_and_words(self):
        found = names(commanders(INDEX, colors="R", words=("goblin",)))
        self.assertEqual(found, ["Krenko, Mob Boss", "Daretti, Scrap Savant"])
        self.assertEqual(names(commanders(INDEX, colors="U")), [])
        self.assertEqual(names(commanders(INDEX)), ["Krenko, Mob Boss", "Daretti, Scrap Savant"])

    def test_land_suggestions_make_the_decks_colors(self):
        self.assertEqual(names(land_suggestions(krenko(), INDEX)), ["Command Tower"])
        self.assertEqual(names(land_suggestions(krenko(cards=["Command Tower"]), INDEX)), [])

    def test_basics_split_follows_mana_symbols(self):
        self.assertEqual(basics_split(krenko(cards=["Lightning Bolt"]), INDEX, 10), {"Mountain": 10})
        self.assertEqual(sum(basics_split(krenko(), INDEX, 7).values()), 7)
        colorless = Build(dataclasses.replace(INDEX["Krenko, Mob Boss"], card=dataclasses.replace(card("Krenko, Mob Boss"), color_identity=(), mana_cost="{4}")))
        self.assertEqual(basics_split(colorless, INDEX, 5), {"Wastes": 5})
        self.assertEqual(basics_split(krenko(), INDEX, 0), {})


class DecklistTests(unittest.TestCase):
    def test_decklist_round_trips(self):
        build = krenko("tokens", "haste", cards=["Sol Ring", "Mountain", "Lightning Bolt", "Mountain"])
        text = to_decklist(build)
        self.assertTrue(text.startswith("// theme: tokens, haste\n"))
        self.assertIn("Commander\n1 Krenko, Mob Boss\n", text)
        self.assertIn("2 Mountain\n", text)
        again = from_decklist(text, INDEX)
        self.assertEqual(again.commander, build.commander)
        self.assertEqual(again.theme, ("tokens", "haste"))
        self.assertEqual(sorted(again.cards), sorted(build.cards))

    def test_the_existing_tools_read_it(self):
        parsed = parse_decklist(to_decklist(krenko(cards=["Sol Ring", "Mountain", "Mountain"])))
        self.assertEqual(parsed.commanders, {"Krenko, Mob Boss": 1})
        self.assertEqual(parsed.main, {"Sol Ring": 1, "Mountain": 2})
        self.assertEqual(parsed.sideboard, {})

    def test_a_file_without_theme_words(self):
        self.assertEqual(from_decklist("Commander\n1 Krenko, Mob Boss\n", INDEX).theme, ())

    def test_unknown_cards_are_named(self):
        with self.assertRaises(ValueError) as caught:
            from_decklist("Commander\n1 Krenko, Mob Boss\nDeck\n1 Sol Rnig\n1 Not A Card\n", INDEX)
        self.assertIn("Sol Rnig", str(caught.exception))
        self.assertIn("Not A Card", str(caught.exception))

    def test_a_file_without_a_commander_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            from_decklist("1 Sol Ring\n", INDEX)
        self.assertIn("Commander", str(caught.exception))

    def test_a_line_it_cant_read_is_a_value_error(self):
        with self.assertRaises(ValueError):
            from_decklist("Commander\nKrenko without a count\n", INDEX)

    def test_cards_after_a_blank_line_or_a_sideboard_are_refused(self):
        for text in ("Commander\n1 Krenko, Mob Boss\n\nDeck\n1 Sol Ring\n\n1 Mountain\n",
                     "Commander\n1 Krenko, Mob Boss\nDeck\n1 Sol Ring\nSideboard\n1 Mountain\n"):
            with self.assertRaises(ValueError) as caught:
                from_decklist(text, INDEX)
            self.assertIn("Mountain", str(caught.exception))

    def test_a_file_saved_with_a_byte_order_mark_opens(self):
        build = from_decklist("\ufeff// theme: tokens\nCommander\n1 Krenko, Mob Boss\n", INDEX)
        self.assertEqual(build.theme, ("tokens",))

    def test_a_failed_save_leaves_no_temporary_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "taken"
            target.mkdir()
            with self.assertRaises(OSError):
                save(krenko(), target)
            self.assertEqual(os.listdir(directory), ["taken"])

    def test_a_saved_file_has_ordinary_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "k.txt"
            old = os.umask(0o022)
            try:
                save(krenko(), path)
            finally:
                os.umask(old)
            self.assertEqual(path.stat().st_mode & 0o777, 0o644)  # not the temporary file's owner-only 0600

    def test_save_writes_the_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "decks" / "k.txt"
            save(krenko(cards=["Sol Ring"]), path)
            self.assertIn("1 Sol Ring", path.read_text())
            self.assertEqual(os.listdir(path.parent), ["k.txt"])

    def test_default_path_is_safe(self):
        build = Build(dataclasses.replace(INDEX["Krenko, Mob Boss"], card=dataclasses.replace(card("Krenko, Mob Boss"), name="A/B: C?")))
        path = default_path(build)
        self.assertEqual(path.parent, Path("decks"))
        self.assertNotRegex(path.name, r"[/:?]")
        self.assertEqual(default_path(krenko()), Path("decks") / "Krenko, Mob Boss.txt")


class CheckTests(unittest.TestCase):
    def test_a_short_deck_skips_mana_base_and_pace(self):
        result = engine_check(krenko(cards=["Sol Ring", "Mountain", "Lightning Bolt", "Goblin Chieftain"]), INDEX)
        self.assertIsNone(result["mana_base"])
        self.assertIsNone(result["pace"])
        self.assertEqual(result["waiting"], "Waiting for 90 cards (5 in).")
        self.assertIn("ramp", result["composition"])
        self.assertIsInstance(result["bracket"], int)
        self.assertEqual(result["cards"], 5)

    def test_a_90_card_deck_runs_everything(self):
        build = krenko(cards=["Sol Ring"] + ["Mountain"] * (FULL_CHECK_AT - 2))
        self.assertEqual(build.size(), FULL_CHECK_AT)
        result = engine_check(build, INDEX, games=2)
        self.assertIsNone(result["waiting"])
        self.assertIn("Mana base", result["mana_base"])
        self.assertTrue(result["pace"] is None or isinstance(result["pace"], int))

    def test_unplayable_cards_are_counted(self):
        build = krenko(cards=["Forked Lightning", "Sol Ring"])
        self.assertEqual(engine_check(build, INDEX)["unplayable"], 1)
        self.assertEqual(deck_state(build, INDEX)["playable"], build.size() - 1)

    def test_deck_state_targets(self):
        state = deck_state(krenko(cards=["Sol Ring"]), INDEX)
        self.assertEqual(state["groups"][LANDS]["target"], 38)
        self.assertEqual(state["groups"][RAMP]["target"], 10)
        self.assertIsNone(state["groups"][THEME]["target"])
        self.assertEqual(state["groups"][RAMP]["cards"][0]["name"], "Sol Ring")
        self.assertEqual(state["size"], 2)
        self.assertEqual(state["suggest_role"], DRAW)
        self.assertFalse(state["can_undo"])
        self.assertEqual(state["words"], ["goblin", "warrior"])

    def test_card_json(self):
        sol = card_json(INDEX["Sol Ring"], ())
        self.assertEqual((sol["name"], sol["playable"], sol["fit"], sol["land"], sol["rank"]), ("Sol Ring", True, None, False, 1))
        self.assertEqual(card_json(INDEX["Goblin Chieftain"], ("goblin",))["fit"], "goblin")


if __name__ == "__main__":
    unittest.main()
