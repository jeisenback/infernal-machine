"""Maskwood Nexus, Arcane Adaptation and Leyline of Transformation, from their real Oracle text: "Creatures you control are every
creature type." / "Creatures you control are the chosen type in addition to their other types.", and "The same is true for creature
spells you control and creature cards you own that aren't on the battlefield." (CR 613.1d). With Maskwood Nexus, its controller's Bear
is an Elf (Imperious Perfect pumps it), and so are the creature cards they own in their library and hand; an opponent's creature and
card are not, nor is a land card, and once the Nexus is gone the Bear is a Bear again. Arcane Adaptation adds only the type chosen as
it enters."""

import unittest

from infernal_machine.filters import has_type
from infernal_machine.game import CAST, CHOOSE_TYPE_PROMPT, Permanent
from tests.helpers import FOREST, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Maskwood Nexus", "Arcane Adaptation", "Leyline of Transformation"]
NEXUS, ADAPTATION, PERFECT = REAL["Maskwood Nexus"], REAL["Arcane Adaptation"], REAL["Imperious Perfect"]
BEAR = real("Bear", "{1}{G}", "Creature — Bear", "", "2", "2")
THEIR_BEAR = real("Their Bear", "{1}{G}", "Creature — Bear", "", "2", "2")
GOBLIN = real("Goblin", "{R}", "Creature — Goblin", "", "1", "1")
THEIR_GOBLIN = real("Their Goblin", "{R}", "Creature — Goblin", "", "1", "1")
ELF = real("Elf", "{G}", "Creature — Elf", "", "1", "1")

# The guards these tests are there to catch (python tools/mutate.py tests.test_maskwood).
MUTATIONS = [
    ("infernal_machine/game.py", '''        if not self._grants or "Creature" not in card.type_line:''', "        if not self._grants:",
     "only creature cards"),
    ("infernal_machine/game.py", "            if any(p.card is card for p in seat.battlefield) or", "            if True or",
     "only its controller's cards"),
    ("infernal_machine/filters.py", "            words, subtypes = words | granted, subtypes | granted\n", "            pass\n",
     "a filter sees the types"),
    ("infernal_machine/filters.py", "        printed += sorted(_TYPE_NAMES[t] for t in granted if t not in have)", "        pass",
     "subtypes_of sees the types"),
]


def board(*mine):
    """Seat 0 controls `mine`, Imperious Perfect and a Bear, with a Goblin in library and hand; seat 1 a Bear and a Goblin in library."""
    game, players = table3()
    a, b = game.seats[0], game.seats[1]
    game.active, game.step = 0, "main1"
    bear = Permanent(BEAR)
    a.battlefield = [*mine, Permanent(PERFECT), bear]
    a.library, a.hand = [GOBLIN, FOREST], [ELF]
    b.battlefield, b.library = [Permanent(THEIR_BEAR)], [THEIR_GOBLIN]
    game._check_state()
    return game, players, a, b, bear


class MaskwoodTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_the_nexus_makes_your_creatures_every_type(self):
        game, _, _, _, bear = board(Permanent(NEXUS))
        self.assertEqual((game.power(bear), "Elf" in game.subtypes(bear)), (3, True))

    def test_and_your_creature_cards_elsewhere(self):
        board(Permanent(NEXUS))
        self.assertEqual((has_type(GOBLIN, "Elf"), has_type(GOBLIN, "Sliver")), (True, True))

    def test_not_an_opponents_nor_a_land(self):
        _, _, _, b, _ = board(Permanent(NEXUS))
        self.assertEqual((has_type(b.battlefield[0].card, "Elf"), has_type(THEIR_GOBLIN, "Elf"), has_type(FOREST, "Elf")),
                         (False, False, False))

    def test_without_it_a_bear_is_a_bear(self):
        game, _, _, _, bear = board()
        self.assertEqual((game.power(bear), has_type(GOBLIN, "Elf")), (2, False))

    def test_not_once_it_is_gone(self):
        game, _, a, _, bear = board(Permanent(NEXUS))
        game.destroy(a.battlefield[0])
        self.assertEqual((game.power(bear), has_type(GOBLIN, "Elf")), (2, False))

    def test_arcane_adaptation_adds_the_chosen_type(self):
        game, players, a, _, bear = board(*lands(3))
        players[0].policy = lambda prompt, options: options.index("Elf") if CHOOSE_TYPE_PROMPT.matches(prompt) else 0
        a.hand.append(ADAPTATION)
        game._perform(a, CAST + ADAPTATION.name)
        run_stack(game)
        game._check_state()
        self.assertEqual((game.power(bear), has_type(GOBLIN, "Elf"), has_type(GOBLIN, "Sliver")), (3, True, False))


if __name__ == "__main__":
    unittest.main()
