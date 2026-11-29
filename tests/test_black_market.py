"""Black Market (#685 by EDHREC rank), from its real Oracle text: "Whenever a creature dies, put a charge counter on this enchantment." and
"At the beginning of your first main phase, add {B} for each charge counter on this enchantment." The second line is `AddManaForEach`
counting the counters on its own source. Two creatures dying put two counters on it, and its first main phase then adds {B}{B}; with no
counters it adds nothing."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import BEAR, run_stack, table3, wording_unlocked
from tests.real import REAL

MARKET = REAL["Black Market"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_black_market).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", '|[a-z]+ counter on (?:this (?:enchantment|artifact|creature)|CARDNAME))', ")",
     "mana for each counter on it"),
]


def first_main(deaths):
    game, _ = table3()
    a, b, _ = game.seats
    market = Permanent(MARKET)
    bears = [Permanent(BEAR) for _ in range(deaths)]
    a.battlefield, b.battlefield = [market], bears
    for bear in bears:
        game.destroy(bear)
        run_stack(game)
    a.mana_pool.clear()
    game.trigger("first_main", market, a)
    run_stack(game)
    return market.counters.get("charge", 0), sorted("".join(sorted(u)) for u in a.mana_pool)


class BlackMarketTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Black Market"])

    def test_it_adds_black_for_each_charge_counter(self):
        self.assertEqual((first_main(2), first_main(0)), ((2, ["B", "B"]), (0, [])))


if __name__ == "__main__":
    unittest.main()
