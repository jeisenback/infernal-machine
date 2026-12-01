"""Underworld Breach, from its real Oracle text: "Each nonland card in your graveyard has escape. The escape cost is equal to the card's
mana cost plus exile three other cards from your graveyard." A Bolt in the graveyard is cast for {R} by exiling three other cards from
the graveyard (CR 702.138), and as an instant it goes back to the graveyard after it resolves. With only two other cards it can't be;
a land in the graveyard never is; and without the Breach nothing is offered."""

import unittest

from infernal_machine.cards import Card
from infernal_machine.game import Permanent
from infernal_machine.report import unsupported_lines
from infernal_machine.zones import CAST_GRAVEYARD
from tests.helpers import BEAR, FOREST, OGRE, SHRINE, lands, run_stack, table3
from tests.real import REAL

BREACH = REAL["Underworld Breach"]
BOLT = Card(name="Bolt", mana_cost="{R}", cmc=1.0, type_line="Instant", oracle_text="Bolt deals 3 damage to any target.", colors=("R",))

# The guards these tests are there to catch (python tools/mutate.py tests.test_underworld_breach).
MUTATIONS = [
    ("infernal_machine/game.py", '                ways = ways + [GraveyardCast("Escape", card.mana_cost, exile=exile)]',
     '                ways = ways + [GraveyardCast("Escape", card.mana_cost, exile=2)]', "three other cards"),
]


def breach(graveyard, with_breach=True):
    """Seat 0 has one land, `graveyard`, and Underworld Breach unless told otherwise."""
    game, _ = table3()
    a = game.seats[0]
    game.active, game.step = 0, "main1"
    a.battlefield = lands(1) + ([Permanent(BREACH)] if with_breach else [])
    a.graveyard = list(graveyard)
    return game, a


class UnderworldBreachTests(unittest.TestCase):
    def test_it_is_understood(self):
        self.assertEqual(unsupported_lines(BREACH), [])

    def test_a_bolt_escapes_for_its_mana_cost_and_three_other_cards(self):
        game, a = breach([BOLT, BEAR, OGRE, SHRINE])
        game._perform(a, CAST_GRAVEYARD + BOLT.name)
        run_stack(game)
        self.assertEqual((sorted(c.name for c in a.exile), [c.name for c in a.graveyard]), (["Bear", "Ogre", "Shrine"], ["Bolt"]))

    def test_not_with_only_two_other_cards(self):
        game, a = breach([BOLT, BEAR, OGRE])
        self.assertNotIn(CAST_GRAVEYARD + BOLT.name, game.legal_actions(a))

    def test_a_land_never_escapes(self):
        game, a = breach([FOREST, BEAR, OGRE, SHRINE])
        self.assertFalse([x for x in game.legal_actions(a) if x.startswith(CAST_GRAVEYARD) and "Forest" in x])

    def test_nothing_without_the_breach(self):
        game, a = breach([BOLT, BEAR, OGRE, SHRINE], with_breach=False)
        self.assertNotIn(CAST_GRAVEYARD + BOLT.name, game.legal_actions(a))


if __name__ == "__main__":
    unittest.main()
