"""A sentence "Its controller ..." after a targeted effect, from the cards' real Oracle text: "Counter target spell. Its controller draws a
card." (Dream Fracture), "Return target creature to its owner's hand. Its controller loses 1 life." (Vapor Snag), "Its controller mills
three cards." (Didn't Say Please). `ItsControllerDoes` reads the rest as "you ..." and has the previous target's controller do it: a
spell's controller, or a permanent's. Dream Fracture countering seat 1's Bolt draws seat 1 a card (and its caster one); Vapor Snag on
seat 1's Bear costs seat 1 a life, not its caster. Without a target just before, "its controller" isn't read: Fate Foretold's "When
enchanted creature dies, its controller draws a card." stays a gap. The cards whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import CAST, Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, FOREST, choose, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Launch Party", "Vapor Snag"]
# Counterspells: the smoke table has no spell on the stack to counter, so these are checked as understood, and Dream Fracture is played below.
COUNTERSPELLS = ["Countersquall", "Didn't Say Please", "Dream Fracture"]
FRACTURE, SNAG, FORETOLD = REAL["Dream Fracture"], REAL["Vapor Snag"], REAL["Fate Foretold"]
BOLT = real("Lightning Bolt", "{R}", "Instant", "Lightning Bolt deals 3 damage to any target.", colors=("R",))

# The guards these tests are there to catch (python tools/mutate.py tests.test_its_controller).
MUTATIONS = [
    ("infernal_machine/effects/families/life_and_damage.py", "                effect.resolve(game, who, None)",
     "                effect.resolve(game, controller, None)", "the target's controller, not the caster"),
    ("infernal_machine/effects/outcomes.py", "        if isinstance(effect, ItsControllerDoes) and not (i and target_kind(effects[i - 1])):",
     "        if False:", "only after a target"),
]


class ItsControllerTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)
        for name in COUNTERSPELLS:
            self.assertEqual(unsupported_lines(REAL[name]), [], name)

    def test_dream_fracture_draws_the_spells_controller_a_card(self):
        game, _ = table3()
        a, b, c = game.seats
        a.library, b.library = [FOREST] * 3, [FOREST] * 3
        b.hand, b.battlefield = [BOLT], lands(1)
        game._perform(b, CAST + BOLT.name)
        a.hand, a.battlefield = [FRACTURE], lands(3)
        game._perform(a, CAST + FRACTURE.name)
        run_stack(game)
        self.assertEqual((len(b.hand), len(a.hand), c.life), (1, 1, 40))

    def test_vapor_snag_costs_the_creatures_controller_a_life(self):
        game, players = table3()
        a, b, _ = game.seats
        bear = Permanent(BEAR)
        b.battlefield = [bear]
        a.hand, a.battlefield = [SNAG], lands(1)
        players[0].policy = choose(game, bear)
        game._perform(a, CAST + SNAG.name)
        run_stack(game)
        self.assertEqual((b.life, a.life, BEAR in b.hand), (39, 40, True))

    def test_no_target_before_it_is_not_read(self):
        self.assertEqual(unsupported_lines(FORETOLD), ["When enchanted creature dies, its controller draws a card."])


if __name__ == "__main__":
    unittest.main()
