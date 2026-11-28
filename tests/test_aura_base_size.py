"""An Aura that strips a creature to a vanilla body, from the cards' real Oracle text: "Enchanted creature loses all abilities and is a
green Elk creature with base power and toughness 3/3." (Kenrith's Transformation; Frogify's 1/1 Frog, Reprobation's 0/1 Coward ...).
As with Darksteel Mutation, the lost abilities and the base size apply (CR 613.4b), the color and creature type are not replaced.
Cast on an opponent's 5/5 flier it makes it a 3/3 without flying and draws its caster a card; another creature beside it keeps its size
and abilities. All eight cards whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import CAST, Permanent
from tests.helpers import FOREST, choose, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Amphibian Downpour", "Eaten by Piranhas", "Frogify", "Ichthyomorphosis", "Kenrith's Transformation", "Noggle the Mind",
         "Reprobation", "Trickster's Elk"]
ELK = REAL["Kenrith's Transformation"]
DRAGON = real("Dragon", "{4}{R}{R}", "Creature — Dragon", "Flying", "5", "5")

# The guards these tests are there to catch (python tools/mutate.py tests.test_aura_base_size).
MUTATIONS = [
    ("infernal_machine/effects/statics.py", "AttachedBuff(Modifier(keywords=frozenset({LOSES_ALL}), set_pt=(int(m[1]), int(m[2]))), line)",
     "AttachedBuff(Modifier(keywords=frozenset({LOSES_ALL})), line)", "the base size"),
    ("infernal_machine/effects/statics.py", "AttachedBuff(Modifier(keywords=frozenset({LOSES_ALL}), set_pt=(int(m[1]), int(m[2]))), line)",
     "AttachedBuff(Modifier(set_pt=(int(m[1]), int(m[2]))), line)", "the lost abilities"),
]


class AuraBaseSizeTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_the_enchanted_creature_is_a_vanilla_three_three(self):
        game, players = table3()
        a, b, _ = game.seats
        dragon, other = Permanent(DRAGON, sick=False), Permanent(DRAGON, sick=False)
        b.battlefield = [dragon, other]
        a.battlefield, a.hand, a.library = lands(2), [ELK], [FOREST]
        players[0].policy = choose(game, dragon)
        game._perform(a, CAST + ELK.name)
        run_stack(game)
        self.assertEqual(((game.power(dragon), game.toughness(dragon)), game.has_keyword(dragon, "flying"), len(a.hand)), ((3, 3), False, 1))
        self.assertEqual(((game.power(other), game.toughness(other)), game.has_keyword(other, "flying")), ((5, 5), True))


if __name__ == "__main__":
    unittest.main()
