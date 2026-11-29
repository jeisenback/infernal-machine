"""Rishkar, Peema Renegade (#901 by EDHREC rank), from his real Oracle text: "Each creature you control with a counter on it has "{T}:
Add {G}."" is a group mana grant (`group_mana_grants`, kind `WITH_COUNTER`) that `Payment._mana_sources` gives only to a creature that
has a counter. A Bear with a +1/+1 counter makes {G}; a Bear without one doesn't, nor does an opponent's Bear with a counter."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import BEAR, table3, wording_unlocked
from tests.real import REAL

RISHKAR = REAL["Rishkar, Peema Renegade"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_counter_mana_grant).
MUTATIONS = [
    ("infernal_machine/payment.py", 'has_type(card, "Creature") and any(permanent.counters.values()) if kind == WITH_COUNTER',
     'has_type(card, "Creature") if kind == WITH_COUNTER', "only one with a counter"),
]


class CounterManaGrantTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Rishkar, Peema Renegade"])

    def test_a_creature_with_a_counter_taps_for_green(self):
        game, _ = table3()
        a, b, _ = game.seats
        countered, plain, theirs = Permanent(BEAR, sick=False), Permanent(BEAR, sick=False), Permanent(BEAR, sick=False)
        countered.counters["+1/+1"] = 1
        theirs.counters["+1/+1"] = 1
        a.battlefield = [Permanent(RISHKAR), countered, plain]
        b.battlefield = [theirs]
        sources = {id(s.permanent): s.types for s in game._mana_sources(a) if s.permanent is not None}
        self.assertEqual((sources.get(id(countered)), id(plain) in sources), (frozenset("G"), False))
        self.assertEqual([s for s in game._mana_sources(b) if s.permanent is theirs], [])


if __name__ == "__main__":
    unittest.main()
