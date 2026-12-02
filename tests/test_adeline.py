"""Adeline, Resplendent Cathar, from its real Oracle text: "Whenever you attack, for each opponent, create a 1/1 white Human creature token
that's tapped and attacking that player or a planeswalker they control." Attacking one opponent with a Bear at a three-player table makes
two Humans, tapped, one attacking each opponent (never declared, CR 508.4); Adeline's power counts them (*/4: the creatures you control)."""

import unittest

from infernal_machine.game import Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, run_stack, table3
from tests.real import REAL

ADELINE = REAL["Adeline, Resplendent Cathar"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_adeline).
MUTATIONS = [
    ("infernal_machine/effects/families/tokens.py", "            game.token_attacking(controller, self.token, opponent)",
     "            game.token_attacking(controller, self.token, game.opponents(controller)[0])", "each attacking its own opponent"),
]


class AdelineTests(unittest.TestCase):
    def test_it_is_understood(self):
        self.assertEqual(unsupported_lines(ADELINE), [])

    def test_attacking_makes_a_human_attacking_each_opponent(self):
        game, players = table3()
        a, b, c = game.seats
        adeline, bear = Permanent(ADELINE), Permanent(BEAR)
        a.battlefield = [adeline, bear]
        players[0].policy = lambda prompt, options: next((i for i, o in enumerate(options) if "(seat 1)" in o), 0) \
            if "Bear" in str(prompt) else 0  # (only the Bear attacks, seat 1)
        game.active = 0
        game.combat.declare_attackers(a)
        run_stack(game)
        humans = [x for x in game.combat.attacks if x.attacker.card.name == "Human"]
        self.assertEqual((sorted(x.defender.index for x in humans), all(x.attacker.tapped for x in humans), game.power(adeline)), ([1, 2], True, 4))


if __name__ == "__main__":
    unittest.main()
