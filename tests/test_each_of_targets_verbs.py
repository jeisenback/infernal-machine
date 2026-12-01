"""More sentences read as the one-target sentence once for each target (issue #933, after `test_each_of_targets.py`), from the cards'
real Oracle text: "Return two target creatures to their owners' hands." (Undo), "Untap two target lands." (Garruk Wildspeaker),
"Jagged Lightning deals 3 damage to each of two target creatures.", "Dual Shot deals 1 damage to each of up to two target creatures."
Every target after the first is a different one (CR 115.3); without "up to" each must be chosen, so Undo and Jagged Lightning need two
creatures, and Dual Shot can be cast with one. The cards whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import CAST, Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, OGRE, choose, lands, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Argothian Elder", "Cast into the Fire", "Dual Shot", "Essence Fracture", "Fire Shrine Keeper", "Furious Reprisal",
         "Garruk Wildspeaker", "Jagged Lightning", "Ley Weaver", "Pinnacle of Rage", "Swelter", "Undo"]
TWO_ARTIFACTS = ["Dust to Dust", "Into the Core"]  # understood; "Exile two target artifacts.": the smoke table has one
UNDO, JAGGED, DUAL_SHOT = REAL["Undo"], REAL["Jagged Lightning"], REAL["Dual Shot"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_each_of_targets_verbs).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", '''                               f"{' to its owner' + chr(39) + 's hand' if m[6] else ''}.", _number(m[3]), "all" if m[2] else "none")),''',
     '''                               f"{' to its owner' + chr(39) + 's hand' if m[6] else ''}.", _number(m[3]), "all")),''', "Undo needs two targets"),
    ("infernal_machine/effects/outcomes.py", '''                               f"{_EACH_DAMAGE_KIND[m[4].lower()]}.", _number(m[3]), "all" if m[2] else "none")),''',
     '''                               f"{_EACH_DAMAGE_KIND[m[4].lower()]}.", _number(m[3]), "all")),''', "Jagged Lightning needs two targets"),
]


def cast(spell, *creatures):
    """Seat 0 casts `spell` at seat 1's `creatures`, if it can: (the game, seat 1's permanents, whether it was cast)."""
    game, players = table3()
    a, b = game.seats[0], game.seats[1]
    b.battlefield = [Permanent(c) for c in creatures]
    a.hand, a.battlefield = [spell], lands(5)
    players[0].policy = choose(game, *b.battlefield)
    castable = CAST + spell.name in game.legal_actions(a)
    if castable:
        game._perform(a, CAST + spell.name)
        run_stack(game)
        game._check_state()
    return game, b, castable


class EachOfTargetsVerbTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)
        for name in TWO_ARTIFACTS:
            self.assertEqual(unsupported_lines(REAL[name]), [], name)

    def test_undo_returns_two_creatures(self):
        _, b, _ = cast(UNDO, BEAR, OGRE)
        self.assertEqual((b.battlefield, b.hand), ([], [BEAR, OGRE]))

    def test_undo_needs_two_creatures(self):
        self.assertFalse(cast(UNDO, BEAR)[2])

    def test_jagged_lightning_hits_two_and_needs_two(self):
        _, b, _ = cast(JAGGED, BEAR, OGRE)
        self.assertEqual(b.battlefield, [])
        self.assertFalse(cast(JAGGED, BEAR)[2])

    def test_dual_shot_may_take_one(self):
        game, b, castable = cast(DUAL_SHOT, BEAR)
        self.assertEqual((castable, b.battlefield[0].damage), (True, 1))


if __name__ == "__main__":
    unittest.main()
