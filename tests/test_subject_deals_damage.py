""""it deals N damage to any target" with the creature the trigger is about as the source (CR 120.3), from the cards' real Oracle text.
Dragon Tempest (#842 by EDHREC rank): "Whenever a Dragon you control enters, it deals X damage to any target, where X is the number of
Dragons you control." A second Dragon entering deals 2 to an opponent, and the damage comes from that Dragon (its lifelink gains its
controller 2); a Bear entering deals nothing. Extra Arms: "Whenever enchanted creature attacks, it deals 2 damage to any target."
Hawkeye, Trick Shot counts "the number of Heroes you control" (the plural read as Hero): entering with another Hero it deals 2. Stalking
Vengeance's "it deals damage equal to its power" stays unread ("its" would be read as the source's own power)."""

import unittest

from infernal_machine.game import Permanent
from tests.helpers import BEAR, attack_all, choose, enter, real, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Dragon Tempest", "Extra Arms", "Scourge of Valkas", "Hawkeye, Trick Shot"]
TEMPEST, ARMS = REAL["Dragon Tempest"], REAL["Extra Arms"]
DRAGON = real("Wyrm", "{4}{R}", "Creature — Dragon", "Flying, lifelink", "4", "4")

# The guards these tests are there to catch (python tools/mutate.py tests.test_subject_deals_damage).
MUTATIONS = [
    ("infernal_machine/effects/outcomes.py", '    if word.lower() == "heroes":', '    if False:', "Heroes is Hero"),
    ("infernal_machine/effects/triggers.py", "    if about_subject and subject_ok and _SUBJECT_DEALS.match(rest) and not any(",
     "    if False and not any(", "a watch trigger's \"it deals\""),
    ("infernal_machine/effects/families/life_and_damage.py",
     "            game.damage(target, game.amount(self.amount), source=item.subject)  # CR 120.3: the damaged creature is the source",
     "            game.damage(target, game.amount(self.amount), source=game.resolving_source)  # CR 120.3: the damaged creature is the source",
     "the creature is the source"),
]


class SubjectDealsDamageTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_dragon_tempest(self):
        game, players = table3()
        a, b, _ = game.seats
        players[0].policy = choose(game, b)
        a.battlefield = [Permanent(TEMPEST), Permanent(DRAGON)]
        enter(game, a, DRAGON)
        run_stack(game)
        self.assertEqual((b.life, a.life), (38, 42))
        enter(game, a, BEAR)
        run_stack(game)
        self.assertEqual(b.life, 38)

    def test_hawkeye_counts_heroes(self):
        game, players = table3()
        a, b, _ = game.seats
        players[0].policy = choose(game, b)
        a.battlefield = [Permanent(real("Sidekick", "{1}", "Creature \u2014 Human Hero", "", "1", "1"))]
        enter(game, a, REAL["Hawkeye, Trick Shot"])
        run_stack(game)
        self.assertEqual(b.life, 38)

    def test_extra_arms(self):
        game, players = table3(attack_all)
        a, b, _ = game.seats
        bear = Permanent(BEAR, sick=False)
        a.battlefield = [bear, Permanent(ARMS, attached_to=bear)]
        players[0].policy = lambda prompt, options: next((i for i, o in enumerate(options) if b.name in o), attack_all(prompt, options))
        game.combat.declare_attackers(a)
        run_stack(game)
        self.assertEqual(sum(40 - s.life for s in game.seats), 2)


if __name__ == "__main__":
    unittest.main()
