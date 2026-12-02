"""Maskwood Nexus, Arcane Adaptation and Leyline of Transformation, from their real Oracle text: "Creatures you control are every
creature type." / "Creatures you control are the chosen type in addition to their other types.", and "The same is true for creature
spells you control and creature cards you own that aren't on the battlefield." (CR 613.1d). With Maskwood Nexus, its controller's Bear
is an Elf (Imperious Perfect pumps it), and so are the creature cards they own in their library and hand; an opponent's creature and
card are not, nor is a land card, and once the Nexus is gone the Bear is a Bear again. Arcane Adaptation adds only the type chosen as
it enters. Conspiracy makes the chosen type their only creature type, and Biotransference makes them artifacts too, so casting a
creature spell sets off its "Whenever you cast an artifact spell" (an opponent's doesn't)."""

import unittest

from infernal_machine.filters import has_type
from infernal_machine.game import CAST, CHOOSE_TYPE_PROMPT, Permanent
from tests.helpers import FOREST, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Maskwood Nexus", "Arcane Adaptation", "Leyline of Transformation", "Biotransference", "Conspiracy"]
NEXUS, ADAPTATION, PERFECT = REAL["Maskwood Nexus"], REAL["Arcane Adaptation"], REAL["Imperious Perfect"]
BIOTRANSFERENCE, CONSPIRACY = REAL["Biotransference"], REAL["Conspiracy"]
BEAR = real("Bear", "{1}{G}", "Creature — Bear", "", "2", "2")
THEIR_BEAR = real("Their Bear", "{1}{G}", "Creature — Bear", "", "2", "2")
GOBLIN = real("Goblin", "{R}", "Creature — Goblin", "", "1", "1")
THEIR_GOBLIN = real("Their Goblin", "{R}", "Creature — Goblin", "", "1", "1")
ELF = real("Elf", "{G}", "Creature — Elf", "", "1", "1")

# The guards these tests are there to catch (python tools/mutate.py tests.test_maskwood).
MUTATIONS = [
    ("infernal_machine/game.py", '''        if not self._grants or "Creature" not in card.type_line:''', "        if not self._grants:",
     "only creature cards"),
    ("infernal_machine/game.py", "            if not (any(p.card is card for p in seat.battlefield)", "            if False and (any(p.card is card for p in seat.battlefield)",
     "only its controller's cards"),
    ("infernal_machine/filters.py", "        words, subtypes = _words(type_line_of(card))", "        words, subtypes = _words(card.type_line)",
     "a filter sees the types"),
    ("infernal_machine/filters.py", '''    return type_line_of(card).partition("\\u2014")[2].split()''', '''    return card.type_line.partition("\\u2014")[2].split()''',
     "subtypes_of sees the types"),
    ("infernal_machine/game.py", "                subtypes = [t for t in subtypes if t not in _CREATURE_TYPE_SET] + [chosen]", "                subtypes.append(chosen)",
     "Conspiracy replaces the creature types"),
    ("infernal_machine/game.py", '''                types = types if "Artifact" in types else''', "                types = types if True else",
     "Biotransference adds Artifact"),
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

    def test_conspiracy_makes_the_chosen_type_the_only_one(self):
        game, _, a, b, bear = board(Permanent(CONSPIRACY, chosen_type="Elf"))
        self.assertEqual((game.subtypes(bear), game.power(bear), has_type(GOBLIN, "Goblin"), has_type(GOBLIN, "Elf"),
                          game.subtypes(b.battlefield[0])), (["Elf"], 3, False, True, ["Bear"]))

    def test_biotransference_makes_your_creature_spells_artifacts(self):
        game, _, a, b, _ = board(Permanent(BIOTRANSFERENCE), *lands(3))
        a.hand = [GOBLIN, ELF]
        game._perform(a, CAST + GOBLIN.name)
        run_stack(game)
        self.assertEqual((a.life, [p.card.name for p in a.battlefield if "Necron" in p.card.type_line], has_type(ELF, "artifact creature"),
                          has_type(THEIR_GOBLIN, "artifact")), (39, ["Necron Warrior"], True, False))

    def test_not_for_an_opponents_spell(self):
        game, _, a, b, _ = board(Permanent(BIOTRANSFERENCE))
        b.hand, b.battlefield = [THEIR_GOBLIN], [*b.battlefield, *lands(1)]
        game.active = 1
        game._perform(b, CAST + THEIR_GOBLIN.name)
        run_stack(game)
        self.assertEqual(a.life, 40)


if __name__ == "__main__":
    unittest.main()
