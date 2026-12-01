"""The Ozolith, from its real Oracle text: "Whenever a creature you control leaves the battlefield, if it had counters on it, put those
counters on The Ozolith." and "At the beginning of combat on your turn, if The Ozolith has counters on it, you may move all counters
from The Ozolith onto target creature." A creature of yours that dies with two +1/+1 counters and a flying counter leaves them on the
Ozolith (put, not moved: the counters it had as it left, CR 608.2h); at the beginning of combat they all move onto a creature. A
creature without counters, or an opponent's, sets nothing off, and with no counters on the Ozolith nothing triggers at combat."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import BEAR, OGRE, begin, choose, table3
from tests.real import REAL

OZOLITH = REAL["The Ozolith"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_ozolith).
MUTATIONS = [
    ("infernal_machine/game.py", "            return subject is not None and any(n > 0 for n in subject.counters.values())",
     "            return subject is not None", "only a creature that had counters"),
    ("infernal_machine/game.py", "            return source is not None and any(n > 0 for n in source.counters.values())",
     "            return source is not None", "only with counters on the Ozolith"),
    ("infernal_machine/effects/families/counters.py", "                game.put_counters(source, kind, count, by=controller)",
     "                pass", "the counters go on the Ozolith"),
]


def board():
    """Seat 0 has The Ozolith and a Bear with two +1/+1 counters and a flying counter, plus an Ogre; seat 1 a Bear with counters."""
    game, players = table3()
    a, b = game.seats[0], game.seats[1]
    game.active = 0
    ozolith, bear, ogre = Permanent(OZOLITH), Permanent(BEAR, counters={"+1/+1": 2, "flying": 1}), Permanent(OGRE)
    a.battlefield = [ozolith, bear, ogre]
    b.battlefield = [Permanent(BEAR, counters={"+1/+1": 1})]
    players[0].policy = choose(game, ogre)
    return game, a, b, ozolith, bear, ogre


def triggers_now(game):
    game._put_triggers_on_stack()
    return len(game.stack)


class OzolithTests(unittest.TestCase):
    def test_the_counters_of_a_creature_that_leaves_go_on_it_and_then_onto_a_creature(self):
        game, a, _, ozolith, bear, ogre = board()
        game.destroy(bear)
        begin(game, "main1", a)  # (resolves what triggered)
        self.assertEqual(ozolith.counters, {"+1/+1": 2, "flying": 1})
        begin(game, "beginning_of_combat", a)
        self.assertEqual((ozolith.counters.get("+1/+1", 0), ogre.counters), (0, {"+1/+1": 2, "flying": 1}))

    def test_a_creature_without_counters_sets_nothing_off(self):
        game, _, _, ozolith, _, ogre = board()
        game.destroy(ogre)
        self.assertEqual((triggers_now(game), ozolith.counters), (0, {}))

    def test_an_opponents_creature_sets_nothing_off(self):
        game, _, b, ozolith, _, _ = board()
        game.destroy(b.battlefield[0])
        self.assertEqual(triggers_now(game), 0)

    def test_nothing_at_combat_without_counters(self):
        game, a, _, _, _, _ = board()
        game.step = "beginning_of_combat"
        game._turn_based_actions(a)
        self.assertEqual(triggers_now(game), 0)


if __name__ == "__main__":
    unittest.main()
