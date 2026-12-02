"""Commander's Plate, from its real Oracle text: "Equipped creature gets +3/+3 and has protection from each color that's not in your
commander's color identity." and "Equip commander {3}". The cheaper equip targets only its controller's commander, not another creature;
a commander with a green identity wearing it is protected from a red source, not a green one (CR 702.16, 903.4)."""

import unittest

from infernal_machine.cards import Card
from infernal_machine.game import Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import OGRE, table3
from tests.real import REAL

PLATE = REAL["Commander's Plate"]
LEADER = Card(name="Leader", mana_cost="{G}", cmc=1.0, type_line="Legendary Creature — Elf", power="2", toughness="2", colors=("G",))

# The guards these tests are there to catch (python tools/mutate.py tests.test_commanders_plate).
MUTATIONS = [
    ("infernal_machine/game.py", "            held |= set(\"WUBRG\") - set(controller.color_identity)", "            held |= set(\"WUBRG\")",
     "only the colors outside the identity"),
    ("infernal_machine/game.py", "            return [(self.label(p), p) for p in caster.battlefield if \"Creature\" in p.card.type_line and p.card.name in caster.commander_names",
     "            return [(self.label(p), p) for p in caster.battlefield if \"Creature\" in p.card.type_line",
     "only the commander"),
]


def board():
    game, _ = table3()
    a = game.seats[0]
    a.commander_names, a.color_identity = {"Leader"}, frozenset("G")
    leader, ogre = Permanent(LEADER), Permanent(OGRE)
    a.battlefield = [leader, ogre]
    return game, a, leader, ogre


class CommandersPlateTests(unittest.TestCase):
    def test_it_is_understood(self):
        self.assertEqual(unsupported_lines(PLATE), [])

    def test_equip_commander_targets_only_the_commander(self):
        game, a, leader, _ = board()
        self.assertEqual([p for _, p in game.target_options("commander you control", a)], [leader])

    def test_protection_from_colors_outside_the_identity(self):
        game, a, leader, _ = board()
        a.battlefield.append(Permanent(PLATE, attached_to=leader))
        self.assertEqual((game.protected_from(leader, frozenset("R")), game.protected_from(leader, frozenset("G")), game.power(leader)),
                         (True, False, 5))


if __name__ == "__main__":
    unittest.main()
