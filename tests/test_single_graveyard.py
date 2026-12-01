"""Several target cards from a single graveyard (issue #933), from the cards' real Oracle text: Shred Memory's "Exile up to four target
cards from a single graveyard." is "Exile target card from a graveyard." once for each target, each a different card (CR 115.3), every
one after the first from the graveyard of the first. With cards in two graveyards, the ones in the other graveyard are never offered.
The cards whose only gap this was are fully playable."""

import unittest

from infernal_machine.game import CAST
from tests.helpers import BEAR, OGRE, SHRINE, lands, pick, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Arashin Sunshield", "Carrion Beetles", "Decompose", "Digsite Conservator", "Ebony Charm", "Famished Ghoul", "Griffnaut Tracker",
         "Rag Dealer", "Rapid Decay", "Scarab Feast", "Shred Memory"]
SHRED = REAL["Shred Memory"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_single_graveyard).
MUTATIONS = [
    ("infernal_machine/casting.py", '''                       and not (getattr(effect, "same_graveyard", False) and isinstance(o[1], g.GraveyardTarget)''',
     '''                       and not (False and isinstance(o[1], g.GraveyardTarget)''', "only from the first card's graveyard"),
]


def shred(*labels):
    """Seat 1 has a Bear and an Ogre in its graveyard, seat 2 a Shrine; seat 0 casts Shred Memory taking the cards labelled `labels`,
    in order (else the first option offered)."""
    game, players = table3()
    a, b, c = game.seats
    b.graveyard, c.graveyard = [BEAR, OGRE], [SHRINE]
    a.hand, a.battlefield = [SHRED], lands(2)
    players[0].policy = pick(*labels)
    game._perform(a, CAST + SHRED.name)
    run_stack(game)
    return b, c


class SingleGraveyardTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_exiles_both_cards_of_one_graveyard_and_not_the_other(self):
        b, c = shred("Bear", "Ogre")
        self.assertEqual((b.graveyard, b.exile, c.graveyard), ([], [BEAR, OGRE], [SHRINE]))

    def test_after_the_shrine_no_card_of_the_other_graveyard_is_offered(self):
        b, c = shred("Shrine", "Bear", "Ogre")
        self.assertEqual((b.graveyard, c.exile), ([BEAR, OGRE], [SHRINE]))


if __name__ == "__main__":
    unittest.main()
