"""Curses: "Enchant player" (CR 303.4), from the cards' real Oracle text. Curse of Opulence is cast on a player and stays attached to
them; "Whenever enchanted player is attacked, create a Gold token. Each opponent attacking that player does the same." gives its
controller a Gold token, and the opponent attacking that player one too. An attack on another player sets nothing off, and a Curse on a
player who has left the game is put into its owner's graveyard (CR 704.5m). The bot puts a Curse on an opponent, not on itself.
Curse of the Bloody Tome's "At the beginning of enchanted player's upkeep, that player mills two cards." mills the enchanted player at
their upkeep, and no one at another player's."""

import unittest

from infernal_machine.bot import BotPlayer
from infernal_machine.cards import Deck
from infernal_machine.game import CAST, TARGET_PROMPT, Permanent
from tests.helpers import BEAR, FOREST, begin, choose, lands, run_stack, table3, wording_unlocked
from tests.real import REAL

CARDS = ["Curse of Disturbance", "Curse of Opulence", "Curse of the Bloody Tome", "Curse of Verbosity", "Curse of Vitality",
         "Gild", "The First Iroan Games"]  # (these two only lacked the Gold token, CR 111.10)
OPULENCE, TOME = REAL["Curse of Opulence"], REAL["Curse of the Bloody Tome"]

# The guards these tests are there to catch (python tools/mutate.py tests.test_curses).
MUTATIONS = [
    ("infernal_machine/combat.py", "                    if permanent.enchanted_player is not None and any(d is permanent.enchanted_player for d in attacked.values()):",
     "                    if permanent.enchanted_player is not None:", "only when the enchanted player is attacked"),
    ("infernal_machine/effects/families/combat_and_pump.py", "            if id(seat) in attackers and not seat.lost:",
     "            if not seat.lost:", "only the opponents attacking that player"),
    ("infernal_machine/game.py", "                            and not permanent.enchanted_player.lost:", "                            and True:",
     "it leaves with its player"),
    ("infernal_machine/game.py", "                    if self.step == \"upkeep\" and permanent.enchanted_player is seat:  # a Curse on the player whose upkeep it is",
     "                    if self.step == \"upkeep\" and permanent.enchanted_player is not None:  # a Curse on the player whose upkeep it is",
     "only at the enchanted player's upkeep"),
    ("infernal_machine/bot.py", '''                and aura_kind(card) != "player"  # a Curse goes on an opponent''', "", "the bot curses an opponent"),
]


def attack_seat(index):
    """Policy: attack with everything, the player in seat `index`."""
    def policy(prompt, options):
        return next((i for i, o in enumerate(options) if f"(seat {index})" in o), 0)
    return policy


def cursed(on):
    """Seat 0 casts Curse of Opulence on seat `on`; seats 1 and 2 each have a Bear."""
    game, players = table3()
    a, b, c = game.seats
    b.battlefield, c.battlefield = [Permanent(BEAR)], [Permanent(BEAR)]
    a.hand, a.battlefield = [OPULENCE], lands(1)
    players[0].policy = choose(game, game.seats[on])
    game._perform(a, CAST + OPULENCE.name)
    run_stack(game)
    return game, players


def golds(seat):
    return sum(p.card.name == "Gold" for p in seat.battlefield)


class CurseTests(unittest.TestCase):
    def test_every_card_with_it_is_playable(self):
        wording_unlocked(self, CARDS)

    def test_it_stays_on_the_player(self):
        game, _ = cursed(1)
        [curse] = [p for p in game.seats[0].battlefield if p.card is OPULENCE]
        game._check_state()
        self.assertEqual((curse.enchanted_player, curse.attached_to, game.on_battlefield(curse)), (game.seats[1], None, True))

    def test_attacking_the_enchanted_player_gives_both_a_gold(self):
        game, players = cursed(1)
        players[2].policy = attack_seat(1)
        game.active = 2
        game.combat.declare_attackers(game.seats[2])
        run_stack(game)
        self.assertEqual([golds(s) for s in game.seats], [1, 0, 1])

    def test_attacking_another_player_does_nothing(self):
        game, players = cursed(1)
        players[2].policy = attack_seat(0)
        game.active = 2
        game.combat.declare_attackers(game.seats[2])
        run_stack(game)
        self.assertEqual([golds(s) for s in game.seats], [0, 0, 0])

    def test_it_leaves_with_its_player(self):
        game, _ = cursed(1)
        game.seats[1].lost = True
        game._check_state()
        self.assertEqual(game.seats[0].graveyard, [OPULENCE])

    def test_the_bloody_tome_mills_the_enchanted_player_at_their_upkeep(self):
        game, _ = table3()
        a, b, c = game.seats
        a.battlefield = [Permanent(TOME, enchanted_player=b)]
        for seat in game.seats:
            seat.library = [FOREST] * 5
        for seat in (b, c):  # (each player's upkeep in turn)
            game.active = seat.index
            begin(game, "upkeep", seat)
        self.assertEqual([len(s.library) for s in game.seats], [5, 3, 5])

    def test_the_bot_curses_an_opponent(self):
        bot = BotPlayer("A", Deck([BEAR], [OPULENCE, FOREST], []))
        bot.notify({"event": "seat", "seat": 0, "name": "A", "life": 40})
        options = ["Player: A (seat 0)", "Player: B (seat 1)", "Player: C (seat 2)"]
        self.assertNotEqual(bot.choose(TARGET_PROMPT(OPULENCE.name), options), 0)

if __name__ == "__main__":
    unittest.main()
