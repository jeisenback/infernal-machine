"""Disciple of Freyalise, the front face from its real Oracle text: "When this creature enters, you may sacrifice another creature. If
you do, you gain X life and draw X cards, where X is that creature's power." Sacrificing an Ogre (power 3) gains 3 life and draws 3
cards; declining does nothing. (The card is double-faced, which the fixture can't hold: the face is built with `real()`.)"""

import unittest

from infernal_machine.game import SACRIFICE_DRAW_PROMPT, Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import FOREST, OGRE, real, run_stack, table3

DISCIPLE = real("Disciple of Freyalise", "{3}{G}{G}{G}", "Creature — Elf Druid", "When this creature enters, you may sacrifice another "
                "creature. If you do, you gain X life and draw X cards, where X is that creature's power.", "3", "3", colors=("G",))

# The guards these tests are there to catch (python tools/mutate.py tests.test_disciple_of_freyalise).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", "all(isinstance(e, (Draw, CreateTokens, DefineX, GainLife)) for e in inner)",
     "all(isinstance(e, (Draw, CreateTokens, DefineX)) for e in inner)", "the life gain is read"),
]


def disciple(sacrifice):
    """Seat 0 has an Ogre; Disciple of Freyalise enters; seat 0 sacrifices the Ogre if `sacrifice`."""
    game, players = table3()
    a = game.seats[0]
    a.battlefield, a.library = [Permanent(OGRE)], [FOREST] * 5
    players[0].policy = lambda prompt, options: (0 if sacrifice else 1) if SACRIFICE_DRAW_PROMPT.matches(prompt) else 0
    game._enter(a, Permanent(DISCIPLE))
    run_stack(game)
    return a


class DiscipleOfFreyaliseTests(unittest.TestCase):
    def test_it_is_understood(self):
        self.assertEqual(unsupported_lines(DISCIPLE), [])

    def test_sacrificing_an_ogre_gains_and_draws_three(self):
        a = disciple(sacrifice=True)
        self.assertEqual((a.life, len(a.hand), [p.card.name for p in a.battlefield]), (43, 3, ["Disciple of Freyalise"]))

    def test_declining_does_nothing(self):
        a = disciple(sacrifice=False)
        self.assertEqual((a.life, len(a.hand)), (40, 0))


if __name__ == "__main__":
    unittest.main()
