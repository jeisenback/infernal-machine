"""The deck builder's logic (docs/deck-builder.md): the card index, the build, suggestions, the decklist file, the engine check."""

import unittest

from infernal_machine.composition import DRAW, RAMP
from infernal_machine.deckbuilder import LANDS, OTHER, THEME, Build, build_index, fits, theme_words
from tests.helpers import deckbuilder_pool, deckbuilder_raw

POOL = deckbuilder_pool()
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

    def test_remove_and_undo(self):
        build = krenko(cards=["Sol Ring"])
        build.remove("Sol Ring")
        self.assertEqual(build.cards, [])
        self.assertTrue(build.undo())
        self.assertEqual(build.cards, ["Sol Ring"])
        self.assertFalse(build.undo())
        with self.assertRaises(KeyError):
            build.remove("Lightning Bolt")

    def test_groups_list_a_card_in_its_role_and_theme(self):
        build = krenko("artifact", cards=["Sol Ring", "Goblin Chieftain", "Mountain", "Forked Lightning", "Faithless Looting"])
        groups = build.groups(INDEX)
        self.assertEqual(groups[RAMP], ["Sol Ring"])
        self.assertEqual(groups[THEME], ["Sol Ring", "Goblin Chieftain"])
        self.assertEqual(groups[LANDS], ["Mountain"])
        self.assertEqual(groups[OTHER], ["Forked Lightning"])
        self.assertEqual(groups[DRAW], ["Faithless Looting"])


if __name__ == "__main__":
    unittest.main()
