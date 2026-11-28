"""An amount "plus N" (Sea Gate Restoration, #665 by EDHREC rank), from its front face's real Oracle text: "Draw cards equal to the number
of cards in your hand plus one. You have no maximum hand size for the rest of the game." `_amount` reads "<an amount> plus one" as that
amount with `plus`. Cast with three other cards in hand it draws four (the hand is counted as it resolves, the spell gone from it), and
with an empty hand one. (The fixture holds no two-faced card, so the face is built with `real`.)"""

import unittest

from infernal_machine.game import CAST
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, lands, real, run_stack, table3

SEA_GATE = real("Sea Gate Restoration", "{4}{U}{U}{U}", "Sorcery",
                "Draw cards equal to the number of cards in your hand plus one. You have no maximum hand size for the rest of the game.")

# The guards these tests are there to catch (python tools/mutate.py tests.test_amount_plus).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", "        return dataclasses.replace(base, plus=_number(m[2]))",
     "        return base", "the plus"),
]


def hand_after(others):
    game, _ = table3()
    a = game.seats[0]
    a.battlefield, a.hand = lands(7), [SEA_GATE] + [BEAR] * others
    a.library = [BEAR] * 10
    game._perform(a, CAST + SEA_GATE.name)
    run_stack(game)
    return len(a.hand), a.no_max_hand


class AmountPlusTests(unittest.TestCase):
    def test_the_front_face_reads(self):
        self.assertEqual(unsupported_lines(SEA_GATE), [])

    def test_it_draws_the_hand_plus_one(self):
        self.assertEqual((hand_after(3), hand_after(0)), ((7, True), (1, True)))


if __name__ == "__main__":
    unittest.main()
