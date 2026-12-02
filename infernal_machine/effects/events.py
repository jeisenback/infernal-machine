"""The events a permanent's abilities can wait for, each declared once.

An event is declared with the rules text that names it ("Whenever you draw a card, ...") and, when the game announces it to
every permanent of a player instead of to one permanent, with the occurrence that sets it off and who hears it:

    declare("opponent_discard", re.compile(r"Whenever an opponent discards a card, (.+)", re.I),
            to="opponents", happens="discarded")

The game then only says that the occurrence happened (`Game.happened("discarded", seat)`), and every event declared for it
fires for whoever hears it. A new "Whenever ..." that an existing occurrence already covers needs a declaration here and
nothing in the game; a new occurrence needs one `happened` call where it happens.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

from .common import _SELF


# Which hearers an occurrence concerns, beyond who they are: (the permanent hearing it, the subject the occurrence is about, the facts the
# occurrence reported) -> whether it triggers. It replaced a string `needs` that `Game.happened` had a branch for (issue #439).
Accepts = Callable[[Any, Any, tuple[str, ...]], bool]


def fact(name: str) -> Accepts:
    """The occurrence reported `name` ("first": the first time this turn, "second", "extra")."""
    return lambda hearer, subject, facts: name in facts


_TRIBE_ATTACK = re.compile(r"Whenever you attack with one or more ((?-i:[A-Z][a-z]+))s, ", re.I)


def attacked_with_tribe(hearer: Any, subject: Any, facts: tuple[str, ...]) -> bool:
    """Hired Claw: "Whenever you attack with one or more Lizards": the attackers (`facts`: their subtypes) include the type it names."""
    found = _TRIBE_ATTACK.search(hearer.card.oracle_text)
    return found is not None and found[1].lower() in facts


def about_artifact(hearer: Any, subject: Any, facts: tuple[str, ...]) -> bool:
    """The subject is an artifact ("Whenever you activate an ability of an artifact")."""
    return subject is not None and "Artifact" in subject.card.type_line


def on_the_subject(hearer: Any, subject: Any, facts: tuple[str, ...]) -> bool:
    """The hearer is attached to the subject: only the Equipment (or Aura) on a creature hears what happens to it."""
    return subject is not None and hearer.attached_to is subject


@dataclass(frozen=True)
class Event:
    name: str
    text: re.Pattern  # the rules text; group 1 is what follows the comma
    to: str = "direct"  # "you": the player it happened to; "opponents": each of their opponents; "everyone": every player; "direct": the game triggers it itself
    happens: tuple[str, ...] = ()  # the occurrences that set it off (the event's own name when not given)
    accepts: Accepts | None = None  # which hearers it concerns, beyond who they are (see Accepts); None: all
    about_creature: bool = False  # it is about some other creature: there "it" and "that creature" mean that creature
    about_player: bool = False  # it is about what another player did: there "that player" and "they" mean that player
    host_gone: bool = False  # the enchanted or equipped creature is gone by the time it resolves
    maybe_player: bool = False  # it may be about "that player" (the one dealt damage); read as about the player only if that is needed


EVENTS: dict[str, Event] = {}
_HEARD: dict[str, list[Event]] = {}


def declare(name: str, text: re.Pattern, to: str = "direct", happens: str | tuple[str, ...] = (), accepts: Accepts | None = None,
            about_creature: bool = False, about_player: bool = False, host_gone: bool = False,
            maybe_player: bool = False) -> Event:
    occurrences = (happens,) if isinstance(happens, str) else tuple(happens)
    event = Event(name, text, to, occurrences or (name,), accepts, about_creature, about_player, host_gone, maybe_player)
    EVENTS[name] = event
    if to != "direct":
        for occurrence in event.happens:
            _HEARD.setdefault(occurrence, []).append(event)
    return event


def heard_on(occurrence: str) -> tuple[Event, ...]:
    """The events that `occurrence` sets off, in the order they were declared."""
    return tuple(_HEARD.get(occurrence, ()))


declare("enters", re.compile(rf"When(?:ever)? {_SELF} enters?(?: the battlefield)?, (.+)", re.I))  # "enter": The Sackville-Bagginses
declare("targeted", re.compile(rf"When(?:ever)? {_SELF} becomes the target of an? (?:spell|spell or ability), (.+)", re.I))
declare("cast_targeting_self", re.compile(rf"Whenever you cast a spell that targets {_SELF}, (.+)", re.I))  # Heroic; Caster._cast: once
# per spell, for each of the caster's own permanents it targets
declare("creature_targeted", re.compile(r"Whenever a creature you control becomes the target of a spell, (.+)", re.I), to="you",
        about_creature=True)  # Venerated Rotpriest: once for each creature the spell targets (casting.py)
declare("targeted_by_opponent", re.compile(rf"When(?:ever)? {_SELF} becomes the target of a spell an opponent controls, (.+)", re.I))  # Tectonic Giant
declare("valiant", re.compile(rf"Whenever {_SELF} becomes the target of a spell or ability you control for the first time each turn, (.+)",
                              re.I))  # Game._valiant
declare("commit_crime", re.compile(r"Whenever you commit a crime, (.+)", re.I), to="you")  # Game._targets_chosen: an opponent, what they
# control or a card in their graveyard was targeted
declare("activate_loyalty", re.compile(r"Whenever you activate a loyalty ability, (.+)", re.I), to="you",
        happens="loyalty_activated")  # Ajani Unrelenting: Game._activate
declare("library_to_graveyard", re.compile(r"When (?:CARDNAME|this card) is put into your graveyard from your library, (.+)", re.I))  # Narcomoeba
declare("class_level_2", re.compile(r"When this Class becomes level 2, (.+)", re.I))  # Game.class_level_up
declare("class_level_3", re.compile(r"When this Class becomes level 3, (.+)", re.I))
declare("cast_self", re.compile(r"When you cast this spell, (.+)", re.I))  # goes on the stack above the spell (Game._cast)
declare("dies", re.compile(rf"When(?:ever)? {_SELF} dies, (.+)", re.I))
declare("attacks", re.compile(rf"Whenever {_SELF} attacks, (.+)", re.I))
declare("attacks_alone", re.compile(rf"Whenever {_SELF} attacks alone, (.+)", re.I))  # Grunn, the Lonely King
declare("attacks_with_greater", re.compile(rf"Whenever {_SELF} attacks with another creature with greater power, (.+)", re.I))  # Training
# (CR 702.149a); Combat.declare_attackers: the powers as attackers are declared
declare("damaged", re.compile(rf"When(?:ever)? {_SELF} is dealt damage, (.+)", re.I))  # Enrage; Game.deal_damage
declare("becomes_monstrous", re.compile(rf"When(?:ever)? {_SELF} becomes monstrous, (.+)", re.I))  # Game.become_monstrous; x is N
declare("plus_counters_put", re.compile(rf"Whenever (?:one or more \+1/\+1 counters are put on|you put one or more \+1/\+1 counters on) "
                                     rf"{_SELF}, (.+)", re.I))  # (Exemplar of Light: "you put" is read as any player putting them)  # Game.put_counters,
# move_counters and _enter (CR 122.6: as it enters with them too); x is how many
declare("attacks_player", re.compile(rf"Whenever {_SELF} attacks an opponent, (.+)", re.I))
declare("blocks", re.compile(rf"Whenever {_SELF} blocks, (.+)", re.I))
declare("becomes_blocked", re.compile(rf"Whenever {_SELF} becomes blocked, (.+)", re.I))
declare("control_none", re.compile(r"When you control no (?:Islands|Swamps|Mountains|Forests|Plains), (.+)", re.I))  # a state trigger
# (CR 603.8): Dandân's "When you control no Islands, sacrifice this creature." (Game._state_triggers, not Game.trigger)
declare("attacks_unblocked", re.compile(rf"Whenever {_SELF} attacks and isn't blocked, (.+)", re.I),  # CR 509.1h: once blockers are declared
        maybe_player=True)  # "defending player" is the player it attacks (read as "that player", triggers.py)
declare("ally_attacks", re.compile(r"Whenever a creature you control attacks, (.+)", re.I), to="you", about_creature=True)
declare("attacked", re.compile(r"Whenever a creature attacks you, (.+)", re.I), to="you", about_creature=True)
declare("attacked_or_walker", re.compile(r"Whenever a creature attacks you or a planeswalker you control, (.+)", re.I),
        to="you", about_creature=True)
declare("transformed", re.compile(rf"When(?:ever)? {_SELF} transforms into (?:{_SELF}|[A-Z][^,]*), (.+)", re.I))
declare("enters_untapped", re.compile(rf"When {_SELF} enters untapped, (.+)", re.I))
declare("tapped_for_mana", re.compile(rf"Whenever you tap {_SELF} for mana, (.+)", re.I))  # Forbidden Orchard (CR 605.1b: a
# triggered ability with a target is not a mana ability, so it uses the stack); Payment._spend_mana
declare("leaves", re.compile(rf"When(?:ever)? {_SELF} leaves the battlefield, (.+)", re.I))
declare("tokens_created", re.compile(r"Whenever you create one or more creature tokens, (.+)", re.I), to="you")
declare("tokens_enter", re.compile(r"Whenever one or more tokens you control enter, (.+)", re.I), to="you")
declare("foretold", re.compile(r"Whenever you foretell a card, (.+)", re.I), to="you")  # Game._foretell
declare("draw", re.compile(r"Whenever you draw a card, (.+)", re.I), to="you", happens="drew")
declare("opponent_draw", re.compile(r"Whenever an opponent draws a card, (.+)", re.I),
        to="opponents", happens="drew", about_player=True)
declare("player_draw", re.compile(r"Whenever a player draws a card, (.+)", re.I),
        to="everyone", happens="drew", about_player=True)  # Spiteful Visions: "that player" is whoever drew
# Orcish Bowmasters: every draw but the one in their draw step
declare("opponent_extra_draw", re.compile(r"Whenever an opponent draws a card except the first one they draw in each of their draw steps, (.+)", re.I),
        to="opponents", happens="drew", accepts=fact("extra"), about_player=True)
declare("opponent_gain_life", re.compile(r"Whenever an opponent gains life, (.+)", re.I),
        to="opponents", happens="life_gained", about_player=True)
declare("opponent_plays_land", re.compile(r"Whenever an opponent plays a land, (.+)", re.I),
        to="opponents", happens="land_played", about_player=True)  # Burgeoning: Game._land_played
declare("opponent_lose_life", re.compile(r"Whenever an opponent loses life, (.+)", re.I),
        to="opponents", happens="life_lost", about_player=True)
declare("become_monarch", re.compile(r"Whenever you become the monarch, (.+)", re.I), to="you", happens="became_monarch")
declare("opponent_become_monarch", re.compile(r"Whenever an opponent becomes the monarch, (.+)", re.I),
        to="opponents", happens="became_monarch", about_player=True)
declare("discard", re.compile(r"Whenever you discard a card, (.+)", re.I), to="you", happens="discarded")
declare("discard_creature", re.compile(r"Whenever you discard a creature card, (.+)", re.I), to="you", happens="discarded",
        accepts=fact("creature"))  # Hashaton: the card discarded is carried ("that card")
declare("exile_library_graveyard", re.compile(
        r"Whenever one or more cards are put into exile from your library and/or your graveyard, (.+)", re.I), to="you")
declare("discard_nonland", re.compile(r"Whenever you discard one or more nonland cards, (.+)", re.I),
        to="you", happens="discarded_nonland")
declare("discard_some", re.compile(r"Whenever you discard one or more cards, (.+)", re.I),
        to="you", happens="discarded_some")  # Inti, Seneschal of the Sun: once for the cards discarded together
declare("opponent_discard", re.compile(r"Whenever an opponent discards a card, (.+)", re.I),
        to="opponents", happens="discarded", about_player=True)
declare("opponent_search", re.compile(r"Whenever an opponent searches their library, (.+)", re.I),
        to="opponents", happens="searched", about_player=True)
declare("opponent_sacrifice_creature", re.compile(r"Whenever an opponent sacrifices a creature, (.+)", re.I))
declare("second_draw", re.compile(r"Whenever you draw your second card each turn, (.+)", re.I),
        to="you", happens="drew", accepts=fact("second"))
declare("third_draw", re.compile(r"When you draw your third card in a turn, (.+)", re.I),
        to="you", happens="drew", accepts=fact("third"))  # Sneaky Snacker, which hears it from the graveyard (Game.draw)
declare("combat_damage_to_player", re.compile(rf"When(?:ever)? {_SELF} deals combat damage to a player, (.+)", re.I), maybe_player=True)
declare("combat_damage_to_player_or_walker", re.compile(rf"When(?:ever)? {_SELF} deals combat damage to a player or planeswalker, (.+)", re.I),
        maybe_player=True)  # Psychic Frog
declare("upkeep", re.compile(r"At the beginning of your upkeep, (.+)", re.I))
declare("end_step", re.compile(r"At the beginning of your end step, (.+)", re.I))
declare("each_upkeep", re.compile(r"At the beginning of each upkeep, (.+)", re.I))
declare("each_player_upkeep", re.compile(r"At the beginning of each player's upkeep, (.+)", re.I), about_player=True)  # Seizan: whose upkeep it is
declare("each_end_step", re.compile(r"At the beginning of (?:each|the) end step, (.+)", re.I))
declare("combat", re.compile(r"At the beginning of combat on your turn, (.+)", re.I))
declare("each_main", re.compile(r"At the beginning of each of your main phases, (.+)", re.I))  # Frontier Siege: the first and the second
declare("opponent_lost_one", re.compile(r"Whenever one or more opponents each lose exactly 1 life, (.+)", re.I))  # Ob Nixilis, Captive Kingpin
declare("opponent_combat", re.compile(r"At the beginning of combat on each opponent's turn, (.+)", re.I), about_player=True)  # Citadel Siege
declare("each_combat", re.compile(r"At the beginning of each combat, (.+)", re.I))  # Unnatural Growth: every player's combat
declare("gain_life", re.compile(r"Whenever you gain life, (.+)", re.I), to="you", happens="life_gained")
declare("lose_life", re.compile(r"Whenever you lose life, (.+)", re.I), to="you", happens="life_lost")
declare("exploits", re.compile(rf"When(?:ever)? {_SELF} exploits a creature, (.+)", re.I))  # the Exploit keyword (Game.exploit)
declare("sacrifice_creature", re.compile(r"Whenever you sacrifice a creature, (.+)", re.I))
declare("sacrifice_permanent", re.compile(r"Whenever you sacrifice a permanent, (.+)", re.I))  # Juri, Master of the Revue
declare("counter_spell", re.compile(r"Whenever a spell or ability you control counters a spell, (.+)", re.I), to="you",
        happens="countered_spell")  # Baral, Chief of Compliance: Game.counter, by the resolving spell or ability (a copy countered too)
declare("sacrifice_nontoken_type", re.compile(r"Whenever you sacrifice a nontoken (?-i:[A-Z][a-z]+), (.+)", re.I))  # Ashling, the Limitless:
# the sacrificed permanent is the subject (Game._leave_together)
declare("ally_combat_damage", re.compile(r"Whenever a creature you control deals combat damage to (?:a player|an opponent), (.+)", re.I),
        about_creature=True)  # (Coastal Piracy: "an opponent" is the same, since your creatures deal combat damage only to opponents)  # (the
# player dealt damage is carried: Grenzo, Havoc Raiser's "that player" in a mode)
declare("self_or_enchanted_combat_damage",  # Calix, Guided by Fate
        re.compile(rf"Whenever {_SELF} or an enchanted creature you control deals combat damage to a player, (.+)", re.I))
declare("combat_damage_to_you", re.compile(r"Whenever a creature deals combat damage to you, (.+)", re.I), to="you",
        happens="combat_damaged")  # The Cabbage Merchant: the player dealt the damage hears it
declare("combat_damage_to_your_opponent", re.compile(r"Whenever a creature deals combat damage to one of your opponents, (.+)", re.I),
        to="opponents", happens="combat_damaged", about_creature=True)  # Gix, Yawgmoth Praetor: any creature, the player's opponents hear it
declare("ally_noncombat_damage", re.compile(r"Whenever a source you control deals noncombat damage to an opponent, (.+)", re.I), about_creature=True)  # Niv-Mizzet, Visionary
declare("paired_damage_opponent", re.compile(rf"As long as {_SELF} is paired with another creature, each of those creatures has "
                                              r"\"Whenever this creature deals damage to an opponent, (.+?)\"", re.I), about_creature=True, about_player=True)  # Tandem Lookout (Soulbond)
declare("dinosaur_damaged", re.compile(r"Whenever a Dinosaur you control is dealt damage, (.+)", re.I), about_creature=True)  # Wrathful Raptors; x is the damage
declare("modified_combat_damage", re.compile(r"Whenever a modified creature you control deals combat damage to a player, (.+)", re.I),
        about_creature=True)  # Kodama of the West Tree (modified: CR 700.9)
declare("token_combat_damage", re.compile(r"Whenever a creature token you control deals combat damage to a player, (.+)",
                                      re.I), about_creature=True)
declare("host_attacks", re.compile(r"Whenever (?:equipped|enchanted) creature attacks, (.+)", re.I), about_creature=True)
declare("attack_with_two", re.compile(r"Whenever you attack with two or more creatures, (.+)", re.I))
declare("attack_with_three", re.compile(r"When(?:ever)? you attack with three or more creatures, (.+)", re.I))  # Legion's Landing
declare("attack_alone", re.compile(r"Whenever (?:you attack with a creature alone|a creature you control attacks alone), (.+)", re.I),
        to="you", about_creature=True)
declare("conjure", re.compile(r"Whenever you conjure one or more cards, (.+)", re.I), to="you")
declare("proliferate", re.compile(r"When(?:ever)? you proliferate, (.+)", re.I), to="you")  # Voidwing Hybrid: "When"
declare("enchanted_attack", re.compile(r"Whenever one or more creatures that are enchanted by an Aura you control attack, (.+)", re.I))
declare("creatures_attack", re.compile(r"Whenever (?:one or more creatures you control attack|you attack), (.+)", re.I))
declare("type_attack", re.compile(r"Whenever one or more (?-i:[A-Z][a-z]+)s you control attack, (.+)", re.I))  # The Ur-Dragon: x is how many of
# that type attack (Combat.declare_attackers)
declare("tribe_attack", re.compile(r"Whenever you attack with one or more (?-i:[A-Z][a-z]+)s, (.+)", re.I), to="you",
        accepts=attacked_with_tribe)  # Hired Claw
declare("opponents_noncombat_damage", re.compile(r"Whenever one or more opponents are dealt noncombat damage, (.+)", re.I))  # Master of Barbs
declare("opponent_attacks", re.compile(r"Whenever an opponent attacks with creatures, (.+)", re.I), about_player=True)
declare("opponent_attacks_you", re.compile(r"Whenever an opponent attacks you and/or one or more planeswalkers you control, (.+)", re.I),
        about_player=True)  # Cunning Rhetoric: once a combat, if any creature attacks its controller or their planeswalkers
declare("opponent_owned_enters", re.compile(r"Whenever a nonland permanent an opponent owns enters the battlefield under your control, (.+)",
                                            re.I), about_creature=True)  # Brainstealer Dragon: the permanent is the subject
declare("activate_x", re.compile(r"Whenever you activate an ability with \{X\} in its activation cost, (.+)", re.I), to="you")
# Rings of Brighthearth and kin: any activated ability that isn't a mana ability, which the game raises as "activated" (the ability is `spell`)
declare("activate_any", re.compile(r"Whenever you activate an ability, if it isn't a mana ability, (.+)", re.I), to="you", happens="activated")
declare("activate_artifact", re.compile(r"Whenever you activate an ability of an artifact, if it isn't a mana ability, (.+)", re.I),
        to="you", happens="activated", accepts=about_artifact)
declare("activate_host", re.compile(r"Whenever an ability of equipped creature is activated, if it isn't a mana ability, (.+)", re.I),
        to="you", happens="activated", accepts=on_the_subject)  # only the Equipment attached to the creature hears it
declare("other_attacks_two", re.compile(r"Whenever another player attacks with two or more creatures, (.+)", re.I), about_player=True)
declare("opponent_creatures_combat_damage_you", re.compile(r"Whenever one or more creatures an opponent controls deal combat damage to you, "
                                                     r"(.+)", re.I), about_player=True)  # Norn's Decree: that opponent is the player
declare("player_attacks_poisoned", re.compile(r"Whenever a player attacks, if one or more players being attacked are poisoned, (.+)", re.I),
        about_player=True)  # Norn's Decree: fired only when one is (CR 603.4); the attacking player is the player
declare("enchanted_player_upkeep", re.compile(r"At the beginning of enchanted player's upkeep, (.+)", re.I),
        about_player=True)  # Curse of the Bloody Tome: Game, on the Curses on the player whose upkeep it is; "that player" is them
declare("enchanted_player_attacked", re.compile(r"Whenever enchanted player is attacked, (.+)", re.I))  # Curse of Opulence: combat.py,
# once for each Curse on each player attacked (not a planeswalker of theirs)
declare("attacks_opponent", re.compile(r"Whenever a player attacks one of your opponents, (.+)", re.I), about_player=True)  # x: the seat attacked
declare("cycle", re.compile(r"Whenever you cycle (?:a|another) card, (.+)", re.I), to="you", happens="cycled")
declare("cycle_or_discard", re.compile(r"Whenever you cycle or discard (?:a|another) card, (.+)", re.I),
        to="you", happens=("cycled", "discarded"))
declare("scry_or_surveil", re.compile(r"Whenever you scry or surveil, (.+)", re.I), to="you", happens=("scried", "surveilled"))
declare("scry", re.compile(r"Whenever you scry, (.+)", re.I), to="you", happens="scried")
declare("surveil", re.compile(r"Whenever you surveil, (.+)", re.I), to="you", happens="surveilled")
declare("draw_step", re.compile(r"At the beginning of your draw step, (.+)", re.I), to="you", happens="draw_step")
declare("other_draw_step", re.compile(r"At the beginning of each (?:other player's|opponent's) draw step, (.+)", re.I),
        to="opponents", happens="draw_step", about_player=True)
declare("each_draw_step", re.compile(r"At the beginning of each player's draw step, (.+)", re.I),
        to="everyone", happens="draw_step", about_player=True)  # Howling Mine, Kami of the Crescent Moon: "that player" is whose step it is
declare("opponent_upkeep", re.compile(r"At the beginning of each opponent's upkeep, (.+)", re.I), about_player=True)
declare("opponent_end_step", re.compile(r"At the beginning of (?:each|an) opponent's end step, (.+)", re.I), about_player=True)
declare("graveyard_leave", re.compile(r"Whenever one or more cards leave your graveyard, (.+)", re.I), to="you")
declare("instant_sorcery_left_graveyard", re.compile(r"Whenever an instant or sorcery card leaves your graveyard, (.+)", re.I),
        to="you")  # Murktide Regent: once for each such card (Game._left_graveyard)
declare("any_sacrifice", re.compile(r"Whenever a player sacrifices a permanent, (.+)", re.I))
declare("coin_flip_won", re.compile(r"Whenever a player wins a coin flip, (.+)", re.I))  # Game.flip_coin: Okaun, Zndrsplt
declare("other_sacrifice", re.compile(r"Whenever a player sacrifices another permanent, (.+)", re.I))
declare("host_dies", re.compile(r"When(?:ever)? (?:enchanted|equipped) creature dies, (.+)", re.I), host_gone=True)
declare("host_combat_damage", re.compile(r"Whenever (?:enchanted|equipped) creature deals combat damage to a player, (.+)", re.I), about_creature=True, about_player=True)
declare("host_damage", re.compile(r"Whenever (?:enchanted|equipped) creature deals damage, (.+)", re.I))  # Spirit Link: x is the damage
declare("deals_damage", re.compile(rf"Whenever {_SELF} deals damage, (.+)", re.I))  # Exalted Angel: x is the damage (Game.damage)
declare("host_damage_opponent", re.compile(r"Whenever (?:enchanted|equipped) creature deals damage to an opponent, (.+)", re.I),
        about_creature=True, about_player=True)  # Curiosity: any damage, to an opponent of the Aura's controller
declare("host_combat_damage_opponent", re.compile(r"Whenever (?:enchanted|equipped) creature deals combat damage to an opponent, (.+)", re.I),
        about_creature=True, about_player=True)  # Sleeper's Robe
declare("put_into_graveyard", re.compile(rf"When {_SELF} is put into a graveyard from the battlefield, (.+)", re.I))
declare("first_life_loss", re.compile(r"Whenever you lose life for the first time each turn, (.+)", re.I),
        to="you", happens="life_lost", accepts=fact("first"))
declare("creatures_combat_damage", re.compile(r"Whenever one or more creatures you control deal combat damage to a player, (.+)",
                                          re.I))
declare("creatures_combat_damage_players", re.compile(r"Whenever one or more creatures you control deal combat damage to one or more "
                                                  r"players, (.+)", re.I))  # Contaminant Grafter: once, however many players were hit
declare("zero_power_combat_damage", re.compile(r"Whenever one or more creatures you control with base power 0 deal combat damage "
                                           r"to a player, (.+)", re.I))
declare("pumped_combat_damage", re.compile(r"Whenever one or more creatures you control each with power greater than its base power deals? "
                                           r"combat damage to a player, (.+)", re.I))  # Kutzil, Malamet Exemplar: combat.py
declare("artifact_creatures_combat_damage", re.compile(r"Whenever one or more artifact creatures you control deal combat damage to a "
                                                   r"player, (.+)", re.I))  # Thopter Spy Network
declare("tokens_combat_damage", re.compile(r"Whenever one or more creature tokens you control deal combat damage to a player, "
                                       r"(.+)", re.I))
declare("first_life_gain", re.compile(r"Whenever you gain life for the first time each turn, (.+)", re.I),
        to="you", happens="life_gained", accepts=fact("first"))
declare("opponent_second_draw", re.compile(r"Whenever an opponent draws their second card each turn, (.+)", re.I),
        to="opponents", happens="drew", accepts=fact("second"), about_player=True)
declare("turned_face_up", re.compile(rf"(?:When(?:ever)?|As) {_SELF} is turned face up, (.+)", re.I))  # Morph: see Game.turn_face_up
declare("unlock_door", re.compile(r"When you unlock this door, (.+)", re.I))  # a Room's door: see Game.unlock_door
declare("first_main", re.compile(r"At the beginning of your first main phase, (.+)", re.I))
declare("second_main", re.compile(r"At the beginning of (?:your second main phase|each of your postcombat main phases), (.+)", re.I))  # Tymna the Weaver
