"""Valakut Awakening (#517 by EDHREC rank), from its front face's real Oracle text: "Put any number of cards from your hand on the bottom
of your library, then draw that many cards plus one." (`BottomFromHandThenDraw`, `Game.bottom_any_from_hand`: one card at a time until
"Done"). Putting the Bear and the Ogre on the bottom draws three, and they end at the bottom of the library; putting none draws one.
(The fixture holds no two-faced card, so the face is built with `real`.)"""

import unittest

from infernal_machine.game import CAST
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, ELF, FOREST, OGRE, lands, real, run_stack, script, table3

AWAKENING = real("Valakut Awakening", "{2}{R}", "Instant",
                 "Put any number of cards from your hand on the bottom of your library, then draw that many cards plus one.")

# The guards these tests are there to catch (python tools/mutate.py tests.test_bottom_from_hand).
MUTATIONS = [
    ("infernal_machine/game.py", "            if pick >= len(seat.hand):\n                break", "            if pick >= len(seat.hand):\n                pick = 0",
     "Done stops"),
    ("infernal_machine/effects/families/library_and_hand.py", "game.draw(controller, game.bottom_any_from_hand(controller) + self.plus)",
     "game.draw(controller, game.bottom_any_from_hand(controller))", "plus one"),
]


def awaken(*answers):
    game, _ = table3(script(*answers))
    a = game.seats[0]
    a.battlefield, a.hand = lands(3), [AWAKENING, BEAR, OGRE, ELF]
    a.library = [FOREST] * 5
    game._perform(a, CAST + AWAKENING.name)
    run_stack(game)
    return a


class BottomFromHandTests(unittest.TestCase):
    def test_the_front_face_reads(self):
        self.assertEqual(unsupported_lines(AWAKENING), [])

    def test_the_cards_go_to_the_bottom_and_that_many_plus_one_are_drawn(self):
        a = awaken("Bear", "Ogre", "Done")
        self.assertEqual(([c.name for c in a.hand], [c.name for c in a.library]),
                         (["Elf", "Forest", "Forest", "Forest"], ["Forest", "Forest", "Bear", "Ogre"]))

    def test_none_draws_one(self):
        a = awaken("Done")
        self.assertEqual(([c.name for c in a.hand], len(a.library)), (["Bear", "Ogre", "Elf", "Forest"], 4))


if __name__ == "__main__":
    unittest.main()
