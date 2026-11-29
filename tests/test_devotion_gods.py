"""The Theros gods, from their real Oracle text: "As long as your devotion to red is less than five, CARDNAME isn't a creature." (Purphoros,
God of the Forge, Thassa, Heliod, Nylea; Karametra's "devotion to green and white is less than seven"). `Game._devotion_gods` swaps in the
card without its creature type while its controller's devotion is short (CR 700.5), and its real card once it is enough. Purphoros alone
(devotion 1) isn't a creature; with a {R}{R}{R}{R} enchantment beside it he is, and once the enchantment leaves he isn't again. Karametra
counts a hybrid {G/W} once: six is short, seven enough. A god that is destroyed while it isn't a creature goes to the graveyard as its
real card. All six gods whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import real, table3, wording_unlocked
from tests.real import REAL

GODS = ["Heliod, God of the Sun", "Karametra, God of Harvests", "Nylea, God of the Hunt", "Purphoros, God of the Forge",
        "Thassa, Deep-Dwelling", "Thassa, God of the Sea"]
PURPHOROS, KARAMETRA = REAL["Purphoros, God of the Forge"], REAL["Karametra, God of Harvests"]
FURNACE = real("Furnace", "{R}{R}{R}{R}", "Enchantment", "")


def shrine(hybrids):
    return real("Shrine", "{G/W}" * hybrids, "Enchantment", "")


# The guards these tests are there to catch (python tools/mutate.py tests.test_devotion_gods).
MUTATIONS = [
    ("infernal_machine/game.py", "                short = self.evaluate(Amount(\"devotion\", rule[0]), seat) < rule[1]",
     "                short = True", "enough devotion makes it a creature"),
    ("infernal_machine/game.py", "[^}}]*[{amount.what}][^}}]*", "[^}}]*{amount.what}[^}}]*", "devotion to two colors"),
    ("infernal_machine/game.py", "            if permanent.ungodded is not None:  # a god goes back to being its own card\n"
     "                permanent.card, permanent.ungodded = permanent.ungodded, None\n", "", "it leaves as its real card"),
]


def creature(game, permanent):
    game._check_state()
    return "Creature" in permanent.card.type_line


class DevotionGodTests(unittest.TestCase):
    def test_every_god_with_it_is_playable(self):
        wording_unlocked(self, GODS)

    def test_purphoros_is_a_creature_only_with_devotion_five(self):
        game, _ = table3()
        a = game.seats[0]
        god, furnace = Permanent(PURPHOROS, sick=False), Permanent(FURNACE)
        a.battlefield = [god]
        alone = creature(game, god)
        a.battlefield.append(furnace)
        with_it = creature(game, god)
        a.battlefield.remove(furnace)
        self.assertEqual((alone, with_it, creature(game, god)), (False, True, False))

    def test_karametra_counts_green_and_white(self):
        results = []
        for hybrids in (4, 5):
            game, _ = table3()
            a = game.seats[0]
            god = Permanent(KARAMETRA, sick=False)
            a.battlefield = [god, Permanent(shrine(hybrids))]
            results.append(creature(game, god))
        self.assertEqual(results, [False, True])

    def test_it_goes_to_the_graveyard_as_its_real_card(self):
        game, _ = table3()
        a = game.seats[0]
        god = Permanent(PURPHOROS, sick=False)
        a.battlefield = [god]
        game._check_state()
        game._leave_battlefield(god, "destroyed")
        self.assertEqual([c for c in a.graveyard], [PURPHOROS])


if __name__ == "__main__":
    unittest.main()
