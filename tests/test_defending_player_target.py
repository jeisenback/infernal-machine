"""A target "defending player controls", from the cards' real Oracle text: "Whenever this creature attacks, tap target creature defending player
controls." (Master of Diversion), "Whenever equipped creature attacks, tap target creature defending player controls." (Captain America's
Shield). The defending player is the one the source (or the creature it is attached to) attacks (CR 506.2); `Game.target_options` keeps
only their permanents. Master of Diversion attacking seat 1 taps seat 1's Ogre, and seat 2's Bear is never offered; the Shield's equipped
Bear attacking seat 1 does the same; with no attack there is no defending player and nothing to target."""

import unittest

from infernal_machine.combat import ATTACK_PROMPT
from infernal_machine.game import Permanent
from tests.helpers import BEAR, OGRE, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Captain America's Shield", "Colossal Whale", "Kogla, the Titan Ape", "Master of Diversion"]
DIVERSION, SHIELD = REAL["Master of Diversion"], REAL["Captain America's Shield"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_defending_player_target).
MUTATIONS = [
    ("infernal_machine/game.py", "if isinstance(target, Permanent) and id(self.controller_of(target)) in defenders]",
     "if isinstance(target, Permanent)]", "only the defending player's"),
    ("infernal_machine/game.py", "attackers = (source, source.attached_to) if source is not None else ()",
     "attackers = (source,) if source is not None else ()", "the creature the Equipment is attached to"),
]


def attack_seat_1(prompt, options):
    return 1 if ATTACK_PROMPT.matches(prompt) else 0


class DefendingPlayerTargetTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def attack(self, attackers):
        game, players = table3(attack_seat_1)
        a, b, c = game.seats
        ogre, bear = Permanent(OGRE, sick=False), Permanent(BEAR, sick=False)
        a.battlefield, b.battlefield, c.battlefield = attackers, [ogre], [bear]
        game.combat.declare_attackers(a)
        run_stack(game)
        return ogre, bear

    def test_master_of_diversion_taps_the_defending_players_creature(self):
        diversion = Permanent(DIVERSION, sick=False)
        ogre, bear = self.attack([diversion])
        self.assertEqual((ogre.tapped, bear.tapped), (True, False))

    def test_the_shield_reads_the_equipped_creatures_attack(self):
        carrier = Permanent(BEAR, sick=False)
        ogre, bear = self.attack([carrier, Permanent(SHIELD, attached_to=carrier)])
        self.assertEqual((ogre.tapped, bear.tapped), (True, False))

    def test_no_attack_no_defending_player(self):
        game, _ = table3()
        a, b, _ = game.seats
        diversion = Permanent(DIVERSION, sick=False)
        a.battlefield, b.battlefield = [diversion], [Permanent(OGRE)]
        game.targeting_source = diversion
        self.assertEqual(game.target_options("creature defending player controls", a), [])


if __name__ == "__main__":
    unittest.main()
