"""Two target kinds, from the cards' real Oracle text: "Destroy target creature with flying." (Plummet; "creature without flying": Pit Trap's
"attacking creature without flying") and "Destroy target artifact or land." (Demolish). Both were understood by the targeting already;
the parser's `_PERMANENT_KIND` now reads them. Plummet is offered the Bird and a Bear given flying this turn, not a plain Bear; Demolish a
land and an artifact, not a creature. 59 cards whose only gap these were are fully playable."""

import unittest

from infernal_machine.effects.spells import spell_effects
from infernal_machine.game import CAST, Modifier, Permanent
from tests.helpers import BEAR, choose, lands, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Air Servant", "Demolish", "Herald of the Sun", "Pit Trap", "Plummet", "Thornado"]
PLUMMET, DEMOLISH = REAL["Plummet"], REAL["Demolish"]
BIRD = real("Bird", "{1}{U}", "Creature — Bird", "Flying", "1", "1")
RELIC = real("Relic", "{1}", "Artifact", "")

# The guards these tests are there to catch (python tools/mutate.py tests.test_target_kinds_flying).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", '                   r"| with(?:out)? (?:flying|reach|defender|trample|deathtouch|haste|vigilance))?)")',
     '                   r"")?)")', "with flying"),
    ("infernal_machine/effects/outcomes.py", "|artifact or enchantment|artifact or creature|artifact or land\"", "|artifact or enchantment|artifact or creature\"",
     "artifact or land"),
]


def targets(game, card, seat):
    (effect,) = spell_effects(card) or []
    return [t for _, t in game.target_options(effect.target, seat) if isinstance(t, Permanent)]


class TargetKindTests(unittest.TestCase):
    def test_every_card_with_them_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_plummet_takes_a_flier(self):
        game, players = table3()
        a, b, _ = game.seats
        bird, bear, flown = Permanent(BIRD), Permanent(BEAR), Permanent(BEAR)
        b.battlefield = [bird, bear, flown]
        game.modify_until_end_of_turn(flown, Modifier(keywords=frozenset({"flying"})))
        offered = targets(game, PLUMMET, a)
        a.battlefield, a.hand = lands(2), [PLUMMET]
        players[0].policy = choose(game, bird)
        game._perform(a, CAST + PLUMMET.name)
        run_stack(game)
        self.assertEqual((offered, bird in b.battlefield), ([bird, flown], False))

    def test_demolish_takes_an_artifact_or_a_land(self):
        game, _ = table3()
        a, b, _ = game.seats
        relic, bear, land = Permanent(RELIC), Permanent(BEAR), lands(1)[0]
        b.battlefield = [relic, bear, land]
        self.assertEqual(targets(game, DEMOLISH, a), [relic, land])


if __name__ == "__main__":
    unittest.main()
