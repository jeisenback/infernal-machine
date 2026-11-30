"""Damage divided as you choose among a number of targets (issue #933), from the cards' real Oracle text: "Magic Missile deals 3 damage
divided as you choose among one, two, or three targets.", Electrolyze's 2 among one or two, Dragonlord Atarka's 5 among any number of
target creatures and/or planeswalkers your opponents control. It is read a point at a time, each point to a target (the first required,
the others optional, the same target allowed again), so each target chosen is dealt at least 1 (CR 601.2d). That is exact only while the
points can't come to more targets than allowed: Forked Lightning's 4 among one, two, or three target creatures stays a gap. The cards
whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import CAST, TARGET_PROMPT, Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, FOREST, OGRE, choose, lands, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Aerial Volley", "Arc Lightning", "Arc Mage", "Chandra's Pyrohelix", "Dragonlord Atarka", "Electrolyze", "Flames of the Firebrand", "Forked Bolt", "Fury", "Gang of Devils", "Inferno Titan", "Iron Fist, Hero for Hire",
         "Magic Missile", "Mogg Mob", "Pyrokinesis", "Ral, Caller of Storms", "Skirk Volcanist", "Spreading Flames",
         "Twin Bolt"]
IN_COMBAT = ["Deft Dismissal", "Fire at Will", "Roil's Retribution"]  # understood; their targets are attacking or blocking creatures
MISSILE, ELECTROLYZE, ATARKA = REAL["Magic Missile"], REAL["Electrolyze"], REAL["Dragonlord Atarka"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_divided_damage).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", "    if not most or amount > most or kind not in _DIVIDED_KINDS:",
     "    if not most or kind not in _DIVIDED_KINDS:", "no more points than targets allowed"),
    ("infernal_machine/effects/outcomes.py", '''                  "target creatures and/or planeswalkers your opponents control": "creature or planeswalker an opponent controls"}''',
     '''                  "target creatures and/or planeswalkers your opponents control": "creature or planeswalker"}''', "only an opponent's"),
]


def in_order(game, *targets):
    """Policy: at each target question the next of `targets` (a permanent or a player); else `choose`'s default."""
    queue = list(targets)

    def policy(prompt, options):
        if TARGET_PROMPT.matches(prompt) and queue:
            return choose(game, queue.pop(0))(prompt, options)
        return choose(game)(prompt, options)
    return policy


class DividedDamageTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)
        for name in IN_COMBAT:
            self.assertEqual(unsupported_lines(REAL[name]), [], name)

    def test_magic_missile_splits_two_and_one(self):
        game, players = table3()
        a, b, c = game.seats
        bear = Permanent(BEAR)
        b.battlefield = [bear]
        a.hand, a.battlefield = [MISSILE], lands(3)
        players[0].policy = in_order(game, bear, bear, c)
        game._perform(a, CAST + MISSILE.name)
        run_stack(game)
        game._check_state()
        self.assertEqual((game.on_battlefield(bear), c.life, b.life), (False, 39, 40))

    def test_electrolyze_may_put_both_on_one_target_and_draws(self):
        game, players = table3()
        a, b, _ = game.seats
        bear = Permanent(BEAR)
        b.battlefield, a.library = [bear], [FOREST]
        a.hand, a.battlefield = [ELECTROLYZE], lands(3)
        players[0].policy = in_order(game, bear, bear)
        game._perform(a, CAST + ELECTROLYZE.name)
        run_stack(game)
        game._check_state()
        self.assertEqual((game.on_battlefield(bear), a.hand), (False, [FOREST]))

    def test_atarka_only_hits_opponents_creatures(self):
        game, players = table3()
        a, b, _ = game.seats
        mine, ogre = Permanent(BEAR), Permanent(OGRE)
        a.battlefield, b.battlefield = [mine], [ogre]
        players[0].policy = choose(game, mine, ogre)  # (asks for its own Bear first: never offered)
        game._enter(a, Permanent(ATARKA))
        run_stack(game)
        game._check_state()
        self.assertEqual((game.on_battlefield(mine), mine.damage, game.on_battlefield(ogre)), (True, 0, False))

    def test_more_points_than_targets_is_not_read(self):
        self.assertEqual(len(unsupported_lines(REAL["Forked Lightning"])), 1)


if __name__ == "__main__":
    unittest.main()
