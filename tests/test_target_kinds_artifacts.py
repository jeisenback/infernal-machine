"""Three more target kinds the targeting read already and the parser's `_PERMANENT_KIND` now does, from the cards' real Oracle text:
"Destroy target noncreature artifact." (Crush), "Destroy target noncreature permanent." (Bramblecrush, Primal Command's "Put target
noncreature permanent on top of its owner's library") and "{1}{R}: Target artifact creature gets +1/+0 until end of turn." (Pia Nalaar).
Against a Relic, a Golem (an artifact creature), a Bear, an enchantment and a land, Crush is offered the Relic, Bramblecrush every
noncreature permanent, and Pia Nalaar's ability the Golem. 24 cards whose only gap these were are fully playable."""

import unittest

from infernal_machine.effects import activated_abilities
from infernal_machine.effects.spells import spell_effects
from infernal_machine.game import Permanent
from tests.helpers import BEAR, lands, real, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Bramblecrush", "Crush", "Mold Shambler", "Pia Nalaar", "Primal Command"]
CRUSH, BRAMBLECRUSH, PIA = REAL["Crush"], REAL["Bramblecrush"], REAL["Pia Nalaar"]
RELIC = real("Relic", "{1}", "Artifact", "")
GOLEM = real("Golem", "{3}", "Artifact Creature — Golem", "", "3", "3")
SHRINE = real("Shrine", "{1}{W}", "Enchantment", "")

# The guards these tests are there to catch (python tools/mutate.py tests.test_target_kinds_artifacts).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", 'r"|noncreature artifact|artifact creature|noncreature permanent"', 'r"|noncreature artifact"',
     "artifact creature and noncreature permanent"),
    ("infernal_machine/effects/outcomes.py", 'r"|noncreature artifact|artifact creature|noncreature permanent"', 'r"|artifact creature|noncreature permanent"',
     "noncreature artifact"),
]


class ArtifactTargetKindTests(unittest.TestCase):
    def test_every_card_with_them_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_each_is_offered_only_its_kind(self):
        game, _ = table3()
        a, b, _ = game.seats
        relic, golem, bear, shrine, land = Permanent(RELIC), Permanent(GOLEM), Permanent(BEAR), Permanent(SHRINE), lands(1)[0]
        b.battlefield = [relic, golem, bear, shrine, land]

        def offered(kind):
            return [t for _, t in game.target_options(kind, a) if isinstance(t, Permanent)]

        (crush,), (bramble,) = spell_effects(CRUSH) or [], spell_effects(BRAMBLECRUSH) or []
        pump = next(e for ability in activated_abilities(PIA) for e in ability.effects if getattr(e, "target", None))
        self.assertEqual((offered(crush.target), offered(bramble.target), offered(pump.target)),
                         ([relic], [relic, shrine, land], [golem]))


if __name__ == "__main__":
    unittest.main()
