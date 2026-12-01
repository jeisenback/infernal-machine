"""Bolas's Citadel, from its real Oracle text: "You may play lands and cast spells from the top of your library. If you cast a spell
this way, pay life equal to its mana value rather than pay its mana cost." and "{T}, Sacrifice ten nonland permanents: Each opponent
loses 10 life." A spell on top is cast for its mana value in life, with no land to pay mana (an alternative cost, CR 118.9); it can't be
when its controller has less life than that (CR 119.4). A land on top can be played. Ten nonland permanents sacrificed drain each
opponent of 10."""

import unittest

from infernal_machine.cards import Card
from infernal_machine.game import ACTIVATE, Permanent
from infernal_machine.report import unsupported_lines
from infernal_machine.zones import CAST_TOP, PLAY_TOP
from tests.helpers import FOREST, SHRINE, run_stack, table3
from tests.real import REAL

CITADEL = REAL["Bolas's Citadel"]
OGRE = Card(name="Ogre", mana_cost="{2}{R}", cmc=3.0, type_line="Creature — Ogre", power="3", toughness="3")

# The guards these tests are there to catch (python tools/mutate.py tests.test_bolas_citadel).
MUTATIONS = [
    ("infernal_machine/zones.py", "            if rule is not None and rule.pay_life:  # Bolas's Citadel", "            if False:  # Bolas's Citadel",
     "life rather than mana"),
    ("infernal_machine/zones.py", "        affordable = (game._can_cast(seat, top, from_hand=False, free=True) and seat.life >= int(top.cmc) if rule.pay_life",
     "        affordable = (game._can_cast(seat, top, from_hand=False, free=True) if rule.pay_life", "only with that much life"),
]


def citadel(top, life=40):
    """Seat 0 controls Bolas's Citadel and no land; `top` is on top of its library."""
    game, _ = table3()
    a = game.seats[0]
    game.active, game.step = 0, "main1"
    a.battlefield, a.library, a.life = [Permanent(CITADEL)], [top, FOREST], life
    return game, a


class BolasCitadelTests(unittest.TestCase):
    def test_it_is_understood(self):
        self.assertEqual(unsupported_lines(CITADEL), [])
        self.assertEqual(unsupported_lines(REAL["Magmaw"]), [])  # "Sacrifice another nonland permanent", the same cost kind

    def test_a_spell_on_top_is_cast_for_life(self):
        game, a = citadel(OGRE)
        game._perform(a, CAST_TOP + OGRE.name)
        run_stack(game)
        self.assertEqual((a.life, [p.card.name for p in a.battlefield]), (37, ["Bolas's Citadel", "Ogre"]))

    def test_not_with_less_life_than_its_mana_value(self):
        game, a = citadel(OGRE, life=2)
        self.assertNotIn(CAST_TOP + OGRE.name, game.legal_actions(a))

    def test_a_land_on_top_is_played(self):
        game, a = citadel(FOREST)
        game._perform(a, PLAY_TOP + FOREST.name)
        self.assertEqual((a.life, sum(p.card is FOREST for p in a.battlefield)), (40, 1))

    def test_ten_nonland_permanents_drain_each_opponent(self):
        game, a = citadel(FOREST)
        a.battlefield += [Permanent(SHRINE) for _ in range(9)]
        action = next(x for x in game.legal_actions(a) if x.startswith(ACTIVATE) and "Citadel" in x)
        game._perform(a, action)
        run_stack(game)
        self.assertEqual(([s.life for s in game.seats], a.battlefield), ([40, 30, 30], []))


if __name__ == "__main__":
    unittest.main()
