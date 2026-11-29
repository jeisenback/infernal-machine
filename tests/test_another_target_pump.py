"""An "another target creature" pump, from the cards' real Oracle text: "{1}{W}: Another target creature gains lifelink until end of turn."
(Heliod, Sun-Crowned), "When Saru enters, another target creature you control gains hexproof until end of turn.", and in a spell
"Target creature gets +2/+2 until end of turn. Another target creature gets -2/-2 until end of turn." (Consume Strength). `Pump.another`
keeps the source out of the targets, and `distinct` a creature the spell already targeted (CR 115.3). Saru's trigger gives the Bear
hexproof, not Saru; Consume Strength can't be cast with a single creature on the battlefield, and with two it pumps one and shrinks the
other."""

import unittest

from infernal_machine.game import CAST, Permanent
from tests.helpers import BEAR, OGRE, choose, lands, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Consume Strength", "Heliod, Sun-Crowned", "Leeching Bite", "Saru, Unthreatened", "Selfless Savior"]
SARU, CONSUME = REAL["Saru, Unthreatened"], REAL["Consume Strength"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_another_target_pump).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", "distinct=(another := m[0].lower().startswith(\"another\")), another=another)",
     "distinct=False, another=m[0].lower().startswith(\"another\"))", "a different creature from the spell's first target"),
    ("infernal_machine/effects/outcomes.py", "distinct=(another := m[0].lower().startswith(\"another\")), another=another)",
     "distinct=(another := m[0].lower().startswith(\"another\")), another=False)", "not the source"),
]


class AnotherTargetPumpTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_saru_gives_another_creature_hexproof(self):
        game, players = table3()
        a = game.seats[0]
        bear, saru = Permanent(BEAR, sick=False), Permanent(SARU)
        a.battlefield = [bear]
        players[0].policy = choose(game, saru, bear)
        game._enter(a, saru)
        run_stack(game)
        self.assertEqual((game.has_keyword(bear, "hexproof"), game.has_keyword(saru, "hexproof")), (True, False))

    def test_consume_strength_needs_two_creatures(self):
        game, players = table3()
        a = game.seats[0]
        bear, ogre = Permanent(BEAR, sick=False), Permanent(OGRE, sick=False)
        a.battlefield, a.hand = [bear] + lands(3), [CONSUME]
        alone = CAST + CONSUME.name in game.legal_actions(a)
        a.battlefield.append(ogre)
        players[0].policy = choose(game, ogre, bear)
        game._perform(a, CAST + CONSUME.name)
        run_stack(game)
        self.assertEqual((alone, game.power(ogre), game.power(bear)), (False, 5, 0))


if __name__ == "__main__":
    unittest.main()
