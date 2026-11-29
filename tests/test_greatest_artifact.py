"""Padeem, Consul of Innovation (#887 by EDHREC rank), from its real Oracle text: "At the beginning of your upkeep, if you control the
artifact with the greatest mana value or tied for the greatest mana value, draw a card." is the condition `greatest_artifact`. With a
3-mana-value artifact against an opponent's 3, a tie, it draws; against an opponent's 5 it doesn't, nor with no artifact of its own."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import FOREST, real, run_stack, table3, wording_unlocked
from tests.real import REAL

PADEEM = REAL["Padeem, Consul of Innovation"]


def relic(mana_value):
    return real(f"Relic {mana_value}", "{" + str(mana_value) + "}", "Artifact", "")


# The guards these tests are there to catch (python tools/mutate.py tests.test_greatest_artifact).
MUTATIONS = [
    ("infernal_machine/game.py", "            return bool(yours) and max(yours) >= max(", "            return bool(yours) and max(yours) > max(",
     "a tie is enough"),
    ("infernal_machine/game.py", "for s in self.seats for p in s.battlefield if \"Artifact\" in p.card.type_line)",
     "for p in seat.battlefield if \"Artifact\" in p.card.type_line)", "every player's artifacts"),
]


def upkeep_draws(mine, theirs):
    game, _ = table3()
    a, b, _ = game.seats
    padeem = Permanent(PADEEM)
    a.battlefield = [padeem] + [Permanent(relic(v)) for v in mine]
    b.battlefield = [Permanent(relic(v)) for v in theirs]
    a.library, a.hand = [FOREST] * 3, []
    game.trigger("upkeep", padeem, a)
    run_stack(game)
    return len(a.hand)


class GreatestArtifactTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Padeem, Consul of Innovation"])

    def test_it_draws_only_with_the_greatest_artifact(self):
        self.assertEqual((upkeep_draws([3], [3]), upkeep_draws([1, 3], [5]), upkeep_draws([], [1])), (1, 0, 0))


if __name__ == "__main__":
    unittest.main()
