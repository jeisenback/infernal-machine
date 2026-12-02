"""Kutzil, Malamet Exemplar, from its real Oracle text: "Whenever one or more creatures you control each with power greater than its
base power deals combat damage to a player, draw a card." A Bear with a +1/+1 counter (power 3, base power 2, CR 208.1) dealing combat
damage draws a card; a Bear without one doesn't; a Bear made 4/4 by "base power and toughness" isn't pumped either."""

import unittest

from infernal_machine.characteristics import Modifier
from infernal_machine.game import Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, FOREST, combat_damage, table3
from tests.real import REAL

KUTZIL = REAL["Kutzil, Malamet Exemplar"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_kutzil).
MUTATIONS = [
    ("infernal_machine/combat.py", "if pumped := [s for s in sources if self.game.power(s) > self.game.base_power(s)]:",
     "if pumped := [s for s in sources if self.game.power(s) > 0]:", "only a creature pumped above its base power"),
    ("infernal_machine/characteristics.py", "    return _base(permanent.card.power, list(modifiers), 0) or 0",
     "    return int(permanent.card.power or 0)", "a base set by an effect"),
]


def hits(bear):
    """Seat 0 has Kutzil and `bear`, which deals combat damage to seat 1; how many cards seat 0 drew."""
    game, _ = table3()
    a, b = game.seats[0], game.seats[1]
    a.battlefield, a.library = [Permanent(KUTZIL), bear], [FOREST] * 3
    game.active = 0
    combat_damage(game, bear, b)
    return len(a.hand)


class KutzilTests(unittest.TestCase):
    def test_it_is_understood(self):
        self.assertEqual(unsupported_lines(KUTZIL), [])

    def test_a_creature_with_a_counter_draws(self):
        self.assertEqual(hits(Permanent(BEAR, counters={"+1/+1": 1})), 1)

    def test_a_plain_creature_does_not(self):
        self.assertEqual(hits(Permanent(BEAR)), 0)

    def test_a_new_base_power_is_not_a_pump(self):
        bear = Permanent(BEAR)
        bear.until_end_of_turn.append(Modifier(set_pt=(4, 4)))
        self.assertEqual(hits(bear), 0)


if __name__ == "__main__":
    unittest.main()
