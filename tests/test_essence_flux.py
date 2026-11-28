"""Essence Flux (#903 by EDHREC rank), from its real Oracle text: "Exile target creature you control, then return that card to the
battlefield under its owner's control. If it's a Spirit, put a +1/+1 counter on it." The second sentence folds into the `Flicker`
(`counter_if`, one `Follow` row): a Spirit comes back with a +1/+1 counter, a Bear without one."""

import unittest

from infernal_machine.game import CAST, Permanent
from tests.helpers import BEAR, choose, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

FLUX = REAL["Essence Flux"]
SPIRIT = real("Wisp", "{1}{W}", "Creature — Spirit", "", "1", "1")

# The guards these tests are there to catch (python tools/mutate.py tests.test_essence_flux).
MUTATIONS = [
    ("infernal_machine/game.py", '        if counter_if and counter_if.lower() in card.type_line.partition("\\u2014")[2].lower().split():',
     "        if counter_if:", "only a card of that type"),
]


def flux(card):
    game, players = table3()
    a = game.seats[0]
    creature = Permanent(card, sick=False)
    a.battlefield, a.hand = [creature] + lands(1), [FLUX]
    players[0].policy = choose(game, creature)
    game._perform(a, CAST + FLUX.name)
    run_stack(game)
    (returned,) = [p for p in a.battlefield if p.card is card]
    return returned is not creature, returned.counters.get("+1/+1", 0)


class EssenceFluxTests(unittest.TestCase):
    def test_it_is_playable(self):
        wording_unlocked(self, ["Essence Flux"])

    def test_a_spirit_returns_with_a_counter_and_a_bear_without(self):
        self.assertEqual((flux(SPIRIT), flux(BEAR)), ((True, 1), (True, 0)))


if __name__ == "__main__":
    unittest.main()
