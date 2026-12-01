"""Arena of Glory and Generator Servant, from their real Oracle text: "{R}, {T}, Exert this land: Add {R}{R}. If any of that mana is
spent on a creature spell, it gains haste until end of turn." and "{T}, Sacrifice this creature: Add {C}{C}. If any of that mana is
spent on a creature spell, it gains haste until end of turn." A creature cast with Generator Servant's mana has haste; one cast another
way doesn't. Arena's filter ability exerts it (CR 701.39): it doesn't untap during the next untap step. Its rider holds only for its
exert ability, not its plain "{T}: Add {R}.", and only for a creature spell."""

import unittest

from infernal_machine.cards import Card
from infernal_machine.game import CAST, Permanent
from infernal_machine.payment import Payment
from infernal_machine.report import unsupported_lines
from tests.helpers import lands, run_stack, table3, untap_step
from tests.real import REAL

ARENA, SERVANT = REAL["Arena of Glory"], REAL["Generator Servant"]
GIANT = Card(name="Giant", mana_cost="{2}", cmc=2.0, type_line="Creature — Giant", power="4", toughness="4")
BOLT = Card(name="Bolt", mana_cost="{R}", cmc=1.0, type_line="Instant", oracle_text="Bolt deals 3 damage to any target.", colors=("R",))

# The guards these tests are there to catch (python tools/mutate.py tests.test_arena_of_glory).
MUTATIONS = [
    ("infernal_machine/casting.py", "                    item.rider_haste = True", "                    pass", "the creature gains haste"),
    ("infernal_machine/game.py", '''            return "Creature" in card.type_line\n''', "            return True\n", "only a creature spell"),
    ("infernal_machine/payment.py", "            if mana_exerts(permanent.card):\n                permanent.skips_next_untap = True",
     "            if mana_exerts(permanent.card):\n                pass", "exerting it"),
]


def giant(with_servant):
    """Seat 0 casts the Giant ({2}) with Generator Servant alone, or with two other lands."""
    game, _ = table3()
    a = game.seats[0]
    game.active, game.step = 0, "main1"
    a.hand, a.battlefield = [GIANT], [Permanent(SERVANT)] if with_servant else lands(2)
    game._perform(a, CAST + GIANT.name)
    run_stack(game)
    return game, next(p for p in a.battlefield if p.card is GIANT)


class ArenaOfGloryTests(unittest.TestCase):
    def test_they_are_understood(self):
        self.assertEqual((unsupported_lines(ARENA), unsupported_lines(SERVANT)), ([], []))

    def test_generator_servant_mana_gives_haste(self):
        game, creature = giant(with_servant=True)
        self.assertTrue(game.has_keyword(creature, "haste"))

    def test_other_mana_does_not(self):
        game, creature = giant(with_servant=False)
        self.assertFalse(game.has_keyword(creature, "haste"))

    def test_the_arena_rider_is_for_its_exert_ability_and_creature_spells(self):
        game, _ = table3()
        a = game.seats[0]
        arena = Permanent(ARENA)
        exerted, plain = Payment([arena]), Payment([arena])
        exerted.filters = (arena,)
        self.assertEqual((game._mana_spent_matches(a, arena, GIANT, False, exerted), game._mana_spent_matches(a, arena, GIANT, False, plain),
                          game._mana_spent_matches(a, arena, BOLT, False, exerted)), (True, False, False))

    def test_exerting_the_arena_keeps_it_tapped(self):
        game, _ = table3()
        a = game.seats[0]
        arena = Permanent(ARENA)
        a.battlefield = [arena]
        payment = Payment([arena])
        payment.filters = (arena,)
        game._spend_mana(a, payment)
        untap_step(game, a)
        self.assertTrue(arena.tapped)


if __name__ == "__main__":
    unittest.main()
