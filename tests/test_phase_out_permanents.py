"""Clever Concealment (#529 by EDHREC rank), from its real Oracle text: "Any number of target nonland permanents you control phase out."
is Guardian of Faith's `PhaseOut` with a wider target, and without "other" (`another=False`). Cast on the Bear and a Relic, both phase out
and a land stays; the targets offered are its controller's nonland permanents, not a land and not an opponent's Ogre."""

import unittest

from infernal_machine.effects.spells import spell_effects
from infernal_machine.game import CAST, Permanent
from tests.helpers import BEAR, OGRE, lands, real, run_stack, script, table3, wording_unlocked
from tests.real import REAL

CONCEALMENT = REAL["Clever Concealment"]
RELIC = real("Relic", "{1}", "Artifact", "")

# The guards these tests are there to catch (python tools/mutate.py tests.test_phase_out_permanents).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", 'lambda m: PhaseOut(m[2].lower() + " you control", another=bool(m[1]))',
     'lambda m: PhaseOut(m[2].lower(), another=bool(m[1]))', "only those you control"),
]


def concealment_effect():
    (effect,) = spell_effects(CONCEALMENT) or []
    return effect


class PhaseOutPermanentsTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Clever Concealment"])

    def test_the_chosen_nonland_permanents_phase_out(self):
        game, _ = table3(script("Bear", "Relic", "No target"))
        a, b, _ = game.seats
        bear, relic, ogre = Permanent(BEAR, sick=False), Permanent(RELIC), Permanent(OGRE)
        land = lands(4)
        a.battlefield, a.hand = [bear, relic] + land, [CONCEALMENT]
        b.battlefield = [ogre]
        offered = [t for _, t in game.target_options(concealment_effect().target, a)]
        self.assertEqual((bear in offered, relic in offered, land[0] in offered, ogre in offered), (True, True, False, False))
        game._perform(a, CAST + CONCEALMENT.name)
        run_stack(game)
        self.assertEqual((a.phased_out, ogre in b.battlefield), ([bear, relic], True))


if __name__ == "__main__":
    unittest.main()
