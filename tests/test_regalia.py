"""Brotherhood Regalia (#571 by EDHREC rank), from its real Oracle text: "Equipped creature has ward {2}, is an Assassin in addition to its
other types, and can't be blocked." is one `AttachedBuff` with the ward, the creature type and "can't be blocked". The equipped Bear has
all three; a Bear beside it has none."""

import unittest

from infernal_machine.effects import CANT_BE_BLOCKED
from infernal_machine.game import Permanent
from tests.helpers import BEAR, table3, wording_unlocked
from tests.real import REAL

REGALIA = REAL["Brotherhood Regalia"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_regalia).
MUTATIONS = [
    ("infernal_machine/effects/statics.py", "Modifier(keywords=_keyword_list(m[1]) | {CANT_BE_BLOCKED}), line, subtype=m[2])",
     "Modifier(keywords=_keyword_list(m[1])), line, subtype=m[2])", "can't be blocked"),
    ("infernal_machine/effects/statics.py", "Modifier(keywords=_keyword_list(m[1]) | {CANT_BE_BLOCKED}), line, subtype=m[2])",
     "Modifier(keywords=frozenset({CANT_BE_BLOCKED})), line, subtype=m[2])", "the ward"),
]


class RegaliaTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Brotherhood Regalia"])

    def test_the_equipped_creature_has_ward_is_an_assassin_and_cant_be_blocked(self):
        game, _ = table3()
        a = game.seats[0]
        equipped, other = Permanent(BEAR, sick=False), Permanent(BEAR, sick=False)
        a.battlefield = [equipped, other, Permanent(REGALIA, attached_to=equipped)]
        self.assertEqual((game.has_keyword(equipped, CANT_BE_BLOCKED), game.ward_of(equipped), "Assassin" in game.subtypes(equipped)),
                         (True, "{2}", True))
        self.assertEqual((game.has_keyword(other, CANT_BE_BLOCKED), game.ward_of(other), "Assassin" in game.subtypes(other)),
                         (False, None, False))


if __name__ == "__main__":
    unittest.main()
