"""Forbidden Orchard (#751 by EDHREC rank), from its real Oracle text: "Whenever you tap this land for mana, target opponent creates a
1/1 colorless Spirit creature token." is a new self event, `tapped_for_mana`, that `Payment._spend_mana` fires as it taps a source. A
triggered ability with a target is not a mana ability (CR 605.1b), so it goes on the stack. Paying for a Bear with it gives the chosen
opponent a Spirit; paying with a Forest gives nobody one."""

import unittest

from infernal_machine.game import CAST, Permanent
from tests.helpers import FOREST, choose, real, run_stack, table3, wording_unlocked
from tests.real import REAL

ORCHARD = REAL["Forbidden Orchard"]
ONE_DROP = real("Sprout", "{G}", "Creature — Plant", "", "1", "1")

# The guards these tests are there to catch (python tools/mutate.py tests.test_tapped_for_mana).
MUTATIONS = [
    ("infernal_machine/payment.py", '            self.game.trigger("tapped_for_mana", source, seat)  # Forbidden Orchard', "            pass",
     "the trigger on tapping it for mana"),
]


def spirits(land):
    game, players = table3()
    a, b, c = game.seats
    a.battlefield, a.hand = [Permanent(land, sick=False)], [ONE_DROP]
    players[0].policy = choose(game, c)
    game._perform(a, CAST + ONE_DROP.name)
    run_stack(game)
    return [sum(p.card.name == "Spirit" for p in seat.battlefield) for seat in (a, b, c)]


class TappedForManaTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Forbidden Orchard"])

    def test_the_target_opponent_gets_a_spirit(self):
        self.assertEqual((spirits(ORCHARD), spirits(FOREST)), ([0, 0, 1], [0, 0, 0]))


if __name__ == "__main__":
    unittest.main()
