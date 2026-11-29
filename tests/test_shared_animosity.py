"""Shared Animosity (#687 by EDHREC rank), from its real Oracle text: "Whenever a creature you control attacks, it gets +1/+0 until end of
turn for each other attacking creature that shares a creature type with it." (`PumpPerSharedAttacker`, on the creature that attacked).
Three Elves and a Bear attack together: each Elf gets +2/+0 (the other two Elves), the Bear nothing."""

import unittest

from infernal_machine.combat import ATTACK_PROMPT
from infernal_machine.game import Permanent
from tests.helpers import BEAR, ELF, run_stack, table3, wording_unlocked
from tests.real import REAL

ANIMOSITY = REAL["Shared Animosity"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_shared_animosity).
MUTATIONS = [
    ("infernal_machine/effects/families/combat_and_pump.py",
     "if a.attacker is not target and types & set(game.subtypes(a.attacker)))", "if a.attacker is not target)", "only a shared type"),
    ("infernal_machine/effects/families/combat_and_pump.py",
     "if a.attacker is not target and types & set(game.subtypes(a.attacker)))", "if types & set(game.subtypes(a.attacker)))",
     "only the other attackers"),
]


def attack_seat_1(prompt, options):
    return 1 if ATTACK_PROMPT.matches(prompt) else 0


class SharedAnimosityTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Shared Animosity"])

    def test_each_attacker_gets_one_for_each_other_sharing_a_type(self):
        game, _ = table3(attack_seat_1)
        a = game.seats[0]
        elves, bear = [Permanent(ELF, sick=False) for _ in range(3)], Permanent(BEAR, sick=False)
        a.battlefield = [Permanent(ANIMOSITY)] + elves + [bear]
        game.combat.declare_attackers(a)
        run_stack(game)
        self.assertEqual(([game.power(e) for e in elves], game.power(bear)), ([3, 3, 3], 2))


if __name__ == "__main__":
    unittest.main()
