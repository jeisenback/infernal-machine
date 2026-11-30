"""Several target creatures, each given the one-target effect (issue #933), from the cards' real Oracle text: "Two target creatures each
get +2/+2 until end of turn." (Symbiosis), "Up to two target creatures can't be blocked this turn." (Ghostform), "Up to three target
creatures can't block this turn." (Unearthly Blizzard). The sentence is read as "Target creature gets ..." once for each target; every
target after the first must be a different creature (CR 115.3), and with "up to" each may be left out. Symbiosis needs two creatures:
with one, it can't be cast. The cards whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import CAST, Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, OGRE, choose, lands, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Abandon Reason", "Abandon the Post", "Bane's Invoker", "Burning Sun's Fury", "Coordinated Assault", "Cutthroat Maneuver",
         "Daring Discovery", "Dauntless Onslaught", "Elspeth, Sun's Nemesis", "Ghostform", "Glarewielder", "Invigorated Rampage",
         "Karfell Kennel-Master", "Markov Waltzer", "Markov Warlord", "Mischief and Mayhem", "Nahiri's Stoneblades", "Nefashu",
         "Nightbird's Clutches", "Panic Attack", "Press the Advantage", "Quickbeam, Upstart Ent", "Rally the Monastery", "Second Breakfast",
         "Seismic Shift", "Seize Opportunity", "Sick and Tired", "Symbiosis", "Tandem Tactics", "Twigwalker", "Unearthly Blizzard",
         "Wind Sail", "You Come to the Gnoll Camp"]
TWO_OF_YOURS = "Windborne Charge"  # understood; "Two target creatures you control": the smoke table gives you one creature
SYMBIOSIS, GHOSTFORM, BLIZZARD = REAL["Symbiosis"], REAL["Ghostform"], REAL["Unearthly Blizzard"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_each_of_targets).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", "    return [dataclasses.replace(single[0], optional_target=optional == \"all\" or (optional == \"after_first\" and n > 0), distinct=n > 0)",
     "    return [dataclasses.replace(single[0], optional_target=optional == \"all\" or (optional == \"after_first\" and n > 0), distinct=False)",
     "each target a different creature"),
    ("infernal_machine/effects/outcomes.py", '    optional = {"up to ": "all", "one or ": "after_first"}.get((m[1] or "").lower(), "none")',
     '    optional = "all"', "only \"up to\" may leave targets out"),
]


def cast(spell, *targets, creatures=(BEAR, OGRE, OGRE)):
    """Seat 0 casts `spell` choosing `targets` (indexes into the creatures, which seat 1 controls), if it can."""
    game, players = table3()
    a, b = game.seats[0], game.seats[1]
    b.battlefield = [Permanent(c) for c in creatures]
    a.hand, a.battlefield = [spell], lands(3)
    players[0].policy = choose(game, *(b.battlefield[i] for i in targets))
    castable = CAST + spell.name in game.legal_actions(a)
    if castable:
        game._perform(a, CAST + spell.name)
        run_stack(game)
    return game, b.battlefield, castable


class EachOfTargetsTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)
        self.assertEqual(unsupported_lines(REAL[TWO_OF_YOURS]), [])

    def test_symbiosis_pumps_two_different_creatures(self):
        game, (bear, ogre, other), _ = cast(SYMBIOSIS, 0, 0, 1)  # (asked for the Bear twice: the second target can't be it)
        self.assertEqual([game.power(p) for p in (bear, ogre, other)], [4, 5, 3])

    def test_symbiosis_needs_two_creatures(self):
        _, _, castable = cast(SYMBIOSIS, 0, creatures=(BEAR,))
        self.assertFalse(castable)

    def test_ghostform_may_leave_the_second_target_out(self):
        game, (bear,), castable = cast(GHOSTFORM, 0, creatures=(BEAR,))
        self.assertEqual((castable, game.has_keyword(bear, "can't be blocked")), (True, True))

    def test_unearthly_blizzard_takes_three(self):
        game, creatures, _ = cast(BLIZZARD, 0, 1, 2, creatures=(BEAR, OGRE, OGRE, BEAR))
        self.assertEqual([game.has_keyword(p, "can't block") for p in creatures], [True, True, True, False])


if __name__ == "__main__":
    unittest.main()
