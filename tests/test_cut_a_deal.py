"""Cut a Deal (#947 by EDHREC rank), from its real Oracle text: "Each opponent draws a card, then you draw a card for each opponent who
drew a card this way." (`OpponentsDrawThenYouDraw`). With two opponents who both draw, its caster draws two; an opponent with an empty
library draws nothing (CR 121.3) and isn't counted, so with one of them the caster draws one."""

import unittest

from infernal_machine.game import CAST
from tests.helpers import FOREST, lands, run_stack, table3, wording_unlocked
from tests.real import REAL

DEAL = REAL["Cut a Deal"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_cut_a_deal).
MUTATIONS = [
    ("infernal_machine/effects/families/library_and_hand.py", "            drew += len(seat.hand) > before", "            drew += 1",
     "only an opponent who drew"),
]


def cut(empty_library_for_c=False):
    game, _ = table3()
    a, b, c = game.seats
    a.battlefield, a.hand, a.library = lands(3), [DEAL], [FOREST] * 5
    b.library = [FOREST] * 5
    c.library = [] if empty_library_for_c else [FOREST] * 5
    game._perform(a, CAST + DEAL.name)
    run_stack(game)
    return len(a.hand), len(b.hand), len(c.hand)


class CutADealTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Cut a Deal"])

    def test_you_draw_one_for_each_opponent_who_drew(self):
        self.assertEqual((cut(), cut(empty_library_for_c=True)), ((2, 1, 1), (1, 1, 0)))


if __name__ == "__main__":
    unittest.main()
