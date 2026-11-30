"""Damage to "target opponent or planeswalker", from the cards' real Oracle text: "Searing Flesh deals 7 damage to target opponent or
planeswalker." (and Ral, Storm Conduit, Jeskai Charm's mode, Cinder Hellion). The damage templates read the target (`_DAMAGE_KIND`) and
`Game.target_options` offers each opponent and each planeswalker, not the caster. Searing Flesh is offered the two opponents and an
opponent's planeswalker, not its caster, and deals 7 to the chosen opponent. 21 cards whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import CAST, Permanent
from tests.helpers import choose, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Cinder Hellion", "Jeskai Charm", "Ral, Storm Conduit", "Searing Flesh"]
FLESH = REAL["Searing Flesh"]
WALKER = real("Walker", "{3}", "Legendary Planeswalker — Test", "")

# The guards these tests are there to catch (python tools/mutate.py tests.test_opponent_or_planeswalker).
MUTATIONS = [
    ("infernal_machine/game.py", 'elif kind in ("opponent", "opponent or planeswalker"):', 'elif kind in ("opponent",):', "the opponents too"),
    ("infernal_machine/effects/outcomes.py", '|target player or planeswalker|target opponent or planeswalker)")', '|target player or planeswalker)")',
     "the damage target"),
]


class OpponentOrPlaneswalkerTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_searing_flesh_hits_an_opponent_or_a_planeswalker(self):
        game, players = table3()
        a, b, c = game.seats
        walker = Permanent(WALKER)
        walker.counters["loyalty"] = 3
        b.battlefield = [walker]
        offered = [t for _, t in game.target_options("opponent or planeswalker", a)]
        a.battlefield, a.hand = lands(7), [FLESH]
        players[0].policy = choose(game, c)
        game._perform(a, CAST + FLESH.name)
        run_stack(game)
        self.assertEqual((offered, c.life, a.life), ([b, c, walker], 33, 40))


if __name__ == "__main__":
    unittest.main()
