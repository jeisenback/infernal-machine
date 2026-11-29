"""Terrasymbiosis (#723 by EDHREC rank), from its real Oracle text: "Whenever you put one or more +1/+1 counters on a creature you control,
you may draw that many cards. Do this only once each turn." is the watch `plus_counters_put_on` read with "you put" (as for "are put":
a player other than you putting them on your creature is not told apart). Two counters on its controller's Bear draw two cards; two more
the same turn draw none; counters on an opponent's creature draw none. The five cards whose only gap the wording was are fully playable."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import BEAR, FOREST, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Casey Jones, Back Alley Brute", "Chekov and McCoy", "Exemplar of Light", "Stocking the Pantry", "Terrasymbiosis"]
TERRASYMBIOSIS = REAL["Terrasymbiosis"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_you_put_counters).
MUTATIONS = [
    ("infernal_machine/effects/triggers.py",
     '"plus_counters_put_on": re.compile(r"Whenever (?:one or more \\+1/\\+1 counters are put on|you put one or more \\+1/\\+1 counters on) "',
     '"plus_counters_put_on": re.compile(r"Whenever (?:one or more \\+1/\\+1 counters are put on) "', "\"you put\""),
]


class YouPutCountersTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_terrasymbiosis_draws_that_many_once_each_turn(self):
        game, _ = table3()
        a, b, _ = game.seats
        mine, theirs = Permanent(BEAR), Permanent(BEAR)
        a.battlefield, b.battlefield = [Permanent(TERRASYMBIOSIS), mine], [theirs]
        a.library, a.hand = [FOREST] * 6, []
        game.put_counters(theirs, "+1/+1", 2, by=b)
        run_stack(game)
        after_theirs = len(a.hand)
        game.put_counters(mine, "+1/+1", 2, by=a)
        run_stack(game)
        after_first = len(a.hand)
        game.put_counters(mine, "+1/+1", 2, by=a)
        run_stack(game)
        self.assertEqual((after_theirs, after_first, len(a.hand)), (0, 2, 2))


if __name__ == "__main__":
    unittest.main()
