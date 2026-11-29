"""Cyberdrive Awakener (#935 by EDHREC rank), from its real Oracle text: "When this creature enters, each noncreature artifact you control
becomes a 4/4 artifact creature until end of turn." is Tezzeret the Seeker's `AnimateArtifacts` with `noncreature`. A Relic becomes a
4/4 artifact creature; an artifact creature already in play keeps its own size; on the next turn the Relic is just an artifact again."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import next_turn, real, run_stack, table3, wording_unlocked
from tests.real import REAL

AWAKENER = REAL["Cyberdrive Awakener"]
RELIC = real("Relic", "{2}", "Artifact", "")
THOPTER = real("Thopter", "{1}", "Artifact Creature — Thopter", "", "1", "1")

# The guards these tests are there to catch (python tools/mutate.py tests.test_cyberdrive_awakener).
MUTATIONS = [
    ("infernal_machine/effects/families/combat_and_pump.py",
     'if "Artifact" in permanent.card.type_line and not (self.noncreature and "Creature" in permanent.card.type_line):',
     'if "Artifact" in permanent.card.type_line:', "only the noncreature ones"),
]


class CyberdriveAwakenerTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Cyberdrive Awakener"])

    def test_noncreature_artifacts_become_four_fours_until_end_of_turn(self):
        game, _ = table3()
        a = game.seats[0]
        relic, thopter = Permanent(RELIC), Permanent(THOPTER)
        a.battlefield = [relic, thopter]
        game._enter(a, Permanent(AWAKENER))
        run_stack(game)
        now = ("Creature" in relic.card.type_line, game.power(relic), game.toughness(relic), game.power(thopter))
        next_turn(game, a)
        self.assertEqual((now, "Creature" in relic.card.type_line), ((True, 4, 4, 1), False))


if __name__ == "__main__":
    unittest.main()
