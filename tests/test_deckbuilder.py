"""The deck builder's logic (docs/deck-builder.md): the card index, the build, suggestions, the decklist file, the engine check."""

import unittest

from infernal_machine.composition import RAMP
from infernal_machine.deckbuilder import build_index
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


if __name__ == "__main__":
    unittest.main()
