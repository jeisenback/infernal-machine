"""The sentences after "Return target creature card from your graveyard to the battlefield." (issue #932), from the cards' real Oracle
text, each folded into the `ReturnFromGraveyard` before it by a `Follow` row:

- Whip of Erebos: "It gains haste. Exile it at the beginning of the next end step. If it would leave the battlefield, exile it instead
  of putting it anywhere else." The creature has haste, is exiled as the next end step begins, and is exiled, not put into the
  graveyard, if it is destroyed first. Another creature that is destroyed still goes to the graveyard.
- Apprentice Necromancer: "That creature gains haste. At the beginning of the next end step, sacrifice it." It goes to the graveyard
  as the end step begins.
- Liliana, Death's Majesty: "That creature is a black Zombie in addition to its other colors and types." It keeps its own types and
  colors as well; when it dies, the card in the graveyard is the card itself again.
"""

import unittest

from infernal_machine.game import CAST, Permanent
from infernal_machine.report import unsupported_lines
from tests.helpers import BEAR, OGRE, activate, end_step, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Apprentice Necromancer", "Footsteps of the Goryo", "Liliana, Death's Majesty", "Whip of Erebos"]
GORYOS = "Goryo's Vengeance"  # understood; the smoke table has no legendary creature card in a graveyard for it to return
GRIZZLY = real("Grizzly Bears", "{1}{G}", "Creature — Bear", "", "2", "2", colors=("G",))
WHIP, APPRENTICE, LILIANA = REAL["Whip of Erebos"], REAL["Apprentice Necromancer"], REAL["Liliana, Death's Majesty"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_reanimation_riders).
MUTATIONS = [
    ("infernal_machine/effects/families/returning.py", "            if self.haste:  # (as unearth's", "            if False:  # (as unearth's",
     "it gains haste"),
    ("infernal_machine/effects/families/returning.py", "                returned.unearthed = True", "                pass",
     "exiled instead of leaving some other way"),
    ("infernal_machine/effects/families/returning.py", '''                                            "exile" if self.at_end == "exile" else "graveyard")''',
     '''                                            "graveyard")''', "exiled, not sacrificed, at the end step"),
    ("infernal_machine/game.py", '''                                         colors=card.colors if "B" in card.colors else (*card.colors, "B"))''',
     '''                                         colors=card.colors)''', "black in addition to its colors"),
    ("infernal_machine/game.py", "            permanent = Permanent(became, sick=True, tapped=tapped, owner=seat, real_card=card)",
     "            permanent = Permanent(became, sick=True, tapped=tapped, owner=seat)", "the card itself goes back to the graveyard"),
]


def returned(source, graveyard=(BEAR,)):
    """Seat 0 has `source` and four lands, and BEAR in its graveyard; it activates `source`'s return ability on BEAR."""
    game, _ = table3()
    a = game.seats[0]
    game.active, game.step = 0, "main1"
    permanent = Permanent(source, loyalty=5) if "Planeswalker" in source.type_line else Permanent(source)
    a.battlefield, a.graveyard = [permanent] + lands(4), list(graveyard)
    activate(game, a, "Return target creature card")
    bear = next(p for p in a.battlefield if p.card.name == graveyard[0].name)
    return game, a, bear


class ReanimationRiderTests(unittest.TestCase):
    def test_every_card_with_them_is_playable(self):
        wording_unlocked(self, CARDS)
        self.assertEqual(unsupported_lines(REAL[GORYOS]), [])

    def test_whip_gives_haste_and_exiles_it_at_the_end_step(self):
        game, a, bear = returned(WHIP)
        self.assertTrue(game.has_keyword(bear, "haste"))
        end_step(game, a)
        self.assertEqual((game.on_battlefield(bear), BEAR in a.exile, BEAR in a.graveyard), (False, True, False))

    def test_whip_exiles_it_instead_of_dying(self):
        game, a, bear = returned(WHIP)
        ogre = Permanent(OGRE)
        a.battlefield.append(ogre)
        game.destroy(bear)
        game.destroy(ogre)
        game._check_state()
        self.assertEqual((BEAR in a.exile, BEAR in a.graveyard, OGRE in a.graveyard), (True, False, True))

    def test_goryos_vengeance_exiles_it_at_the_end_step(self):  # (no "exile it instead" here: the end step alone exiles it)
        game, _ = table3()
        a = game.seats[0]
        isamaru = real("Isamaru, Hound of Konda", "{W}", "Legendary Creature \u2014 Dog", "", "2", "2", colors=("W",))
        a.hand, a.graveyard, a.battlefield = [REAL[GORYOS]], [isamaru], lands(2)
        game._perform(a, CAST + GORYOS)
        run_stack(game)
        [dog] = [p for p in a.battlefield if p.card is isamaru]
        self.assertTrue(game.has_keyword(dog, "haste"))
        end_step(game, a)
        self.assertEqual((game.on_battlefield(dog), isamaru in a.exile, isamaru in a.graveyard), (False, True, False))

    def test_apprentice_sacrifices_it_at_the_end_step(self):
        game, a, bear = returned(APPRENTICE)
        self.assertTrue(game.has_keyword(bear, "haste"))
        end_step(game, a)
        self.assertEqual((game.on_battlefield(bear), BEAR in a.graveyard), (False, True))

    def test_liliana_makes_it_a_black_zombie_too(self):
        game, a, bear = returned(LILIANA, (GRIZZLY,))
        self.assertEqual((sorted(game.subtypes(bear)), sorted(bear.card.colors)), (["Bear", "Zombie"], ["B", "G"]))
        self.assertFalse(game.has_keyword(bear, "haste"))
        end_step(game, a)  # (it stays: Liliana sets up no end step)
        game.destroy(bear)
        game._check_state()
        self.assertIn(GRIZZLY, a.graveyard)


if __name__ == "__main__":
    unittest.main()
