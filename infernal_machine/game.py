"""Commander game: setup, mulligans and the turn/priority loop.

Players act only through the Player protocol, so TCP and local players are
interchangeable. Actions so far: play a land, cast a spell (including your
commander, with commander tax), and pass priority. Mana comes from lands and
from permanents with simple mana abilities. Spells use the stack; instants and
sorceries do what the effects package understands of their rules text, and permanents'
other rules text is not implemented yet.
"""

from __future__ import annotations

import dataclasses
import functools
import itertools
import operator
import random
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Callable, TypeVar

from .analysis import is_land
from .cards import Card, Deck, has_keyword, shown_type_line
from .formats import COMMANDER, Format
from . import characteristics
from .characteristics import LOSES, LOSES_HEXPROOF, MINUS, PLUS, Modifier, source_qualities
from .combat import Attack, Combat
from . import casting
from .zones import (CAST_PLOTTED, PLOT, PLOTTED, CAST_EXILE, CAST_GRAVEYARD, CAST_PARAGON, CAST_PERMIT, CAST_TOP, EXILE, GRAVEYARD, LIBRARY, MILLED, PARAGON, PERMITS, PLAY_EXILE, PLAY_GRAVEYARD,
                    PLAY_PARAGON, PLAY_TOP, ZONE_PLAYS)
from .effects.common import colors_spent
from .effects import (HEXPROOF_FROM_COLOR, instant_loyalty, vehicle_crew, devotion_god, exiled_abilities_kind, opposes_searches, CastEncodedCopy, apply_copy_changes, copy_of, CopyChanges, Draw, EVENTS, Quantity, MorphCost, ReturnWithCounter, heard_on, morph_of, is_room, room_view, rules_lines, CANT_ATTACK, CANT_BLOCK, CANT_CREW, LOSES_ALL, NO_ACTIVATING, NO_ACTIVATING_NONMANA, NO_ACTIVATING_TAP, NO_UNTAP, PROTECTION_CHOSEN, ActivatedAbility, NinjutsuEnter, AlternativeCost, AttachAura, EntersTapped, GiveBack, Modal,
                      activates_as_though_haste, Amount, Condition, GraveyardCast, MassFilter, TriggeredAbility, WardCounter,
                      replacement_effects, temporary_clone_keyword, is_class, class_view, is_leveler, leveler_view, keeps_its_protection_aura, spares_your_attachments, granted_triggers, is_clone_line, copies_per_sacrifice, graveyard_statics, aura_controls, saga_chapters, granted_abilities, group_activated_grants, untaps_in_other_untap_steps, suspend_of, clone_rule, CloneRule, chooses_card_name, chooses_siege_mode, heals_before_damage, equip_target_discount, free_first_equip, free_equip_while, storied, your_turn_creature, chooses_creature_type, granted_creature_types, chooses_basic_land_type, enters_by_discarding_land, is_chosen_type_itself, annihilator_of, toxic_of, dredge_of, day_night_face, ninjutsu_of, sneak_of, foretell_of, plot_of, disturb_of, gift_of, FISH, OCTOPUS, SQUIRREL, PayToReturnSelf, ReturnThisFromGraveyard, Backup, encore_cost, embalm_cost, eternalize_cost, eternalize_discards, unearth_cost, damage_prevention, damage_modifiers, DamageModifier, rules_statics, CLUE, FOOD, TREASURE, madness_cost, miracle_cost, fused, bestow_aura, line_effects, ThroneOfTheDeadThree, activated_abilities, cycling, hand_abilities, chooses_color, color_choice_excludes, may_skip_untap, kicked_effects, attached_abilities, aura_kind, enters_tapped_rule, reconfigure_cost, cumulative_upkeep, devour, echo_cost, reanimation_aura, enters_prepared, enters_with_counters, unleashes, riots, amplify_of, has_sunburst, extra_votes, graveyard_casts, is_aftermath, graveyard_permission, top_of_library, TopOfLibrary, grants_escape, CastExiledCopy, no_max_hand_size, begins_on_battlefield, begins_with_luck, hand_size_counter, power_toughness_amount, players_have_no_max_hand, entering_counters_amount,
                      SacrificeSelf,
                      printed_protection, protection_tokens, ward_cost, ward_fields,
                      filter_mana_ability, mana_spent_trigger, spell_effects, static_abilities, target_kind,
                      triggered_abilities, binding)
from .effects.targets import DEAD_SOURCE, DEAD_SUBJECT, PLAYER, PREVIOUS_TARGET, SOURCE, SOURCE_AND_SUBJECT, SUBJECT
from .undercity import ROOMS, START
from . import filters
from .creature_types import CREATURE_TYPES
from .filters import has_type, parse_filter, subtypes_of
from .mana import Cost, cost_of, parse_cost
from .payment import ManaPayer, ManaSource, Payment
from .player import Player
from .prompts import PRIORITY_PROMPT, PromptKind

_T = TypeVar("_T")

STARTING_LIFE = 40
LOOP_CHECK_AFTER = 1000  # stack resolutions in one priority round after which the game state is compared from one resolution to the next (see LoopDraw)
BOARD_LIMIT = 300  # permanents in play, all players together, past which a game is ended as a draw (see BoardLimitReached)
HAND_SIZE = 7
STEPS = [
    "untap",
    "upkeep",
    "draw",
    "main1",
    "beginning_of_combat",
    "declare_attackers",
    "declare_blockers",
    "combat_damage",
    "end_of_combat",
    "main2",
    "end",
    "cleanup",
]
NO_PRIORITY_STEPS = {"untap", "cleanup"}  # CR 502.4, 514.3
PASS = "Pass"
PLAY_LAND = "Play land: "
CAST = "Cast: "
CAST_COMMANDER = "Cast commander: "
ENCORE = "Encore: "  # followed by the card's name
_COLOR_LETTERS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}
EVERYTHING = 10**9  # more damage than there will ever be: "prevent all damage"
SHUFFLED = "library_shuffled"  # where a card goes when it is shuffled into its owner's library instead of a graveyard
ETERNALIZE = "Eternalize: "  # followed by the card's name
EMBALM = "Embalm: "  # followed by the card's name
UNEARTH = "Unearth: "  # followed by the card's name
SUSPEND = "Suspend: "  # followed by the card's name
COMPANION = "Companion: "  # followed by the companion's name: pay {3} and put it into the hand from outside the game
FORETELL = "Foretell: "  # followed by the card's name: pay {2} and exile it face down from the hand
CAST_DISTURB = "Cast with disturb: "  # followed by the card's name: its back face, from the graveyard
CAST_FORETOLD = "Cast foretold: "  # followed by the card's name: cast from exile for its foretell cost, on a later turn
FORETELL_COST = "{2}"
COMPANION_COST = "{3}"
NINJUTSU = "Ninjutsu: "  # followed by the card's name: return an unblocked attacker, and it comes in attacking in its place
GIFT_PROMPT = PromptKind("gift", "Promise a gift with ")  # followed by the card's name; options: no gift, or one opponent to give it to
NINJUTSU_PROMPT = PromptKind("ninjutsu", "Return which unblocked attacker to hand for ninjutsu with ")  # followed by the card's name
SNEAK = "Sneak: "  # followed by the card's name: cast it for its sneak cost, returning an unblocked attacker (CR 702.190a)
SNEAK_PROMPT = PromptKind("sneak", "Return which unblocked attacker to hand to sneak ")  # followed by the card's name
FOREVER = 10**9  # the last turn of a permission that does not run out (a card on an adventure)
CAST_PREPARED = "Cast prepared: "  # a copy of a prepared creature's spell
IMPRINT_PROMPT = PromptKind("imprint", "Exile which card from your hand? ")
CHOOSE_EXILED_PROMPT = PromptKind("choose_exiled", "Choose one of the exiled cards to play")
AMASS_PROMPT = PromptKind("amass", "Put the counters on which Army? ")
MOX_DIAMOND_PROMPT = PromptKind("mox_diamond", "Discard which land to put it onto the battlefield? ")
MANA_COLOR_PROMPT = PromptKind("mana_color", "Which color of mana? ")
REVEAL_CHOSEN_PROMPT = PromptKind("reveal_chosen", "Reveal it and put it into your hand? ")
CYCLE = "Cycle: "
ACTIVATE_HAND = "Activate from hand: "  # followed by the card's name: "{U/R}{U/R}, Discard this card: ..." (Magma Opus)
ACTIVATE_COMMAND = "Activate from the command zone: "  # followed by the card's name: "{1}{G}{W}{U}: Put Derevi onto the battlefield from the command zone."
ACTIVATE_GRAVEYARD = "Activate from graveyard: "  # followed by the card's name: "{B}{G}: Return this card from your graveyard to the battlefield tapped."
REVEAL_PROMPT = PromptKind("reveal", "Reveal a card from your hand for ")  # followed by the land's name
SHOCK_PROMPT = PromptKind("shock", "Pay life so it enters untapped? ")  # followed by the land's name
ACTIVATE = "Activate: "  # followed by "<permanent label>: <ability text>"
UNLOCK = "Unlock: "  # followed by "<door name> of <Room label>": pay a locked door's mana cost (a sorcery-speed special action)
COMMANDER_TAX = 2  # CR 903.8
PERMANENT_TYPES = ("Artifact", "Battle", "Creature", "Enchantment", "Land", "Planeswalker")
KEEP_PROMPT = PromptKind("keep", "Keep this hand?")
OPENING_PROMPT = PromptKind("opening", "Begin the game with this on the battlefield: ")  # followed by the card's name
HAND_EXILE_PROMPT = PromptKind("hand_exile", "Exile a card from your hand for ")  # Gemstone Caverns; options: the cards in hand
BOTTOM_PROMPT = PromptKind("bottom", "Put a card on the bottom of your library")
SHUFFLE_BACK_PROMPT = PromptKind("shuffle_back", "Choose a card from your graveyard to shuffle into your library")  # options: cards, then DONE
LEARN_PROMPT = PromptKind("learn", "Learn: a Lesson from outside the game, or discard a card to draw a card")  # options: lessons, the rummage, "Nothing"
SECOND_OR_BOTTOM_PROMPT = PromptKind("second_or_bottom", "Second from the top or the bottom of your library for ")  # followed by its name
DISCARD_PROMPT = PromptKind("discard", "Discard down to hand size")
DISCARD_CARD_PROMPT = PromptKind("discard_card", "Choose a card to discard")  # options are card names
CHOOSE_DISCARD_PROMPT = PromptKind("choose_discard", "Choose a card from their hand to discard")  # options are card names
TARGET_PROMPT = PromptKind("target", "Choose a target for ")  # followed by the spell's name
NO_MORE_TARGETS = "No more"  # the last option when "up to that many" targets are chosen one at a time
SEARCH_PROMPT = PromptKind("search", "Choose a basic land to put onto the battlefield")
SEARCH_OPTIONAL_PROMPT = PromptKind("search_optional", "Search your library for a basic land?")
COMMAND_ZONE_PROMPT = PromptKind("command_zone", "Move your commander to the command zone?")  # options: "Command zone", then the zone it's going to
OPTIONAL_PROMPT = PromptKind("optional", "Use this ability of ")  # followed by the source's name
ROLL_AGAIN_PROMPT = PromptKind("roll_again", "Roll again for ")  # Delina, Wild Mage: followed by the source's name; options YES_NO
X_PROMPT = PromptKind("x", "Choose X for ")  # followed by the spell's name; options are "0", "1", ...
SPLIT_HAND_PROMPT = PromptKind("split_hand", "Put which card into your hand? ")
SPLIT_BOTTOM_PROMPT = PromptKind("split_bottom", "Put which card on the bottom of your library? ")
MANIFEST_DREAD_PROMPT = PromptKind("manifest_dread", "Manifest which card? ")  # the other goes to the graveyard
DANCE_PROMPT = PromptKind("dance", "Exile the top card of your library? ")  # followed by "(N exiled, total mana value M)"; Yes or No
DANCE_CAST_PROMPT = PromptKind("dance_cast", "Cast for free: ")  # followed by the card's name; Yes or No
TURN_UP = "Turn face up: "  # followed by the manifested creature's label
CAST_FUSED = "Cast fused: "  # Fuse (CR 702.102): followed by the split card's name, both halves cast as one spell from the hand
CAST_FACE_DOWN = "Cast face down: "  # Morph, Megamorph and Disguise: followed by the card's name
FACE_DOWN = Card(name="Face-down creature", mana_cost="{3}", cmc=3.0, type_line="Creature", power="2", toughness="2")
FACE_DOWN_DISGUISED = dataclasses.replace(FACE_DOWN, oracle_text="Ward {2}")  # Disguise: a face-down creature with ward {2}
PUT_FROM_HAND_PROMPT = PromptKind("put_from_hand", "Put a card from your hand onto the battlefield: ")
RETURN_CHOSEN_PROMPT = PromptKind("return_chosen", "Return which card from your graveyard? ")
DECLINE = "Don't"
EACH_CARD_TYPE = "each card type"  # a look's card type: one card of each type may be taken (Atraxa, Grand Unifier)
CARD_TYPES = ("artifact", "battle", "creature", "enchantment", "instant", "land", "planeswalker", "sorcery")  # CR 205.2a


def _nonland_types(card: Card) -> list[str]:
    """The nonland card types of `card`, from its type line ("Artifact Creature": artifact, creature)."""
    words = card.type_line.partition("\u2014")[0].lower().split()
    return [t for t in CARD_TYPES if t != "land" and t in words]
GRAVEYARD_CAST_PROMPT = PromptKind("graveyard_cast", "Cast which spell from your graveyard? ")  # Bilbo
DECLINE_CAST = "Don't cast"
CHOOSE_COLOR_PROMPT = PromptKind("choose_color", "Choose a color for ")  # followed by the card's name; white, blue, black, red, green
KAROO_PROMPT = PromptKind("karoo", "Return a land or sacrifice ")  # followed by the card's name; the last option is SACRIFICE_IT
SACRIFICE_IT = "Sacrifice it"
CHOOSE_SIEGE_PROMPT = PromptKind("choose_siege", "Choose Khans or Dragons for ")  # followed by the Siege's name; options: Khans, Dragons
CHOOSE_LAND_TYPE_PROMPT = PromptKind("choose_land_type", "Choose a basic land type for ")  # followed by the land's name; Plains, Island, Swamp, Mountain, Forest
WISH_PROMPT = PromptKind("wish", "Put into your hand for ")  # followed by the source's name; options: "<card> (outside the game)", "<card> (exile)", "Nothing"
CHOOSE_NAME_PROMPT = PromptKind("choose_name", "Choose a card name for ")  # followed by the card's name; options are the names in view
CHOOSE_SOURCE_PROMPT = PromptKind("choose_source", "Choose the source whose next damage to you is prevented by ")  # Circle of Protection
CHOOSE_TYPE_PROMPT = PromptKind("choose_type", "Choose a creature type for ")  # followed by the card's name; options are the types, most common first
_PRIMES = frozenset({2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97})
CLONE_PROMPT = PromptKind("clone", "Choose what to copy for ")  # followed by the card's name; the last option is NOT_A_COPY
NOT_A_COPY = "Don't copy anything"
CREW_PROMPT = PromptKind("crew", "Choose a creature to tap to crew ")  # followed by the Vehicle's name
PROLIFERATE_PROMPT = PromptKind("proliferate", "Proliferate: choose a permanent")
DONE = "Done"
STACK_TARGET_KINDS = {  # what "Change the target of target ..." can be aimed at: (which spells or abilities, given their lone target
    # and the permanent whose ability this is; whether they need a lone target)
    "spell with a single target": (lambda item, target, me: not item.ability, True),
    "spell or ability with a single target": (lambda item, target, me: True, True),
    "activated ability with a single target": (lambda item, target, me: isinstance(item.ability, ActivatedAbility), True),
    "instant or sorcery spell with a single target": (lambda item, target, me: not item.ability and bool(
        re.search(r"\b(Instant|Sorcery)\b", item.card.type_line)), True),
    "spell that targets only a player": (lambda item, target, me: not item.ability and isinstance(target, Seat), True),
    "spell that targets only a single creature": (lambda item, target, me: not item.ability and isinstance(target, Permanent)
                                                  and "Creature" in target.card.type_line, True),
    "spell that targets only this creature": (lambda item, target, me: not item.ability and target is me, True),
    "spell or ability that targets only this creature": (lambda item, target, me: target is me, True),
    "spell or ability": (lambda item, target, me: True, False),  # Deflecting Swat, Spellskite
}
MORPH_RETURN_PROMPT = PromptKind("morph_return", "Return which permanent to turn face up ")  # followed by the creature's name
CHANGE_WHICH_PROMPT = PromptKind("change_which", "Change which target of ")  # followed by the spell's name
NO_TARGET = "No target"  # the choice that leaves out an "up to one target"
SACRIFICE_PROMPT = PromptKind("sacrifice", "Choose a creature to sacrifice")
EXILE_CHOICE_PROMPT = PromptKind("exile_choice", "Choose what to exile for ")  # followed by the spell's name; options are your permanents
EXPLOIT_PROMPT = PromptKind("exploit", "Exploit: choose a creature to sacrifice for ")  # followed by the exploiting creature's name
NO_EXPLOIT = "Don't sacrifice a creature"
PAIR_PROMPT = PromptKind("pair", "Soulbond: pair ")  # followed by the creature's name
NO_PAIR = "Don't pair"
SACRIFICE_COST_PROMPT = PromptKind("sacrifice_cost", "Choose what to sacrifice for ")  # followed by the spell's name
RETURN_COST_PROMPT = PromptKind("return_cost", "Choose what to return to its owner's hand for ")  # Daze; followed by the spell's name
BLIGHT_PROMPT = PromptKind("blight", "Choose a creature to blight for ")  # followed by the spell's name; options are your creatures
DISCARD_COST_PROMPT = PromptKind("discard_cost", "Choose a card to discard for ")  # followed by the ability's source
EXILE_COST_PROMPT = PromptKind("exile_cost", "Choose a card to exile from your graveyard for ")  # followed by the ability's source
COST_PROMPT = PromptKind("cost", "Choose how to cast ")  # followed by the spell's name; options: "Pay {2}{U}{U}", then alternative costs
ENTWINE_PROMPT = PromptKind("entwine", "Pay the entwine cost for ")  # followed by the spell's name; options: YES_NO
MADNESS_PROMPT = PromptKind("madness", "Cast it for its madness cost: ")  # followed by the card's name; options: YES_NO
MIRACLE_PROMPT = PromptKind("miracle", "Cast it for its miracle cost: ")  # followed by the card's name; options: YES_NO
BUYBACK_PROMPT = PromptKind("buyback", "Pay the buyback cost for ")  # followed by the spell's name; options: YES_NO
SYLVAN_PROMPT = PromptKind("sylvan", "Draw two additional cards with Sylvan Library? ")  # options: Yes, No
DREDGE_PROMPT = PromptKind("dredge", "Dredge instead of drawing a card? ")  # options: Draw a card, then one per card that can be dredged
SYLVAN_CHOOSE_PROMPT = PromptKind("sylvan_choose", "Choose a card you drew this turn: ")  # asked twice, for the two cards
SYLVAN_PAY_PROMPT = PromptKind("sylvan_pay", "Pay life for it or put it on top of your library: ")  # followed by the card's name
LEGEND_PROMPT = PromptKind("legend", "Keep which legendary permanent named ")  # followed by the name; the permanents with that name
ENCODE_PROMPT = PromptKind("encode", "Encode on a creature you control: ")  # followed by the card's name; the creatures, then DECLINE
REBOUND_PROMPT = PromptKind("rebound", "Cast it again with rebound: ")  # followed by the card's name; options: YES_NO
FREE_TOP = "cast the top card free"  # Planetarium of Wan Shi Tong's "Do this only once each turn", kept in Permanent.activated_turn
COMMANDER_FREE_PROMPT = PromptKind("commander_free", "Cast your commander without paying its mana cost")  # names, then NONE_TAKEN
VILLAINOUS_PROMPT = PromptKind("villainous", "Face a villainous choice from ")  # followed by the card's name; the two options' texts
PUT_LAND_PROMPT = PromptKind("put_land", "Put a land onto the battlefield from among the exiled cards")  # land names, then NONE_TAKEN
PARADIGM_PROMPT = PromptKind("paradigm", "Cast a copy with paradigm: ")  # followed by the card's name; options: YES_NO
SPLICE_PROMPT = PromptKind("splice", "Splice onto the Arcane spell: ")  # followed by the spliced card's name; options: YES_NO
KICKER_PROMPT = PromptKind("kicker", "Pay the kicker cost for ")  # followed by the spell's name; options: YES_NO
MULTIKICKER_PROMPT = PromptKind("multikicker", "Choose how many times to kick ")  # followed by the spell's name; options are "0", "1", ...
PITCH_PROMPT = PromptKind("pitch", "Choose a card to exile from your hand")
ESCAPE_PROMPT = PromptKind("escape", "Choose a card to exile from your graveyard")
VOTE_PROMPT = PromptKind("vote", "Vote: ")  # followed by the source's name; options are the choices, or permanent labels
VENTURE_PROMPT = PromptKind("venture", "Venture into the Undercity: choose the next room")  # options are room names
THRONE_PROMPT = PromptKind("throne", "Throne of the Dead Three: choose a creature")  # options are card names
UNLESS_PROMPT = PromptKind("unless", "Pay to stop ")  # followed by the triggering card's name; options: "Pay {1}", "Don't pay"
PROTECTION_PROMPT = PromptKind("protection", "Choose a color for protection: ")  # followed by the source's name; options are the five colors
WARD_PROMPT = PromptKind("ward", "Pay the ward cost to keep ")  # followed by the spell's or source's name; options: "Pay {2}", "Don't pay"
COLOR_NAMES = {"W": "white", "U": "blue", "B": "black", "R": "red", "G": "green"}
COLOR_LETTERS = {name: letter for letter, name in COLOR_NAMES.items()}
DAMAGE_ORDER_PROMPT = PromptKind("damage_order", "Choose the order the damage is changed in: ")  # followed by who is dealt it; options are the orders, least damage first
MODE_PROMPT = PromptKind("mode", "Choose a mode for ")  # followed by the spell's name; options are the modes, then DONE_MODES once enough are chosen
DONE_MODES = "Done choosing modes"
SEARCH_CARD_PROMPT = PromptKind("search_card", "Choose a card to search for")  # options are card names
SEARCH_LAND_PROMPT = PromptKind("search_land", "Choose a land to put onto the battlefield")
SEARCH_LAND_HAND_PROMPT = PromptKind("search_land_hand", "Choose a land to put into your hand")
SCRY_PROMPT = PromptKind("scry", "Scry: ")  # followed by the card's name; options are KEEP_ON_TOP and PUT_ON_BOTTOM
SURVEIL_PROMPT = PromptKind("surveil", "Surveil: ")  # options are KEEP_ON_TOP and PUT_IN_GRAVEYARD
EXPLORE_PROMPT = PromptKind("explore", "Explore: ")  # followed by the nonland card's name; options are KEEP_ON_TOP and PUT_IN_GRAVEYARD
ORDER_TOP_PROMPT = PromptKind("order_top", "Put on top next")  # options are card names; asked while two or more cards stay on top
PUT_ATTACHMENT_PROMPT = PromptKind("put_attachment", "Put an Aura or Equipment onto the battlefield")  # options are card names, then NONE_TAKEN
EQUIP_PROMPT = PromptKind("equip", "Attach it to which creature? ")  # followed by the Equipment's name; the last option leaves it unattached
CAST_FREE_PROMPT = PromptKind("cast_free", "Cast an Aura spell from among the exiled cards without paying its mana cost")  # then NONE_TAKEN
SHOW_AND_TELL_PROMPT = PromptKind("show_and_tell", "Put a card from your hand onto the battlefield")  # Show and Tell; then NONE_TAKEN
PUT_PERMANENT_PROMPT = PromptKind("put_permanent", "Put a nonland permanent card onto the battlefield")  # then NONE_TAKEN to stop
SET_ASIDE_PROMPT = PromptKind("set_aside", "Choose a nonland card exiled this way; it can't be cast")
UNLEASH_PROMPT = PromptKind("unleash", "Unleash: enter with a +1/+1 counter? ")  # then the card's name; it can't block while it has one
UNLEASHED, NOT_UNLEASHED = "Enter with a +1/+1 counter", "Enter without it"
AMPLIFY_PROMPT = PromptKind("amplify", "Amplify: reveal a card that shares a creature type with ")  # then the card's name; cards, then AMPLIFY_DONE
AMPLIFY_DONE = "Reveal no more"
RIOT_PROMPT = PromptKind("riot", "Riot: a +1/+1 counter or haste for ")  # then the card's name; options: RIOT_COUNTER, RIOT_HASTE
RIOT_COUNTER, RIOT_HASTE = "Enter with a +1/+1 counter", "It gains haste"
KINSHIP_PROMPT = PromptKind("kinship", "Reveal the top card of your library for kinship with ")  # then the source's name: Reveal or not
CAST_FREE_EXILED_PROMPT = PromptKind("cast_free_exiled", "Cast a spell from among the other exiled cards without paying its mana cost")  # then NONE_TAKEN
CHOOSE_EXILED_WITH_PROMPT = PromptKind("choose_exiled_with", "Choose a card exiled with this permanent")
EVIDENCE_PROMPT = PromptKind("evidence", "Exile a card from your graveyard to collect evidence for ")  # followed by the spell's name; options are cards, then EVIDENCE_NONE
EVIDENCE_NONE = "Don't collect evidence"
EXILE_NAME_PROMPT = PromptKind("exile_name", "Exile a card from an opponent's graveyard, and every card with its name, for ")  # followed by the spell's name
EXILE_TYPE_PROMPT = PromptKind("exile_type", "Exile a card of this type from your graveyard: ")  # followed by the card type; then NONE_TAKEN
CAST_COPIES_PROMPT = PromptKind("cast_copies", "Cast one of the copies without paying its mana cost")  # Uldaros Theorix; followed by the mana value left; then NONE_TAKEN
TEAMWORK_PROMPT = PromptKind("teamwork", "Tap a creature for teamwork for ")  # followed by the spell's name; options are creatures, then TEAMWORK_NONE
TEAMWORK_NONE = "Don't use teamwork"
ASSIST_PROMPT = PromptKind("assist", "Ask a player to assist with ")  # then the spell's name; options: ASSIST_NONE, then the other players
ASSIST_NONE = "No one"
ASSIST_PAY_PROMPT = PromptKind("assist_pay", "How much generic mana to pay for ")  # then the spell's name; options: "0", "1", ...
CRAFT_PROMPT = PromptKind("craft", "Exile an artifact to craft ")  # followed by the source's name; options are permanents and graveyard cards
CAST_EXILED_TOP_PROMPT = PromptKind("cast_exiled_top", "Cast the exiled card? ")  # Chandra, Torch of Defiance; followed by its name; Yes or No
HARMONIZE_PROMPT = PromptKind("harmonize", "Tap a creature to pay less for ")  # followed by the spell's name; options are creatures, then HARMONIZE_NONE
HARMONIZE_NONE = "Tap none"
PUNISHER_PROMPT = PromptKind("punisher", "Lose life, sacrifice or discard for ")  # Rottenmouth Viper; followed by the source's name
SACRIFICE_DISCOUNT_PROMPT = PromptKind("sacrifice_discount", "Sacrifice how many permanents, {1} less each, to cast ")  # Rottenmouth Viper; followed by the spell's name; options are "0", "1", ...
SCAPESHIFT_PROMPT = PromptKind("scapeshift", "Sacrifice how many lands for ")  # followed by the spell's name; options are "0", "1", ...
CASUALTY_PROMPT = PromptKind("casualty", "Sacrifice a creature for casualty, to copy ")  # then the spell's name; options: CASUALTY_NONE, then creatures
CASUALTY_NONE = "Don't sacrifice"
CONSPIRE_PROMPT = PromptKind("conspire", "Tap a creature that shares a color with it, to conspire and copy ")  # then the spell's name; CONSPIRE_NONE first, then creatures
CONSPIRE_NONE = "Don't conspire"
SACRIFICE_COPIES_PROMPT = PromptKind("sacrifice_copies", "Sacrifice how many creatures to copy ")  # followed by the spell's name; options are "0", "1", ...
LOOK_PROMPT = PromptKind("look", "Take a card from the top of your library")  # options are card names, then NONE_TAKEN if optional
NONE_TAKEN = "Take none"
PUT_CREATURE_PROMPT = PromptKind("put_creature", "Put a creature card from your hand onto the battlefield")  # options are card names, then NONE_TAKEN
RETURN_CARD_PROMPT = PromptKind("return_card", "Return which card from your graveyard: ")  # followed by the kind of card; options are card names
KEEP_ON_TOP, PUT_ON_BOTTOM, PUT_IN_GRAVEYARD = "Keep on top", "Put on the bottom", "Put into your graveyard"
MAX_TARGETS = 30  # a bound on "any number of target ..."
MAX_X = 30  # stop looking for a bigger affordable X here
YES_NO = ["Yes", "No"]
LIFE_X_PROMPT = PromptKind("life_x", "Pay how much life (X) for ")  # followed by the spell's name; options are the numbers
REMOVE_AMONG_PROMPT = PromptKind("remove_among", "Remove a counter from ")  # followed by the ability's source; Tekuthal's cost
REMOVE_COUNTER_PROMPT = PromptKind("remove_counter", "Remove a counter to draw a card? ")  # followed by the permanent's name
ATTACH_PROMPT = PromptKind("attach", "Attach it to the new token? ")  # followed by the Aura's name
UNSUSPECT_PROMPT = PromptKind("unsuspect", "Have it become no longer suspected: ")  # followed by the creature's name; Yes/No
SUSPECT_PROMPT = PromptKind("suspect", "Suspect ")  # followed by the creature's name; Yes/No (Rubblebelt Braggart)
DESTROY_EQUIPMENT_PROMPT = PromptKind("destroy_equipment", "Destroy all Equipment attached to ")  # followed by the creature; Yes/No
ATTACH_EQUIPMENT_PROMPT = PromptKind("attach_equipment", "Attach an Equipment you control to ")  # followed by the creature; options: none, or one
NO_EQUIPMENT = "Don't attach one"
MAY_PAY_PROMPT = PromptKind("may_pay", "Pay the cost for ")  # followed by the source's name; options are "Pay <cost>" and "Don't pay"
DRAW_UP_TO_PROMPT = PromptKind("draw_up_to", "How many cards do you draw? ")
SACRIFICE_DRAW_PROMPT = PromptKind("sacrifice_draw", "Sacrifice a permanent to draw cards? ")
SHARE_SACRIFICE_PROMPT = PromptKind("share_sacrifice", "Sacrifice a permanent that shares a card type, for ")  # the source's name; Yes or No
LOOT_PROMPT = PromptKind("loot", "Discard a card to draw a card? ")
MAY_DISCARD_PROMPT = PromptKind("may_discard", "Discard a card for ")  # followed by the source's name; options are Yes and No
EXPLORE_TAKE_PROMPT = PromptKind("explore_take", "Reveal and take ")  # Explore the Vastlands: followed by "a land card" or "an instant or sorcery card"
CHAIN_COPY_PROMPT = PromptKind("chain_copy", "Copy this spell: ")  # Chain of Smog, Chain of Vapor: followed by the spell's name
CHAIN_COPY_OPTIONS = ["No", "Yes"]  # "No" first: a player who takes the first option (the smoke tests, a bot) ends the chain
DISCARD_UNLESS_PROMPT = PromptKind("discard_unless", "Discard a card (one of the named kind is enough)")  # options are the hand's cards
DISCARD_OR_SACRIFICE_PROMPT = PromptKind("discard_or_sacrifice", "Discard a card or sacrifice a land to draw? ")  # Highway Robbery
DISCARD_A_CARD, SACRIFICE_A_LAND, DO_NEITHER = "Discard a card", "Sacrifice a land", "Neither"
PUT_ATTACKING_PROMPT = PromptKind("put_attacking", "Put which creature card onto the battlefield attacking? ")
SHUFFLE_PROMPT = PromptKind("shuffle", "Shuffle your library? ")
DEVOUR_PROMPT = PromptKind("devour", "Devour: sacrifice which creature to ")  # followed by the creature's name; the last option is DEVOUR_DONE
DEVOUR_DONE = "Done"
REPLICATE_PROMPT = PromptKind("replicate", "Choose how many times to replicate ")  # followed by the spell's name; options are "0", "1", ...
PILE_PROMPT = PromptKind("pile", "Put which pile into the graveyard? ")  # an opponent chooses; the options are the piles
SEPARATE_PROMPT = PromptKind("separate", "Put into which pile: ")  # followed by the card's name; the options are the two piles
PILE_TAKE_PROMPT = PromptKind("pile_take", "Put which pile into your hand? ")  # the options are the two piles
PILE_GIVE_PROMPT = PromptKind("pile_give", "Which pile goes into the hand of ")  # followed by the player's name; the options are the piles
PILE_CAST_PROMPT = PromptKind("pile_cast", "Cast a spell from the pile for free? ")  # the options are the cards, then "None"
EXILE_FROM_TOP_PROMPT = PromptKind("exile_from_top", "Exile which card from among them? ")  # The Key to the Vault; then NONE_TAKEN
CASCADE_PROMPT = PromptKind("cascade", "Cast for free (cascade): ")  # followed by the card's name; Yes or No
DISCOVER_PROMPT = PromptKind("discover", "Cast for free (discover), or else put into your hand: ")  # the card's name; Yes casts it
DELVE_PROMPT = PromptKind("delve", "Exile which card from your graveyard to pay for ")  # followed by the spell's name
UPKEEP_PROMPT = PromptKind("upkeep", "Pay the cumulative upkeep of ")  # followed by the permanent's name; Yes or No (No sacrifices it)
PUT_BACK_PROMPT = PromptKind("put_back", "Put which card from your hand on top of your library? ")
BOTTOM_FROM_HAND_PROMPT = PromptKind("bottom_from_hand", "Put a card from your hand on the bottom of your library")  # options: cards, then DONE
WHEEL_PROMPT = PromptKind("wheel", "Discard your hand and draw a new hand? ")
HIDEAWAY_PROMPT = PromptKind("hideaway", "Hide away a card for ")  # followed by the permanent's name; options: the top cards
HIDEAWAY_PLAY_PROMPT = PromptKind("hideaway_play", "Play the hidden card for free: ")  # followed by its name; options: "Play it", "Don't"
UNTAP_PROMPT = PromptKind("untap", "Untap during your untap step: ")  # followed by the permanent's name; options: "Untap", "Leave tapped"
TAP_OR_UNTAP_PROMPT = PromptKind("tap_or_untap", "Tap or untap ")  # followed by the creature's name
POISON_LIMIT = 10  # CR 704.5c


_CREATURE_TYPE_SET = frozenset(CREATURE_TYPES)  # Conspiracy


class _Epoch:
    """A counter that moves whenever anything `Game._board_view` depends on changes: which permanents and graveyard cards there are
    and where, what card a permanent is, and what it is attached to. The view is reused while the counter stands still. It is shared by
    every game in the process, which only means a change in one game also makes another rebuild its view."""
    n = 0


def _bumping(method_name: str):
    method = getattr(list, method_name)

    def changed(self, *args, **kwargs):
        _Epoch.n += 1
        return method(self, *args, **kwargs)

    changed.__name__ = method_name
    return changed


class _Tracked(list):
    """A list that moves the epoch counter on every change: the battlefield and the graveyard of a seat."""
    __slots__ = ()


for _method in ("append", "extend", "insert", "remove", "pop", "clear", "sort", "reverse",
                "__setitem__", "__delitem__", "__iadd__", "__imul__"):
    setattr(_Tracked, _method, _bumping(_method))


@dataclass(eq=False)
class Permanent:
    card: Card
    tapped: bool = False
    sick: bool = False  # entered since its controller's last untap step
    entered_turn: int | None = None  # the turn it came onto the battlefield ("that entered this turn")
    entered_with: list["Permanent"] = field(default_factory=list, repr=False)  # the tokens created at the same time, itself included (Kambal)
    damage: int = 0
    deathtouched: bool = False  # dealt damage by a source with deathtouch (CR 704.5h)
    loyalty: int | None = None
    loyalty_turn: int | None = None  # turn a loyalty ability was last activated (CR 606.3)
    counters: dict[str, int] = field(default_factory=dict)  # "+1/+1" -> 2
    until_end_of_turn: list[Modifier] = field(default_factory=list)
    until_next_turn: list[Modifier] = field(default_factory=list)  # "until your next turn": ends as its controller's turn begins
    activated_turn: dict[str, int] = field(default_factory=dict)  # ability text -> turn last activated
    triggered_turn: dict[str, int] = field(default_factory=dict)  # ability text -> turn last triggered (once-a-turn ones)
    resolved_turn: dict[str, tuple[int, int]] = field(default_factory=dict)  # ability text -> (turn, times it resolved that turn)
    locked_while_tapped: bool = False  # Braided Net: its activated abilities can't be activated for as long as it remains tapped
    loses_abilities_while: "Permanent | None" = None  # The Wondrous Wasp: it has no abilities for as long as this one stays (Game.strip_while)
    last_controller: "Seat | None" = None  # who controlled it when it left the battlefield
    last_auras: dict[int, int] = field(default_factory=dict)  # when it died: how many Auras each seat (by index) had on it
    last_power: int = 0  # its power just before it left (CR 608.2h: last known information)
    owner: "Seat | None" = None  # whose card it is; None means its controller (the usual case)
    attached_to: "Permanent | None" = None  # the permanent this Equipment or Aura is attached to
    enchanted_player: "Seat | None" = None  # a Curse's "Enchant player": the player it is attached to (CR 303.4), never `attached_to`
    paired: "Permanent | None" = None  # Soulbond: the creature it is paired with (each points at the other)
    held_from_hand: list = field(default_factory=list)  # (owner seat, card) exiled from a hand until this leaves (Mesmeric Fiend)
    linked_exile: list = field(default_factory=list)  # (owner seat, card) exiled "until this leaves the battlefield"
    exiled_with: list = field(default_factory=list)  # (owner seat, card) this permanent's abilities exiled for good
    playable_exile: "Card | None" = None  # Unstable Amulet: the card it exiled last, playable "until you exile another card with this"
    kicked: int = 0  # how many times its kicker cost was paid when it was cast
    kickers: tuple[str, ...] = ()  # the mana kicker costs paid, once per payment
    regeneration: int = 0  # regeneration shields, which last until end of turn
    real_card: "Card | None" = None  # a Clone's own card, while it is a copy of something else; a Class's whole card
    level: int = 1  # a Class's level
    extra_counters: int = 0  # +1/+1 counters it enters with besides its own (Opal Palace's rider)
    control_origin: "Seat | None" = None  # who controlled it before a control-change effect took it
    control_aura: "Permanent | None" = None  # the Aura (Control Magic) that holds control of it
    control_keeper: "Permanent | None" = None  # Roil Elemental: control lasts for as long as its controller controls this permanent
    keeper_any_controller: bool = False  # Sower of Temptation: ... for as long as that permanent remains on the battlefield
    control_eot: bool = False  # control changes back at end of turn (Threaten)
    original: "Card | None" = None  # a crewed Vehicle's real card, while it is an artifact creature
    reconfigured: "Card | None" = None  # an Equipment creature's real card, while it is attached (and not a creature)
    vehicled: "Card | None" = None  # Swift Reconfiguration: the real card, while an Aura makes it a Vehicle artifact (Game._vehicles)
    ungodded: "Card | None" = None  # a Theros god's real card, while its controller's devotion is too low for it to be a creature
    attacked_turn: int | None = None  # the last turn it attacked
    lured_turn: int = 0  # the turn all creatures able to block it have to ("All creatures able to block target creature this turn do so.")
    must_block_turn: int = 0  # the turn it has to block if able ("Target creature blocks this turn if able.")
    defender_ok_turn: int = 0  # the turn it can attack as though it didn't have defender (Skyclave Squid)
    must_block_what: "Permanent | None" = None  # ... that creature in particular ("blocks this creature this turn if able")
    vow_of: "Seat | None" = None  # Promise of Loyalty: while it has a vow counter it can't attack this player
    escaped: bool = False  # cast with escape: "escapes with two +1/+1 counters on it" (Woe Strider)
    encoded: list[Card] = field(default_factory=list)  # Cipher (CR 702.99a): cards exiled encoded on it; its combat damage casts copies
    delved_spells: int = 0  # the instant and sorcery cards its delve exiled (Murktide Regent)
    turn_up_cost: "MorphCost | None" = None  # Morph, Megamorph, Disguise: what it costs to turn it face up (a manifested card pays its own mana cost)
    megamorph: bool = False  # it gets a +1/+1 counter when it is turned face up
    doors: tuple[str, ...] = ()  # a Room: the names of its unlocked doors (its `card` reads as only those; the whole card is `real_card`)
    cast: bool = False  # it came from a spell that was cast ("When it enters, if you cast it")
    mana_types_spent: tuple[frozenset[str], ...] = ()  # the types each mana spent to cast it could be (Deceit: "if {U}{U} was spent to cast it")
    blitzed: bool = False  # Blitz, Jaxis's copy: it has haste and "When this creature dies, draw a card." (CR 702.152a)
    rioted: bool = False  # Riot, its controller chose haste as it entered: it has haste for as long as it stays (CR 702.136a)
    returns_when_dies: int = 0  # Malakir Rebirth: the turn it gained "When this creature dies, return it to the battlefield tapped"
    returns_with_counter: str = ""  # Undying Malice: "... with a +1/+1 counter on it" (the kind of counter it comes back with)
    animated_until: int | None = None  # Karn, the Great Creator: animated "until your next turn", the index of the seat whose turn ends it
    skips_next_untap: bool = False  # "It doesn't untap during its controller's next untap step." (Sleep of the Dead)
    harnessed: bool = False  # an Infinity Stone that was harnessed: its \u221e ability works
    suspected: bool = False  # CR 701.60: it has menace and can't block until it leaves the battlefield
    monstrous: bool = False  # CR 701.37b: it stays monstrous until it leaves the battlefield
    awakened: bool = False  # a land awakened into a 0/0 Elemental creature with haste for good (CR 702.113a): `original` is the land
    earthbent: bool = False  # a land earthbent into a creature for good: `original` is the land, and it returns tapped when it dies or is exiled
    chosen_type: str | None = None  # "As this enters, choose a creature type." (Patchwork Banner)
    chosen_color: str | None = None  # "As this enters, choose a color." (a color letter)
    chosen_name: str | None = None  # "As this artifact enters, choose a card name." (Pithing Needle)
    manifested: bool = False  # a face-down 2/2 whose real card is `real_card`; a creature card can be turned face up
    bestowed_from: "Card | None" = None  # a bestowed Aura: the creature card it goes back to when its creature leaves
    must_attack: "Seat | None" = None  # an Encore token: it attacks this player this turn if able
    must_attack_turn: int = 0  # the turn it attacks this combat if able, at the defender its controller picks (Howlsquad Heavy's token)
    goaded_by: "Seat | None" = None  # until that player's next turn it must attack, and not them if possible
    prepared: bool = False  # a prepare creature whose controller may cast a copy of its spell
    renowned: bool = False  # Renown: it has already got its counters
    transformed_from: "Card | None" = None  # a transformed double-faced permanent: its front face (`card` is the back face)
    no_max_hand: bool = False  # The Great Synthesis: its controller has no maximum hand size while they control it
    echo_pending: bool = False  # its echo cost is due at its controller's next upkeep
    stored: int = 0  # a number it remembers (the life Soulgorger Orgg's controller lost)
    goad_forever: "Seat | None" = None  # goaded for the rest of the game by this player (Life of the Party's copies)
    exile_if_dies: int | None = None  # the turn it was marked: exiled instead of dying that turn (Lava Coil)
    unearthed: bool = False  # brought back with unearth (or by Whip of Erebos): exiled instead of going anywhere else
    paragon_life: tuple["Seat", int] | None = None  # played with Serra Paragon: (who gains life, how much) when it goes to the graveyard








def _checked(value: _T | None) -> _T:
    """`value` for a caller that has already checked there is one (the action was legal, so the cost can be paid, the card has
    the ability, the spell has targets)."""
    assert value is not None
    return value


@dataclass(eq=False)
class GraveyardTarget:
    """A card in a graveyard chosen as a target."""
    card: Card
    seat: "Seat"  # whose graveyard


@dataclass(eq=False)
class StackItem:
    card: Card  # the spell, or the source of a triggered ability
    controller: "Seat"
    effects: list | None = field(default_factory=list)  # None: rules text not understood
    targets: list = field(default_factory=list)  # one per targeting effect, in order
    ability: TriggeredAbility | ActivatedAbility | None = None  # set for an ability rather than a spell
    source: "Permanent | None" = None  # the ability's source, for effects on "it"
    x: int = 0  # the value chosen for X when it was cast
    kicked: int = 0  # how many times the kicker cost was paid
    kickers: tuple[str, ...] = ()  # the mana kicker costs paid, once per payment
    bought_back: bool = False  # its buyback cost was paid: it returns to its owner's hand as it resolves
    additional_paid: bool = False  # its additional cost was paid, when that was a choice ("you may blight 1")
    carried: Any = None  # what an earlier effect chose, for a later one (a fight's first target)
    resolution: int = 0  # for an ability: the how-manyth time this turn it resolves (Tannuk: "the second time this ability has resolved")
    mana_spent: int = 0  # the mana paid to cast it (Deekah: "the amount of mana spent to cast that spell")
    mana_types_spent: tuple[frozenset[str], ...] = ()  # the types each of that mana could be (Deceit: "if {U}{U} was spent to cast it")
    exile_after: bool = False  # cast with flashback: exiled, not put in the graveyard, when it leaves the stack
    rider_counters: int = 0  # Opal Palace: how many of its mana was spent on this commander
    rider_haste: bool = False  # Arena of Glory: mana that gives a creature spell haste was spent on it
    from_graveyard: bool = False  # cast from a graveyard (flashback and the like): Sevinne's Reclamation asks
    bottom_after: bool = False  # Quintorius: put on the bottom of its owner's library instead of into the graveyard
    teamwork: bool = False  # cast using teamwork: creatures with enough total power were tapped for it
    transform_after: bool = False  # Esper Origins: onto the battlefield transformed, with a finality counter, instead of into a zone
    is_copy: bool = False  # a copy of a spell: not a card, so it vanishes instead of going to the graveyard
    evoked: bool = False  # cast for its evoke cost: it is sacrificed when it enters
    subject: "Permanent | None" = None  # for a watching trigger: the permanent that set it off ("on it")
    player: "Seat | None" = None  # for a watching trigger: the player whose action set it off ("that player")
    suspend_after: int = 0  # "Exile it with N time counters on it" once it has resolved
    escaped: bool = False  # cast for its escape cost
    delved: tuple[Card, ...] = ()  # the cards its delve exiled (Murktide Regent)
    bestowed: bool = False  # cast for its bestow cost: an Aura spell that may resolve as a creature
    sacrificed_power: int = 0  # for an ability: the power of the creature sacrificed to pay for it
    sacrificed_toughness: int = 0  # ... and its toughness (Witch's Oven)
    sacrificed_value: int = 0  # ... and its mana value (Repurposing Bay)
    sacrificed_cards: tuple[Card, ...] = ()  # ... and what it was, as it last was (Cleaver Skaab)
    sacrificed_suspected: bool = False  # ... and whether it was suspected (Agency Coroner)
    tapped_power: int = 0  # for an ability: the power of the creature tapped to pay for it (Station)
    warding: "StackItem | None" = None  # for a ward trigger: the spell or ability it will counter unless paid for
    cant_be_countered: bool = False  # Cavern of Souls: mana from it was spent to cast this spell
    warped: bool = False  # cast for its warp cost: exiled at the next end step, castable from exile on a later turn
    phyrexian_life: int = 0  # Phyrexian mana symbols of its cost paid with life: a Compleated walker enters with two fewer loyalty each
    dashed: bool = False  # cast for its dash cost: haste, and back to its owner's hand at the next end step
    treasure_mana: bool = False  # mana from a Treasure was spent to cast it (Price of Loyalty)
    sneaked: "tuple[Seat, Any] | None" = None  # cast for its sneak cost: whom the returned creature attacked (player, planeswalker or battle)
    blitzed: bool = False  # cast for its blitz cost (CR 702.152)
    evidence: bool = False  # evidence was collected as it was cast (Deadly Cover-Up)
    impending: int = 0  # cast for its impending cost: it enters with this many time counters, not a creature until the last goes
    prototyped: bool = False  # cast prototyped (CR 718): `card` has the prototype's characteristics, `whole` is the card itself
    whole: Card | None = None  # cast as one half of this card (an Adventure, a split half): the card that moves between zones
    from_hand: bool = False  # cast from its owner's hand (rebound only works then)
    face_down: tuple[str, "MorphCost"] | None = None  # cast face down: (Morph, Megamorph or Disguise; the cost to turn it face up)
    shuffle_after: bool = False  # Green Sun's Zenith: shuffled into its owner's library once it has resolved
    gift: "Seat | None" = None  # the opponent promised a gift as it was cast
    owner: "Seat | None" = None  # whose card it is when that is not the caster (cast from another player's exile: Plargg and Nassari, Etali)
    foretold: bool = False  # cast from exile after being foretold ("If this spell was foretold")
    discarded: tuple[Card, ...] = ()  # the cards discarded to pay its additional cost (Grab the Prize: "the discarded card")

    @property
    def physical(self) -> Card:
        """The card that leaves the stack: the whole card when one of its halves was cast."""
        return self.whole or self.card

    @property
    def home(self) -> "Seat":
        """Whose zones the card goes to when it leaves the stack: its owner's (CR 108.3, 400.3)."""
        return self.owner or self.controller


GERM = Card(name="Phyrexian Germ", type_line="Token Creature — Phyrexian Germ", colors=("B",), power="0", toughness="0")
RETURN_WHEN_DIES = TriggeredAbility("dies", (ReturnWithCounter("", True),), False,
                                    "When this creature dies, return it to the battlefield tapped under its owner's control.")
RETURN_WHEN_DIES_COUNTER = TriggeredAbility("dies", (ReturnWithCounter("+1/+1", True),), False,  # Undying Malice, Feign Death
                                            "When this creature dies, return it to the battlefield tapped under its owner's control with a "
                                            "+1/+1 counter on it.")
RETURN_WHEN_DIES_SUSPECTED = TriggeredAbility("dies", (ReturnWithCounter("", False, suspect=True),), False,  # Presumed Dead
                                              "When this creature dies, return it to the battlefield under its owner's control and suspect it.")
BLITZ_DRAW = TriggeredAbility("dies", (Draw(1),), False, "When this creature dies, draw a card.")  # CR 702.152a
RETURN_WHEN_EXILED = TriggeredAbility("leaves", (ReturnWithCounter("", True),), False,
                                      "When this creature is exiled, return it to the battlefield tapped.")  # an earthbent land
EVOKE_SACRIFICE = TriggeredAbility("enters", (SacrificeSelf(),), False,
                                   "When this permanent enters, if its evoke cost was paid, sacrifice it.")


@dataclass(eq=False)
class PendingTrigger:
    ability: TriggeredAbility
    permanent: "Permanent | None"  # None for a dungeon room's ability, which has no permanent behind it (see `card`)
    controller: "Seat"
    x: int = 0  # for "Whenever you cast a spell with {X}, put X counters ...": that spell's X
    subject: "Permanent | None" = None  # what a watching trigger saw happen
    player: "Seat | None" = None  # who did it
    card: Card | None = None  # for a dungeon room's ability, which has no permanent behind it
    spell: "StackItem | Card | tuple | None" = None  # for a cast trigger: the spell that was cast
    sacrificed_power: int = 0  # for a reflexive trigger: the power of the creature its ability sacrificed (Ziatora)

    @property
    def source(self) -> Card:
        return self.card or _checked(self.permanent).card


@dataclass(eq=False)
class DelayedTrigger:
    """A triggered ability a resolved spell or ability set up (CR 603.7): "Until end of turn, whenever you cast a spell, ...".
    `watcher` stands in for the permanent a watching ability needs; it is not on the battlefield."""
    ability: TriggeredAbility
    watcher: "Permanent"
    controller: "Seat"
    born: int  # the turn it was set up
    next_turn: bool = False  # "until the end of your next turn": it lasts through the controller's next turn
    only: "Permanent | None" = None  # "Whenever that creature deals combat damage ...": the creature it is about
    when: frozenset = frozenset()  # ... and the kinds of hit that set it off (Game._remembered)
    until_your_turn: bool = False  # Tamiyo, Field Researcher: "Until your next turn, ...": gone as the controller's next turn begins

    def expired(self, game: "Game") -> bool:
        """Checked as a turn's cleanup step ends (CR 514.2)."""
        if self.until_your_turn:
            return False  # (Game._turn_based_actions ends it, at the controller's untap step)
        return not self.next_turn or (game.turn > self.born and game.active == self.controller.index)


@dataclass(eq=False)
class Seat:
    player: Player
    index: int
    life: int = STARTING_LIFE
    library: list[Card] = field(default_factory=list)
    hand: list[Card] = field(default_factory=list)
    _battlefield: list = field(default_factory=_Tracked, init=False, repr=False)
    exile_play: list[tuple[Card, int]] = field(default_factory=list)  # exiled cards its owner may play, and the last turn they can
    graveyard_play: list[tuple[Card, int]] = field(default_factory=list)  # milled cards it may play from the graveyard, and the turn (Tablet of Discovery)
    borrowed: list[tuple[Card, "Seat"]] = field(default_factory=list)  # cards in this exile that belong to other players (Ragavan), and whose
    undercity_room: str | None = None  # where this player's venture marker is, if they are in the Undercity
    dungeons_completed: int = 0  # White Plume Adventurer: "If you've completed a dungeon"
    mana_pool: list[frozenset[str]] = field(default_factory=list)  # mana added by rituals, gone at the end of the step
    _graveyard: list = field(default_factory=_Tracked, init=False, repr=False)
    exile: list[Card] = field(default_factory=list)
    command_zone: list[Card] = field(default_factory=list)
    emblems: list = field(default_factory=_Tracked)  # Permanents never on the battlefield (CR 114): their statics and triggers work
    commander_names: set[str] = field(default_factory=set)
    color_identity: frozenset[str] = frozenset()
    commander_casts: dict[str, int] = field(default_factory=dict)
    commander_damage: dict[tuple[int, str], int] = field(default_factory=dict)  # (seat, commander) -> damage
    lands_played: int = 0
    turns_taken: int = 0  # this player's own turns so far, the current one included ("your first, second, or third turn of the game")
    draw_turn: int | None = None  # the last turn this player drew a card (not counting the opening hand)
    draw_count: int = 0  # how many they drew on draw_turn
    life_lost_turn: int | None = None  # the last turn this player lost life
    extra_mountain_mana_turn: int | None = None  # Molten Tide: this turn, a Mountain tapped for mana adds an additional {R}
    life_mana_turn: int | None = None  # Channel: this turn, 1 life buys {C} any time
    conjurable: dict[str, Card] = field(default_factory=dict)  # Alchemy: the cards this player's deck can conjure, by name
    noncombat_damage_turn: int | None = None  # the last turn this player was dealt damage that wasn't combat damage
    combat_damage_turn: int | None = None  # the last turn this player was dealt combat damage (Tymna the Weaver)
    token_turn: int | None = None  # the last turn this player created a token
    damage_taken_turn: int | None = None  # the turn `damage_taken` counts for
    damage_taken: int = 0  # the damage dealt to this player that turn
    attackers_turn: int | None = None  # the turn `most_attackers` counts for
    most_attackers: int = 0  # the creatures this player attacked with that turn
    life_lost_amount: int = 0  # how much they lost on life_lost_turn
    keep_pool_turn: int | None = None  # the turn its mana pool is kept as steps end (Rousing Refrain)
    combat_mana: int = 0  # how many {R} in its mana pool stay until end of combat (firebending)
    suspended: list = field(default_factory=list)  # [card, time counters] for each card suspended in exile
    foretold: list = field(default_factory=list)  # (turn, card) for each foretold card in exile (it can be cast from the next turn on)
    plotted: list = field(default_factory=list)  # (turn, card) for each plotted card in exile (it can be cast free from the next turn on)
    signature: str | None = None  # an Oathbreaker's signature spell, which starts in the command zone and is cast only while its owner controls the Oathbreaker
    sideboard: list = field(default_factory=list)  # cards outside the game: "an artifact card you own from outside the game" (Karn, the Great Creator)
    next_uncounterable_turn: int | None = None  # Mistrise Village: the turn in which the next spell this player casts can't be countered
    uncounterable_turn: int | None = None  # Veil of Summer: the turn in which this player's spells can't be countered
    hexproof_turn: int = -1  # Lazotep Plating: the turn "You ... gain hexproof until end of turn"
    hexproof_from: tuple[int, frozenset[str]] | None = None  # Veil of Summer: (the turn, the colors) the player and their permanents have hexproof from
    flashback_granted: list = field(default_factory=list)  # (card, turn): it has flashback for its mana cost that turn (Snapcaster Mage)
    enduring_story: bool = False  # Storied: three or more artifacts, legendaries and/or Sagas once, with a storied permanent; for good
    equip_turn: int | None = None  # the last turn this player activated an equip ability (Kili: only the first each turn is free)
    companion: Card | None = None  # kept outside the game: for {3}, once, at sorcery timing, it goes into the hand (CR 702.139)
    companion_used: bool = False
    player_counters: dict[str, int] = field(default_factory=dict)  # counters on the player: poison, energy, ...
    died_turn: int | None = None  # the turn `died` counts for
    died: int = 0  # creatures that died under this player's control that turn
    sacrificed: int = 0  # Obsessive Pursuit: the permanents this player sacrificed on `sacrificed_turn`
    sacrificed_turn: int | None = None
    creatures_entered_turn: int | None = None  # the turn `creatures_entered` counts for
    creatures_entered: int = 0  # nontoken creatures that entered under this player's control that turn
    land_entered_turn: int | None = None  # the last turn a land entered the battlefield under this player's control
    life_gained_turn: int | None = None
    phased_out: list = field(default_factory=list)  # permanents (with what is attached to them) that phased out; back at its untap step
    life_gained_amount: int = 0  # how much life this player gained on life_gained_turn
    delayed_mana: int = 0  # {C} to add at the beginning of this player's next main phase (Mana Drain)
    combat_shield_turn: int | None = None  # Inkshield: the turn combat damage to this player is prevented
    combat_shield_token: Card | None = None  # ... and the token made for each point prevented
    copy_next_turn: int | None = None  # the turn the next instant or sorcery this player casts is copied (Pigment Wrangler)
    x_rider_turn: int | None = None  # Brass Infiniscope: the turn its delayed "next spell with {X}" triggers were set up
    x_rider_count: int = 0
    copy_next_per_commander: bool = False  # ... once per time the commander was cast from the command zone (Thunderclap Drake)
    flash_turn: int | None = None  # the turn this player may cast spells as though they had flash (Alchemist's Refuge)
    drawn_turn: int | None = None  # the turn `drawn_cards` are from
    drawn_cards: list = field(default_factory=list)  # the cards it drew that turn (Sylvan Library)
    protected: bool = False  # protection from everything until its next turn begins (The One Ring)
    sorcery_flash: bool = False  # it may cast sorceries as though they had flash until its next turn begins (Teferi, Time Raveler)
    life_locked: bool = False  # its life total can't change until its next turn begins (Teferi's Protection)
    no_life_gain: bool = False  # it can't gain life for the rest of the game (Screaming Nemesis)
    discarded_on: dict[int, int] = field(default_factory=dict, repr=False)  # the turn each card (by id) was last discarded: Mayhem
    discards_turn: tuple[int, int] = (0, 0)  # (the turn, how many cards it cycled or discarded that turn): Hollow One
    extra_lands: int = 0  # additional lands this player may play on `extra_lands_turn` (Explore)
    extra_lands_turn: int | None = None
    cant_attack_walkers: list[tuple["Seat", str, int]] = field(default_factory=list)  # Jace, Multiverse Architect: (whose, planeswalker
    #                                                    type, turn): this player's creatures can't attack those planeswalkers that turn
    rebounding: list[tuple[Card, int]] = field(default_factory=list)  # cards exiled by rebound, and the turn they were: cast at the next upkeep
    paradigms: list[Card] = field(default_factory=list)  # the first resolved spell of each name with paradigm, in exile: a copy each first main phase
    cast_barred: tuple[int, str] | None = None  # (the turn, "" or "noncreature") this player can't cast spells on (Silence)
    spent_turn: int | None = None  # the turn `spent_amount` counts for
    spent_amount: int = 0  # the mana this player spent casting spells that turn ("Whenever you expend 4")
    surge: tuple[int, Card] | None = None  # Surge to Victory: (the turn, the exiled card its creatures copy on combat damage)
    paragon_turn: int | None = None  # the last turn Serra Paragon's once-a-turn permission was used
    free_once_turn: int | None = None  # the last turn One with the Multiverse's free cast was used
    exile_free: list[Card] = field(default_factory=list)  # cards in `exile_play` that are played without paying (Fallen Shinobi)
    no_max_hand: bool = False  # Ancient Silver Dragon: "You have no maximum hand size for the rest of the game."
    exile_any_mana: list[Card] = field(default_factory=list)  # cards in `exile_play` that mana of any type can be spent on (Court of Locthwain)
    paragon_marked: list = field(default_factory=list)  # cards played with it, which are exiled if they go back (+ life)
    modified_died_turn: int | None = None  # the last turn a modified creature died under this player's control
    citys_blessing: bool = False  # Ascend: ten permanents, for the rest of the game
    graveyard_left_turn: int | None = None  # the last turn a card left this player's graveyard
    permanent_left_turn: int | None = None  # the last turn a permanent left the battlefield under this player's control (Revolt)
    cast_log: list[tuple[int, Card]] = field(default_factory=list)  # (turn, spell) for every spell cast
    drew_from_empty: bool = False
    lost_by_effect: bool = False  # "If you don't, you lose the game." (the Pacts, CR 104.3e)
    speed: int = 0  # Start your engines!: 0 (none), 1 to 4 (max speed)
    speed_turn: int = 0  # the turn it last went up (once each turn)
    wins_game: bool = False  # Laboratory Maniac: it drew from an empty library with the card out
    lost: bool = False

    @property
    def battlefield(self) -> list[Permanent]:
        return self._battlefield

    @battlefield.setter
    def battlefield(self, value: list[Permanent]) -> None:
        self._battlefield = value if type(value) is _Tracked else _Tracked(value)
        _Epoch.n += 1

    @property
    def graveyard(self) -> list[Card]:
        return self._graveyard

    @graveyard.setter
    def graveyard(self, value: list[Card]) -> None:
        self._graveyard = value if type(value) is _Tracked else _Tracked(value)
        _Epoch.n += 1

    @property
    def name(self) -> str:
        return self.player.name


def _moving(name: str) -> property:
    """A property for a Permanent attribute whose change moves the epoch counter. The value lives in `_<name>`; a read is a plain
    attribute fetch (`attrgetter` runs in C)."""
    private = "_" + name

    def set_(self, value) -> None:
        self.__dict__[private] = value
        _Epoch.n += 1

    return property(operator.attrgetter(private), set_)


setattr(Permanent, "card", _moving("card"))
setattr(Permanent, "attached_to", _moving("attached_to"))


@functools.lru_cache(maxsize=None)
def _watches_from_graveyard(card: Card) -> bool:
    """Whether a card in a graveyard has a watching ability that does something there: only those that return it (a card in a graveyard
    watches for nothing else, and `Game._observe` skips every other ability of one)."""
    return any(ability.watch and any(isinstance(effect, (PayToReturnSelf, ReturnThisFromGraveyard)) for effect in ability.effects)
               for ability in triggered_abilities(card))


def _strips_abilities(card: Card) -> bool:
    """Whether the card (or one of its other faces) is an Aura or Equipment that takes away all the abilities of what it is attached to."""
    return any(face is not None and any(LOSES_ALL in b.modifier.keywords for b in attached_abilities(face))
               for face in (card, card.back, card.prepare, card.alternate, card.flip))


class _BoardView:
    """What is true of the whole board at once and is asked for many times a step: the static abilities in play, the permanents
    stripped of their abilities, what is attached to each permanent, who controls each, and the rules-changing statics. See Game._board_view."""
    __slots__ = ("epoch", "key", "sources", "stripped", "attached", "controller", "rules")

    def __init__(self, epoch: int, key: tuple | None, sources: list, stripped: set, attached: dict, controller: dict):
        self.epoch, self.key, self.sources, self.stripped, self.attached, self.controller = epoch, key, sources, stripped, attached, controller
        self.rules: list | None = None


class BoardLimitReached(Exception):
    """Too many permanents are in play. Nothing in the rules stops a token engine that copies itself (a copy of a creature for each
    creature, every turn, or within one resolution), but each step costs more as the board grows, so such a game never finishes.
    `Game.play` catches this and ends the game as a draw, with `Game.ended` set to "board_limit"."""

class LoopDraw(Exception):
    """The game state came back exactly as it was while only stack items were resolving and nobody did anything but pass: a loop of
    mandatory actions with no way to stop, which draws the game (CR 104.4b). `Game.play` catches this and ends the game as a draw, with
    `Game.ended` set to "loop"."""


class Game:
    # What the mana being paid is for, so "Spend this mana only ..." sources can say whether they qualify: a spell, or an
    # ability whose cost has {X}.

    _draw_step_draw = False  # the turn-based draw of a draw step is in progress (Orcish Bowmasters ignores it)

    def __init__(self, seats: list[tuple[Player, Deck]], seed: int | None = None, format: Format = COMMANDER,
                 board_limit: int | None = BOARD_LIMIT):
        if len(seats) < 2:
            raise ValueError(f"{format.name.capitalize()} needs at least two players")
        self.format = format
        self.board_limit = board_limit  # None for no limit
        self.ended: str | None = None  # why the game stopped without a winner, if it did: "board_limit" or "loop"
        self.rng = random.Random(seed)
        self.seats = [
            Seat(
                player,
                i,
                life=format.starting_life(len(seats)),
                library=list(deck.main),
                command_zone=list(deck.commanders) + ([deck.signature_spell] if deck.signature_spell else []),
                commander_names={c.name for c in deck.commanders} | ({deck.signature_spell.name} if deck.signature_spell else set()),
                signature=deck.signature_spell.name if deck.signature_spell else None,
                color_identity=frozenset(color for c in deck.commanders for color in c.color_identity),
                conjurable=dict(deck.conjured),
                companion=deck.companion,
                sideboard=list(deck.sideboard),
            )
            for i, (player, deck) in enumerate(seats)
        ]
        self.turn = 0
        self.active = 0
        self.step = STEPS[0]
        self.stack: list[StackItem] = []
        self.payer = ManaPayer(self)
        self.caster = casting.Caster(self)
        self.combat = Combat(self)
        self.pending: list[PendingTrigger] = []  # triggered, not yet on the stack
        self.delayed: list[DelayedTrigger] = []  # "Until end of turn, whenever ..." abilities that are set up (CR 603.7)
        self._view: _BoardView | None = None  # see _board_view
        self._grants: list[tuple[Seat, str, str]] = []  # see _type_line
        self._grants_epoch = -1
        filters.type_view = None  # (a game before this one may have left its own)
        self.extra_turns: list[int] = []  # seats that take an extra turn next; the last one asked for goes first
        self.no_attacks_turn = -1  # Orim's Chant, kicked: "Creatures can't attack this turn."
        self._plan: list[str] = list(STEPS)  # the steps of the current turn, extended by extra combat phases
        self._plan_index = 0
        self.regular = 0  # the seat whose regular turn it is (or was, during an extra turn)
        self.starting_seat = 0  # who took the first turn ("if you were the starting player")
        self.monarch: Seat | None = None
        self.monarch_at_turn_start: Seat | None = None  # who was the monarch as this turn began
        self.initiative: Seat | None = None
        self.graveyarded_turn, self.graveyarded_count = 0, 0  # permanents put into a graveyard this turn (Gravestorm)
        self.deaths_turn, self.deaths_count = 0, 0  # how many creatures have died this turn, for "two or more creatures died this turn"
        self.previous_player: Seat | None = None  # whose turn came before this one, for the day/night rule
        self.day_night: str | None = None  # None until a permanent with daybound or nightbound is around, then "day" or "night"
        self._batch: set[tuple[int, ...]] | None = None  # watchers of "one or more ..." already told about this simultaneous event
        self.at_upkeep: list[tuple[int, Callable[[], None]]] = []  # (turn made, what) to do as the next turn's upkeep begins
        self.spectators: list = []  # watchers with notify(event): they see every public event and the board, never a hand
        self.at_end_step: list[tuple[int, Callable[[], None]]] = []  # (turn, what) to do as that turn's next end step begins
        self.void_exiled: list[Card] = []  # cards exiled with a void counter on them (Dauthi Voidwalker)
        self.at_owner_upkeep: list[tuple[Seat, int, Callable[[], None]]] = []  # (whose upkeep, the turn it was set up, what)
        self.targeting_x = 0  # the X of the spell whose targets are being chosen ("up to X target creatures")
        self.targeting_player: Seat | None = None  # the player a trigger is about while its targets are chosen ("that player controls")
        self.targeting_source: Permanent | None = None  # the permanent whose ability is having its targets chosen ("this creature")
        self.targeting_card: Card | None = None  # the card in a graveyard whose ability is having its targets chosen ("another target card")
        self.targeting_max: int | None = None  # how many targets "any number of target ..." may have (Strive: what the mana pays for)
        self.cost_sacrificed_power = 0  # the power of what the ability being activated sacrificed
        self.cost_sacrificed_toughness = 0  # ... and its toughness
        self.cost_sacrificed_value = 0  # ... and its mana value (Repurposing Bay)
        self.cost_sacrificed_suspected = False  # ... and whether it was suspected (Agency Coroner)
        self.cost_sacrificed_cards: tuple[Card, ...] = ()  # ... and what it was (Cleaver Skaab: "copies of the sacrificed creature")
        self.cost_tapped_power = 0  # the power of what the ability being activated tapped as a cost (Station)
        self.x_value = 0  # X of the spell resolving right now
        self.die_result = 0  # the result of the last die rolled (CR 706): the Ancient dragons' "equal to the result"
        self.flips_won = 0  # the flips won by the last "flip a coin until you lose a flip" (Mirror March, Crazed Firecat)
        self.resolving_source: Permanent | None = None  # the source of the ability resolving right now
        self.resolving_item: StackItem | None = None  # what is resolving right now
        self.resolving_damaged: list[Permanent] = []  # the creatures the spell or ability resolving now has dealt damage to
        self.resolving_heard: set = set()  # the seats (or ("lost_one", seat)) whose "one or more opponents ..." trigger it already set off
        self.resolving_target: Any = None  # the last target chosen for it, which "that creature" in a condition means
        self.resolving_colors: frozenset[str] = frozenset()  # its colors (for protection from damage)
        self.fog_turn: int | None = None  # the turn all combat damage is prevented (Fog)
        self.creature_fog_turn: int | None = None  # the turn all damage creatures would deal is prevented (Ethereal Haze)
        # "Prevent all damage that would be dealt to you this turn." and the like: (turn, seat index of the effect's controller, kind, the
        # permanent it is about or None, combat damage only); see _prevention_rule_applies
        self.prevention_rules: list[tuple[int, int, str, Permanent | None, bool]] = []
        # Circle of Protection: "The next time a red source of your choice would deal damage to you this turn, prevent that damage.":
        # (turn, seat index, the source chosen: a permanent, or the card of a spell on the stack); used up by that damage
        self.source_shields: list[tuple[int, int, Any]] = []
        self.no_prevention_turn: int | None = None  # the turn damage can't be prevented (Impractical Joke)
        self.shields: list[list] = []  # [what is shielded, damage still to prevent, turn]: "prevent the next 2 damage ... this turn"

    @property
    def multiplayer(self) -> bool:
        return len(self.seats) > 2

    def live_seats(self) -> list[Seat]:
        return [s for s in self.seats if not s.lost]

    def opponents(self, seat: Seat) -> list[Seat]:
        return [s for s in self.live_seats() if s is not seat]

    def winner(self) -> Seat | None:
        alive = self.live_seats()
        return alive[0] if len(alive) == 1 else None

    # --- setup ---------------------------------------------------------------

    def setup(self) -> None:
        self.active = self.starting_seat = self.rng.randrange(len(self.seats))
        for seat in self.seats:
            self.rng.shuffle(seat.library)
            self.broadcast({"event": "seat", "seat": seat.index, "name": seat.name, "life": seat.life,
                            "commanders": [c.name for c in seat.command_zone], **({"damage_limit": self.format.commander_damage} if self.format.commander and self.format.commander_damage is not None else {})})
        self.broadcast({"event": "starting_player", "seat": self.active})
        for seat in self._turn_order(self.active):
            self._mulligan(seat)
        for seat in self._turn_order(self.active):  # CR 103.6: Leyline-style cards may start on the battlefield
            for card in [c for c in seat.hand if begins_on_battlefield(c)]:
                luck = begins_with_luck(card)  # Gemstone Caverns: not for the starting player
                if (luck and seat.index == self.starting_seat) or card not in seat.hand:  # (or exiled by another Caverns)
                    continue
                if seat.player.choose(OPENING_PROMPT(f"{card.name}?"), ["Yes", "No"]) == 0:
                    seat.hand.remove(card)
                    self._enter(seat, Permanent(card, counters={"luck": 1} if luck else {}))
                    if luck and seat.hand:  # "If you do, exile a card from your hand."
                        exiled = seat.hand.pop(seat.player.choose(HAND_EXILE_PROMPT(card.name), [c.name for c in seat.hand]))
                        self._move_card(seat, exiled, "exile")

    def _mulligan(self, seat: Seat) -> None:
        """London mulligan (CR 103.5); the first one is free in multiplayer (103.5c)."""
        taken = 0
        while True:
            seat.library += seat.hand
            seat.hand = []
            self.rng.shuffle(seat.library)
            self.draw(seat, HAND_SIZE, announce=False)
            seat.player.notify({"event": "opening_hand", "cards": [c.name for c in seat.hand], "mulligans": taken})
            to_bottom = max(0, taken - (1 if self.multiplayer else 0))
            if to_bottom >= HAND_SIZE or seat.player.choose(KEEP_PROMPT, ["Keep", "Mulligan"]) == 0:
                break
            taken += 1
        for _ in range(min(to_bottom, HAND_SIZE)):
            i = seat.player.choose(BOTTOM_PROMPT, [c.name for c in seat.hand])
            seat.library.append(seat.hand.pop(i))
        self.broadcast({"event": "kept", "seat": seat.index, "mulligans": taken, "hand_size": len(seat.hand)})

    # --- turn loop -----------------------------------------------------------

    def play(self, max_turns: int = 100) -> Seat | None:
        """Run setup and turns until one player is left or `max_turns` is reached."""
        self.setup()
        self.regular = self.active
        try:
            while self.winner() is None and self.turn < max_turns:
                self.turn += 1
                self._take_turn(self.seats[self.active])
                self.previous_player = self.seats[self.active]
                self.active = self._next_turn_seat()
        except BoardLimitReached:
            self.ended = "board_limit"  # the turn was cut off mid-way: nobody wins
        except LoopDraw:
            self.ended = "loop"
        winner = None if self.ended else self.winner()
        self.broadcast({"event": "game_over", "winner": winner.index if winner else None, "turn": self.turn,
                        **({"reason": self.ended} if self.ended else {})})
        return winner

    def _next_turn_seat(self) -> int:
        """Whose turn comes next: an extra turn if one was asked for (CR 500.7), else the next regular turn."""
        while self.extra_turns:
            index = self.extra_turns.pop()
            if not self.seats[index].lost:
                return index
        self.regular = self._next_live_seat(self.regular)
        return self.regular

    def _take_turn(self, seat: Seat) -> None:
        seat.lands_played = 0
        seat.turns_taken += 1
        self.monarch_at_turn_start = self.monarch
        self.broadcast({"event": "turn", "turn": self.turn, "seat": seat.index})
        over = lambda: self.winner() is not None or seat.lost
        self._plan, index = list(STEPS), 0
        while index < len(self._plan):
            step = self._plan[index]
            self._plan_index = index
            index += 1
            if step in ("declare_blockers", "combat_damage") and not self.combat.attacks:
                continue  # CR 508.8: no attackers, no blockers or damage steps
            if step == "combat_damage" and self.combat.has_first_strike():
                self.step = "first_strike_damage"  # CR 510.4
                self.combat.deal_damage(first_strike_step=True)
                self._check_state()
                if over():
                    return
                self._priority_round(seat)
                self._empty_pools()
                if over():
                    return
            self.step = step
            self._turn_based_actions(seat)
            if over():
                return
            if step not in NO_PRIORITY_STEPS:
                self._priority_round(seat)
            self._empty_pools()

    def _turn_based_actions(self, seat: Seat) -> None:
        if self.step == "untap":
            self._update_day_night()
            seat.protected = seat.life_locked = seat.sorcery_flash = False  # "until your next turn"
            self.delayed = [d for d in self.delayed if not (d.until_your_turn and d.controller is seat)]  # Tamiyo, Field Researcher
            self.combat = Combat(self)
            seat.battlefield += seat.phased_out  # they phase in first, then untap with everything else
            seat.phased_out = []
            for permanent in seat.battlefield:
                if permanent.skips_next_untap:  # Sleep of the Dead: this untap step only
                    permanent.skips_next_untap = False
                elif self.has_keyword(permanent, NO_UNTAP) or "no_untap" in rules_statics(permanent.card) \
                        and not self.loses_abilities(permanent):  # Infinite Coursework; Basalt Monolith
                    pass
                elif permanent.tapped and may_skip_untap(permanent.card) and \
                        seat.player.choose(UNTAP_PROMPT(permanent.card.name), ["Untap", "Leave tapped"]) != 0:
                    pass  # Hollow Trees: left tapped to collect a storage counter at upkeep
                else:
                    self.untap(permanent)
                permanent.sick = False
                permanent.until_next_turn = []
                self._your_turn_creature(permanent)
            for other in self.live_seats():  # goad lasts until the goader's next turn
                for permanent in other.battlefield:
                    if permanent.goaded_by is seat:
                        permanent.goaded_by = None
                    if permanent.animated_until == seat.index:  # Karn, the Great Creator's +1: "until your next turn"
                        permanent.card, permanent.original, permanent.animated_until = _checked(permanent.original), None, None
            for other in self.live_seats():  # Seedborn Muse: everything untaps in each other player's untap step
                if other is not seat:
                    for source in other.battlefield:
                        if self.loses_abilities(source):
                            continue
                        for key in rules_statics(source.card):
                            if key == "untap_others":
                                for permanent in other.battlefield:
                                    self.untap(permanent)
                            elif key == "untap_others:artifact":  # Unwinding Clock
                                for permanent in other.battlefield:
                                    if "Artifact" in permanent.card.type_line:
                                        self.untap(permanent)
                            elif key == "untap_others:self":  # Bender's Waterskin
                                self.untap(source)
            for other in self.live_seats():  # Quest for Renewal: untap in each other player's untap step too
                if other is not seat and any(
                        (rule := untaps_in_other_untap_steps(p.card)) and p.counters.get(rule[0], 0) >= rule[1]
                        for p in other.battlefield):
                    for permanent in other.battlefield:
                        if "Creature" in permanent.card.type_line:
                            self.untap(permanent)
        elif self.step == "draw":
            # CR 103.8a: only a two-player game skips the first player's first draw.
            if not (self.turn == 1 and not self.multiplayer):
                self._draw_step_draw = True  # the draw Orcish Bowmasters ignores
                try:
                    self.draw(seat, 1)
                finally:
                    self._draw_step_draw = False
            self.happened("draw_step", seat)  # and "each other player's draw step" (Well of Ideas)
        elif self.step in ("upkeep", "end"):
            if self.step == "end":  # "at the beginning of the next end step"
                self._impending_end_step(seat)
                due = [what for turn, what in self.at_end_step if turn <= self.turn]
                self.at_end_step = [(turn, what) for turn, what in self.at_end_step if turn > self.turn]
                for what in due:
                    what()
            if self.step == "upkeep":
                due = [what for turn, what in self.at_upkeep if turn < self.turn]
                self.at_upkeep = [(turn, what) for turn, what in self.at_upkeep if turn >= self.turn]
                for what in due:
                    what()
                self._pay_upkeep_costs(seat)
                due = [fn for owner, born, fn in self.at_owner_upkeep if owner is seat and born < self.turn]  # Phytotitan
                self.at_owner_upkeep = [(o, b, fn) for o, b, fn in self.at_owner_upkeep if not (o is seat and b < self.turn)]
                for what in due:
                    what()
                self._tick_suspend(seat)
                self._rebound(seat)
            for permanent in list(seat.battlefield) + list(seat.emblems):
                self.trigger("upkeep" if self.step == "upkeep" else "end_step", permanent, seat)
            if self.step == "upkeep":  # Squee: a card that returns itself from the graveyard at the beginning of your upkeep
                self._graveyard_returns(seat, "upkeep")
            for other in self.live_seats():  # "At the beginning of each upkeep / end step"
                for permanent in list(other.battlefield):
                    self.trigger("each_upkeep" if self.step == "upkeep" else "each_end_step", permanent, other)
                    if self.step == "upkeep":  # Seizan: "At the beginning of each player's upkeep, that player ..."
                        self.trigger("each_player_upkeep", permanent, other, player=seat)
                    if self.step == "upkeep" and permanent.enchanted_player is seat:  # a Curse on the player whose upkeep it is
                        self.trigger("enchanted_player_upkeep", permanent, other, player=seat)
                    if other is not seat:  # "At the beginning of each opponent's upkeep / end step"
                        self.trigger("opponent_upkeep" if self.step == "upkeep" else "opponent_end_step", permanent, other,
                                     player=seat)  # "that player" is whose turn it is
            if self.step == "upkeep" and self.initiative is seat:  # CR 726.2: the initiative ventures at upkeep
                self.venture(seat)
            if self.step == "end" and self.monarch is seat:  # CR 725.2: the monarch draws at their end step
                self.broadcast({"event": "monarch_draw", "seat": seat.index})
                self.draw(seat, 1)
        elif self.step == "main1":  # after the draw step, each Saga gets a lore counter and its chapter triggers
            for permanent in list(seat.battlefield):
                if saga_chapters(permanent.card):
                    permanent.counters["lore"] = permanent.counters.get("lore", 0) + 1
                    self.broadcast({"event": "counters", "card": permanent.card.name, "counter": "lore",
                                    "added": 1, "total": permanent.counters["lore"]})
                    self.trigger(f"chapter_{permanent.counters['lore']}", permanent, seat)
            self._add_delayed_mana(seat)
            for permanent in list(seat.battlefield):
                self.trigger("first_main", permanent, seat)
                self.trigger("each_main", permanent, seat)
            for card in list(seat.paradigms):  # Paradigm: a copy from exile, without paying its mana cost
                if any(c is card for c in seat.exile) and seat.player.choose(PARADIGM_PROMPT(card.name), YES_NO) == 0:
                    self.cast_copy_free(seat, card)
        elif self.step == "beginning_of_combat":
            self.combat = Combat(self)
            for permanent in list(seat.battlefield) + list(seat.emblems):  # Tezzeret, Cruel Captain's emblem
                self.trigger("combat", permanent, seat)
            for other in self.opponents(seat):  # Citadel Siege: "that player" is whose turn it is
                for permanent in list(other.battlefield):
                    self.trigger("opponent_combat", permanent, other, player=seat)
            self._graveyard_returns(seat, "combat")  # Arclight Phoenix
            for holder in self.live_seats():  # "At the beginning of each combat": whoever's turn it is
                for permanent in list(holder.battlefield):
                    self.trigger("each_combat", permanent, holder)
        elif self.step == "declare_attackers":
            self.combat.declare_attackers(seat)
        elif self.step == "declare_blockers":
            self.combat.declare_blockers()
        elif self.step == "combat_damage":
            self.combat.deal_damage(first_strike_step=False)
        elif self.step == "main2":
            doomed = [a.attacker for a in self.combat.attacks if self.has_keyword(a.attacker, "decayed")
                      and self.on_battlefield(a.attacker)]
            if doomed:  # decayed: sacrifice it at end of combat
                self._leave_together([(p, "sacrificed") for p in doomed])
            if tokens := [p for p in self.combat.exile_at_end if self.on_battlefield(p)]:  # myriad
                self._leave_together([(p, "exiled") for p in tokens], "exile")
            self.combat = Combat(self)  # CR 511.3: creatures leave combat
            self._add_delayed_mana(seat)
            for permanent in list(seat.battlefield):
                self.trigger("second_main", permanent, seat)
                self.trigger("each_main", permanent, seat)
        elif self.step == "cleanup":
            everyone = any(players_have_no_max_hand(p.card) for s in self.seats for p in s.battlefield)  # Price of Knowledge
            limits = [p.counters.get(c, 0) for p in seat.battlefield if (c := hand_size_counter(p.card))]  # Midnight Oil
            excess = 0 if everyone or seat.no_max_hand or any(no_max_hand_size(p.card) or p.no_max_hand for p in seat.battlefield) \
                else len(seat.hand) - (min(limits) if limits else HAND_SIZE)
            for _ in range(max(0, excess)):
                i = seat.player.choose(DISCARD_PROMPT, [c.name for c in seat.hand])
                card = seat.hand.pop(i)
                self.broadcast({"event": "discard", "seat": seat.index, "card": card.name})
                self._discard_into_zone(seat, card)
            for other in self.seats:  # CR 514.2
                for permanent in other.battlefield:
                    permanent.damage = 0
                    permanent.deathtouched = False
                    permanent.until_end_of_turn = []  # CR 514.2
                    permanent.regeneration = 0
                    if permanent.original is not None and not permanent.earthbent and not permanent.awakened and permanent.animated_until is None:  # a Vehicle's crew lasts until end of turn
                        permanent.card, permanent.original = permanent.original, None
            for permanent in [p for s in self.live_seats() for p in s.battlefield]:  # control "until end of turn" ends
                if permanent.control_eot:
                    self._return_control(permanent)
            self.delayed = [d for d in self.delayed if not d.expired(self)]
        self._check_state()

    def _loop_state(self) -> tuple:
        """Everything that decides what happens next, as a hashable value: two equal states mean the same thing will happen again.
        Permanents are described by what they are, not by identity, since a loop may put the same card back as a new object."""
        def describe(thing: object) -> object:
            if isinstance(thing, Seat):
                return ("seat", thing.index)
            if isinstance(thing, Permanent):
                return ("permanent", thing.card.name, thing.tapped)
            return getattr(thing, "name", type(thing).__name__)

        seats = []
        for seat in self.seats:
            battlefield = tuple((p.card.name, p.tapped, p.sick, tuple(sorted(p.counters.items())), p.damage,
                                 seat.battlefield.index(p.attached_to) if p.attached_to in seat.battlefield else -1) for p in seat.battlefield)
            zones = tuple(tuple(c.name for c in zone) for zone in (seat.hand, seat.library, seat.graveyard, seat.exile, seat.command_zone))
            seats.append((seat.life, seat.lost, battlefield, zones, tuple(sorted(tuple(sorted(u)) for u in seat.mana_pool))))
        stack = tuple((item.card.name, item.controller.index, item.x, tuple(describe(t) for t in item.targets)) for item in self.stack)
        pending = tuple((t.controller.index, t.card.name if t.card else t.permanent.card.name if t.permanent else "") for t in self.pending)
        return (self.turn, self.step, self.active, tuple(seats), stack, pending, hash(self.rng.getstate()))

    def resolve_stack(self) -> None:
        """Let the triggers go on the stack and the stack resolve with nobody doing anything: what a priority round does when every
        player only passes, with the state-based actions checked after each resolution (CR 704.3)."""
        while self.pending or self.stack:
            self._put_triggers_on_stack()
            while self.stack:
                self._resolve(self.stack.pop())
                self._check_state()
            if self.winner() is not None:
                return
        self._check_state()

    def _priority_round(self, active: Seat) -> None:
        """Pass priority around the table (CR 117.4).

        When every live player passes in a row, the top of the stack resolves
        and the active player gets priority again; with an empty stack the step ends.
        """
        passes = 0
        holder = active
        resolved = 0  # stack items resolved since a player last did something
        seen: set = set()
        self._put_triggers_on_stack()
        while True:
            if passes >= len(self.live_seats()):
                if not self.stack:
                    return
                resolved += 1
                if resolved > LOOP_CHECK_AFTER:  # CR 104.4b: only passes and resolutions, and the game is where it was before
                    state = self._loop_state()
                    if state in seen:
                        raise LoopDraw()
                    seen.add(state)
                self._resolve(self.stack.pop())
                holder = active  # after resolving, the active player gets priority (CR 117.3b)
            else:
                actions = self.legal_actions(holder)
                self.send_state(holder)
                choice = actions[holder.player.choose(PRIORITY_PROMPT(self.step), actions)]
                if choice == PASS:
                    passes += 1
                    holder = self.seats[self._next_live_seat(holder.index)]
                    continue
                resolved = 0  # something was done: a player could have stopped it, so this is no loop of mandatory actions
                seen.clear()
                self._perform(holder, choice)  # the same player gets priority again (CR 117.3c)
            passes = 0
            self._check_state()
            if self.winner() is not None or active.lost:
                return
            self._put_triggers_on_stack()
            if holder.lost:
                holder = self.seats[self._next_live_seat(holder.index)]

    # --- actions -------------------------------------------------------------

    def _rebound(self, seat: Seat) -> None:
        """At the beginning of its owner's next upkeep, a card exiled by rebound may be cast from exile without paying its mana cost."""
        due = [card for card, turn in seat.rebounding if turn < self.turn]
        seat.rebounding = [(card, turn) for card, turn in seat.rebounding if turn >= self.turn]
        for card in due:
            if card in seat.exile and seat.player.choose(REBOUND_PROMPT(card.name), ["Yes", "No"]) == 0:
                self._cast(seat, card, seat.exile, free=True)

    def legal_actions(self, seat: Seat) -> list[str]:
        actions = [PASS]
        if any(not item.ability and has_keyword(item.card, "split second") for item in self.stack):
            return actions  # split second: nobody can cast spells or activate abilities (mana abilities aside) while it is on the stack
        sorcery_timing = seat.index == self.active and self.step in ("main1", "main2") and not self.stack
        if sorcery_timing and seat.lands_played < self._land_drops(seat):
            actions += [PLAY_LAND + c.name for c in _unique(seat.hand) if is_land(c)]
            actions += [PLAY_LAND + c.back.name for c in _unique(seat.hand) if c.back]  # a Pathway's other face
            actions += GRAVEYARD.land_offers(self, seat)
        for card in _unique(seat.hand):
            if not is_land(card) and (sorcery_timing or seat.flash_turn == self.turn or self._instant_speed(seat, card)) and self._can_cast(seat, card):
                actions.append(CAST + card.name)
            if (other := card.alternate) and not is_aftermath(other) and (sorcery_timing or seat.flash_turn == self.turn or self._instant_speed(seat, other)) \
                    and self._can_cast(seat, other):
                actions.append(CAST + other.name)  # the Adventure, or the other half of a split card
            if (both := fused(card)) is not None and spell_effects(both) is not None \
                    and (sorcery_timing or self._instant_speed(seat, both)) and self._can_cast(seat, both):
                actions.append(CAST_FUSED + card.name)  # Fuse: both halves
        for card in seat.command_zone:
            if card.name == seat.signature and not self._controls_oathbreaker(seat):
                continue  # the signature spell can be cast only if its owner controls their Oathbreaker
            if (sorcery_timing or seat.flash_turn == self.turn or self._instant_speed(seat, card)) and self._can_cast(seat, card, from_command_zone=True):
                actions.append(CAST_COMMANDER + card.name)
        actions += GRAVEYARD.offers(self, seat, sorcery_timing)
        actions += PARAGON.offers(self, seat, sorcery_timing)
        actions += PERMITS.offers(self, seat, sorcery_timing)
        for card in _unique(seat.hand):  # Morph: a face-down 2/2 for {3}, as a creature spell
            if (morph := morph_of(card)) and sorcery_timing and not self._cast_barred(seat, card) \
                    and self._payment(seat, FACE_DOWN) is not None:
                actions.append(CAST_FACE_DOWN + card.name)
        actions += [NINJUTSU + c.name for c in self._ninjutsu_cards(seat)]
        actions += [SNEAK + c.name for c in self._sneak_cards(seat)]
        if seat.index == self.active:  # Foretell: pay {2} to exile it face down, any time you have priority on your turn
            actions += [FORETELL + c.name for c in _unique(seat.hand)
                        if foretell_of(c) and self._payment(seat, dataclasses.replace(c, mana_cost=FORETELL_COST)) is not None]
        for card in _unique(seat.graveyard):  # Disturb: cast the back face from the graveyard; it is exiled if it would go back
            if (cost := disturb_of(card)) and card.flip is not None and not self.casts_from_graveyards_barred() \
                    and (sorcery_timing or seat.flash_turn == self.turn or self._instant_speed(seat, card.flip)) \
                    and self._can_cast(seat, card.flip, graveyard=GraveyardCast("Disturb", cost)):
                actions.append(CAST_DISTURB + card.name)
        for turn, card in seat.foretold:  # ... and cast it from exile on a later turn for its foretell cost
            if turn < self.turn and card in seat.exile and (sorcery_timing or seat.flash_turn == self.turn or self._instant_speed(seat, card)) \
                    and self._can_cast(seat, card, graveyard=GraveyardCast("Foretell", _checked(foretell_of(card)))) \
                    and CAST_FORETOLD + card.name not in actions:
                actions.append(CAST_FORETOLD + card.name)
        for card in _unique(seat.hand):  # Suspend N: pay the cost, exile it with time counters
            if (suspend := suspend_of(card)) and (sorcery_timing or seat.flash_turn == self.turn or self._instant_speed(seat, card)) \
                    and self._payment(seat, dataclasses.replace(card, mana_cost=suspend[1])) is not None:
                actions.append(SUSPEND + card.name)
        if sorcery_timing:
            for card in _unique(seat.graveyard):
                if (cost := encore_cost(card)) and self._keyword_payment(seat, card, cost) is not None:
                    actions.append(ENCORE + card.name)
                if (cost := eternalize_cost(card)) and self._keyword_payment(seat, card, cost) is not None \
                        and (seat.hand or not eternalize_discards(card)):
                    actions.append(ETERNALIZE + card.name)
                if (cost := embalm_cost(card)) and self._keyword_payment(seat, card, cost) is not None:
                    actions.append(EMBALM + card.name)
                if (cost := unearth_cost(card)) and not self.caged(card) and self._keyword_payment(seat, card, cost) is not None:
                    actions.append(UNEARTH + card.name)
        actions += EXILE.offers(self, seat, sorcery_timing)
        actions += LIBRARY.offers(self, seat, sorcery_timing)
        actions += PLOTTED.offers(self, seat, sorcery_timing)
        actions += MILLED.offers(self, seat, sorcery_timing)
        for spell in _unique([p.card.prepare for p in seat.battlefield if p.prepared and p.card.prepare]):
            if (sorcery_timing or seat.flash_turn == self.turn or self._instant_speed(seat, spell)) and self._can_cast(seat, spell):
                actions.append(CAST_PREPARED + spell.name)
        actions += [TURN_UP + self.label(p) for p in self._turn_up_options(seat)]  # manifested creature cards
        if sorcery_timing and seat.companion is not None and not seat.companion_used and self._pay_cost(seat, cost_of(COMPANION_COST)) is not None:
            actions.append(COMPANION + seat.companion.name)
        for card in _unique(seat.hand):
            if self.name_locked(card):  # Pithing Needle: cycling and channel are activated abilities too
                continue
            if (found := cycling(card)) and self._can_cycle(seat, found[1], found[3]):
                actions.append(CYCLE + card.name)
            for ability in hand_abilities(card)[:1]:
                if (not ability.sorcery_speed or sorcery_timing) and self._pay_cost(seat, self._hand_ability_cost(seat, ability)) is not None \
                        and self._effects_possible(seat, ability.effects, source_qualities(card)):
                    actions.append(ACTIVATE_HAND + card.name)
        for card in _unique(seat.graveyard):
            for ability in activated_abilities(card):
                if ability.from_graveyard and not self.name_locked(card) and (sorcery_timing or not ability.sorcery_speed) \
                        and not (ability.condition and not self.condition_holds(ability.condition, seat, None)) \
                        and self._zone_ability_payable(seat, ability) \
                        and self._graveyard_targets_exist(seat, card, ability):
                    actions.append(ACTIVATE_GRAVEYARD + card.name)
                    break
        for card in _unique(seat.command_zone):
            if any(a.from_command_zone and self._zone_ability_payable(seat, a) for a in activated_abilities(card)):
                actions.append(ACTIVATE_COMMAND + card.name)
        if sorcery_timing:
            actions += list(self._unlocks(seat))
        actions += list(self._activations(seat, sorcery_timing))
        return actions

    def _door_unlocked(self, room: Permanent, door: Card) -> None:
        """A door of `room` just unlocked: its "When you unlock this door" abilities trigger (and no other door's)."""
        seat = self.controller(room)
        self.broadcast({"event": "door_unlocked", "seat": seat.index, "card": _checked(room.real_card).name, "door": door.name})
        for line in rules_lines(door):
            self.trigger("unlock_door", room, seat, text=line)

    def _unlocks(self, seat: Seat) -> dict[str, tuple[Permanent, Card]]:
        """The locked doors `seat` can unlock now by paying their mana costs, keyed by action text."""
        found = {}
        for room in seat.battlefield:
            if room.real_card is not None and is_room(room.real_card):
                for door in (room.real_card, _checked(room.real_card.alternate)):
                    if door.name not in room.doors and self._payment(seat, door) is not None:
                        found[f"{UNLOCK}{door.name} of {self.label(room)}"] = (room, door)
        return found

    def unlock_door(self, room: Permanent, door: Card) -> None:
        """The door joins the Room's unlocked doors; the Room reads as those doors from now on."""
        room.doors += (door.name,)
        room.card = room_view(room.real_card, room.doors)
        self._door_unlocked(room, door)

    def _activations(self, seat: Seat, sorcery_timing: bool) -> dict[str, tuple[Permanent, ActivatedAbility]]:
        """Activated abilities `seat` can activate now, keyed by their action text."""
        options = {}
        for permanent in seat.battlefield:
            granted = [a for other in self.seats for attachment in other.battlefield if attachment.attached_to is permanent
                       for a in granted_abilities(attachment.card)]
            granted += [ability for source in seat.battlefield if not self.loses_abilities(source)  # Bootleggers' Stash: "Lands you control have ..."
                        for kind, ability in group_activated_grants(source.card) if has_type(permanent.card, kind)]
            granted += [ability for source in seat.battlefield if not self.loses_abilities(source)  # Hazel's Brewmaster
                        and (kind := exiled_abilities_kind(source.card)) and has_type(permanent.card, kind)
                        for owner, card in source.exiled_with if "Creature" in card.type_line and any(c is card for c in owner.exile)
                        for ability in activated_abilities(card)]
            own = [] if self.loses_abilities(permanent) else activated_abilities(permanent.card)
            for ability in [*own, *granted]:
                if not ability.discard_self and not ability.from_graveyard and not ability.from_command_zone \
                        and self._can_activate(seat, permanent, ability, sorcery_timing):
                    text = ability.text.replace("CARDNAME", permanent.card.name)
                    options[f"{ACTIVATE}{self.label(permanent)}: {text}"] = (permanent, ability)
        return options

    def as_though_haste(self, seat: Seat) -> bool:
        """Whether `seat` may use its creatures' {T} abilities as though they had haste (Tyvar, Thousand-Year Elixir, Shang-Chi)."""
        return any(activates_as_though_haste(p.card) and not self.loses_abilities(p) for p in seat.battlefield)

    def summoning_sick(self, seat: Seat, permanent: Permanent) -> bool:
        """Whether `permanent` can't use an ability with {T} yet (CR 302.6): a creature that has not been under its controller's control
        since the start of the turn, unless it has haste, however it got it, or `seat` may use creatures' {T} abilities as though they did."""
        return permanent.sick and "Creature" in permanent.card.type_line \
            and not self.has_keyword(permanent, "haste") and not self.as_though_haste(seat)

    def _can_activate(self, seat: Seat, permanent: Permanent, ability: ActivatedAbility, sorcery_timing: bool) -> bool:
        card = permanent.card
        if self._ability_barred(permanent):
            return False
        if ability.tap and self._tap_abilities_barred(permanent):  # Serra Bestiary
            return False
        if ability.sorcery_speed and not sorcery_timing and not (ability.loyalty is not None and instant_loyalty(card)):
            return False  # Teferi, Master of Time: his loyalty abilities at instant speed, on any turn (still once each turn)
        if ability.tap and (permanent.tapped or self.summoning_sick(seat, permanent)):
            return False
        if ability.once_per_turn and permanent.activated_turn.get(ability.text) == self.turn:
            return False
        if ability.power_up and ability.text in permanent.activated_turn:  # "Activate each power-up ability only once."
            return False
        if ability.loyalty is not None and (permanent.loyalty_turn == self.turn
                                            or (permanent.loyalty or 0) + ability.loyalty < 0):
            return False
        if not self._card_costs_payable(seat, permanent, ability):
            return False
        if ability.condition and not self.condition_holds(ability.condition, seat, permanent):
            return False
        if (ability.reconfigure == "unattach" or ability.unattach_source) and permanent.attached_to is None:
            return False
        if ability.reconfigure == "attach" and not any(p is not permanent and "Creature" in p.card.type_line
                                                       for p in seat.battlefield):
            return False
        if ability.crew and (permanent.original is not None
                             or any(i.source is permanent and getattr(i.ability, "crew", 0) for i in self.stack)  # already crewing
                             or sum(self.power(p) for p in self._crew_candidates(seat, permanent, crewing=True)) < ability.crew):
            return False
        if self._ability_payment(seat, permanent, ability) is None:
            return False
        if any(" with mana value x" in (target_kind(e) or "") for e in ability.effects) and not self._ability_x_values(seat, permanent, ability):
            return False  # The Mycosynth Gardens: no X it can pay for has a target "with mana value X"
        if ability.sacrifice_x and not self._sacrifice_x_values(seat, permanent, ability):
            return False  # Ruthless Technomancer: no X it can sacrifice for (not 0) has a target "with power X or less"
        return self._effects_possible(seat, ability.effects, source_qualities(card), permanent)

    def _sacrifice_x_values(self, seat: Seat, permanent: Permanent, ability: ActivatedAbility) -> list[int]:
        """ "Sacrifice X artifacts": the X `seat` can sacrifice for, that leave its "power X or less" targets something (Ruthless Technomancer;
        "X can't be 0")."""
        most = min(len(self._sacrifice_choices(seat, permanent, ability)), MAX_X)
        return [n for n in self._x_values_with_targets(seat, list(ability.effects), source_qualities(permanent.card), most)
                if n or not ability.x_not_zero]

    def _ability_x_values(self, seat: Seat, permanent: Permanent, ability: ActivatedAbility) -> list[int]:
        """The X that `seat` can pay for an "{X}" activated ability and that leave its "with mana value X" targets something."""
        most = 0
        while most < MAX_X and self._ability_payment(seat, permanent, ability, most + 1) is not None:
            most += 1
        return self._x_values_with_targets(seat, list(ability.effects), source_qualities(permanent.card), most)

    def _card_costs_payable(self, seat: Seat, source: Permanent | None, ability: ActivatedAbility) -> bool:
        """Whether `seat` has what the ability's costs other than mana ask for: the life, the cards to discard or exile from the graveyard,
        the permanents to sacrifice, the counters to remove, the creatures to tap. `source` is None when the ability works from a zone."""
        if self._life_cost(seat, ability) > seat.life:  # CR 119.4
            return False
        if ability.energy > seat.player_counters.get("energy", 0):  # CR 107.14: energy is paid from the player's counters
            return False
        if len(self._discard_cost_choices(seat, ability)) < ability.discard or len(self._exile_cost_choices(seat, ability)) < ability.exile_graveyard:
            return False
        if ability.sacrifice_other and not ability.sacrifice_x and len(self._sacrifice_choices(seat, source, ability)) < ability.sacrifice_count:
            return False
        if ability.remove_counter and source is not None and source.counters.get(ability.remove_counter, 0) < ability.remove_count:
            return False
        if ability.remove_among and sum(n for _, _, n in self._counters_among(seat, source)) < ability.remove_among:
            return False
        if ability.bounce_other and not any(_permanent_matches(ability.bounce_other, p.card) for p in seat.battlefield):
            return False
        if ability.craft and not self._craft_choices(seat, source, ability.craft):
            return False
        return not ability.tap_creatures or len(self._crew_candidates(seat, source, ability.tap_legendary, ability.tap_type)) >= ability.tap_creatures

    def _craft_choices(self, seat: Seat, source: Permanent | None, kind: str) -> list:
        """Craft with artifact: the other artifacts `seat` controls and the artifact cards in its graveyard it could exile."""
        return [p for p in seat.battlefield if p is not source and _permanent_matches(kind, p.card)] \
            + [c for c in _unique(seat.graveyard) if _card_matches(kind, c)]

    def _discard_cost_choices(self, seat: Seat, ability: ActivatedAbility) -> list[Card]:
        """The cards in hand `ability`'s discard cost may discard: any card, or one of its kind ("Discard a creature card")."""
        return [c for c in seat.hand if not ability.discard_kind or _card_matches(ability.discard_kind, c)]

    def _exile_cost_choices(self, seat: Seat, ability: ActivatedAbility) -> list[Card]:
        """The cards of `seat`'s graveyard that could be exiled to pay the ability's "Exile a creature card" cost."""
        return [c for c in seat.graveyard if _card_matches(ability.exile_graveyard_kind or "card", c)]

    def _life_cost(self, seat: Seat, ability: ActivatedAbility) -> int:
        return ability.life + (len(seat.color_identity) if ability.life_identity else 0)

    def _sacrifice_choices(self, seat: Seat, source: Permanent | None, ability: ActivatedAbility) -> list[Permanent]:
        """What `seat` could sacrifice to pay the ability's "Sacrifice a creature" cost."""
        kind = _checked(ability.sacrifice_other)
        return [p for p in seat.battlefield if _permanent_matches(kind, p.card) and not (ability.sacrifice_another and p is source)]

    def _crew_candidates(self, seat: Seat, vehicle: Permanent | None, legendary: bool = False, kind: str = "",
                         crewing: bool = False) -> list[Permanent]:
        """The untapped creatures that could crew `vehicle` (summoning sickness doesn't matter, CR 702.122); only legendary
        ones, for Relic of Legends. `crewing`: for a crew ability, so not one that can't crew Vehicles (Revoke Privileges)."""
        if crewing:
            return [p for p in self._crew_candidates(seat, vehicle) if not self.has_keyword(p, CANT_CREW)]
        if kind in ("permanent", "artifact"):  # Gene Pollinator: "Tap an untapped permanent you control"; Bladewheel Chariot: "artifacts"
            return [p for p in seat.battlefield if p is not vehicle and not p.tapped and (kind == "permanent" or "Artifact" in p.card.type_line)]
        return [p for p in seat.battlefield if p is not vehicle and not p.tapped and "Creature" in p.card.type_line
                and (not legendary or "Legendary" in p.card.type_line) and (not kind or kind in subtypes_of(p.card))]

    def become_creature(self, vehicle: Permanent) -> None:
        """A crewed Vehicle is an artifact creature until end of turn."""
        if vehicle.original is None:
            vehicle.original = vehicle.card
            vehicle.card = dataclasses.replace(vehicle.card, type_line=vehicle.card.type_line.replace("Artifact", "Artifact Creature", 1))
            self.broadcast({"event": "became_creature", "card": vehicle.card.name})

    def animate(self, permanent: Permanent, power: int, toughness: int, colors: tuple[str, ...], subtypes: str,
                artifact: bool, keywords: frozenset[str], on_your_turn: frozenset[str] = frozenset()) -> None:
        """"Until end of turn, this land becomes a 3/3 green Ape creature with trample. It's still a land.": it keeps
        its other types and gains Creature (and Artifact); the card comes back at end of turn (like a crewed Vehicle)."""
        base = permanent.original or permanent.card
        permanent.original = base
        types = base.type_line.partition("\u2014")[0].split()
        for added in (["Artifact"] if artifact and "Artifact" not in types else []) + ["Creature"]:
            if added not in types:
                types.append(added)
        type_line = " ".join(types) + (f" \u2014 {subtypes}" if subtypes else "")
        permanent.card = dataclasses.replace(base, type_line=type_line, power=str(power), toughness=str(toughness),
                                             colors=colors or base.colors)
        if keywords:
            permanent.until_end_of_turn.append(Modifier(0, 0, keywords))
        if on_your_turn:
            permanent.until_end_of_turn.append(Modifier(0, 0, on_your_turn, your_turn=True))
        self.broadcast({"event": "became_creature", "card": permanent.card.name, "power": power, "toughness": toughness})

    def add_subtype_until_end_of_turn(self, permanent: Permanent, subtype: str) -> None:
        """Sarkhan, Dragon Ascendant: "Until end of turn, Sarkhan becomes a Dragon in addition to his other types." The card it was
        comes back in the cleanup step, as an animated land's does."""
        card = permanent.card
        head, dash, tail = card.type_line.partition(" \u2014 ")
        permanent.original = permanent.original or card
        permanent.card = dataclasses.replace(card, type_line=f"{head} \u2014 {tail} {subtype}" if dash else f"{head} \u2014 {subtype}")

    def animate_for_good(self, permanent: Permanent, power: int, toughness: int, colors: tuple[str, ...], subtypes: str,
                         keywords: frozenset[str], grant: str = "") -> None:
        """Soulstone Sanctuary, Great Hall of the Biblioplex: "This land becomes a 3/3 creature with vigilance ..." with no duration: it
        stays a creature (the card it was is forgotten, so the cleanup step keeps it), and its keywords and quoted ability are written
        on it."""
        self.animate(permanent, power, toughness, colors, subtypes, False, frozenset())
        permanent.original = None
        lines = [keyword.capitalize() for keyword in sorted(keywords)] + ([grant] if grant else [])
        if lines:
            permanent.card = dataclasses.replace(permanent.card, oracle_text="\n".join([permanent.card.oracle_text, *lines]).strip())

    def become_creature_for_good(self, permanent: Permanent, power: int, toughness: int, subtype: str) -> None:
        """Tezzeret, Cruel Captain's emblem: "If it's not a creature, it becomes a 0/0 Robot artifact creature." With no duration it is
        for good: `animate`, then the card it was is forgotten so the cleanup step keeps it."""
        base = (permanent.original or permanent.card).type_line.partition("\u2014")[2].split()
        self.animate(permanent, power, toughness, (), " ".join(base + [subtype]), True, frozenset())
        permanent.original = None

    def animate_until_next_turn(self, controller: Seat, permanent: Permanent) -> None:
        """Karn, the Great Creator's +1: until `controller`'s next turn the noncreature artifact is an artifact creature with power and
        toughness each equal to its mana value (it reverts in that player's untap step, not in the cleanup step)."""
        value = int(permanent.card.cmc)
        self.animate(permanent, value, value, (), (permanent.original or permanent.card).type_line.partition("\u2014")[2].strip(), True, frozenset())
        permanent.animated_until = controller.index

    def become_land_until_next_turn(self, controller: Seat, permanent: Permanent, color: str) -> None:
        """Hydro-Man: until `controller`'s next turn `permanent` is a land (keeping its supertypes, CR 205.1a; no longer a creature) with
        its abilities and "{T}: Add {color}."; like Karn's animation it reverts in that player's untap step."""
        base = permanent.original or permanent.card
        supertypes = [word for word in base.type_line.partition("\u2014")[0].split() if word in ("Legendary", "Snow")]
        permanent.original = base
        permanent.card = dataclasses.replace(base, type_line=" ".join([*supertypes, "Land"]), power=None, toughness=None,
                                             oracle_text=f"{base.oracle_text}\n{{T}}: Add {{{color}}}.", produced_mana=(color,))
        permanent.animated_until = controller.index

    def learn(self, seat: Seat) -> None:
        """Learn: `seat` may put a Lesson card from outside the game (its sideboard) into its hand, or discard a card to draw
        a card, or do neither."""
        lessons = [card for card in seat.sideboard if has_type(card, "Lesson")]
        options = [f"{card.name} (outside the game)" for card in lessons] + (["Discard a card to draw a card"] if seat.hand else []) + ["Nothing"]
        pick = seat.player.choose(LEARN_PROMPT, options)
        if pick < len(lessons):
            seat.sideboard.remove(lessons[pick])
            seat.hand.append(lessons[pick])
            self.broadcast({"event": "returned_to_hand", "seat": seat.index, "card": lessons[pick].name, "from": "sideboard"})
        elif options[pick] == "Discard a card to draw a card":
            self.discard(seat, 1)
            self.draw(seat, 1)

    def wish_artifact(self, seat: Seat, source: str) -> None:
        """Karn, the Great Creator's −2: "You may reveal an artifact card you own from outside the game or choose a face-up artifact
        card you own in exile. Put that card into your hand." Outside the game is the sideboard; a foretold card is face down."""
        face_down = [card for _, card in seat.foretold]
        options = [(seat.sideboard, card, f"{card.name} (outside the game)") for card in seat.sideboard if "Artifact" in card.type_line] + \
            [(seat.exile, card, f"{card.name} (exile)") for card in seat.exile
             if "Artifact" in card.type_line and not any(card is c for c in face_down)]
        if not options:
            return
        i = seat.player.choose(WISH_PROMPT(source), [label for _, _, label in options] + ["Nothing"])
        if i < len(options):
            zone, card, _ = options[i]
            zone.remove(card)
            seat.hand.append(card)
            self.broadcast({"event": "returned_to_hand", "seat": seat.index, "card": card.name, "from": "sideboard" if zone is seat.sideboard else "exile"})

    def _opponent_dealt_noncombat_damage(self, victim: Seat) -> None:
        """Master of Barbs: "Whenever one or more opponents are dealt noncombat damage, ...": once for each spell or ability, however
        many of its controller's opponents it dealt damage to."""
        for watcher in self.opponents(victim):
            if self.resolving_item is not None:
                if watcher.index in self.resolving_heard:
                    continue
                self.resolving_heard.add(watcher.index)
            for permanent in list(watcher.battlefield):
                self.trigger("opponents_noncombat_damage", permanent, watcher)

    def _opponent_lost_one(self, victim: Seat) -> None:
        """Ob Nixilis, Captive Kingpin: once for each spell or ability, however many opponents it made lose exactly 1 life."""
        for watcher in self.opponents(victim):
            if self.resolving_item is not None:
                if ("lost_one", watcher.index) in self.resolving_heard:
                    continue
                self.resolving_heard.add(("lost_one", watcher.index))
            for permanent in list(watcher.battlefield):
                self.trigger("opponent_lost_one", permanent, watcher)

    def _your_turn_creature(self, permanent: Permanent) -> None:
        """Kaito, Bane of Nightmares: on its controller's turn it is a 3/4 Ninja creature with hexproof, a planeswalker still
        (CR 306.8: damage dealt to it is marked and removes loyalty). The cleanup step reverts it. The "as long as he has loyalty
        counters" clause is left out: a planeswalker without loyalty is put into the graveyard at once (CR 704.5i)."""
        if (animation := your_turn_creature(permanent.card)) is not None:
            power, toughness, subtype, keyword = animation
            base = (permanent.original or permanent.card).type_line.partition("\u2014")[2].split()
            self.animate(permanent, power, toughness, (), " ".join(base + [subtype]), False, frozenset({keyword}))

    def awaken(self, land: Permanent, count: int) -> None:
        """Awaken N (CR 702.113a): "put N +1/+1 counters on target land you control and it becomes a 0/0 Elemental creature with haste.
        It's still a land." For good; when it leaves the battlefield it is the land card again."""
        base = land.original or land.card
        self.animate(land, 0, 0, (), " ".join(base.type_line.partition("\u2014")[2].split() + ["Elemental"]), False, frozenset())
        land.card = dataclasses.replace(land.card, oracle_text=f"{land.card.oracle_text}\nHaste".strip())
        land.awakened = True
        self.put_counters(land, PLUS, count)

    def earthbend(self, land: Permanent, count: int) -> None:
        """Earthbend N (its reminder text): the land becomes a 0/0 creature with haste that's still a land, for good (not until
        end of turn), and gets N +1/+1 counters; when it dies or is exiled it returns to the battlefield tapped, as a land again."""
        base = land.original or land.card
        self.animate(land, 0, 0, (), base.type_line.partition("\u2014")[2].strip(), False, frozenset())
        land.card = dataclasses.replace(land.card, oracle_text=f"{land.card.oracle_text}\nHaste".strip())
        land.earthbent = True
        self.put_counters(land, PLUS, count)

    def move_counters(self, source: Permanent, destination: Permanent, counter: str | None, count: int | None) -> None:
        """Move up to `count` counters (all of them if None) from one permanent to another. They are moved, not put
        on it, so nothing that doubles counters applies."""
        if counter is None:  # Nexus Mentality: all counters, of every kind
            for kind in list(source.counters):
                self.move_counters(source, destination, kind, count)
            return
        moved = min(source.counters.get(counter, 0), source.counters.get(counter, 0) if count is None else count)
        if not moved:
            return
        self.remove_counters(source, counter, moved)
        destination.counters[counter] = destination.counters.get(counter, 0) + moved
        self.broadcast({"event": "counters", "card": destination.card.name, "counter": counter,
                        "added": moved, "total": destination.counters[counter]})
        if counter == "level":
            self._relevel(destination)
        self._plus_counters_put(destination, counter, moved)

    def _pay_card_costs(self, seat: Seat, source: Permanent | None, ability: ActivatedAbility, sacrifice_x: int = 0, name: str = "",
                        discard_x: int = 0) -> None:
        """Pay an activated ability's "Sacrifice a creature", "Discard a card" and "Exile a card from your
        graveyard" costs (CR 602.2b). `source` is None, and `name` the card's, when the ability works from a zone."""
        name = source.card.name if source is not None else name
        if ability.energy:
            self.change_energy(seat, -ability.energy)
        if ability.craft:  # Craft: exile another artifact you control or an artifact card from your graveyard
            options = self._craft_choices(seat, source, ability.craft)
            material = options[seat.player.choose(CRAFT_PROMPT(name), [self.label(o) if isinstance(o, Permanent) else f"{o.name} (graveyard)"
                                                                       for o in options])]
            if isinstance(material, Permanent):
                self._leave_battlefield(material, "exiled", destination="exile")
            else:
                seat.graveyard.remove(material)
                self._move_card(seat, material, "exile")
                self._left_graveyard(seat, [material])
        if ability.crew:  # tap creatures until their power adds up to the crew number
            crewed = 0
            while crewed < ability.crew:
                options = self._crew_candidates(seat, source, crewing=True)
                member = options[seat.player.choose(CREW_PROMPT(name), [self.label(p) for p in options])]
                self.tap(member)
                crewed += self.power(member)
        self.cost_tapped_power = 0
        for _ in range(ability.tap_creatures):  # like crewing, but a fixed number of creatures
            options = self._crew_candidates(seat, source, ability.tap_legendary, ability.tap_type)
            member = options[seat.player.choose(CREW_PROMPT(name), [self.label(p) for p in options])]
            self.cost_tapped_power += self.power(member)
            self.tap(member)
        if ability.bounce_other:  # Quirion Ranger: "Return a Forest you control to its owner's hand"
            options = [p for p in seat.battlefield if _permanent_matches(ability.bounce_other, p.card)]
            self.return_to_hand(options[seat.player.choose(RETURN_COST_PROMPT(name), [self.label(p) for p in options])])
        if ability.discard_hand:  # Lion's Eye Diamond
            for card in list(seat.hand):
                seat.hand.remove(card)
                self.broadcast({"event": "discard", "seat": seat.index, "card": card.name})
                self._discard_into_zone(seat, card)
        for _ in range(discard_x if ability.discard_x else ability.discard):
            options = self._discard_cost_choices(seat, ability)
            card = options[seat.player.choose(DISCARD_COST_PROMPT(name), [c.name for c in options])]
            seat.hand.remove(card)
            self.broadcast({"event": "discard", "seat": seat.index, "card": card.name})
            self._discard_into_zone(seat, card)
        for _ in range(ability.exile_graveyard):
            options = self._exile_cost_choices(seat, ability)
            card = options[seat.player.choose(EXILE_COST_PROMPT(name), [c.name for c in options])]
            seat.graveyard.remove(card)
            self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": "exile"})
            self._move_card(seat, card, "exile")
        if ability.exile_graveyard:
            self._left_graveyard(seat)
        if ability.remove_counter and source is not None:
            self.remove_counters(source, ability.remove_counter, ability.remove_count)
        for _ in range(ability.remove_among):  # Tekuthal: one counter at a time, from any of them (CR 118.3)
            held = self._counters_among(seat, source)
            permanent, kind, _ = held[seat.player.choose(REMOVE_AMONG_PROMPT(name), [f"{self.label(p)}: {k}" for p, k, _ in held])]
            if kind == "loyalty":
                permanent.loyalty = (permanent.loyalty or 0) - 1
            else:
                self.remove_counters(permanent, kind, 1)
        if ability.put_counter and source is not None:
            self.put_counters(source, ability.put_counter, 1, by=seat)
        self._pay_sacrifice_cost(seat, name, source, ability, sacrifice_x if ability.sacrifice_x else None)

    def _pay_sacrifice_cost(self, seat: Seat, name: str, source: Permanent | None, ability: ActivatedAbility,
                            count: int | None = None) -> None:
        """Sacrifice what the ability's "Sacrifice a creature" cost asks for (`count`: X, when it is "Sacrifice X creatures"); `source` is None
        when the ability works from a zone."""
        if count is None:
            count = ability.sacrifice_count if ability.sacrifice_other else 0
        chosen = []
        for _ in range(count):
            options = [p for p in self._sacrifice_choices(seat, source, ability) if p not in chosen]
            chosen.append(options[seat.player.choose(SACRIFICE_COST_PROMPT(name), [self.label(p) for p in options])])
        self.cost_sacrificed_power = sum(self.power(p) for p in chosen)
        self.cost_sacrificed_toughness = sum(self.toughness(p) or 0 for p in chosen)
        self.cost_sacrificed_value = int(sum(p.card.cmc for p in chosen))
        self.cost_sacrificed_cards = tuple(p.card for p in chosen)
        self.cost_sacrificed_suspected = any(p.suspected for p in chosen)
        if chosen:
            self._leave_together([(p, "sacrificed") for p in chosen])

    def _ability_payment(self, seat: Seat, permanent: Permanent, ability: ActivatedAbility,
                         x: int = 0, target: Permanent | None = None) -> Payment | None:
        cost = (cost_of(ability.mana_cost) if ability.mana_cost else Cost()).with_x(x)
        if ability.discount_each:  # The Lonely Mountain: "costs {1} less to activate for each Equipment you control"
            kind = ability.discount_each.removeprefix("other ")  # Etherium Pteramander: "for each other artifact": not itself
            cost = cost.reduced(sum(_permanent_matches(kind, p.card) for p in seat.battlefield
                                    if not (kind != ability.discount_each and p is permanent)))
        if ability.equip:
            cost = Cost() if self._free_equip(seat) else cost.reduced(self._equip_discount(seat, ability, target))
        if ability.power_up and permanent.entered_turn == self.turn and permanent.card.mana_cost:  # "Reduce the cost by her mana cost
            cost = cost.minus(cost_of(permanent.card.mana_cost))  # if she entered this turn."
        if _is_token(permanent.card) and "Artifact" in permanent.card.type_line:  # Mutagen Man
            cost = cost.reduced(sum(owner is seat and key == "token_ability_discount" for owner, _, key in self._static_rules()))
        # A permanent can't tap for mana to pay for its own {T} or sacrifice ability.
        self.payer._spending_x, self.payer._waterbending = "{X}" in ability.mana_cost, ability.waterbend
        try:
            return self._pay_cost(seat, cost, exclude=permanent if ability.tap or ability.sacrifice or ability.exile_source else None)
        finally:
            self.payer._spending_x = self.payer._waterbending = False

    def _free_equip(self, seat: Seat) -> bool:
        """Kili the Resourceful: with an enduring story, the first equip ability activated this turn costs {0}. Puresteel Paladin: while
        its condition holds, every Equipment has equip {0} too (CR 702.6)."""
        live = [p for p in seat.battlefield if not self.loses_abilities(p)]
        if any((condition := free_equip_while(p.card)) and self.condition_holds(condition, seat, p) for p in live):
            return True
        return seat.enduring_story and seat.equip_turn != self.turn and any(free_first_equip(p.card) for p in live)

    def _equip_discount(self, seat: Seat, ability: ActivatedAbility, target: Permanent | None) -> int:
        """How much less an equip ability costs for `target` (Dwarven Mauler's own discount; Dragonfire Blade's, one for each of its
        colors); without a target yet, for the creature it would cost least for."""
        if target is None:
            return max((self._equip_discount(seat, ability, p) for p in seat.battlefield if "Creature" in p.card.type_line), default=0)
        own = 0 if self.loses_abilities(target) else equip_target_discount(target.card)
        return own + (len(target.card.colors) if ability.discount_target_colors else 0)

    def _mana_spent_matches(self, seat: Seat, source: Permanent, card: Card, from_command_zone: bool, tapped) -> bool:
        """Whether `source`'s "When that mana is spent to cast ..." rider applies to casting `card`. A Study Hall
        tapped for its plain {C} spent no such mana: only its "{1}, {T}" ability carries the rider."""
        rider = mana_spent_trigger(source.card)
        if rider is None or (filter_mana_ability(source.card) and source not in getattr(tapped, "filters", ())):
            return False
        if rider.copy:  # Pyromancer's Goggles: "a red instant or sorcery spell"
            return parse_filter(rider.copy).matches(card)
        if rider.haste:  # Arena of Glory: "If any of that mana is spent on a creature spell"
            return "Creature" in card.type_line
        if rider.spell == "commander":
            return from_command_zone and card.name in seat.commander_names
        if "Creature" not in card.type_line:
            return False
        types = set(subtypes_of(card))
        commanders = [c for zone in (seat.command_zone, seat.graveyard, seat.exile, seat.library, seat.hand) for c in zone
                      if c.name in seat.commander_names] + [p.card for p in seat.battlefield if p.card.name in seat.commander_names]
        return any(types & set(subtypes_of(c)) for c in commanders)

    def _controls_oathbreaker(self, seat: Seat) -> bool:
        """Whether the seat has its Oathbreaker (a commander other than the signature spell) on the battlefield."""
        return any(p.card.name in seat.commander_names and p.card.name != seat.signature for p in seat.battlefield)

    def commander_tax(self, seat: Seat, card: Card) -> int:
        return COMMANDER_TAX * seat.commander_casts.get(card.name, 0)

    def _static_rules(self) -> list[tuple[Seat, Permanent, str]]:
        """Every rules-changing static ability on the battlefield: (its controller, the permanent, its key)."""
        view = self._board_view()
        if view.rules is None:
            view.rules = [(s, p, key) for s in self.live_seats() for p in s.battlefield if id(p) not in view.stripped
                          for key in rules_statics(p.card)]
        return view.rules

    def _instant_speed(self, seat: Seat, card: Card) -> bool:
        """Whether `seat` may cast `card` at instant speed: an instant, flash, or a permanent that lets it ("You may cast creature
        spells as though they had flash")."""
        if _instant_speed(card) or (seat.sorcery_flash and "Sorcery" in card.type_line):  # Teferi, Time Raveler's +1
            return True
        return any(owner is seat and key.startswith("flash:") and _flash_covers(key.removeprefix("flash:"), card)
                   for owner, _, key in self._static_rules())

    def _cast_barred(self, seat: Seat, card: Card) -> bool:
        """Whether a static ability stops `seat` casting `card` now: "Your opponents can't cast spells during your turn" (Kutzil),
        "... during combat" (Marisi), one spell a turn (Rule of Law), "You can't cast creature spells" (Steel Golem)."""
        casts = sum(1 for turn, _ in seat.cast_log if turn == self.turn)
        if seat.cast_barred and seat.cast_barred[0] == self.turn and (not seat.cast_barred[1] or "Creature" not in card.type_line):
            return True  # Silence, Ranger-Captain of Eos
        for owner, _, key in self._static_rules():
            if key == "opp_no_cast:turn" and owner is not seat and self.seats[self.active] is owner:
                return True
            if key == "opp_no_cast:combat" and owner is not seat and self.step in COMBAT_STEPS:
                return True
            if key == "opp_sorcery_speed" and owner is not seat \
                    and not (seat.index == self.active and self.step in ("main1", "main2") and not self.stack):
                return True  # Teferi, Time Raveler: only when they could cast a sorcery (CR 307.1)
            if key == "one_spell:each" and casts >= 1 or key == "one_spell:you" and owner is seat and casts >= 1:
                return True
            if key == "one_noncreature:each" and "Creature" not in card.type_line and any(  # Deafening Silence
                    turn == self.turn and "Creature" not in cast.type_line for turn, cast in seat.cast_log):
                return True
            if owner is seat and key.startswith("no_cast_kind:") and ("Creature" in card.type_line) == (key.endswith(":creature")):
                return True
        return False

    def _land_drops(self, seat: Seat) -> int:
        """How many lands `seat` may play a turn: one, and one more for each "You may play an additional land" it controls."""
        extra = seat.extra_lands if seat.extra_lands_turn == self.turn else 0
        return 1 + extra + sum(1 for owner, _, key in self._static_rules()
                               if (owner is seat and key == "extra_land") or key == "extra_land:all")  # Rites of Flourishing: every player

    def _graveyard_lands(self, seat: Seat) -> bool:
        return any(owner is seat and key == "graveyard_lands" for owner, _, key in self._static_rules())

    def _land_type_mana(self, land: Permanent) -> frozenset[str]:
        """The mana a land can make because a static ability gives it basic land types: "Each land is a Swamp" (Urborg) for every
        land, "Lands you control are every basic land type" (Dryad of the Ilysian Grove) for its controller's."""
        controller = self.controller_of(land)
        mana: set[str] = set()
        for owner, _, key in self._static_rules():
            if key == "land_type:all_yours" and owner is controller:
                mana |= set("WUBRG")
            elif key.startswith("land_type:") and key != "land_type:all_yours":
                mana.add(key.removeprefix("land_type:"))
        return frozenset(mana)

    def _ability_barred(self, permanent: Permanent, mana: bool = False) -> bool:
        """Whether a static ability stops the abilities of `permanent` being activated: Stony Silence (artifacts), Clarion Conqueror
        (artifacts, creatures and planeswalkers), Karn, the Great Creator (an opponent's artifacts), Grand Abolisher
        (an opponent's artifacts, creatures and enchantments, on its controller's turn), Pithing Needle (the chosen name, unless
        `mana`: a mana ability). A land's mana ability is not stopped by the second."""
        if not mana and self.name_locked(permanent.card):
            return True
        if permanent.locked_while_tapped:  # Braided Net, until it untaps (mana abilities too: they are activated abilities)
            return True
        locks = {NO_ACTIVATING, NO_ACTIVATING_TAP} if mana else {NO_ACTIVATING, NO_ACTIVATING_NONMANA}  # Arrest; Faith's Fetters: "unless they're mana
        if any(locks & buff.modifier.keywords for a in self._board_view().attached.get(id(permanent), ())  # abilities"
               for buff in attached_abilities(a.card)):
            return True
        controller = self.controller_of(permanent)
        for owner, _, key in self._static_rules():
            if key.startswith("lock:") and any(t in permanent.card.type_line for t in key.removeprefix("lock:").split(",")):
                return True  # Stony Silence; Clarion Conqueror: artifacts, creatures and planeswalkers
            if key.startswith("lock_opp:") and owner is not controller and any(t in permanent.card.type_line for t in key.removeprefix("lock_opp:").split(",")):
                return True  # Karn, the Great Creator: its controller's opponents' artifacts, on every turn
            if key.startswith("opp_lock:") and owner is not controller and self.seats[self.active] is owner \
                    and any(t in permanent.card.type_line for t in key.removeprefix("opp_lock:").split(",")):
                return True
        return False

    def _tap_abilities_barred(self, permanent: Permanent) -> bool:
        """Serra Bestiary: "its activated abilities with {T} in their costs can't be activated" (its mana abilities: `_ability_barred`
        with `mana`, which takes them all to have {T} in their costs)."""
        return any(NO_ACTIVATING_TAP in buff.modifier.keywords for a in self._board_view().attached.get(id(permanent), ())
                   for buff in attached_abilities(a.card))

    def uncounterable(self, item: StackItem) -> bool:
        """Whether a permanent its controller has says the spell can't be countered (Rhythm of the Wild, Hexing Squelcher)."""
        if item.cant_be_countered or item.controller.uncounterable_turn == self.turn:  # Veil of Summer: "this turn"
            return True
        return any(owner is item.controller and (key == "uncounterable:spell" or key == "uncounterable:creature"
                                                 and "Creature" in item.card.type_line)
                   for owner, _, key in self._static_rules())

    def _plays_from_top(self, seat: Seat, card: Card) -> TopOfLibrary | None:
        """The permission of a permanent of `seat`'s that lets them play `card`, the top card of their library, as a land or cast it;
        None if none does."""
        for permanent in seat.battlefield:
            rule = top_of_library(permanent.card)
            if rule is None or (rule.attached and permanent.attached_to is None) or self.loses_abilities(permanent):
                continue
            if is_land(card):
                if rule.lands and (rule.lands == "any" or "Snow" in card.type_line):
                    return rule
            elif any(self._top_spell_matches(term, card, permanent) for term in rule.spells):
                return rule
        return None

    @staticmethod
    def _top_spell_matches(term: str, card: Card, permanent: Permanent) -> bool:
        """One kind of spell a "from the top of your library" permission names: "", "artifact", "colorless", "Goblin", "creature of
        the chosen type", "with flash or flying", "with mana value 4 or greater"."""
        if not term:
            return True
        if term == "colorless":
            return not card.colors
        if term == "creature of the chosen type":  # Realmwalker
            return "Creature" in card.type_line and permanent.chosen_type is not None and permanent.chosen_type in subtypes_of(card)
        if m := re.fullmatch(r"with mana value (\d+) or (greater|less)", term):
            return card.cmc >= int(m[1]) if m[2] == "greater" else card.cmc <= int(m[1])
        if m := re.fullmatch(r"with ([a-z]+) or ([a-z]+)", term):
            return has_keyword(card, m[1]) or has_keyword(card, m[2])
        return parse_filter(term).matches(card)

    def _can_cast(self, seat: Seat, card: Card, from_command_zone: bool = False,
                  graveyard: GraveyardCast | None = None, from_hand: bool = True, free: bool = False, any_mana: bool = False) -> bool:
        if self._cast_barred(seat, card):
            return False
        if (not from_hand or from_command_zone or graveyard is not None) and any(
                key == "opp_hand_only" and owner is not seat for owner, _, key in self._static_rules()):
            return False  # Drannith Magistrate: an opponent of its controller casts spells only from their hand (a commander too)
        paying = dataclasses.replace(card, mana_cost=casting.any_type_cost(card.mana_cost)) if any_mana else card  # Court of Locthwain
        if not free and not self._cast_ways(seat, paying, from_command_zone, graveyard, from_hand):  # `free`: no cost to afford
            return False
        effects, colors = kicked_effects(_effects(card), 0) or [], source_qualities(card)
        if not self._effects_possible(seat, effects, colors):
            return False
        cost = parse_cost(card.mana_cost)  # None for a back face, which has no mana cost of its own
        if cost is not None and cost.x and any((kind := target_kind(e)) and kind.endswith(" with mana value x") for e in effects):
            # "target creature with mana value X": some X it can pay for has to match a creature
            return bool(self._x_values_with_targets(seat, effects, colors, self._max_x(seat, card, from_command_zone, ())))
        return True

    def untap(self, permanent: Permanent) -> None:
        """Untap a permanent. One with a stun counter loses a stun counter instead and stays tapped."""
        if not permanent.tapped:
            return
        if permanent.counters.get("stun"):
            self.remove_counters(permanent, "stun", 1)
        else:
            permanent.tapped, permanent.locked_while_tapped = False, False

    def tap(self, permanent: Permanent) -> None:
        """Tap a permanent. A tapped one stays as it is; one that becomes tapped is seen by "Whenever a creature you
        control becomes tapped"."""
        if permanent.tapped:
            return
        permanent.tapped = True
        controller = self.controller_of(permanent)
        if controller is not None:
            self._observe("permanent_taps", permanent.card, controller, subject=permanent)

    def _mana_sources(self, seat: Seat, exclude: Permanent | None = None) -> list[ManaSource]:
        return self.payer._mana_sources(seat, exclude)

    def _convoke_sources(self, seat: Seat, exclude: Permanent | None, taken: list[ManaSource]) -> list[ManaSource]:
        return self.payer._convoke_sources(seat, exclude, taken)

    def _pay_cost(self, seat: Seat, cost: Cost, exclude: Permanent | None = None) -> Payment | None:
        """The permanents to tap for `cost`, or None if it can't be paid (see ManaPayer)."""
        return self.payer._pay_cost(seat, cost, exclude)

    def _spend_mana(self, seat: Seat, sources: list[Permanent]) -> None:
        self.payer._spend_mana(seat, sources)

    def _paying_for(self, seat: Seat, card: Card):
        """While mana is paid for casting `card`, which is still in the zone it is cast from."""
        return self.payer._paying_for(seat, card)

    @staticmethod
    def _restricted_mana_ok(source: Permanent, limited, spell: Card | None) -> bool:
        return ManaPayer._restricted_mana_ok(source, limited, spell)

    def add_mana(self, seat: Seat, units: tuple[frozenset[str], ...]) -> None:
        """Mana from a spell or ability goes to the pool, to be spent before the step ends."""
        seat.mana_pool.extend(units)
        self.broadcast({"event": "mana_added", "seat": seat.index, "mana": ["".join(sorted(u)) for u in units]})

    def _tick_suspend(self, seat: Seat) -> None:
        """At the beginning of its owner's upkeep a suspended card loses a time counter; when the last is gone it is cast
        without paying its mana cost, if the owner chooses to."""
        for entry in list(seat.suspended):
            entry[1] -= 1
            if entry[1] > 0:
                continue
            seat.suspended.remove(entry)
            card = entry[0]
            if card in seat.exile and seat.player.choose(CASCADE_PROMPT(card.name), YES_NO) == 0:
                self._cast(seat, card, seat.exile, free=True)
            elif card in seat.exile:
                seat.exile.remove(card)  # not cast: it stays exiled for good
                seat.exile.append(card)

    def _empty_pools(self) -> None:
        for seat in self.seats:
            if seat.keep_pool_turn == self.turn and self.step != "cleanup":  # "you don't lose this mana ... until end of turn"
                continue
            kept = 0
            if seat.combat_mana and self.step in COMBAT_STEPS - {"end_of_combat"} | {"first_strike_damage"}:
                kept = min(seat.combat_mana, seat.mana_pool.count(frozenset("R")))  # firebending's {R}, what of it is left
            seat.mana_pool.clear()
            seat.mana_pool.extend(frozenset("R") for _ in range(kept))
            seat.combat_mana = kept





    def _cast(self, seat: Seat, card: Card, zone: list[Card], from_command_zone: bool = False,
              graveyard: GraveyardCast | None = None, prepared: Permanent | None = None, free: bool = False,
              copy: bool = False, bottom_after: bool = False, madness: AlternativeCost | None = None,
              whole: Card | None = None, face_down: tuple[str, MorphCost] | None = None, exile_after: bool = False,
              any_mana: bool = False) -> None:
        return self.caster._cast(seat, card, zone, from_command_zone, graveyard, prepared, free, copy, bottom_after, madness, whole, face_down,
                                 exile_after, any_mana)

    def _cast_ways(self, seat: Seat, card: Card, from_command_zone: bool,
                   graveyard: GraveyardCast | None = None, from_hand: bool = True) -> list[AlternativeCost | None]:
        return self.caster._cast_ways(seat, card, from_command_zone, graveyard, from_hand)

    def cost_reduction(self, seat: Seat, card: Card) -> int:
        """How much less generic mana `card` costs `seat` (Medallions and the like)."""
        return self.caster.cost_reduction(seat, card)

    def _max_x(self, seat: Seat, card: Card, from_command_zone: bool, kickers: tuple[str, ...], extra: str = "") -> int:
        return self.caster._max_x(seat, card, from_command_zone, kickers, extra)

    def _choose_modes(self, seat: Seat, card: Card, modal: Modal, from_command_zone: bool = False,
                      casting: bool = False, source: Permanent | None = None) -> tuple[list, str]:
        return self.caster._choose_modes(seat, card, modal, from_command_zone, casting, source)

    def _choose_targets(self, seat: Seat, effects, source_name: str, source: Permanent | None = None,
                        colors: frozenset[str] = frozenset()) -> tuple[list, list[str]] | None:
        return self.caster._choose_targets(seat, effects, source_name, source, colors)

    def _payment(self, seat: Seat, card: Card, from_command_zone: bool = False, x: int = 0,
                 alternative: AlternativeCost | None = None, kickers: tuple[str, ...] = (), extra: str = "",
                 delve: int = 0) -> Payment | None:
        """The permanents to tap for `card` with X = `x`, or None if it can't be paid for now."""
        return self.caster._payment(seat, card, from_command_zone, x, alternative, kickers, extra, delve)

    def _x_values_with_targets(self, seat: Seat, effects, colors: frozenset[str], most: int) -> list[int]:
        return self.caster._x_values_with_targets(seat, effects, colors, most)





    def _sacrifice_for_copies(self, seat: Seat, card: Card) -> int:
        """Plumb the Forbidden: "you may sacrifice one or more creatures. When you do, copy this spell for each creature sacrificed";
        returns how many were."""
        if not copies_per_sacrifice(card):
            return 0
        creatures = sum("Creature" in p.card.type_line for p in seat.battlefield)
        if not creatures:
            return 0
        wanted = seat.player.choose(SACRIFICE_COPIES_PROMPT(card.name), [str(n) for n in range(creatures + 1)])
        return len([gone for _ in range(wanted) for gone in self.sacrifice(seat, "creature")])











    def remove_from_combat(self, permanent: Permanent, untap: bool = False) -> None:
        """CR 506.4: `permanent` stops being an attacking or blocking creature (its attack goes; as a blocker it leaves each block)."""
        self.combat.attacks = [a for a in self.combat.attacks if a.attacker is not permanent]
        for attack in self.combat.attacks:
            attack.blockers = [b for b in attack.blockers if b is not permanent]
        if untap:
            self.untap(permanent)
        self.broadcast({"event": "removed_from_combat", "card": permanent.card.name})

    def _land_played(self, seat: Seat) -> None:
        """`seat` just played a land (CR 305.1: a special action, from whatever zone allowed it): it counts toward the land drops,
        and "Whenever an opponent plays a land" (Burgeoning) hears it."""
        seat.lands_played += 1
        self.happened("land_played", seat)

    def _perform(self, seat: Seat, action: str) -> None:
        if any(zone.perform(self, seat, action) for zone in ZONE_PLAYS):  # a zone other than the hand (zones.py)
            return
        if action.startswith(PLAY_LAND):
            name = action.removeprefix(PLAY_LAND)
            card = _take_face(seat.hand, name)
            self._enter(seat, Permanent(card, sick=True))  # a land that becomes a creature can't attack the turn it came in
            self._land_played(seat)
            self.broadcast({"event": "play_land", "seat": seat.index, "card": card.name})
        elif action.startswith(CAST_FACE_DOWN):
            card = next(c for c in seat.hand if c.name == action.removeprefix(CAST_FACE_DOWN))
            kind, cost = _checked(morph_of(card))
            self._cast(seat, FACE_DOWN_DISGUISED if kind == "Disguise" else FACE_DOWN, seat.hand, whole=card, face_down=(kind, cost))
        elif action.startswith(TURN_UP):
            permanent = next(p for p in self._turn_up_options(seat) if self.label(p) == action.removeprefix(TURN_UP))
            self.turn_face_up(seat, permanent)
        elif action.startswith(COMPANION):
            self._take_companion(seat)
        elif action.startswith(CYCLE):
            self._cycle(seat, _take(seat.hand, action.removeprefix(CYCLE)))
        elif action.startswith(FORETELL):
            self._foretell(seat, action.removeprefix(FORETELL))
        elif action.startswith(CAST_DISTURB):
            card = next(c for c in seat.graveyard if c.name == action.removeprefix(CAST_DISTURB))
            self._cast(seat, _checked(card.flip), seat.graveyard, graveyard=GraveyardCast("Disturb", _checked(disturb_of(card)), exile_after=True), whole=card)
        elif action.startswith(CAST_FORETOLD):
            self._cast_foretold(seat, action.removeprefix(CAST_FORETOLD))
        elif action.startswith(NINJUTSU):
            self._ninjutsu(seat, action.removeprefix(NINJUTSU))
        elif action.startswith(SNEAK):
            self._sneak(seat, action.removeprefix(SNEAK))
        elif action.startswith(ACTIVATE_HAND):
            self._activate_from_hand(seat, _take(seat.hand, action.removeprefix(ACTIVATE_HAND)))
        elif action.startswith(ACTIVATE_GRAVEYARD):
            card = next(c for c in seat.graveyard if c.name == action.removeprefix(ACTIVATE_GRAVEYARD))
            self._activate_from_zone(seat, card, next(a for a in activated_abilities(card) if a.from_graveyard))
        elif action.startswith(ACTIVATE_COMMAND):
            card = next(c for c in seat.command_zone if c.name == action.removeprefix(ACTIVATE_COMMAND))
            self._activate_from_zone(seat, card, next(a for a in activated_abilities(card) if a.from_command_zone))
        elif action.startswith(CAST_COMMANDER):
            name = action.removeprefix(CAST_COMMANDER)
            card = next(c for c in seat.command_zone if c.name == name)
            self._cast(seat, card, seat.command_zone, from_command_zone=True)
            seat.commander_casts[name] = seat.commander_casts.get(name, 0) + 1
        elif action.startswith(SUSPEND):
            card = next(c for c in seat.hand if c.name == action.removeprefix(SUSPEND))
            counters, cost = _checked(suspend_of(card))
            self._spend_mana(seat, _checked(self._payment(seat, dataclasses.replace(card, mana_cost=cost))))
            seat.hand.remove(card)
            seat.exile.append(card)
            seat.suspended.append([card, counters])
            self.broadcast({"event": "suspended", "seat": seat.index, "card": card.name, "counters": counters})
        elif action.startswith(UNEARTH):
            self._unearth(seat, next(c for c in seat.graveyard if c.name == action.removeprefix(UNEARTH)))
        elif action.startswith(ETERNALIZE):
            self._eternalize(seat, next(c for c in seat.graveyard if c.name == action.removeprefix(ETERNALIZE)))
        elif action.startswith(EMBALM):
            self._embalm(seat, next(c for c in seat.graveyard if c.name == action.removeprefix(EMBALM)))
        elif action.startswith(ENCORE):
            self._encore(seat, next(c for c in seat.graveyard if c.name == action.removeprefix(ENCORE)))
        elif action.startswith(UNLOCK):
            room, door = self._unlocks(seat)[action]
            self._spend_mana(seat, _checked(self._payment(seat, door)))
            self.unlock_door(room, door)
        elif action.startswith(CAST_FUSED):
            whole = next(c for c in seat.hand if c.name == action.removeprefix(CAST_FUSED))
            self._cast(seat, _checked(fused(whole)), seat.hand, whole=whole)
        elif action.startswith(CAST_PREPARED):
            name = action.removeprefix(CAST_PREPARED)
            permanent = next(p for p in seat.battlefield if p.prepared and p.card.prepare and p.card.prepare.name == name)
            prepare = _checked(permanent.card.prepare)
            self._cast(seat, prepare, [prepare], prepared=permanent)
        elif action.startswith(CAST):
            name = action.removeprefix(CAST)
            card = next((c for c in seat.hand if c.name == name), None)
            if card is not None:
                self._cast(seat, card, seat.hand)
            else:  # the other half of a card in hand
                whole = next(c for c in seat.hand if c.alternate and c.alternate.name == name)
                self._cast(seat, _checked(whole.alternate), seat.hand, whole=whole)
        elif action.startswith(ACTIVATE):
            sorcery_timing = seat.index == self.active and self.step in ("main1", "main2") and not self.stack
            permanent, ability = self._activations(seat, sorcery_timing)[action]
            self._activate(seat, permanent, ability)

    def choose_piles(self, seat: Seat) -> None:
        """Abstract Performance: two piles of four exiled cards (one face down); an opponent chooses which goes to the
        graveyard, then `seat` may cast a spell from the other one for free and puts the rest into their hand."""
        piles = []
        for face in ("face-down", "face-up"):
            pile = [seat.library.pop(0) for _ in range(min(4, len(seat.library)))]
            piles.append(pile)
            self.broadcast({"event": "exiled_pile", "seat": seat.index, "face": face,
                            "cards": [] if face == "face-down" else [c.name for c in pile]})
        opponents = self.opponents(seat)
        chooser = opponents[0] if opponents else seat
        lost = piles[chooser.player.choose(PILE_PROMPT, [f"The face-down pile ({len(piles[0])} cards)",
                                                           "The face-up pile: " + ", ".join(c.name for c in piles[1])])]
        kept = piles[1] if lost is piles[0] else piles[0]
        for card in lost:
            self._move_card(seat, card, "graveyard")
        for card in kept:
            seat.exile.append(card)
        options = [c for c in kept if not is_land(c)]
        if options:
            pick = seat.player.choose(PILE_CAST_PROMPT, [c.name for c in options] + ["None"])
            if pick < len(options):
                self._cast(seat, options[pick], seat.exile, free=True)
        for card in kept:
            if card in seat.exile:
                seat.exile.remove(card)
                seat.hand.append(card)

    def reveal_split(self, seat: Seat, count: int, you_separate: bool, rest: str) -> None:
        """Fact or Fiction: reveal the top `count` cards; an opponent separates them into two piles (one may be empty, CR 700.3) and
        `seat` puts one pile into their hand, the other into the graveyard (or on the bottom of the library). With `you_separate`,
        `seat` separates and the opponent chooses the pile for `seat`'s hand (Steam Augury). The opponent is the next in turn order."""
        cards = seat.library[:count]
        del seat.library[:len(cards)]
        self.broadcast({"event": "revealed", "seat": seat.index, "cards": [c.name for c in cards]})
        opponents = self.opponents(seat)
        other = opponents[0] if opponents else seat
        separator, chooser = (seat, other) if you_separate else (other, seat)
        piles: tuple[list[Card], list[Card]] = ([], [])
        label = lambda n: f"Pile {n + 1}: " + (", ".join(c.name for c in piles[n]) or "empty") + f" (mana value {sum(int(c.cmc) for c in piles[n])})"  # noqa: E731
        for card in cards:
            piles[separator.player.choose(SEPARATE_PROMPT(card.name), [label(0), label(1)])].append(card)
        prompt = PILE_TAKE_PROMPT if chooser is seat else PILE_GIVE_PROMPT(seat.player.name)
        taken = chooser.player.choose(prompt, [label(0), label(1)])
        seat.hand.extend(piles[taken])
        for card in piles[1 - taken]:
            if rest == "graveyard":
                self._move_card(seat, card, "graveyard")
            else:
                seat.library.append(card)  # "on the bottom of your library in any order"

    def cast_free(self, seat: Seat, card: Card) -> None:
        """Cast `card` from `seat`'s hand without paying its mana cost (it stays in hand if it has no legal target)."""
        self._cast(seat, card, seat.hand, free=True)

    def basic_land_types(self, seat: Seat) -> int:
        """Domain: how many of the five basic land types are among the lands `seat` controls (CR 205.3i)."""
        return sum(any(basic in p.card.type_line.partition("\u2014")[2].split() for p in seat.battlefield if is_land(p.card))
                   for basic in ("Plains", "Island", "Swamp", "Mountain", "Forest"))

    def shuffle_permanents_into_libraries(self, permanents: list[Permanent]) -> None:
        """Floodpits Drowner: these permanents are shuffled into their owners' libraries (a token just stops existing)."""
        self._leave_together([(p, "shuffled") for p in permanents if self.on_battlefield(p)], destination=SHUFFLED)

    def may_cast_from_graveyard(self, seat: Seat, kinds: tuple[str, ...], exile_after: bool, free: bool = False,
                                most: int | None = None) -> None:
        """Bilbo: `seat` may cast a spell of one of `kinds` from their graveyard now, paying its mana cost (CR 608.2g: timing is
        ignored while an ability resolves). With `exile_after`, an instant or sorcery cast this way is exiled instead of going back.
        Sword of Once and Future: without paying its mana cost (`free`), and only one with mana value `most` or less."""
        if free:
            spells = _unique([c for c in seat.graveyard if any(kind in c.type_line for kind in kinds) and (most is None or c.cmc <= most)
                              and not self.casts_from_graveyards_barred()])
            pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for c in spells] + [NONE_TAKEN]) if spells else len(spells)
            if pick < len(spells):
                self._cast(seat, spells[pick], seat.graveyard, free=True, exile_after=exile_after)
            return
        options = []
        for card in _unique([c for c in seat.graveyard if any(kind in c.type_line for kind in kinds) and not self.casts_from_graveyards_barred()]):
            way = GraveyardCast("From the graveyard", card.mana_cost,
                                exile_after=exile_after and ("Instant" in card.type_line or "Sorcery" in card.type_line))
            if self._cast_ways(seat, card, False, way):
                options.append((card, way))
        if not options:
            return
        pick = seat.player.choose(GRAVEYARD_CAST_PROMPT, [c.name for c, _ in options] + [DECLINE_CAST])
        if pick < len(options):
            card, way = options[pick]
            self._cast(seat, card, seat.graveyard, graveyard=way)

    def exile_each_type_cast_copies(self, seat: Seat, total: int) -> None:
        """Uldaros Theorix: exile up to one nonland card of each card type from `seat`'s graveyard (chosen as this resolves), copy them,
        and cast any number of the copies with total mana value `total` or less without paying their mana costs."""
        exiled: list[Card] = []
        for kind in ("Artifact", "Battle", "Creature", "Enchantment", "Instant", "Kindred", "Planeswalker", "Sorcery"):
            options = _unique([c for c in seat.graveyard if kind in c.type_line.partition("\u2014")[0] and "Land" not in c.type_line
                               and not any(c is e for e in exiled)])
            if not options:
                continue
            pick = seat.player.choose(EXILE_TYPE_PROMPT(kind.lower()), [c.name for c in options] + [NONE_TAKEN])
            if pick < len(options) and self.exile_from_graveyard(GraveyardTarget(options[pick], seat)):
                exiled.append(options[pick])
        left = total
        while True:
            options = [c for c in exiled if c.cmc <= left]
            if not options:
                return
            pick = seat.player.choose(CAST_COPIES_PROMPT(f" (mana value {left} or less left)"), [c.name for c in options] + [NONE_TAKEN])
            if pick >= len(options):
                return
            card = options[pick]
            exiled.remove(card)
            left -= int(card.cmc)
            self.cast_copy_free(seat, card)

    def exile_until_total_cast_free(self, seat: Seat, total: int) -> None:
        """Improvisation Capstone: exile cards from the top of the library until their total mana value is `total` or greater; `seat` may
        cast any number of spells from among them without paying their mana costs (as it resolves). The rest stay exiled."""
        exiled: list[Card] = []
        while seat.library and sum(c.cmc for c in exiled) < total:
            exiled.append(seat.library.pop(0))
            seat.exile.append(exiled[-1])
        self.broadcast({"event": "exiled_from_library", "seat": seat.index, "cards": [c.name for c in exiled], "may_play": True})
        spells = [c for c in exiled if not is_land(c)]
        while spells:
            pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for c in spells] + [NONE_TAKEN])
            if pick >= len(spells):
                return
            self._cast(seat, spells.pop(pick), seat.exile, free=True)

    def exile_top_cast_one_of_each_type(self, seat: Seat, count: int) -> None:
        """Aminatou's Augury: exile the top `count` cards; `seat` may put a land from among them onto the battlefield; then, for each
        nonland card type, may cast a spell of that type from among them without paying its mana cost. The spells are cast as it resolves
        (the card allows it until end of turn); a spell of several types uses up the first of them not used yet."""
        exiled = seat.library[:count]
        del seat.library[:count]
        seat.exile.extend(exiled)
        self.broadcast({"event": "exiled_from_library", "seat": seat.index, "cards": [c.name for c in exiled], "may_play": True})
        found = [c for c in exiled if is_land(c)]
        if found and (pick := seat.player.choose(PUT_LAND_PROMPT, [c.name for c in found] + [NONE_TAKEN])) < len(found):
            seat.exile.remove(found[pick])
            self._enter(seat, Permanent(found[pick], sick=True, owner=seat))
        used: set[str] = set()
        while True:
            spells = [c for c in exiled if not is_land(c) and any(c is x for x in seat.exile) and set(_nonland_types(c)) - used]
            if not spells:
                return
            pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for c in spells] + [NONE_TAKEN])
            if pick >= len(spells):
                return
            used.add(next(t for t in _nonland_types(spells[pick]) if t not in used))
            self._cast(seat, spells[pick], seat.exile, free=True)

    def look_take_land_and_spell(self, seat: Seat, count: int) -> None:
        """Explore the Vastlands, for one player: look at the top `count` cards, take a land card and/or an instant or sorcery card from
        among them into the hand, and put the rest on the bottom in a random order."""
        looked = [seat.library.pop(0) for _ in range(min(count, len(seat.library)))]
        for kind, test in (("a land card", is_land), ("an instant or sorcery card", lambda c: "Instant" in c.type_line or "Sorcery" in c.type_line)):
            options = [c for c in looked if test(c)]
            if options:
                pick = seat.player.choose(EXPLORE_TAKE_PROMPT(kind), [c.name for c in options] + [NONE_TAKEN])
                if pick < len(options):
                    looked.remove(options[pick])
                    seat.hand.append(options[pick])
                    self.broadcast({"event": "revealed_to_hand", "seat": seat.index, "card": options[pick].name})
        self.rng.shuffle(looked)
        seat.library.extend(looked)

    def chain_copy(self, seat: Seat, sacrifice_land: bool = False) -> None:
        """Chain of Smog: "That player may copy this spell and may choose a new target for that copy." Chain of Vapor: first "that
        permanent's controller may sacrifice a land of their choice. If the player does, they may copy this spell ..." The copy is
        `seat`'s, and it may chain again; a player who never agrees ends the chain."""
        item = self.resolving_item
        if item is None or (sacrifice_land and not any(is_land(p.card) for p in seat.battlefield)):
            return
        if CHAIN_COPY_OPTIONS[seat.player.choose(CHAIN_COPY_PROMPT(item.card.name), CHAIN_COPY_OPTIONS)] != "Yes":
            return
        if sacrifice_land and not self.sacrifice(seat, "land"):
            return
        self.copy_spell(item, seat, new_targets=True)

    def cast_copies_free(self, seat: Seat, cards: list[Card]) -> None:
        """Copy each of `cards`; `seat` may cast any number of the copies without paying their mana costs (Arcane Bombardment)."""
        left = list(cards)
        while left:
            pick = seat.player.choose(CAST_COPIES_PROMPT(""), [c.name for c in left] + [NONE_TAKEN])
            if pick >= len(left):
                return
            self.cast_copy_free(seat, left.pop(pick))

    def exile_top_cast_or_damage(self, seat: Seat, amount: int, source: Permanent | None) -> None:
        """Chandra, Torch of Defiance: "Exile the top card of your library. You may cast that card. If you don't, Chandra deals 2 damage
        to each opponent." Casting it pays its costs as usual."""
        card = seat.library.pop(0) if seat.library else None
        if card is not None:
            seat.exile.append(card)
            self.broadcast({"event": "exiled_from_library", "seat": seat.index, "cards": [card.name]})
            self._exiled_from_library_or_graveyard(seat)
            if self._can_cast(seat, card, from_hand=False) \
                    and seat.player.choose(CAST_EXILED_TOP_PROMPT(card.name), YES_NO) == 0:
                self._cast(seat, card, seat.exile)
                return
        for opponent in self.opponents(seat):
            self.damage(opponent, amount, source)

    def graveyard_casts_for(self, seat: Seat, card: Card) -> list[GraveyardCast]:
        """The ways `seat` may cast `card` from its graveyard: the card's own (flashback, escape ...), then flashback for its mana cost
        if a spell or ability gave it that this turn (Snapcaster Mage, Flashback)."""
        ways = graveyard_casts(card)
        if any(c is card and turn == self.turn for c, turn in seat.flashback_granted):
            ways = ways + [GraveyardCast("Flashback", card.mana_cost, exile_after=True)]
        if card.mana_cost:  # Underworld Breach: escape for its mana cost (CR 702.138; a land, with none, never has it)
            exile = next((n for p in seat.battlefield if not self.loses_abilities(p) and (n := grants_escape(p.card)) is not None), None)
            if exile is not None:
                ways = ways + [GraveyardCast("Escape", card.mana_cost, exile=exile)]
        return ways

    def cast_copy_free(self, seat: Seat, card: Card) -> None:
        """Cast a copy of `card` without paying its mana cost (Surge to Victory); the copy stops existing afterwards."""
        self._cast(seat, card, [card], free=True, copy=True)

    def _paragon_options(self, seat: Seat) -> list[Card]:
        """Cards in the graveyard Serra Paragon lets `seat` play this turn (once a turn): a land, or a permanent spell
        of mana value 3 or less."""
        if seat.paragon_turn == self.turn:
            return []
        limits = [found[0] for p in seat.battlefield if (found := graveyard_permission(p.card))]
        if not limits:
            return []
        return _unique([c for c in seat.graveyard
                        if is_land(c) or ("Instant" not in c.type_line and "Sorcery" not in c.type_line and c.cmc <= max(limits))])

    def _used_paragon(self, seat: Seat, card: Card) -> None:
        seat.paragon_turn = self.turn
        seat.paragon_marked = [card]

    def _milled_playable(self, seat: Seat) -> list[Card]:
        """The cards in `seat`'s graveyard it may play this turn because they were milled so (Tablet of Discovery)."""
        return [c for c, turn in seat.graveyard_play if turn == self.turn and any(x is c for x in seat.graveyard)]

    def _use_milled(self, seat: Seat, name: str) -> Card:
        """The milled card named `name` is played: its permission is used up."""
        card = next(c for c in self._milled_playable(seat) if c.name == name)
        seat.graveyard_play = [(c, turn) for c, turn in seat.graveyard_play if c is not card]
        return card

    def _used_exile_permission(self, seat: Seat, card: Card) -> None:
        seat.exile_play = [(c, until) for c, until in seat.exile_play if c != card] + \
                          [(c, until) for c, until in seat.exile_play if c == card][1:]

    def exile_top(self, seat: Seat, count: int, play: str | None, choose_one: bool = False, spells_only: bool = False,
                  only: str = "") -> list[Card]:
        """Exile the top `count` cards of the library; `play` is None, "this turn", "next turn" (until the end of
        their controller's next turn), "next end step" or "until another" (until the source exiles another card this way: Unstable
        Amulet): the cards may then be played from exile until that turn ends
        (the end step itself is counted in: the permission is kept to the turn). With `choose_one`, only the card the
        controller chooses may be played."""
        seats = len(self.seats)
        mine_now = seat.index == self.active and self.step not in ("end", "cleanup")  # their end step is still to come this turn
        until = (None if play is None else self.turn if play == "this turn" or (play == "next end step" and mine_now)
                 else self.turn + ((seat.index - self.active) % seats or seats))  # the end of their next turn
        source = self.resolving_source
        if play == "until another":
            until = FOREVER
            if source is not None and source.playable_exile is not None:  # the card it exiled before may no longer be played
                seat.exile_play = [(c, u) for c, u in seat.exile_play if c is not source.playable_exile]
        exiled = [seat.library.pop(0) for _ in range(min(count, len(seat.library)))]
        if play == "until another" and source is not None and exiled:
            source.playable_exile = exiled[-1]
        self.broadcast({"event": "exiled_from_library", "seat": seat.index, "cards": [c.name for c in exiled],
                        "may_play": play is not None})
        chosen = None
        if choose_one and until is not None and len(exiled) > 1:  # CR 701: the others stay exiled, and cannot be played
            chosen = exiled[seat.player.choose(CHOOSE_EXILED_PROMPT, [c.name for c in exiled])]
        for card in exiled:
            self._move_card(seat, card, "exile")
            if until is not None and card in seat.exile and (chosen is None or card is chosen) and not (spells_only and is_land(card)) \
                    and (not only or _card_matches(only, card)):  # Rundvelt Hordemaster: only a Goblin creature card
                seat.exile_play.append((card, until))
        if exiled:
            self._exiled_from_library_or_graveyard(seat)
        return exiled

    def leftovers_to_graveyard_at_end_step(self, seat: Seat, exiled: list[Card], token: Card) -> None:
        """Glimpse the Impossible: as the next end step begins, the `exiled` cards still in exile go to their owner's graveyard, and
        `seat` creates a `token` for each card put there this way."""
        def clean_up() -> None:
            left = [card for card in exiled if any(c is card for c in seat.exile)]
            for card in left:
                seat.exile = [c for c in seat.exile if c is not card]
                self._move_card(seat, card, "graveyard")
            if left:
                self.create_tokens(seat, token, len(left))
        self.at_end_step.append((self.turn + 1 if self.step in ("end", "cleanup") else self.turn, clean_up))

    def exile_random_from_graveyard(self, seat: Seat, play_this_turn: bool) -> None:
        """Exile a card chosen at random from the graveyard; it can be played until the turn ends."""
        if seat.graveyard:
            self.exile_card_from_graveyard(seat, seat.graveyard[self.rng.randrange(len(seat.graveyard))], play_this_turn)

    def exile_card_from_graveyard(self, seat: Seat, card: Card, play_this_turn: bool) -> None:
        """Exile that card from `seat`'s graveyard; it can be played until the turn ends."""
        seat.graveyard.remove(card)
        self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": "exile"})
        self._move_card(seat, card, "exile")
        self._note_exiled_with(seat, card)
        self._left_graveyard(seat, [card])
        self._exiled_from_library_or_graveyard(seat)
        if play_this_turn and card in seat.exile:
            seat.exile_play.append((card, self.turn))

    def _can_cycle(self, seat: Seat, cost: str, life: int) -> bool:
        """Cycling costs mana, or life you can spare (never down to 0)."""
        return life < seat.life if life else self._pay_cost(seat, cost_of(cost)) is not None

    def _cycle(self, seat: Seat, card: Card) -> None:
        """Cycling: pay the cost, discard the card, and draw a card when the ability resolves."""
        word, cost, effects, life = _checked(cycling(card))
        tapped = _checked(self._pay_cost(seat, cost_of(cost))) if cost else Payment()
        self._spend_mana(seat, tapped)
        if life:
            self.change_life(seat, -life)
        ability = ActivatedAbility(f"{word} {cost}" if cost else f"{word}\u2014Pay {life} life.", effects, mana_cost=cost, life=life)
        self.broadcast({"event": "discard", "seat": seat.index, "card": card.name, "reason": "cycling"})
        self._move_card(seat, card, "graveyard")
        self.stack.append(StackItem(card, seat, list(effects), [], ability))
        self._count_discard(seat)
        self.happened("cycled", seat)
        self.broadcast({"event": "activate", "seat": seat.index, "card": card.name, "ability": _shown(ability.text, card),
                        "targets": [], "tapped": [p.card.name for p in tapped]})

    def _take_companion(self, seat: Seat) -> None:
        """Companion (CR 702.139a): a special action, once per game, at sorcery timing. {3} is paid and the companion goes from outside the
        game into the hand."""
        card = _checked(seat.companion)
        self._spend_mana(seat, _checked(self._pay_cost(seat, cost_of(COMPANION_COST))))
        seat.companion_used = True
        seat.hand.append(card)
        self.broadcast({"event": "companion", "seat": seat.index, "card": card.name})

    def _foretell(self, seat: Seat, name: str) -> None:
        """Foretell: a special action. {2} is paid and the card goes from the hand to exile face down; from the next turn it can be cast
        for its foretell cost."""
        card = next(c for c in seat.hand if c.name == name)
        self._spend_mana(seat, _checked(self._payment(seat, dataclasses.replace(card, mana_cost=FORETELL_COST))))
        seat.hand.remove(card)
        seat.exile.append(card)
        seat.foretold.append((self.turn, card))
        self.broadcast({"event": "foretold", "seat": seat.index})
        self.happened("foretold", seat)

    def _plot(self, seat: Seat, name: str) -> None:
        """Plot (CR 702.170): a special action. The plot cost is paid and the card goes from the hand to exile, face up."""
        card = next(c for c in seat.hand if c.name == name)
        self._spend_mana(seat, _checked(self._payment(seat, dataclasses.replace(card, mana_cost=_checked(plot_of(card))))))
        seat.hand.remove(card)
        seat.exile.append(card)
        seat.plotted.append((self.turn, card))
        self.broadcast({"event": "plotted", "seat": seat.index, "card": card.name})

    def _cast_plotted(self, seat: Seat, name: str) -> None:
        card = next(c for turn, c in seat.plotted if c.name == name and turn < self.turn and c in seat.exile)
        before = seat.exile.count(card)
        self._cast(seat, card, seat.exile, graveyard=GraveyardCast("Plot", "{0}"))
        if seat.exile.count(card) < before:  # it was cast (it stays plotted if it couldn't be)
            seat.plotted.remove(next(entry for entry in seat.plotted if entry[1] == card))

    def _cast_foretold(self, seat: Seat, name: str) -> None:
        card = next(c for turn, c in seat.foretold if c.name == name and turn < self.turn and c in seat.exile)
        before = seat.exile.count(card)
        self._cast(seat, card, seat.exile, graveyard=GraveyardCast("Foretell", _checked(foretell_of(card))))
        if seat.exile.count(card) < before:  # it was cast (it stays foretold if it couldn't be)
            seat.foretold.remove(next(entry for entry in seat.foretold if entry[1] == card))

    def _ninjutsu_cards(self, seat: Seat) -> list[Card]:
        """The cards whose ninjutsu `seat` can use right now: after blockers are declared, with an unblocked attacker to return and
        the mana for it. From the hand, or for Commander ninjutsu the command zone too."""
        if self.step != "declare_blockers" or not self._unblocked_attackers(seat):
            return []
        commanders = [c for c in seat.command_zone if (found := ninjutsu_of(c)) and found[1]]
        return [c for c in _unique(seat.hand + commanders)
                if (found := ninjutsu_of(c)) and self._payment(seat, dataclasses.replace(c, mana_cost=found[0])) is not None]

    def _sneak_cards(self, seat: Seat) -> list[Card]:
        """The cards in `seat`'s hand it may cast for their sneak cost now: any time it could cast an instant during its own declare
        blockers step, with an unblocked attacker to return (CR 702.190a), the mana and a legal target."""
        if self.step != "declare_blockers" or self.active != seat.index or not self._unblocked_attackers(seat):
            return []
        return [c for c in _unique(seat.hand) if (cost := sneak_of(c)) and not self._cast_barred(seat, c)
                and self._payment(seat, dataclasses.replace(c, mana_cost=cost)) is not None
                and self._effects_possible(seat, kicked_effects(_effects(c), 0) or [], source_qualities(c))]

    def _sneak(self, seat: Seat, name: str) -> None:
        """Sneak: cast the card for its sneak cost; the unblocked attacker goes back to its owner's hand as the cost is paid, after
        targets are chosen (`Caster._pay_extras`), and a permanent spell enters tapped and attacking whom it attacked (CR 702.190b)."""
        card = next(c for c in self._sneak_cards(seat) if c.name == name)
        cost = _checked(sneak_of(card))
        self._cast(seat, card, seat.hand, madness=AlternativeCost(f"Sneak {cost}", mana_cost=cost, sneak=True))

    def _unblocked_attackers(self, seat: Seat) -> list[Attack]:
        return [a for a in self.combat.attacks if a.controller is seat and not a.blocked and not a.blockers and self.on_battlefield(a.attacker)]

    def _ninjutsu(self, seat: Seat, name: str) -> None:
        """Ninjutsu: pay its cost, return an unblocked attacker to its owner's hand, and the ability goes on the stack; when it resolves
        the card comes in tapped and attacking whom the creature attacked."""
        card = next(c for c in self._ninjutsu_cards(seat) if c.name == name)
        cost, _ = _checked(ninjutsu_of(card))
        attacks = self._unblocked_attackers(seat)
        pick = seat.player.choose(NINJUTSU_PROMPT(card.name), [self.label(a.attacker) for a in attacks]) if len(attacks) > 1 else 0
        attack = attacks[pick]
        self._spend_mana(seat, _checked(self._payment(seat, dataclasses.replace(card, mana_cost=cost))))
        self.return_to_hand(attack.attacker)
        ability = ActivatedAbility(f"Ninjutsu {cost}", (NinjutsuEnter(),), mana_cost=cost)
        self.stack.append(StackItem(card, seat, [NinjutsuEnter()], [], ability, player=attack.defender, subject=attack.walker))
        self.broadcast({"event": "ninjutsu", "seat": seat.index, "card": card.name, "returned": attack.attacker.card.name})

    def ninjutsu_enter(self, seat: Seat, item: StackItem) -> None:
        """A ninjutsu ability resolves: the card, if it is still in the hand (or command zone), enters tapped and attacking; it was never
        declared as an attacker, so attack triggers don't see it."""
        card = item.card
        zone = next((z for z in (seat.hand, seat.command_zone) if card in z), None)
        if zone is None:
            return
        zone.remove(card)
        permanent = Permanent(card, sick=True, tapped=True, loyalty=_starting_loyalty(card), owner=seat)
        self._enter(seat, permanent)
        if item.player is not None and self.on_battlefield(permanent):
            self.combat.attacks.append(Attack(permanent, seat, item.player, walker=item.subject))
            self.broadcast({"event": "attack", "seat": seat.index, "card": card.name, "defender": item.player.index})

    def _hand_ability_cost(self, seat: Seat, ability: ActivatedAbility) -> Cost:
        """The mana an ability from the hand costs: Channel abilities cost {1} less for each permanent of a kind they count (Boseiju)."""
        cost = cost_of(ability.mana_cost) if ability.mana_cost else Cost()
        if ability.discount_each:
            cost = cost.reduced(sum(_permanent_matches(ability.discount_each, p.card) for p in seat.battlefield))
        return cost

    def _activate_from_hand(self, seat: Seat, card: Card) -> None:
        """"{U/R}{U/R}, Discard this card: Create a Treasure token.": like cycling, the card is discarded as a cost and
        the ability goes on the stack."""
        ability = hand_abilities(card)[0]
        effects = list(ability.effects)
        if ability.exile_from_hand:  # a Spirit Guide's mana ability: exiled as the cost, and the mana is added at once
            self.broadcast({"event": "exiled_from_hand", "seat": seat.index, "card": card.name})
            self._move_card(seat, card, "exile")
            for effect in effects:
                effect.resolve(self, seat, None)
            return
        targets, labels = _checked(self._choose_targets(seat, effects, card.name, colors=source_qualities(card)))
        tapped = _checked(self._pay_cost(seat, self._hand_ability_cost(seat, ability))) if ability.mana_cost else Payment()
        self._spend_mana(seat, tapped)
        self.broadcast({"event": "discard", "seat": seat.index, "card": card.name, "reason": "cost"})
        self._move_card(seat, card, "graveyard")
        self.stack.append(StackItem(card, seat, effects, targets, ability))
        self.broadcast({"event": "activate", "seat": seat.index, "card": card.name, "ability": _shown(ability.text, card),
                        "targets": labels, "tapped": [p.card.name for p in tapped]})

    def _keyword_payment(self, seat: Seat, card: Card, cost: str) -> Payment | None:
        """What to tap for the mana `cost` of encore, eternalize, embalm or unearth on `card` in the graveyard, or None. Each is an
        activated ability (CR 702.128a, 702.129a, 702.141a, 702.84a): none for a card a Pithing Needle names, and its cost is an
        ability's, with no spell's taxes or reductions (CR 601.2f applies to spells)."""
        if self.name_locked(card):
            return None
        return self._pay_cost(seat, cost_of(cost))

    def _zone_ability_payable(self, seat: Seat, ability: ActivatedAbility) -> bool:
        """Whether `seat` can pay the cost of an ability that works from the graveyard or the command zone: its mana (an ability with
        none, "Sacrifice a Food: Return this card ...", costs nothing in mana) and the rest of it (the cards to discard, the permanents
        to sacrifice, the creatures to tap)."""
        if not self._card_costs_payable(seat, None, ability):
            return False
        return self._pay_cost(seat, cost_of(ability.mana_cost) if ability.mana_cost else Cost()) is not None

    def _graveyard_targets_exist(self, seat: Seat, card: Card, ability: ActivatedAbility) -> bool:
        """Whether an ability that works from the graveyard has its targets: "another target creature card" is not the card itself."""
        saved, self.targeting_card = self.targeting_card, card
        try:
            return self._effects_possible(seat, ability.effects, source_qualities(card))
        finally:
            self.targeting_card = saved

    def _activate_from_zone(self, seat: Seat, card: Card, ability: ActivatedAbility) -> None:
        """An ability that works from the graveyard or the command zone. "{B}{G}: Return this card from your graveyard to the
        battlefield tapped." or Derevi's "{1}{G}{W}{U}: Put Derevi onto the battlefield from the command zone.": only its mana cost is
        paid; the card stays where it is until the ability resolves. "{3}{B}, Exile this card from your graveyard: Return another target
        creature card from your graveyard to your hand.": the targets are chosen first (the card is still there to be excluded), then it
        is exiled. The rest of its cost is paid as a battlefield ability's is: "Discard two cards: Return this card ..." discards them (#529)."""
        saved, self.targeting_card = self.targeting_card, card
        try:
            targets, labels = _checked(self._choose_targets(seat, list(ability.effects), card.name, None, source_qualities(card)))
        finally:
            self.targeting_card = saved
        tapped = _checked(self._pay_cost(seat, cost_of(ability.mana_cost))) if ability.mana_cost else Payment()
        self._spend_mana(seat, tapped)
        if life := self._life_cost(seat, ability):
            self.change_life(seat, -life)
        self._pay_card_costs(seat, None, ability, name=card.name)
        if ability.exile_from_graveyard:  # a cost: the ability exists apart from the card (CR 113.7a)
            seat.graveyard.remove(card)
            self._move_card(seat, card, "exile")
            self._left_graveyard(seat, [card])
        self.stack.append(StackItem(card, seat, list(ability.effects), targets, ability))
        self.broadcast({"event": "activate", "seat": seat.index, "card": card.name, "ability": _shown(ability.text, card),
                        "targets": labels, "tapped": [p.card.name for p in tapped]})

    def _activate(self, seat: Seat, permanent: Permanent, ability: ActivatedAbility) -> None:
        effects = list(ability.effects)
        if effects and isinstance(effects[0], Modal):
            effects, _ = self._choose_modes(seat, permanent.card, effects[0], source=permanent)
        x = 0
        if ability.loyalty_x:  # "\u2212X": X from 0 up to its loyalty (CR 606.4)
            choices = list(range((permanent.loyalty or 0) + 1))
            x = choices[seat.player.choose(X_PROMPT(permanent.card.name), [str(n) for n in choices])]
        if ability.mana_cost and cost_of(ability.mana_cost).x:  # "{X}, {T}: ...": X is chosen, then targets (CR 602.2b), then X is paid
            choices = self._ability_x_values(seat, permanent, ability)
            x = choices[seat.player.choose(X_PROMPT(permanent.card.name), [str(n) for n in choices])]
        sacrificed = 0
        if ability.sacrifice_x:  # "Sacrifice X Squirrels": X is as many as the player chooses to sacrifice, announced before targets (CR 601.2b)
            choices = self._sacrifice_x_values(seat, permanent, ability)
            sacrificed = x = choices[seat.player.choose(X_PROMPT(permanent.card.name), [str(n) for n in choices])]
        if ability.equip:  # what it costs depends on the creature (Dwarven Mauler, Dragonfire Blade): only those it can be paid for
            options = [o for o in self.target_options(target_kind(effects[0]) or "creature you control", seat, source_qualities(permanent.card))
                       if self._ability_payment(seat, permanent, ability, 0, o[1]) is not None]
            pick = seat.player.choose(TARGET_PROMPT(permanent.card.name), [label for label, _ in options])
            targets, labels = [options[pick][1]], [options[pick][0]]
        else:
            saved_x, self.targeting_x = self.targeting_x, x  # The Mycosynth Gardens: "target ... with mana value X"
            try:
                targets, labels = _checked(self._choose_targets(seat, effects, permanent.card.name, permanent,
                                                                source_qualities(permanent.card)))
            finally:
                self.targeting_x = saved_x
        discarded = 0
        if ability.discard_x:  # "Discard X cards": X is as many as the player chooses to discard
            discarded = x = seat.player.choose(X_PROMPT(permanent.card.name), [str(n) for n in range(min(len(seat.hand), MAX_X) + 1)])
        target = targets[0] if ability.equip and targets and isinstance(targets[0], Permanent) else None
        tapped = _checked(self._ability_payment(seat, permanent, ability, x, target))
        self._spend_mana(seat, tapped)
        if ability.equip:
            seat.equip_turn = self.turn
        if ability.tap:
            self.tap(permanent)
        if life := self._life_cost(seat, ability):
            self.change_life(seat, -life)
        self._pay_card_costs(seat, permanent, ability, sacrificed, discard_x=discarded)
        if ability.loyalty is not None:
            permanent.loyalty = (permanent.loyalty or 0) + ability.loyalty - (x if ability.loyalty_x else 0)
            permanent.loyalty_turn = self.turn
        permanent.activated_turn[ability.text] = self.turn
        if ability.unattach_source:  # Sunforger: unattaching it is part of the cost (CR 602.2)
            self.detach(permanent)
        if ability.exile_source or ability.bounce_source:  # a cost: the ability exists apart from the source (CR 113.7a)
            self._leave_battlefield(permanent, "exiled" if ability.exile_source else "returned",
                                    destination="exile" if ability.exile_source else "hand")
        item = StackItem(permanent.card, seat, effects, targets, ability, permanent, x=x,
                         sacrificed_power=self.cost_sacrificed_power, sacrificed_toughness=self.cost_sacrificed_toughness,
                         sacrificed_value=self.cost_sacrificed_value, sacrificed_cards=self.cost_sacrificed_cards, sacrificed_suspected=self.cost_sacrificed_suspected,
                         tapped_power=self.cost_tapped_power)
        self.stack.append(item)
        if ability.loyalty is not None:  # Ajani Unrelenting: "Whenever you activate a loyalty ability" (above the ability)
            self.happened("loyalty_activated", seat)
        self.broadcast({"event": "activate", "seat": seat.index, "card": permanent.card.name,
                        "ability": _shown(ability.text, permanent.card), "targets": labels,
                        "tapped": [p.card.name for p in tapped]})
        if ability.mana_cost and cost_of(ability.mana_cost).x:  # Unbound Flourishing
            self.happened("activate_x", seat, spell=item)
        self.happened("activated", seat, subject=permanent, spell=item)
        self._targets_chosen(item)
        self._check_ward(item)
        if ability.sacrifice:
            self._leave_battlefield(permanent, "sacrificed")
        elif ability.exile_source:  # "Exile this land" (Tomb Fortress)
            self.exile(permanent)


    def _effects_possible(self, seat: Seat, effects, colors: frozenset[str] = frozenset(),
                          source: Permanent | None = None) -> bool:
        """Whether the targets exist: for a modal spell or ability, for enough of its modes."""
        if effects and isinstance(effects[0], Modal):
            modal = effects[0]
            return sum(self._targets_exist(seat, modes, colors, source) for modes in modal.modes) >= (min(modal.min, 1) if modal.repeat else modal.min)
        return self._targets_exist(seat, effects, colors, source)

    def option_is_source(self, option: Any, source: Permanent | None) -> bool:
        """Whether a target option is the source of the ability itself, for an "another" target: the permanent, or its own card in a
        graveyard (a dies trigger such as Myr Retriever's, or an ability that works from the graveyard), unless an identical card is there too."""
        if isinstance(option, GraveyardTarget):
            own = source.card if source is not None else self.targeting_card
            return own is not None and option.card == own and sum(c == own for c in option.seat.graveyard) <= 1
        return option is source

    def _targets_exist(self, seat: Seat, effects, colors: frozenset[str] = frozenset(),
                       source: Permanent | None = None) -> bool:
        """Whether every targeting effect (but "up to one target") has a legal target; a `distinct` one needs one
        besides the targets chosen for earlier effects of the same kind, and an "another" one can't be `source`."""
        kinds = [(kind, getattr(e, "distinct", False), getattr(e, "another", False)) for e in effects
                 if (kind := target_kind(e)) and not getattr(e, "optional_target", False)]
        saved, self.targeting_source = self.targeting_source, source
        try:
            for i, (kind, distinct, another) in enumerate(kinds):
                needed = 1 + (sum(k == kind for k, _, _ in kinds[:i]) if distinct else 0)
                kind = kind.replace(" with mana value x", "").replace("|p<=x:", ":")  # X isn't chosen yet: any creature could do
                options = [o for _, o in self.target_options(self._fixed_kind(kind, source), seat, colors)
                           if not (another and self.option_is_source(o, source))]
                if len(options) < needed:
                    return False
            return True
        finally:
            self.targeting_source = saved





    def _give_gift(self, item: StackItem) -> None:
        """The promised gift reaches the opponent: a card drawn, a token made (Treasure, Food, a tapped Fish, an 8/8 Octopus) or an extra turn."""
        to, kind = _checked(item.gift), _checked(gift_of(item.card))
        self.broadcast({"event": "gift", "seat": item.controller.index, "to": to.index, "gift": kind})
        if kind == "card":
            self.draw(to, 1)
        elif kind == "extra turn":
            self.extra_turns.append(to.index)
        else:
            token = {"Treasure": TREASURE, "Food": FOOD, "tapped Fish": FISH, "Octopus": OCTOPUS}[kind]
            self.create_tokens(to, token, 1, tapped=kind == "tapped Fish")


    # --- what players see ----------------------------------------------------

    def snapshot(self, viewer: Seat | None) -> dict:
        """The board as `viewer` may see it: everything public, plus their own hand. Opponents' hands and
        libraries show as counts only. A spectator (no viewer) sees no hand at all. It's plain data, ready to send
        as JSON."""
        return {
            "turn": self.turn, "step": self.step, "active": self.active, "you": viewer.index if viewer else -1,
            "stack": [{"card": i.card.name, "seat": i.controller.index, "ability": _shown(i.ability.text, i.card) if i.ability else None}
                      for i in self.stack],
            "hand": [c.name for c in viewer.hand] if viewer else [],
            "seats": [{
                "seat": s.index, "name": s.name, "life": s.life, "poison": s.player_counters.get("poison", 0), "lost": s.lost,
                "mana_pool": ["".join(sorted(u)) for u in s.mana_pool],
                "hand": len(s.hand), "library": len(s.library),
                "graveyard": [c.name for c in s.graveyard], "exile": [c.name for c in s.exile],
                "command_zone": [{"name": c.name, "tax": self.commander_tax(s, c)} for c in s.command_zone],
                "emblems": [e.card.name for e in s.emblems],
                "companion": s.companion.name if s.companion is not None and not s.companion_used else None,
                "commander_damage": [{"from_seat": seat, "commander": name, "damage": dmg}
                                     for (seat, name), dmg in s.commander_damage.items()],
                "battlefield": [self._permanent_view(p, viewer if viewer is s else None) for p in s.battlefield],
            } for s in self.seats],
        }

    def _permanent_view(self, p: Permanent, owner_viewing: Seat | None = None) -> dict:
        creature = "Creature" in p.card.type_line
        mods = self.modifiers(p) if creature else []  # once for both power and toughness
        host = p.attached_to
        return {
            "name": p.card.name, "type": shown_type_line(p.card), "tapped": p.tapped, "token": _is_token(p.card),
            "sick": p.sick and creature,
            "power": characteristics.power(p, mods) if creature else None, "toughness": characteristics.toughness(p, mods) if creature else None,
            "damage": p.damage, "loyalty": p.loyalty, "counters": {k: v for k, v in p.counters.items() if v},
            "attached_to": host.card.name if host is not None and self.on_battlefield(host) else None,
            # a manifested card is face down for everyone but the player who controls it
            "face_down_as": p.real_card.name if p.manifested and p.real_card is not None and owner_viewing is not None else None,
        }

    def send_state(self, seat: Seat) -> None:
        """Show the board to a player who wants to see it (TCP players do; bots don't)."""
        if getattr(seat.player, "wants_state", False):
            seat.player.notify({"event": "state", **self.snapshot(seat)})
        if self.spectators:
            board = {"event": "state", **self.snapshot(None)}
            for spectator in self.spectators:
                spectator.notify(board)

    def _resolve(self, item: StackItem) -> None:
        seat, card = item.controller, item.card
        if item.ability:
            self._resolve_ability(item)
            return
        if item.bestowed:
            self._resolve_bestow(item)
            return
        if _is_permanent(card) and aura_kind(card):
            self._resolve_aura(item)
            return
        if _is_permanent(card):
            self.broadcast({"event": "resolve", "seat": seat.index, "card": card.name, "to": "battlefield"})
            if item.is_copy:  # a copy of a permanent spell becomes a token (CR 707.10f)
                card = copy_of(card, as_token=True)
            if item.face_down is not None:  # cast with morph: it enters face down, the real card kept for turning up
                kind, cost = item.face_down
                entering = Permanent(card, sick=True, cast=not item.is_copy, real_card=item.whole, manifested=True, owner=item.home,
                                     turn_up_cost=cost, megamorph=kind == "Megamorph", mana_types_spent=item.mana_types_spent)
                self._enter(seat, entering, x=item.x, mana_spent=item.mana_spent)
                return
            whole = item.whole or card  # a Room enters with the door that was cast unlocked (the card itself is its front door)
            door = card if is_room(whole) else None
            if door is not None:
                card = room_view(whole, (door.name,))
            entering = Permanent(card, sick=True, loyalty=self._entering_loyalty(card, item), kicked=item.kicked, kickers=item.kickers,
                                 escaped=item.escaped, delved_spells=sum(_is_instant_or_sorcery(c) for c in item.delved), cast=not item.is_copy, doors=(door.name,) if door else (),
                                 transformed_from=whole if whole.flip is card else None,
                                 real_card=whole if door or item.prototyped else None, owner=item.owner,
                                 extra_counters=item.rider_counters * seat.commander_casts.get(card.name, 0),
                                 mana_types_spent=item.mana_types_spent)
            if enters_by_discarding_land(card) and not self._discard_land_to_enter(seat, card):  # Mox Diamond
                return
            if item.rider_haste:  # Arena of Glory, Generator Servant: "it gains haste until end of turn"
                self.modify_until_end_of_turn(entering, Modifier(keywords=frozenset({"haste"})))
            if item.impending:  # it isn't a creature while it has a time counter; the card it is waits in real_card
                entering.real_card, entering.card = card, _without_creature(card)
                entering.counters["time"] = item.impending
            if item.evoked:  # queued first, so it resolves after the creature's own "when it enters" abilities
                self._queue(EVOKE_SACRIFICE, entering, seat)
            self._enter(seat, entering, x=item.x, mana_spent=item.mana_spent)
            if item.gift is not None:  # "when it enters, they draw a card"
                self._give_gift(item)
            if door is not None:
                self._door_unlocked(entering, door)
            if item.warped:  # exiled as the next end step begins, then it may be cast from exile on a later turn
                fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
                self.at_end_step.append((fire_turn, lambda: self._warp_exile(entering, seat)))
            if item.sneaked is not None and self.on_battlefield(entering):  # CR 702.190b: tapped and attacking
                entering.tapped = True
                self.combat.attacks.append(Attack(entering, seat, item.sneaked[0], walker=item.sneaked[1]))
                self.broadcast({"event": "attack", "seat": seat.index, "card": card.name, "defender": item.sneaked[0].index})
            if item.dashed:  # Ragavan: it has haste this turn and is back in its owner's hand at the end step
                self.modify_until_end_of_turn(entering, Modifier(keywords=frozenset({"haste"})))
                self.leave_at_next_end_step([entering], "returned", "hand")
            if item.blitzed:  # CR 702.152a: haste, "When this creature dies, draw a card.", sacrificed as the next end step begins
                entering.blitzed = True
                self.leave_at_next_end_step([entering], "sacrificed", "graveyard")
            return
        if item.effects is None:
            self.broadcast({"event": "resolve", "seat": seat.index, "card": card.name, "unsupported": True})
            if not item.is_copy:
                self._finish_spell(item)
            return
        if item.gift is not None:  # "they draw a card before its other effects"
            self._give_gift(item)
        resolved = self._apply_effects(item)  # fizzled or not, the spell goes to the graveyard (or exile, after flashback)
        if item.suspend_after and not item.is_copy:  # "Exile it with three time counters on it"
            seat.exile.append(card)
            seat.suspended.append([card, item.suspend_after])
            self.broadcast({"event": "suspended", "seat": seat.index, "card": card.name, "counters": item.suspend_after})
        elif not item.is_copy:
            self._finish_spell(item, resolved)


    def _finish_spell(self, item: StackItem, resolved: bool = True) -> None:
        """A resolved instant or sorcery goes to its graveyard; exiled after flashback; or, cast with Quintorius, to the bottom of
        its owner's library. One that was bought back returns to its owner's hand, but only if it resolved."""
        card, home = item.physical, item.home
        if item.transform_after:  # Esper Origins: exiled, then back with its back face up
            self.broadcast({"event": "put_onto_battlefield", "seat": home.index, "card": _checked(card.flip).name, "tapped": False})
            permanent = self._transformed_permanent(card, home)
            permanent.counters["finality"] = 1
            self._enter(home, permanent)
            return
        if item.bought_back and resolved:
            self.broadcast({"event": "buyback", "seat": item.controller.index, "card": item.card.name})
            self._move_card(home, card, "hand")
            return
        if item.shuffle_after and resolved and not item.is_copy:
            home.library.append(card)
            self.rng.shuffle(home.library)
            return
        if item.bottom_after and card.name not in home.commander_names:
            home.library.append(card)
            return
        if resolved and has_keyword(item.card, "paradigm") and not item.is_copy:  # "Then exile this spell."
            home.exile.append(card)
            if not any(c.name == card.name for c in item.controller.paradigms):  # "After you first resolve a spell with this name"
                item.controller.paradigms.append(card)
            self.broadcast({"event": "paradigm", "seat": item.controller.index, "card": card.name})
            return
        if resolved and has_keyword(item.card, "cipher") and self._encode(item.controller, home, card):  # (a copy never gets here)
            return
        if resolved and item.from_hand and has_keyword(item.card, "rebound") and not item.is_copy:
            home.exile.append(card)  # Ephemerate: it comes back at the next upkeep
            item.controller.rebounding.append((card, self.turn))
            self.broadcast({"event": "rebound", "seat": item.controller.index, "card": card.name})
            return
        if resolved and "Adventure" in item.card.type_line:
            # it goes on an adventure: exiled, and its owner may cast the creature from there for as long as it stays
            home.exile.append(card)
            home.exile_play.append((card, FOREVER))
            self.broadcast({"event": "adventure", "seat": item.controller.index, "card": card.name})
            return
        self._move_card(home, card, "exile" if item.exile_after else "graveyard")

    def _encode(self, seat: Seat, home: Seat, card: Card) -> bool:
        """Cipher (CR 702.99a): "Then you may exile this spell card encoded on a creature you control." Whether it was."""
        creatures = self.mass_targets("creature you control", seat)
        if not creatures:
            return False
        pick = seat.player.choose(ENCODE_PROMPT(card.name), [self.label(p) for p in creatures] + [DECLINE])
        if pick >= len(creatures):
            return False
        home.exile.append(card)
        creatures[pick].encoded.append(card)
        self.broadcast({"event": "encoded", "seat": seat.index, "card": card.name, "on": creatures[pick].card.name})
        return True

    def _impending_end_step(self, seat: Seat) -> None:
        """Impending: "At the beginning of your end step, remove a time counter from it." With the last one gone it is a creature
        again."""
        for permanent in list(seat.battlefield):
            real = permanent.real_card
            if real is None or not permanent.counters.get("time"):  # (only impending leaves time counters on a stand-in card)
                continue
            self.remove_counters(permanent, "time", 1)
            if not permanent.counters.get("time"):
                permanent.card, permanent.real_card = real, None
                self.broadcast({"event": "became_creature", "card": real.name, "power": real.power, "toughness": real.toughness})

    def exile_name_everywhere(self, caster: Seat, source: str) -> None:
        """Deadly Cover-Up: exile a card from an opponent's graveyard, then every card with its name from its owner's graveyard, hand and
        library; that player shuffles, then draws a card for each card exiled from their hand."""
        options = [(seat, card) for seat in self.opponents(caster) for card in _unique(seat.graveyard)]
        if not options:
            return
        owner, chosen = options[caster.player.choose(EXILE_NAME_PROMPT(source), [f"{c.name} (seat {s.index})" for s, c in options])]
        name = chosen.name
        from_hand = [c for c in owner.hand if c.name == name]
        from_graveyard = [c for c in owner.graveyard if c.name == name]
        from_library = [c for c in owner.library if c.name == name]
        owner.hand[:] = [c for c in owner.hand if c.name != name]
        owner.graveyard[:] = [c for c in owner.graveyard if c.name != name]
        owner.library[:] = [c for c in owner.library if c.name != name]
        owner.exile.extend(from_graveyard + from_hand + from_library)
        self.broadcast({"event": "exiled_name", "seat": owner.index, "card": name,
                        "count": len(from_graveyard) + len(from_hand) + len(from_library)})
        if from_graveyard:
            self._left_graveyard(owner, from_graveyard)
        self.rng.shuffle(owner.library)
        self.draw(owner, len(from_hand))

    def _discard_land_to_enter(self, seat: Seat, card: Card) -> bool:
        """Mox Diamond: "you may discard a land card instead"; without doing so it goes to its owner's graveyard."""
        lands_in_hand = [c for c in seat.hand if is_land(c)]
        if lands_in_hand:
            choice = seat.player.choose(MOX_DIAMOND_PROMPT(card.name), [c.name for c in lands_in_hand] + ["Don't discard"])
            if choice < len(lands_in_hand):
                land = lands_in_hand[choice]
                seat.hand.remove(land)
                self.broadcast({"event": "discard", "seat": seat.index, "card": land.name})
                self._discard_into_zone(seat, land)
                return True
        self._move_card(seat, card, "graveyard")
        return False

    def _resolve_bestow(self, item: StackItem) -> None:
        """A bestow spell enters attached to its creature as an Aura. If that creature is no longer a legal target,
        it resolves as a creature spell instead (CR 702.103e)."""
        seat, card = item.controller, item.card
        target = item.targets[0] if item.targets else None
        aura = bestow_aura(card)
        self.broadcast({"event": "resolve", "seat": seat.index, "card": card.name, "to": "battlefield"})
        if target is not None and self.is_legal_target("creature", target, seat, source_qualities(card)):
            self._enter(seat, Permanent(aura, sick=True, attached_to=target, bestowed_from=card, kicked=item.kicked))
            self.broadcast({"event": "attached", "card": card.name, "to": target.card.name})
        else:
            self._enter(seat, Permanent(card, sick=True, owner=item.owner), x=item.x)

    def _resolve_aura(self, item: StackItem) -> None:
        """An Aura spell enters attached to its target, or goes to the graveyard if the target
        is no longer legal (CR 608.3b)."""
        seat, card = item.controller, item.card
        target = item.targets[0] if item.targets else None
        if target is None or not self.is_legal_target(_checked(aura_kind(card)), target, seat, source_qualities(card)):
            self.broadcast({"event": "fizzle", "seat": seat.index, "card": card.name})
            if not item.is_copy:
                self._move_card(seat, item.physical, "exile" if item.exile_after else "graveyard")
            return
        if item.is_copy:  # a copy of an Aura spell becomes a token Aura
            card = copy_of(card, as_token=True)
        if (reanimation := reanimation_aura(card)) is not None:  # Animate Dead: the creature comes back, the Aura on it
            self.broadcast({"event": "resolve", "seat": seat.index, "card": card.name, "to": "battlefield"})
            self.return_from_graveyard(target, seat, "battlefield", tapped=reanimation[0])
            creature = next((p for p in reversed(seat.battlefield) if p.card is target.card), None)
            if creature is None:  # it could not come back (it was exiled instead, say): the Aura has nothing to enchant
                self._move_card(seat, card, "graveyard")
                return
            self._enter(seat, Permanent(card, sick=True, attached_to=creature, kicked=item.kicked, kickers=item.kickers, owner=item.owner))
            self.broadcast({"event": "attached", "card": card.name, "to": creature.card.name})
            return
        self.broadcast({"event": "resolve", "seat": seat.index, "card": card.name, "to": "battlefield"})
        self._enter(seat, self._aura_on(card, target, kicked=item.kicked, kickers=item.kickers, owner=item.owner,
                                        transformed_from=item.whole if item.whole is not None and item.whole.flip is card else None))
        self.broadcast({"event": "attached", "card": card.name, "to": target.card.name if isinstance(target, Permanent) else target.name})
        if item.gift is not None:
            self._give_gift(item)

    @staticmethod
    def _aura_on(card: Card, target: Any, **fields: Any) -> Permanent:
        """The Aura `card` entering attached to `target`: a permanent, or a player for "Enchant player" (CR 303.4)."""
        if isinstance(target, Seat):
            return Permanent(card, sick=True, enchanted_player=target, **fields)
        return Permanent(card, sick=True, attached_to=target, **fields)

    def return_to_hand_from_graveyard(self, card: Card) -> None:
        """Put `card` from whichever graveyard it is in into its hand (it may already be gone)."""
        for seat in self.seats:
            if any(c is card for c in seat.graveyard):
                seat.graveyard = [c for c in seat.graveyard if c is not card]
                seat.hand.append(card)
                self.broadcast({"event": "returned_to_hand", "seat": seat.index, "card": card.name})
                self._left_graveyard(seat, [card])
                return

    def attach(self, attachment: Permanent, creature: Permanent) -> None:
        """Attach an Equipment to a creature (moving it if it was on another)."""
        if self.on_battlefield(attachment) and self.on_battlefield(creature):
            attachment.attached_to = creature
            if reconfigure_cost(attachment.card) and attachment.reconfigured is None and "Creature" in attachment.card.type_line:
                attachment.reconfigured = attachment.card  # Reconfigure: attached, it isn't a creature
                head, dash, tail = attachment.card.type_line.partition("\u2014")
                attachment.card = dataclasses.replace(attachment.card,
                                                      type_line=" ".join(w for w in head.split() if w != "Creature") + f" {dash}{tail}".rstrip())
            self.broadcast({"event": "attached", "card": attachment.card.name, "to": creature.card.name})

    def may_attach(self, seat: Seat, attachment: Permanent, creature: Permanent) -> None:
        """ "You may attach it to the token.": asked, then the Aura moves."""
        if seat.player.choose(ATTACH_PROMPT(attachment.card.name), YES_NO) == 0:
            self.attach(attachment, creature)

    def suspect(self, creature: "Permanent | GraveyardTarget") -> None:
        """CR 701.60a, d: the creature becomes suspected (it can't become suspected again); a new object, when it comes back, isn't. A card
        (It Doesn't Add Up: "Return target creature card from your graveyard to the battlefield. Suspect it.") is the permanent it became."""
        if isinstance(creature, GraveyardTarget):
            found = next((p for s in self.seats for p in reversed(s.battlefield) if p.card is creature.card), None)  # (the newest: copies share a card)
            if found is None:
                return
            creature = found
        if self.on_battlefield(creature) and "Creature" in creature.card.type_line and not creature.suspected:
            creature.suspected = True
            self.broadcast({"event": "suspected", "card": creature.card.name})

    def may_unsuspect(self, seat: Seat, creature: Permanent) -> None:
        """ "You may have it become no longer suspected." """
        if seat.player.choose(UNSUSPECT_PROMPT(creature.card.name), YES_NO) == 0:
            creature.suspected = False

    def may_suspect(self, seat: Seat, creature: Permanent) -> None:
        """ "you may suspect it": asked, then suspected."""
        if seat.player.choose(SUSPECT_PROMPT(creature.card.name), YES_NO) == 0:
            self.suspect(creature)

    def may_destroy_equipment_on(self, seat: Seat, creature: Permanent) -> None:
        """Awaken the Sleeper: if the creature is equipped, `seat` may destroy all Equipment attached to it."""
        equipment = [p for s in self.seats for p in s.battlefield if p.attached_to is creature and "Equipment" in p.card.type_line]
        if equipment and seat.player.choose(DESTROY_EQUIPMENT_PROMPT(creature.card.name), YES_NO) == 0:
            for permanent in equipment:
                self.destroy(permanent)

    def attach_equipment_until_end_step(self, seat: Seat, creature: Permanent) -> None:
        """Unexpected Request: `seat` may attach an Equipment it controls to the creature; if it does, the Equipment is unattached as
        the next end step begins, wherever it is attached by then."""
        options = [p for p in seat.battlefield if "Equipment" in p.card.type_line and p.attached_to is not creature]
        if not options:
            return
        pick = seat.player.choose(ATTACH_EQUIPMENT_PROMPT(creature.card.name), [NO_EQUIPMENT] + [self.label(p) for p in options])
        if pick == 0:
            return
        equipment = options[pick - 1]
        self.attach(equipment, creature)
        fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
        self.at_end_step.append((fire_turn, lambda: self.detach(equipment) if equipment.attached_to is not None and self.on_battlefield(equipment) else None))

    def untap_all(self, seat: Seat, kind: str) -> None:
        for permanent in seat.battlefield:
            if _permanent_matches(kind, permanent.card):
                self.untap(permanent)

    def detach(self, attachment: Permanent) -> None:
        """An Equipment stops being attached; a Reconfigure creature becomes a creature again."""
        attachment.attached_to = None
        if attachment.reconfigured is not None:
            attachment.card, attachment.reconfigured = attachment.reconfigured, None

    def _resolve_ability(self, item: StackItem) -> None:
        seat, ability = item.controller, _checked(item.ability)
        done = getattr(ability, "once_if_done", False) and item.source is not None  # "Do this only once each turn."
        if done and _checked(item.source).triggered_turn.get("done: " + ability.text) == self.turn or \
                getattr(ability, "optional", False) and seat.player.choose(OPTIONAL_PROMPT(item.card.name), YES_NO) != 0:
            self.broadcast({"event": "resolve", "seat": seat.index, "card": item.card.name,
                            "ability": _shown(ability.text, item.card), "declined": True})
            return
        condition = getattr(ability, "condition", None)
        if condition and not self.condition_holds(condition, seat, item.source, item.x, item.player, item.subject, item.carried,
                                                  trigger=True):  # checked again on resolution (CR 603.4)
            self.broadcast({"event": "resolve", "seat": seat.index, "card": item.card.name,
                            "ability": _shown(ability.text, item.card), "condition_false": True})
            return
        if done:
            _checked(item.source).triggered_turn["done: " + ability.text] = self.turn
        if item.source is not None:
            turn, times = item.source.resolved_turn.get(ability.text, (self.turn, 0))
            item.resolution = (times if turn == self.turn else 0) + 1
            item.source.resolved_turn[ability.text] = (self.turn, item.resolution)
        self._apply_effects(item)

    def evaluate_for(self, amount: Amount, controller: Seat, source: Permanent) -> int:
        """`evaluate` for an amount of a permanent's own ability outside the stack (a mana ability: Gyre Sage's counters, Marwyn's power)."""
        saved, self.resolving_source = self.resolving_source, source
        try:
            return self.evaluate(amount, controller)
        finally:
            self.resolving_source = saved

    def evaluate(self, amount: Amount, controller: Seat) -> int:
        """Work out an amount that depends on the game, for the resolving spell or ability."""
        if amount.plus:  # "2 plus the number of ..."
            return amount.plus + self.evaluate(dataclasses.replace(amount, plus=0), controller)
        source, kind = self.resolving_source, amount.kind
        this_turn = [card for turn, card in controller.cast_log if turn == self.turn]
        if kind == "colors_spent":  # Converge (CR 702.119): the spell's own mana, or the permanent's when its ability resolves
            spent = source.mana_types_spent if source is not None else self.resolving_item.mana_types_spent if self.resolving_item else ()
            return colors_spent(spent)
        if kind == "subject_power":  # Warstorm Surge: the power of the creature that set the trigger off, last known if it left (CR 608.2h)
            subject = self.resolving_item.subject if self.resolving_item is not None else None
            if not isinstance(subject, Permanent):
                return 0
            return self.power(subject) if self.on_battlefield(subject) else subject.last_power
        if kind == "subject_toughness":  # Pantlaza: the toughness of the creature that set the trigger off
            subject = self.resolving_item.subject if self.resolving_item is not None else None
            return (self.toughness(subject) or 0) if isinstance(subject, Permanent) else 0
        if kind == "source_power":
            if source is None:
                return 0
            return self.power(source) if self.on_battlefield(source) else source.last_power  # last known (CR 608.2h)
        if kind == "auras_on_creatures":
            return sum(1 for p in controller.battlefield if "Aura" in p.card.type_line and p.attached_to is not None
                       and "Creature" in p.attached_to.card.type_line)
        if kind == "auras_on_subject":  # Hateful Eidolon: the Auras you controlled that were attached to the creature that died
            subject = self.resolving_item.subject if self.resolving_item is not None else None
            return subject.last_auras.get(controller.index, 0) if subject is not None else 0
        if kind == "creatures_died":  # creatures that died under your control this turn
            return controller.died if controller.died_turn == self.turn else 0
        if kind == "sacrificed":  # Obsessive Pursuit: the permanents you've sacrificed this turn
            return controller.sacrificed if controller.sacrificed_turn == self.turn else 0
        if kind == "all_creatures_died":  # creatures that died this turn, under anyone's control
            return self.deaths_count if self.deaths_turn == self.turn else 0
        if kind == "creatures_entered":  # nontoken creatures that entered under your control this turn
            return controller.creatures_entered if controller.creatures_entered_turn == self.turn else 0
        if kind == "basic_land_types":  # Domain
            return self.basic_land_types(controller)
        if kind == "devotion":  # Gray Merchant of Asphodel: every {B} (hybrid and Phyrexian too) in the mana costs of your permanents
            return sum(len(re.findall(rf"\{{[^}}]*[{amount.what}][^}}]*\}}", p.card.mana_cost)) for p in controller.battlefield)  # Karametra:
            # "devotion to green and white" ("GW"): a hybrid {G/W} counts once
        if kind == "sacrificed_power":  # the creature sacrificed to pay this ability's (or spell's) cost
            return self.resolving_item.sacrificed_power if self.resolving_item else 0
        if kind == "sacrificed_value":  # ... and its mana value (Reckoner's Bargain)
            return self.resolving_item.sacrificed_value if self.resolving_item else 0
        if kind == "tapped_power":  # the creature tapped to pay this ability's cost (Station)
            return self.resolving_item.tapped_power if self.resolving_item else 0
        if kind == "source_counters":
            return source.counters.get(amount.what, 0) if source else 0
        if kind == "on_battlefield":
            return sum(has_type(p.card, amount.what) for s in self.live_seats() for p in s.battlefield)
        if kind == "you_control":
            mercenaries = amount.what.lower() in ("outlaw", "mercenary") and any(
                "unowned_mercenaries" in rules_statics(p.card) for p in controller.battlefield)  # Laughing Jasper Flint
            return sum(has_type(p.card, amount.what) or (mercenaries and "Creature" in p.card.type_line and self.owner_of(p) is not controller)
                       for p in controller.battlefield)
        if kind == "you_control_matching":  # "for each colorless creature you control", "for each basic Swamp you control"
            wanted = parse_filter(amount.what)
            return sum(wanted.matches(p.card) for p in controller.battlefield)
        if kind == "you_control_chosen_type":  # Three Tree City: the creature type its source chose as it entered
            wanted = source.chosen_type if source is not None else None
            return sum("Creature" in p.card.type_line and wanted in self.subtypes(p) for p in controller.battlefield) if wanted else 0
        if kind == "you_control_counter":  # Inspiring Call: "each creature you control with a +1/+1 counter on it"
            return sum("Creature" in p.card.type_line and p.counters.get(amount.what, 0) > 0 for p in controller.battlefield)
        if kind == "life_total":  # Storm Herd
            return max(0, controller.life)
        if kind == "opponents_control":  # Riot Control: every opponent's
            return sum(has_type(p.card, amount.what) for s in self.opponents(controller) for p in s.battlefield)
        if kind == "greatest_mana_value":  # One with the Machine
            return max((int(p.card.cmc) for p in controller.battlefield if has_type(p.card, amount.what)), default=0)
        if kind == "you_control_state":  # "tapped creatures", "attacking Elves" you control
            state, what = amount.what.split("|")
            return sum(has_type(p.card, what) and self._in_state(p, state) for p in controller.battlefield)
        if kind == "you_control_other":  # "each other Dinosaur you control": not the source
            return sum(has_type(p.card, amount.what) and p is not source for p in controller.battlefield)
        if kind == "power_at_least":  # "for each creature you control with power 4 or greater": its power now
            return sum("Creature" in p.card.type_line and (self.power(p) or 0) >= int(amount.what) for p in controller.battlefield)
        if kind == "greatest_attacking_power":  # Cosmic Cube: "the greatest power among attacking creatures you control"
            return max((self.power(p) for p in controller.battlefield if self._in_state(p, "attacking")), default=0)
        if kind == "greatest_power":
            kind_wanted = amount.what.removeprefix("other ")
            return max((self.power(p) for p in controller.battlefield if has_type(p.card, kind_wanted)
                        and not (kind_wanted != amount.what and p is self.resolving_source)), default=0)
        if kind == "graveyard":
            return sum(_card_matches(amount.what, c) for c in controller.graveyard)
        if kind == "spells_and_exiled_flashback":  # Seize the Storm
            return sum(any(t in c.type_line for t in ("Instant", "Sorcery")) for c in controller.graveyard) \
                + sum(any(g.word == "Flashback" for g in graveyard_casts(c)) for c in controller.exile)
        if kind == "half_life":
            return max(0, controller.life) // 2 if amount.what == "down" else (max(0, controller.life) + 1) // 2
        if kind == "life_lost":
            return controller.life_lost_amount if controller.life_lost_turn == self.turn else 0
        if kind == "life_gained":
            return controller.life_gained_amount if controller.life_gained_turn == self.turn else 0
        if kind == "flips_won":  # "for each flip you won"
            return self.flips_won
        if kind == "die_result":  # "equal to the result", "where X is the result"
            return self.die_result
        if kind == "spells_cast":
            return len(this_turn)
        if kind == "one_plus_spells":  # Rionya: one plus the instant and sorcery spells you've cast this turn
            return 1 + sum(_watch_type_matches(amount.what, c) for c in this_turn)
        if kind == "spells_before":  # Thousand-Year Storm: the instant and sorcery spells cast this turn before the one being cast
            return max(0, sum(_watch_type_matches(amount.what, c) for c in this_turn) - 1)
        if kind == "greatest_mana_value_cast":
            return int(max((c.cmc for c in this_turn if _watch_type_matches(amount.what, c)), default=0))
        if kind == "opponents":
            return len(self.opponents(controller))
        if kind == "opponents_lost_life":
            return sum(o.life_lost_turn == self.turn for o in self.opponents(controller))
        if kind == "spell_colors":  # Mana Cannons: the spell that set off this trigger
            spell = self.resolving_item.carried if self.resolving_item is not None else None
            return len(spell.card.colors) if isinstance(spell, StackItem) else 0
        if kind == "graveyards_same_name":  # Aven Shrine
            spell = self.resolving_item.carried if self.resolving_item is not None else None
            return sum(c.name == spell.card.name for s in self.seats for c in s.graveyard) if isinstance(spell, StackItem) else 0
        if kind == "hand_size":
            return len(controller.hand)
        if kind in ("player_hand", "player_hand_minus"):  # the player the trigger is about (Price of Knowledge, Viseling)
            who = self.resolving_item.player if self.resolving_item is not None else None
            return max(0, len(who.hand) - int(amount.what or 0)) if who is not None else 0
        if kind == "spell_mana_value":  # Renegade Bull: the spell that set off this trigger
            spell = self.resolving_item.carried if self.resolving_item is not None else None
            return int(spell.card.cmc) + spell.x if isinstance(spell, StackItem) else 0
        if kind == "mana_spent":  # on the spell that set off this trigger; a copy of a spell was never cast
            spell = self.resolving_item.carried if self.resolving_item is not None else None
            return spell.mana_spent if isinstance(spell, StackItem) else 0
        raise ValueError(f"unknown amount {kind}")

    def amount(self, value: Quantity) -> int:
        """A number from an effect; "X" is the resolving spell's X, "2X" twice it."""
        if value == "hX":  # half X, rounded down (Hydroid Krasis, The Goose Mother)
            return self.x_value // 2
        if value == "hX+":  # ... rounded up
            return (self.x_value + 1) // 2
        if isinstance(value, str) and value[:-1].isdigit() and value.endswith("X"):  # "4X": four times X (Shamanic Revelation)
            return int(value[:-1]) * self.x_value
        return self.x_value if value == "X" else 2 * self.x_value if value == "2X" else int(value)

    def _apply_effects(self, item: StackItem) -> bool:
        """Do a spell's or ability's effects; False if it fizzled because every target was gone (CR 608.2b)."""
        self.x_value, self.resolving_source = item.x, item.source
        self.resolving_item, self.resolving_colors = item, source_qualities(item.card)
        self.resolving_damaged, self.resolving_heard = [], set()
        try:
            return self._apply_effects_now(item)
        finally:
            self.x_value, self.resolving_source = 0, None
            self.resolving_item, self.resolving_colors = None, frozenset()
            self.resolving_target = None

    def _apply_effects_now(self, item: StackItem) -> bool:
        effects = item.effects
        assert effects is not None  # a spell whose text isn't understood is not applied (see _resolve)
        seat = item.controller
        colors = source_qualities(item.card)
        declared = {}  # a target list that had targets when the spell was put on the stack
        for index, (e, t) in enumerate(zip([e for e in effects if target_kind(e)], item.targets)):
            if getattr(e, "multi_target", False):  # keep only the targets that are still legal
                declared[index] = bool(t)
                item.targets[index] = [p for p in t if self.is_legal_target(_checked(target_kind(e)), p, seat, colors)]
        legal = [(index in declared and (not declared[index] or bool(t)))  # a list with none chosen still resolves
                 or (t is None and getattr(e, "optional_target", False))
                 or (index not in declared and self.is_legal_target(self._fixed_kind(_checked(target_kind(e)), item.source, item.x), t, seat, colors))
                 for index, (e, t) in enumerate(zip([e for e in effects if target_kind(e)], item.targets))]
        about = {"seat": seat.index, "card": item.card.name}
        if item.ability:
            about["ability"] = _shown(item.ability.text, item.card)
        if legal and not any(legal):
            self.broadcast({"event": "fizzle", **about})
            return False
        self.broadcast({"event": "resolve", **about})
        if (item.ability is None and not seat.citys_blessing and len(seat.battlefield) >= 10 and has_keyword(item.card, "ascend")
                and ("Instant" in item.card.type_line or "Sorcery" in item.card.type_line)):  # CR 702.131b: as the spell resolves
            seat.citys_blessing = True
            self.broadcast({"event": "citys_blessing", "seat": seat.index})
        checks = iter(zip(item.targets, legal))
        previous = None  # the last targeting effect's target, for "Its controller ..." follow-ups
        for effect in effects:
            target = None
            if target_kind(effect):
                candidate, ok = next(checks)
                target = previous = candidate if ok else None
            elif (binds := binding(effect)) is None:
                pass  # it acts on nothing of the ability's context
            elif binds == PREVIOUS_TARGET:
                target = previous
            elif binds == PLAYER:
                target = item.player if item.player and not item.player.lost else None
            elif binds == SUBJECT:
                target = item.subject if item.subject and self.on_battlefield(item.subject) else None
            elif binds == DEAD_SUBJECT:
                target = item.subject  # "When enchanted creature dies, return it ...": the creature has already left
            elif binds == SOURCE_AND_SUBJECT:
                target = (item.source, item.subject) if item.source else None
            elif binds == DEAD_SOURCE:
                target = item.source  # persist and undying: the creature has already left the battlefield
            elif binds == SOURCE:
                target = item.source if item.source and self.on_battlefield(item.source) else None
            self.resolving_target = previous
            effect.resolve(self, seat, target)
        return True

    # --- triggered abilities -------------------------------------------------

    def trigger(self, event: str, permanent: Permanent, controller: Seat, subject: Permanent | None = None,
                player: Seat | None = None, x: int = 0, spell: "StackItem | Card | tuple | None" = None, text: str | None = None) -> None:
        """Note that `permanent`'s abilities for `event` triggered; they go on the stack
        the next time a player would get priority (CR 603.3). With `text`, only the ability printed as that line (a Room's door)."""
        if event not in EVENTS and not event.startswith("chapter_"):
            raise ValueError(f"{event!r} is not a declared event (effects/events.py)")
        if self.loses_abilities(permanent):
            return
        for ability in self._triggers_of(permanent):
            if ability.event == event and ability.watch is None and (text is None or ability.text == text):
                if any(isinstance(e, ReturnThisFromGraveyard) for e in ability.effects) and self.on_battlefield(permanent):
                    continue  # it only works from the graveyard (Squee)
                for _ in range(self._trigger_times(controller, event, permanent.card, source=permanent)):
                    self._queue(ability, permanent, controller, x=x, subject=subject, player=player, spell=spell)

    def _triggers_of(self, permanent: Permanent) -> tuple:
        """`permanent`'s triggered abilities: its own, and those an Aura or Equipment attached to it grants (Sixth Sense, Black Mage's
        Rod). What is attached comes from the board view, which is rebuilt only when the board changes."""
        own = triggered_abilities(permanent.card)
        if permanent.encoded:  # CR 702.99a: each card encoded on it grants it a trigger
            own = own + tuple(TriggeredAbility("combat_damage_to_player", (CastEncodedCopy(card),), False, f"Cipher: {card.name}")
                              for card in permanent.encoded)
        attached = self._board_view().attached.get(id(permanent))
        return own + tuple(a for attachment in attached for a in granted_triggers(attachment.card)) if attached else own

    def happened(self, occurrence: str, seat: Seat, *facts: str, subject: Permanent | None = None,
                 spell: "StackItem | Card | tuple | None" = None, x: int = 0) -> None:
        """`occurrence` happened to `seat` (it drew, discarded, gained life ...): every event declared for it
        (effects/events.py) triggers for whoever hears it, the player's own permanents or those of each opponent. An
        event that is about only some hearers or occasions (`Event.accepts`: the first time this turn, an artifact's ability, the Equipment
        on the creature) is asked about each hearer, with the `facts` the caller reported. `subject` is the permanent it happened to,
        `spell` the spell (or card) involved, `x` the number it carried."""
        for event in heard_on(occurrence):
            accepts = event.accepts or (lambda hearer, about, reported: True)
            if event.to == "you":
                for permanent in list(seat.battlefield) + list(seat.emblems):
                    if accepts(permanent, subject, facts):
                        self.trigger(event.name, permanent, seat, subject, x=x, spell=spell)
                hearers = [seat]
            else:  # "opponents", or "everyone" (Howling Mine: "each player's draw step"), each told whose it was
                for opponent in self.live_seats() if event.to == "everyone" else self.opponents(seat):
                    for permanent in list(opponent.battlefield) + list(opponent.emblems):
                        if accepts(permanent, subject, facts):
                            self.trigger(event.name, permanent, opponent, subject, seat, x=x, spell=spell)
                hearers = self.live_seats() if event.to == "everyone" else self.opponents(seat)
            for delayed in list(self.delayed):  # "Until end of turn, whenever you gain life, ..." (CR 603.7)
                if (delayed.ability.event == event.name and delayed.ability.watch is None and delayed.controller in hearers
                        and accepts(delayed.watcher, subject, facts)):
                    self._queue(delayed.ability, delayed.watcher, delayed.controller, x, subject,
                                None if event.to == "you" else seat, spell)

    def _opposing_agent(self, seat: Seat) -> Seat | None:
        """Opposition Agent: the opponent of `seat` whose Agent controls `seat` while it searches its library, if any."""
        return next((other for other in self.live_seats() if other is not seat
                     and any(opposes_searches(p.card) and not self.loses_abilities(p) for p in other.battlefield)), None)

    def _searcher(self, seat: Seat) -> Player:
        """Who makes `seat`'s choices while it searches its library: the Opposition Agent's controller, or `seat` (CR 722.2)."""
        agent = self._opposing_agent(seat)
        return agent.player if agent is not None else seat.player

    def _found(self, seat: Seat, card: Card) -> bool:
        """`seat` found `card` (already taken out of its library). Under an opponent's Opposition Agent it is exiled instead, and the
        Agent's controller may play it for as long as it remains exiled, with mana of any type: whether that happened."""
        agent = self._opposing_agent(seat)
        if agent is None:
            return False
        agent.exile.append(card)
        agent.borrowed.append((card, seat))
        agent.exile_play.append((card, FOREVER))
        agent.exile_any_mana.append(card)
        self.broadcast({"event": "exiled_from_library", "seat": seat.index, "cards": [card.name], "may_play": True})
        return True

    def _searched(self, seat: Seat) -> None:
        """`seat` searched their library (found something or not)."""
        self.happened("searched", seat)

    def _discarded(self, seat: Seat, card: Card | None = None, together: bool = False) -> None:
        """`seat` discarded a card: "Whenever you discard a card" and "Whenever an opponent discards a card". Cards
        discarded `together` set off "one or more nonland cards" once, which the caller reports (_discarded_nonland)."""
        self._count_discard(seat)
        self.happened("discarded", seat, *(("creature",) if card is not None and "Creature" in card.type_line else ()), spell=card)
        if not together and card is not None:
            self._discarded_nonland(seat, [card])

    def _count_discard(self, seat: Seat) -> None:
        """One more card cycled or discarded by `seat` this turn (Hollow One)."""
        turn, count = seat.discards_turn
        seat.discards_turn = (self.turn, count + 1 if turn == self.turn else 1)

    def _discarded_nonland(self, seat: Seat, cards: list[Card]) -> None:
        """"Whenever you discard one or more cards" once, and "... one or more nonland cards" once, carrying the nonland cards among
        those discarded."""
        if cards:
            self.happened("discarded_some", seat, x=len(cards))  # Marauding Mako: "put that many +1/+1 counters"
        if nonland := tuple(c for c in cards if "Land" not in c.type_line):
            self.happened("discarded_nonland", seat, spell=nonland)

    def _queue(self, ability: TriggeredAbility, permanent: Permanent, controller: Seat, x: int = 0,
               subject: Permanent | None = None, player: Seat | None = None, spell: "StackItem | Card | tuple | None" = None) -> None:
        if ability.condition and not self.condition_holds(ability.condition, controller, permanent, x, player, subject, spell, trigger=True):
            return
        if ability.once_per_turn:  # "This ability triggers only once each turn."
            if permanent.triggered_turn.get(ability.text) == self.turn:
                return
            permanent.triggered_turn[ability.text] = self.turn
        self.pending.append(PendingTrigger(ability, permanent, controller, x, subject, player, spell=spell))

    def reflexive_trigger(self, controller: Seat, effects: tuple, condition: Condition | None, text: str,
                          subject: Permanent | None = None, sacrificed_power: int = 0) -> None:
        """"When you do, ...": a reflexive trigger (CR 603.12) of the ability resolving now, queued for its source like any trigger, so
        it chooses its targets as it goes on the stack; with no legal target it is removed (CR 603.3d), the effect before it done."""
        if self.resolving_source is not None:
            self._queue(TriggeredAbility("reflexive", effects, False, text, condition=condition), self.resolving_source, controller,
                        subject=subject)  # Thorin: "that creature"
            if sacrificed_power and self.pending:  # Ziatora: "that creature's power", the one sacrificed
                self.pending[-1] = dataclasses.replace(self.pending[-1], sacrificed_power=sacrificed_power)

    def add_delayed(self, ability: TriggeredAbility, item: "StackItem", controller: Seat, next_turn: bool = False,
                    only: Permanent | None = None, when: frozenset = frozenset(), until_your_turn: bool = False) -> None:
        """Set up `ability` for `controller` (CR 603.7): it watches until the turn ends, or the controller's next turn does. A spell
        that was kicked passes that on to its delayed ability's "if this spell was kicked"."""
        watcher = Permanent(item.card, kicked=item.kicked, kickers=item.kickers)
        self.delayed.append(DelayedTrigger(ability, watcher, controller, self.turn, next_turn, only, when, until_your_turn))

    def _remembered(self, creature: Permanent, kinds: set[str], amount: int = 0, player: Seat | None = None) -> None:
        """`creature` did something (dealt damage ...) that a delayed ability about that creature watches for."""
        for delayed in list(self.delayed):
            if delayed.only is creature and delayed.when & kinds:
                self._queue(delayed.ability, delayed.watcher, delayed.controller, amount, creature, player)

    def _remembered_attack(self, creature: Permanent, defender: Seat) -> None:
        for delayed in list(self.delayed):
            kinds = {"attacks_opponent"} if defender in self.opponents(delayed.controller) else set()
            if defender is self.monarch:
                kinds.add("attacks_monarch")
            if delayed.only is creature and delayed.when & kinds:
                self._queue(delayed.ability, delayed.watcher, delayed.controller, 0, creature, defender)

    def condition_holds(self, condition: Condition, seat: Seat, source: Permanent | None = None, x: int = 0,
                        player: Seat | None = None, subject: Permanent | None = None, spell: Any = None, trigger: bool = False) -> bool:
        """Whether an intervening "if" clause is true for `seat`, the ability's controller, and `source`. `x` is the
        number the event carried (how many attackers went at the controller, for "two or more of those creatures");
        `player` is the player the trigger is about ("that player"); `subject` the permanent it is about ("that creature").
        `trigger`: it is a triggered ability's own condition, so "X" is the X it carries, not the resolving spell's."""
        kind = condition.kind
        if condition.otherwise is not None and self.condition_holds(condition.otherwise, seat, source, x, player, subject, trigger=trigger):
            return True
        if condition.also is not None and not self.condition_holds(condition.also, seat, source, x, player, subject, trigger=trigger):
            return False
        if kind == "source_entered_this_turn":  # Gleaming Bastion: "this land entered this turn"
            return source is not None and source.entered_turn == self.turn
        if kind == "no_spell_cast_turn":
            return not any(turn == self.turn for turn, _ in seat.cast_log)
        if kind == "delirium":  # four or more card types among the cards in the graveyard
            return _card_type_count(seat.graveyard) >= 4
        if kind == "exiled_with_types":  # Keen-Eyed Curator: card types among the cards still exiled with it
            return source is not None and _card_type_count(
                [card for owner, card in source.exiled_with if any(c is card for c in owner.exile)]) >= condition.count
        if kind == "each_life_at_most":  # Cryptolith Fragment: every player has that much life or less
            return all(s.life <= condition.count for s in self.live_seats())
        if kind == "source_equipped":
            return source is not None and any(a.attached_to is source and "Equipment" in a.card.type_line for s in self.seats for a in s.battlefield)
        if kind == "cast_from_hand":  # Apex of Power: "If this spell was cast from your hand"
            return self.resolving_item is not None and self.resolving_item.from_hand
        if kind == "foretold":  # the spell resolving was cast from exile for its foretell cost
            return self.resolving_item is not None and self.resolving_item.foretold
        if kind == "no_mana_spent":  # Vexing Bauble: the spell that set the trigger off was cast without spending mana
            return isinstance(spell, StackItem) and spell.mana_spent == 0
        if kind == "no_colored_mana_spent":  # Void Mirror: none of the mana spent on the spell that set it off was colored (a mana that
            # could have been colored is counted so: its player would have made it so)
            return isinstance(spell, StackItem) and not any(types & set("WUBRG") for types in spell.mana_types_spent)
        if kind == "same_name_artifacts":  # Mechanized Production: that many artifacts you control share one name
            names = [p.card.name for p in seat.battlefield if "Artifact" in p.card.type_line]
            return any(names.count(name) >= condition.count for name in set(names))
        if kind == "revolt":  # a permanent left the battlefield under your control this turn
            return seat.permanent_left_turn == self.turn
        if kind == "discarded_nonland":  # Grab the Prize: the card discarded to cast it wasn't a land card
            return self.resolving_item is not None and any(not is_land(c) for c in self.resolving_item.discarded)
        if kind == "no_spells_last_turn":  # the old werewolves: nobody cast a spell in the previous turn
            return not any(turn == self.turn - 1 for other in self.seats for turn, _ in other.cast_log)
        if kind == "two_spells_last_turn":  # ... or one player cast two or more
            return any(sum(1 for turn, _ in other.cast_log if turn == self.turn - 1) >= 2 for other in self.seats)
        if kind in ("day", "night"):
            return self.day_night == kind
        if kind == "greatest_artifact":  # Padeem: an artifact you control has the greatest mana value among all artifacts, or ties it
            yours = [p.card.cmc for p in seat.battlefield if "Artifact" in p.card.type_line]
            return bool(yours) and max(yours) >= max(p.card.cmc for s in self.seats for p in s.battlefield if "Artifact" in p.card.type_line)
        if kind == "lands_different_names":  # Field of the Dead: "seven or more lands with different names"
            return len({p.card.name for p in seat.battlefield if is_land(p.card)}) >= condition.count
        if kind == "subject_unique_name":  # Guardian Project: no other creature you control nor creature card in your graveyard has its name
            return subject is not None and not any(
                p is not subject and "Creature" in p.card.type_line and p.card.name == subject.card.name for p in seat.battlefield) \
                and not any("Creature" in c.type_line and c.name == subject.card.name for c in seat.graveyard)
        if kind == "subject_greater":  # Evolve: the creature that entered has greater power or toughness than the source
            return (source is not None and subject is not None
                    and (self.power(subject) > self.power(source) or (self.toughness(subject) or 0) > (self.toughness(source) or 0)))
        if kind == "all_hands_empty":  # Howltooth Hollow
            return not any(s.hand for s in self.live_seats())
        if kind == "subject_land_type":  # Emeria Shepherd: "If that land is a Plains" (the land that entered)
            subject = subject or (self.resolving_item.subject if self.resolving_item is not None else None)  # (Koth: checked as it resolves)
            return subject is not None and condition.what in subtypes_of(subject.card)
        if kind == "different_powers":  # Coven: creatures you control with at least that many different powers
            return len({self.power(p) for p in seat.battlefield if "Creature" in p.card.type_line}) >= condition.count
        if kind == "source_monstrous":  # Fleecemane Lion: "As long as this creature is monstrous"
            return source is not None and source.monstrous
        if kind == "source_not_suspected":  # Rubblebelt Braggart: "if it's not suspected"
            return source is not None and not source.suspected
        if kind == "source_not_token":  # Progenitor Mimic: "if this creature isn't a token"
            return source is not None and not _is_token(source.card)
        if kind == "nth_resolution":  # Tannuk: "If this is the second time this ability has resolved this turn"
            return self.resolving_item is not None and self.resolving_item.resolution == condition.count
        if kind == "source_power_at_least":  # Kitsa, Otterball Elite: "Activate only if Kitsa's power is 3 or greater."
            return source is not None and self.power(source) >= condition.count
        if kind == "creature_with_power":  # Garruk's Uprising: a creature you control with power N or greater
            return any(self.power(p) >= condition.count for p in seat.battlefield if "Creature" in p.card.type_line)
        if kind == "attacked_this_turn":  # Raid: you declared an attack this turn (CR 508.1)
            return seat.attackers_turn == self.turn and seat.most_attackers > 0
        if kind == "control_commander":  # Lieutenant: one of your commanders is on the battlefield under your control
            return any(p.card.name in seat.commander_names for p in seat.battlefield)
        if kind == "created_token":  # Idol of Oblivion
            return seat.token_turn == self.turn
        if kind == "creature_power_at_least":  # Mosswort Bridge: creatures you control have total power N or greater
            return sum(self.power(p) for p in seat.battlefield if "Creature" in p.card.type_line) >= condition.count
        if kind == "any_library_at_most":  # Shelldock Isle
            return any(len(s.library) <= condition.count for s in self.live_seats())
        if kind == "opponent_damage_at_least":  # Spinerock Knoll: one opponent was dealt that much this turn
            return any(o.damage_taken_turn == self.turn and o.damage_taken >= condition.count for o in self.opponents(seat))
        if kind == "opponent_poison_at_least":  # Corrupted (an ability word: the rule is just the count)
            return any(o.player_counters.get("poison", 0) >= condition.count for o in self.opponents(seat))
        if kind == "attacked_with_at_least":  # Windbrisk Heights: that many creatures in one combat this turn
            return seat.attackers_turn == self.turn and seat.most_attackers >= condition.count
        if kind == "source_counters_at_least":  # a Planet's "12+ |" abilities: that many counters of the kind on it
            return source is not None and source.counters.get(condition.what, 0) >= condition.count
        if kind == "instant_and_sorcery_in_graveyard":  # Flow State
            types = {t for c in seat.graveyard for t in ("Instant", "Sorcery") if t in c.type_line}
            return types == {"Instant", "Sorcery"}
        if kind == "sacrificed_toughness_at_least":  # Witch's Oven: "If the sacrificed creature's toughness was 4 or greater"
            return self.resolving_item is not None and self.resolving_item.sacrificed_toughness >= condition.count
        if kind == "behold":  # Elven Passage: "behold an Elf": choose an Elf you control or reveal an Elf card from your hand
            return any(condition.what in c.type_line.split() for c in [p.card for p in seat.battlefield] + seat.hand)
        if kind == "completed_dungeon":  # White Plume Adventurer: "If you've completed a dungeon"
            return seat.dungeons_completed > 0
        if kind == "another_named":  # Faerie Miscreant: "if you control another creature named CARDNAME"
            return source is not None and any(p is not source and p.card.name == source.card.name and "Creature" in p.card.type_line
                                              for p in seat.battlefield)
        if kind == "in_graveyard":  # Anger: "As long as this card is in your graveyard"
            return source is not None and any(c is source.card for c in seat.graveyard)
        if kind == "has_exiled_with":  # Currency Converter, Quintorius: "a card exiled with this"
            return source is not None and any(any(c is card for c in owner.exile) for owner, card in source.exiled_with)
        if kind == "x_at_least":  # Kinetic Ooze: the X the resolving spell or ability carries; ravenous's enters trigger: the X it was cast with
            return (x if trigger else self.x_value) >= condition.count
        if kind == "attackers_at_most":
            return x <= condition.count
        if kind == "defender_more_life":  # Breena: x is the seat attacked; it has more life than another of the opponents
            defender = self.seats[x]
            return any(defender.life > other.life for other in self.opponents(seat) if other is not defender)
        if kind == "land_entered":
            return seat.land_entered_turn == self.turn
        if kind == "lands_prime":
            return sum("Land" in p.card.type_line for p in seat.battlefield) in _PRIMES
        if kind == "cast_it":  # The One Ring: it came from a spell that was cast
            return source is not None and source.cast
        if kind == "source_not_token":  # Life of the Party: its copies don't copy themselves again
            return source is not None and not _is_token(source.card)
        if kind == "control_no_other":  # Lone Revenant
            return not any("Creature" in p.card.type_line and p is not source for p in seat.battlefield)
        if kind == "player_cast_none":  # "that player didn't cast a creature spell this turn" (Predatory Advantage)
            return player is not None and not any(
                turn == self.turn and _watch_type_matches(condition.what, c) for turn, c in player.cast_log)
        if kind == "player_hand_at_most":
            return player is not None and len(player.hand) <= condition.count
        if kind == "attackers_at_least":
            return x >= condition.count
        if kind == "control_none_keyword":  # Jadar: "you control no creatures with decayed"
            return not any("Creature" in p.card.type_line and self.has_keyword(p, condition.what) for p in seat.battlefield)
        if kind == "opponent_life_at_most":  # Bloodghast
            return any(o.life <= condition.count for o in self.opponents(seat))
        if kind == "modified_died":
            return seat.modified_died_turn == self.turn
        if kind == "control_no_other":
            return not any(has_type(p.card, condition.what) for p in seat.battlefield if p is not source)
        if kind == "eminence":  # the watcher is only looked for on the battlefield and in the command zone
            return True
        if kind == "mana_spent_colors":  # Deceit: "if {U}{U} was spent to cast it": that much of the mana could have been that color
            # (a source that makes either color counts for either: the choice of what it paid was the caster's, taken in their favour)
            return source is not None and all(sum(letter in types for types in source.mana_types_spent) >= condition.what.count(letter)
                                              for letter in set(condition.what))
        if kind == "kicked":  # "if it was kicked (with its {R} kicker)"
            return source is not None and bool(source.kicked) and (not condition.what or condition.what in source.kickers)
        if kind == "graveyard_left":
            return seat.graveyard_left_turn == self.turn
        if kind == "your_main_phase":  # Addendum: a spell resolving in your main phase was cast in it (CR 117.4: a step ends with the stack empty)
            return self.seats[self.active] is seat and self.step in ("main1", "main2")
        if kind == "gained_life":
            return seat.life_gained_turn == self.turn
        if kind == "opponent_more_lands":
            lands = lambda s: sum(is_land(p.card) for p in s.battlefield)
            return any(lands(o) > lands(seat) for o in self.opponents(seat))
        if kind == "player_more_lands":  # Archaeomancer's Map: the player whose land entered
            lands = lambda s: sum(is_land(p.card) for p in s.battlefield)
            return player is not None and lands(player) > lands(seat)
        if kind == "opponent_dealt_noncombat_damage":  # Whiplash Wordsmith
            return any(o.noncombat_damage_turn == self.turn for o in self.opponents(seat))
        if kind == "spell_mv_at_least":  # Prismari Pianist: "if that spell's mana value is 5 or greater" (the spell that set it off)
            spell = self.resolving_item.carried if self.resolving_item is not None else None
            return isinstance(spell, StackItem) and int(spell.card.cmc) + spell.x >= condition.count
        if kind == "target_power_at_least":  # Yavimaya Bloomsage: "if that creature has power 7 or greater"
            target = self.resolving_target
            return isinstance(target, Permanent) and self.on_battlefield(target) and self.power(target) >= condition.count
        if kind == "opponent_more_creatures":  # Emeritus of Truce
            creatures = lambda s: sum("Creature" in p.card.type_line for p in s.battlefield)
            return any(creatures(o) > creatures(seat) for o in self.opponents(seat))
        if kind == "opponent_cast_this_turn":  # Veil of Summer: "if an opponent has cast a blue or black spell this turn"
            return any(turn == self.turn and _watch_type_matches(condition.what, c) for o in self.opponents(seat) for turn, c in o.cast_log)
        if kind == "cast_this_turn":  # "if you've cast a creature spell this turn"; with a count, that many (Arclight Phoenix)
            return sum(turn == self.turn and _watch_type_matches(condition.what, c) for turn, c in seat.cast_log) >= max(condition.count, 1)
        if kind == "no_counter":  # "if it had no -1/-1 counters on it": what it had when it left
            return source is None or source.counters.get(condition.what, 0) == 0
        if kind == "opponent_lost_life":
            return any(o.life_lost_turn == self.turn and o.life_lost_amount > 0 for o in self.opponents(seat))
        if kind == "lost_life_at_least":  # "if a player lost 4 or more life this turn": the most any one of them lost
            players = self.opponents(seat) if condition.what == "opponent" else self.live_seats()
            return any(p.life_lost_turn == self.turn and p.life_lost_amount >= condition.count for p in players)
        if kind == "max_speed":
            return seat.speed >= 4
        if kind == "harnessed":  # The Mind Stone's \u221e ability
            return source is not None and source.harnessed
        if kind == "teamwork":  # "If this spell was cast using teamwork"
            return self.resolving_item is not None and self.resolving_item.teamwork
        if kind == "source_is_creature":  # Hydro-Man: "if Hydro-Man is a creature"
            return source is not None and "Creature" in source.card.type_line
        if kind == "your_turn":
            return self.active == seat.index
        if kind == "not_your_turn":
            return self.active != seat.index
        if kind == "own_first_turns":  # Starting Town: one of this player's own first turns (an opponent's turn is not one of theirs)
            return self.active == seat.index and seat.turns_taken <= condition.count
        if kind == "monarch":
            return self.monarch is seat
        if kind == "source_no_counters":
            return source is not None and source.counters.get(condition.what, 0) == 0
        if kind == "source_any_counters":  # The Ozolith: "if CARDNAME has counters on it"
            return source is not None and any(n > 0 for n in source.counters.values())
        if kind == "subject_had_counters":  # The Ozolith: the creature that left had counters on it (last known information)
            return subject is not None and any(n > 0 for n in subject.counters.values())
        if kind == "source_counters_at_least":
            return source is not None and source.counters.get(condition.what, 0) >= condition.count
        if kind == "monarch_at_turn_start":
            return self.monarch_at_turn_start is seat
        if kind == "life_at_least":  # Felidar Sovereign: "if you have 40 or more life"
            return seat.life >= condition.count
        if kind == "hand_exactly":  # Triskaidekaphile: "if you have exactly thirteen cards in your hand"
            return len(seat.hand) == condition.count
        if kind == "hand_at_least":
            return len(seat.hand) >= condition.count
        if kind == "hand_none":
            return not seat.hand
        if kind == "control_color_at_least":
            letter = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}[condition.what]
            return sum(letter in p.card.colors for p in seat.battlefield) >= condition.count
        if kind == "gained_life_at_least":
            return seat.life_gained_turn == self.turn and seat.life_gained_amount >= condition.count
        if kind == "creatures_died":
            return self.deaths_turn == self.turn and self.deaths_count >= condition.count
        if kind == "citys_blessing":
            return seat.citys_blessing
        if kind == "source_tapped":
            return source is not None and source.tapped
        if kind == "no_creatures":  # Pestilence: "if no creatures are on the battlefield"
            return not any("Creature" in p.card.type_line for s in self.live_seats() for p in s.battlefield)
        if kind == "source_untapped":  # Howling Mine: "if this artifact is untapped"
            return source is not None and not source.tapped
        if kind == "not_prepared":
            return source is not None and not source.prepared
        if kind == "not_renowned":
            return source is not None and not source.renowned
        if kind == "graveyard_at_least":
            return sum(_card_matches(condition.what, c) for c in seat.graveyard) >= condition.count
        if kind == "any_hand_at_most":
            return any(len(s.hand) <= condition.count for s in self.live_seats())
        if kind == "opponent_more_cards":
            return any(len(o.hand) > len(seat.hand) for o in self.opponents(seat))
        if kind == "control_another":  # Dain's Company: "as long as you control another Dwarf"
            return sum(has_type(p.card, condition.what) for p in seat.battlefield if p is not source) >= max(condition.count, 1)  # Svyelun: two
        if kind == "control_none_token":  # Pest Rescuer: "you don't control a Pest creature token"
            return not any(_is_token(p.card) and "Creature" in p.card.type_line and has_type(p.card, condition.what)
                           for p in seat.battlefield)
        matching = sum(has_type(p.card, condition.what) for p in seat.battlefield)
        return matching >= condition.count if kind == "control_at_least" else matching == 0

    def _observe(self, event: str, card: Card, seat: Seat, subject: Permanent | None = None,
                 extra: Sequence[tuple[Permanent, Seat]] = (), x: int = 0, from_hand: bool = False,
                 prepared: bool = False, spell: "StackItem | None" = None, from_graveyard: bool = False,
                 player: "Seat | None" = None, from_exile: bool = False, from_battlefield: bool = False) -> None:
        """Trigger abilities that watch for `event` happening to `card` (controlled by `seat`; `player` is "that player" when it is
        someone else: the player a creature dealt combat damage to):
        "Whenever another creature enters", landfall, "whenever a creature dies",
        "whenever you cast a spell". `extra` adds watchers that just left the battlefield
        and still "look back in time" (CR 603.10a). Event "copy" is a spell being copied, which only a
        "cast or copy" watcher (magecraft) notices."""
        watchers = [(p, s) for s in self.live_seats() for p in s.battlefield] + [(e, s) for s in self.live_seats() for e in s.emblems] + list(extra)
        # Eminence abilities (Edgar Markov) also work from the command zone, where a card is no Permanent.
        eminent = [(Permanent(c), s) for s in self.live_seats() for c in s.command_zone]
        # A few cards watch from the graveyard (Vanguard of the Restless), where a card is no Permanent either.
        buried = [(Permanent(c), s) for s in self.live_seats() for c in s.graveyard if _watches_from_graveyard(c)]  # (the rest could not trigger)
        in_command_zone_ids, in_graveyard_ids = {id(p) for p, _ in eminent}, {id(p) for p, _ in buried}
        for watcher, watcher_seat in watchers + eminent + buried + [(d.watcher, d.controller) for d in self.delayed]:
            in_command_zone = id(watcher) in in_command_zone_ids
            in_graveyard = id(watcher) in in_graveyard_ids
            delayed = [d.ability for d in self.delayed if d.watcher is watcher]
            if not delayed and self.loses_abilities(watcher):
                continue
            for ability in delayed or self._triggers_of(watcher):
                watch = ability.watch
                if not watch or ability.event != ("cast" if event == "copy" else event):
                    continue
                if in_command_zone and not ability.text.startswith("Eminence"):
                    continue
                if in_graveyard and not any(isinstance(effect, (PayToReturnSelf, ReturnThisFromGraveyard)) for effect in ability.effects):
                    continue
                if watch.other and event in ("cast", "copy") and card is watcher.card:
                    continue  # "another" spell: not the one that has this ability
                if event == "copy" and not watch.with_copy:
                    continue
                if event in ("cast", "copy") and (card.cmc < watch.mv_at_least or (watch.from_hand and not from_hand)):
                    continue
                if watch.from_zone == "not_battlefield" and from_battlefield:  # Syr Konrad: "from anywhere other than the battlefield"
                    continue
                if event in ("cast", "copy") and ((watch.from_zone == "graveyard" and not from_graveyard)
                                                  or (watch.from_zone == "not_hand" and from_hand)
                                                  or (watch.from_zone == "exile" and not from_exile)):
                    continue
                if watch.qualifier == "targets_modified":  # a cast of a spell that targets a modified permanent you control
                    if not self._targets_modified(spell, watcher_seat):
                        continue
                elif watch.qualifier == "mv_is_charge":  # Chalice of the Void
                    if card.cmc != watcher.counters.get("charge", 0):
                        continue
                elif watch.qualifier == "targets_only_source":  # Mirrorwing Dragon: the spell targets only the watcher
                    flat = [t for target in (spell.targets if isinstance(spell, StackItem) else [])
                            for t in (target if isinstance(target, list) else [target])]
                    if not flat or any(t is not watcher for t in flat):
                        continue
                elif watch.qualifier and (subject is None or not self._qualifies(watch.qualifier, subject)):
                    continue
                if event == "expend" and watch.expend != x:  # x is the total the spell took the count up to
                    continue
                if watch.other and subject is watcher:
                    continue
                if event in ("cast", "copy"):
                    if watch.caster == "you" and watcher_seat is not seat:
                        continue
                    if watch.caster == "opponent" and watcher_seat is seat:
                        continue
                elif watch.yours and watcher_seat is not seat:
                    continue
                if watch.theirs and watcher_seat is seat:
                    continue
                if watch.nontoken and _is_token(card):
                    continue
                if watch.not_starting_deck and not card.conjured:
                    continue
                if watch.kind == "prepared spell":  # cast as a prepared creature's spell, whatever kind of spell it is
                    if not prepared:
                        continue
                elif not _watch_type_matches(watch.kind, card):
                    continue
                if watch.chosen and watcher.chosen_type not in subtypes_of(card):
                    continue  # "of the chosen type": the type the watcher named as it entered
                if watch.nth_each_turn and sum(turn == self.turn and _watch_type_matches(watch.kind, c)
                                               for turn, c in seat.cast_log) != watch.nth_each_turn:
                    continue
                if watch.batch and self._batch is not None:  # "one or more": once for everything that happened together (to each
                    key = (id(watcher), id(ability), id(player))  # player hit), counted only for what the watch is about
                    if key in self._batch:
                        continue
                    self._batch.add(key)
                for _ in range(self._trigger_times(watcher_seat, event, card, seat, source=watcher)):
                    self._queue(ability, watcher, watcher_seat, x, subject, player or seat, spell)

    def _is_modified(self, permanent: Permanent, controller: Seat | None = None) -> bool:
        """CR 700.9: it has a counter, or an Equipment or an Aura its controller controls is attached to it."""
        controller = controller or self.controller_of(permanent)
        return bool(permanent.counters and any(permanent.counters.values())) or any(
            a.attached_to is permanent and self.controller_of(a) is controller
            and ("Equipment" in a.card.type_line or "Aura" in a.card.type_line)
            for s in self.live_seats() for a in s.battlefield)

    def _targets_modified(self, spell: "StackItem | Card | None", seat: Seat) -> bool:
        """Whether the spell targets a modified permanent that `seat` controls (Pearl-Ear)."""
        targets = spell.targets if isinstance(spell, StackItem) else []
        flat = [t for target in targets for t in (target if isinstance(target, list) else [target])]
        return any(isinstance(t, Permanent) and self.on_battlefield(t) and self.controller_of(t) is seat and self._is_modified(t, seat)
                   for t in flat)

    def _qualifies(self, qualifier: str, permanent: Permanent) -> bool:
        """A watch's "with power 4 or greater" / "with flying" / "with a +1/+1 counter on it": for a creature that is
        gone (it died), what it last was."""
        here = self.on_battlefield(permanent)
        if m := re.fullmatch(r"(power|toughness)(>=|<=)(\d+)", qualifier):
            if m[1] == "power":
                value = self.power(permanent) if here else permanent.last_power
            else:  # a gone creature's toughness: its printed one plus counters, the last known information
                value = _checked(self.toughness(permanent)) if here else int(permanent.card.toughness or 0) + permanent.counters.get("+1/+1", 0)
            return value >= int(m[3]) if m[2] == ">=" else value <= int(m[3])
        if m := re.fullmatch(r"mv(>=|<=)(\d+)", qualifier):  # Simulacrum Synthesizer: "with mana value 3 or greater"
            return permanent.card.cmc >= int(m[2]) if m[1] == ">=" else permanent.card.cmc <= int(m[2])
        if qualifier == "enchanted":  # "an enchanted creature dies": it had an Aura on it (as it died, if it is gone)
            if here:
                return any(p.attached_to is permanent and "Aura" in p.card.type_line for s in self.seats for p in s.battlefield)
            return any(permanent.last_auras.values())
        if qualifier == "legendary":  # a copiable supertype: a creature that died is what it last was
            return "Legendary" in permanent.card.type_line
        if qualifier in ("flying", "no_flying"):  # a gone creature's last known flying: printed, or a flying counter (Luminous Broodmoth)
            flies = self.has_keyword(permanent, "flying") if here else has_keyword(permanent.card, "flying") or permanent.counters.get("flying", 0) > 0
            return flies == (qualifier == "flying")
        return permanent.counters.get(qualifier.removeprefix("counter:"), 0) > 0

    def _put_triggers_on_stack(self) -> None:
        """Active player's triggers first, then the others in turn order (CR 603.3b).

        Targets are chosen now; an ability with no legal target is removed (CR 603.3d).
        """
        order = {seat.index: n for n, seat in enumerate(self.turn_order_from_active())}
        pending = sorted(self.pending, key=lambda t: order.get(t.controller.index, len(order)))
        self.pending = []
        for trigger in pending:
            seat = trigger.controller
            if seat.lost:
                continue
            effects = list(trigger.ability.effects)
            if effects and isinstance(effects[0], Modal):  # "When this enters, choose one —": modes, then targets
                self.targeting_player = trigger.player  # Grenzo: a mode's "target creature that player controls" needs the player
                try:
                    effects, _ = self._choose_modes(seat, trigger.source, effects[0], source=trigger.permanent)
                finally:
                    self.targeting_player = None
                if not effects:
                    continue
            self.targeting_x = trigger.x  # "mana value X or less, where X is the damage dealt" (Venerable Warsinger)
            self.targeting_player = trigger.player
            try:
                chosen = self._choose_targets(seat, effects, trigger.source.name, trigger.permanent,
                                              source_qualities(trigger.source))
            finally:
                self.targeting_x = 0
                self.targeting_player = None
            if chosen is None:
                continue
            targets, labels = chosen
            item = StackItem(trigger.source, seat, effects, targets, trigger.ability,
                             trigger.permanent, x=trigger.x, subject=trigger.subject, player=trigger.player,
                             carried=trigger.spell, sacrificed_power=trigger.sacrificed_power)
            self.stack.append(item)
            self.broadcast({"event": "trigger", "seat": seat.index, "card": trigger.source.name,
                            "ability": _shown(trigger.ability.text, trigger.source), "targets": labels})
            self._targets_chosen(item)
            self._check_ward(item)

    # --- targets -------------------------------------------------------------

    def target_options(self, kind: str, caster: Seat, colors: frozenset[str] = frozenset()) -> list[tuple[str, Any]]:
        """Legal targets of `kind` for a spell or ability `caster` controls, as (label, object). `colors` are the
        colors of the source: a permanent with protection from one of them can't be chosen."""
        options: list[tuple[str, Any]] = []
        if kind.endswith(" defending player controls"):  # Ancient Hellkite: the player its source is attacking (CR 506.2), none if it isn't
            source = self._source_now()
            attackers = (source, source.attached_to) if source is not None else ()  # Captain America's Shield: "equipped creature attacks"
            defenders = {id(a.defender) for a in self.combat.attacks if a.attacker is not None and any(a.attacker is x for x in attackers)}
            return [(label, target) for label, target in self.target_options(kind.removesuffix(" defending player controls"), caster, colors)
                    if isinstance(target, Permanent) and id(self.controller_of(target)) in defenders]
        if m := re.fullmatch(r"spell with mana value at most your (\w+)s", kind):  # Spellstutter Sprite: X is how many Faeries you control
            kind = f"spell with mana value {self.count_yours(caster, m[1])} or less"
        if kind.startswith("spell or ") and kind not in STACK_TARGET_KINDS:  # Sink into Stupor: a spell or a permanent
            rest = kind.removeprefix("spell or ")
            return (self.target_options("spell you don't control" if "an opponent controls" in rest else "spell", caster, colors)
                    + self.target_options(rest, caster, colors))
        if kind in STACK_TARGET_KINDS:  # Deflection, Bolt Bend, Reroute, Deflecting Swat
            wanted, lone = STACK_TARGET_KINDS[kind]
            me = self._source_now()
            return [(f"{'Ability' if i.ability else 'Spell'}: {i.card.name} (seat {i.controller.index})", i) for i in self.stack
                    if (not lone or self._lone_target(i) is not None)
                    and wanted(i, i.targets[_checked(self._lone_target(i))] if lone else None, me)]
        if kind == "commander you control":  # Commander's Plate: "Equip commander" (a commander creature of the caster's)
            return [(self.label(p), p) for p in caster.battlefield if "Creature" in p.card.type_line and p.card.name in caster.commander_names
                    and p.card.name != caster.signature and not self.protected_from(p, colors)]
        if kind == "triggered ability you control":  # Strionic Resonator
            return [(f"Ability: {i.card.name} (seat {i.controller.index})", i) for i in self.stack
                    if isinstance(i.ability, TriggeredAbility) and i.controller is caster]
        if kind == "activated or triggered ability":  # Tishana's Tidebinder (a mana ability never uses the stack)
            return [(f"Ability: {i.card.name} (seat {i.controller.index})", i) for i in self.stack if i.ability]
        if kind == "activated or triggered ability you control":  # Lithoform Engine (a mana ability never uses the stack)
            return [(f"Ability: {i.card.name} (seat {i.controller.index})", i) for i in self.stack if i.ability and i.controller is caster]
        if kind == "instant spell, sorcery spell, activated ability, or triggered ability":  # Return the Favor
            return [(f"{'Ability' if i.ability else 'Spell'}: {i.card.name} (seat {i.controller.index})", i) for i in self.stack
                    if i.ability or re.search(r"\b(Instant|Sorcery)\b", i.card.type_line)]
        if kind == "creature card in a graveyard":  # Animate Dead is cast on one
            kind = "graveyard:creature:any"
        if kind.startswith("graveyard:"):  # "graveyard:<card type>:<yours|opponents|any>"
            _, card_type, whose = kind.split(":")
            x = self.x_value if self.resolving_item is not None else self.targeting_x  # Likeness Looter: X is chosen before targets (CR 602.2b)
            card_type = re.sub(r"\|p<=x$", f"|p<={x}", re.sub(r"mana value x\b", f"mana value {x}", card_type))  # Ruthless Technomancer
            for seat in self.live_seats():
                if (whose == "yours" and seat is not caster) or (whose == "opponents" and seat is caster):
                    continue
                options += [(f"{card.name} (seat {seat.index} graveyard)", GraveyardTarget(card, seat))
                            for card in _unique(seat.graveyard) if _card_matches(card_type, card)]
            return options
        if kind in ("any", "player", "player or planeswalker") or kind.startswith("any non-"):
            options += [(f"Player: {s.name} (seat {s.index})", s) for s in self.live_seats()
                        if not self._player_untargetable(s, caster, colors)]
        elif kind in ("opponent", "opponent or planeswalker"):  # Ral, Storm Conduit: "target opponent or planeswalker" (and any planeswalker below)
            options += [(f"Player: {s.name} (seat {s.index})", s) for s in self.opponents(caster)
                        if not self._player_untargetable(s, caster, colors)]
        if (spell_filter := parse_filter(kind)) and re.search(r"spell( you control| you don't control)?( with mana value \d+( or less| or greater)?)?$", kind):  # "spell", "noncreature spell", "... spell you control", "spell with mana value 1"
            options += [(f"Spell: {i.card.name} (seat {i.controller.index})", i) for i in self.stack
                        if not i.ability and spell_filter.matches(i.card)
                        and not (spell_filter.controller == "you" and i.controller is not caster)
                        and not (spell_filter.controller == "opponent" and i.controller is caster)]
            return options
        that_player = None
        if kind.endswith((" that player controls", " that opponent controls")):  # Throat Slitter: what the player this trigger is about
            kind = kind.removesuffix(" that player controls").removesuffix(" that opponent controls")  # controls (Parapet Thrasher)
            that_player = self.resolving_item.player if self.resolving_item is not None else self.targeting_player
            if that_player is None:
                return options
        counter_needed = re.search(r" with an? (\S+) counter on it$", kind)  # Floodpits Drowner: "creature with a stun counter on it"
        if counter_needed:
            kind = kind[:counter_needed.start()]
        flying = None if not kind.endswith(" flying") else not kind.endswith(" without flying")  # Charring Bite: "creature without flying"
        kind = re.sub(r" with(?:out)? flying$", "", kind)
        attacked = kind.endswith(" that attacked this turn")  # "creature that attacked this turn"
        lesser = self._source_now() if kind.endswith(" with lesser power") else None  # Mentor
        # Escape Tunnel's "with power 2 or less", Valorous Stance's "with toughness 4 or greater", Warping Wail's "with power or toughness 1 or
        # less": the creature's power and toughness now, counters and pumps included
        power_limit = re.search(r" with (power or toughness|power|toughness) (\d+) or (less|greater)$", kind)
        wanted = parse_filter(re.sub(r"mana value x\b", lambda m: "mana value %d" % (
            self.x_value if self.resolving_item is not None else self.targeting_x),
            kind.removesuffix(" that attacked this turn").removesuffix(" with lesser power")[:power_limit.start() if power_limit else None]))
        controller = wanted.controller
        for seat in self.live_seats():
            if (controller == "opponent" and seat is caster) or (controller == "you" and seat is not caster):
                continue
            if that_player is not None and seat is not that_player:
                continue
            for n, permanent in enumerate(seat.battlefield):
                if not wanted.matches(permanent.card) or self.has_keyword(permanent, "shroud"):
                    continue
                if controller == "own" and (permanent.owner or seat) is not caster:
                    continue
                if attacked and permanent.attacked_turn != self.turn:
                    continue
                if flying is not None and self.has_keyword(permanent, "flying") != flying:
                    continue
                if counter_needed and not permanent.counters.get(counter_needed[1]):
                    continue
                if kind.endswith(" with lesser power") and (lesser is None or self.power(permanent) >= self.power(lesser)):
                    continue
                if power_limit is not None and not any(
                        value <= int(power_limit[2]) if power_limit[3] == "less" else value >= int(power_limit[2])
                        for value in ([self.power(permanent)] if power_limit[1] != "toughness" else [])
                        + ([self.toughness(permanent) or 0] if power_limit[1] != "power" else [])):
                    continue
                if not self._in_state(permanent, wanted.state):
                    continue
                if self.has_keyword(permanent, "hexproof") and seat is not caster:
                    continue
                if "monocolored" in colors and self.has_keyword(permanent, "hexproof from monocolored") and seat is not caster:
                    continue  # Dragonfire Blade
                if self._hexproof_from(seat, caster, colors):  # Veil of Summer: "permanents you control gain hexproof from blue"
                    continue
                if seat is not caster and any(self.has_keyword(permanent, HEXPROOF_FROM_COLOR + c) for c in colors if len(c) == 1):
                    continue  # Skrelv, Defector Mite: "hexproof from that color"
                if self.protected_from(permanent, colors):
                    continue
                options.append((self.label(permanent), permanent))
        return options

    def _player_untargetable(self, seat: Seat, caster: Seat, colors: frozenset[str]) -> bool:
        """Whether `caster`'s spell or ability can't target the player `seat`: protection from everything, Veil of Summer's hexproof from
        colors, Leyline of Sanctity's "You have hexproof." (only an opponent's: CR 702.11c) or Ivory Mask's "You have shroud." (anyone's:
        CR 702.18c)."""
        if seat.protected or self._hexproof_from(seat, caster, colors) or (seat.hexproof_turn == self.turn and caster is not seat):
            return True
        return any(owner is seat and (key == "you_shroud" or (key == "you_hexproof" and caster is not seat))
                   for owner, _, key in self._static_rules())

    def _hexproof_from(self, seat: Seat, caster: Seat, colors: frozenset[str]) -> bool:
        """Whether `seat` and its permanents have hexproof this turn from a source of `colors` an opponent controls (Veil of Summer)."""
        return seat.hexproof_from is not None and seat.hexproof_from[0] == self.turn and seat is not caster \
            and bool(seat.hexproof_from[1] & colors)

    def _lone_target(self, item: StackItem) -> int | None:
        """Which of `item.targets` is the only thing the spell or ability targets; None if it targets nothing or several things."""
        chosen = [i for i, t in enumerate(item.targets) if t is not None and not isinstance(t, list)]
        return chosen[0] if len(chosen) == 1 and not any(isinstance(t, list) and t for t in item.targets) else None

    def _source_now(self) -> Permanent | None:
        """The permanent whose ability is resolving, or whose ability's targets are being chosen ("this creature")."""
        return self.resolving_source if self.resolving_item is not None else self.targeting_source

    def change_target(self, chooser: Seat, item: StackItem, every: bool = False, to: str = "", lone: bool = True) -> None:
        """`chooser` picks a new target for the one target of `item`: another one that is legal for it. With none, nothing changes.
        With `every`, each of its targets may be changed, and may stay (Deflecting Swat). `to` limits the new target: "player",
        "creature" or "this" (the permanent whose ability this is); with `lone` False the chooser picks which target to change
        (Spellskite)."""
        effects = [e for e in item.effects or [] if target_kind(e)]
        me = self.resolving_source

        def new_options(index: int) -> list[tuple[str, Any]]:
            current = item.targets[index]
            kind = self._fixed_kind(_checked(target_kind(effects[index])), item.source, item.x)
            options = self.target_options(kind, item.controller, source_qualities(item.card))
            if to:
                options = [o for o in options if (isinstance(o[1], Seat) if to == "player" else o[1] is me if to == "this"
                                                  else isinstance(o[1], Permanent) and "Creature" in o[1].card.type_line)]
            return sorted(options, key=lambda o: o[1] is not current) if every else [o for o in options if o[1] is not current]

        if every:
            indexes = [i for i, t in enumerate(item.targets) if t is not None and not isinstance(t, list)]
        elif lone:
            indexes = [self._lone_target(item)]
        else:  # "Change a target of target spell or ability": one of its targets that can be changed
            movable = [i for i, t in enumerate(item.targets) if t is not None and not isinstance(t, list) and new_options(i)]
            indexes = movable[:1] if len(movable) < 2 else [movable[chooser.player.choose(
                CHANGE_WHICH_PROMPT(item.card.name), [self._target_label(item.targets[i]) for i in movable])]]
        for index in indexes:
            if index is None:
                return
            current = item.targets[index]
            options = new_options(index)
            if options:
                label, new = options[chooser.player.choose(TARGET_PROMPT(item.card.name), [o[0] for o in options])]
                item.targets[index] = new
                if new is not current:
                    self.broadcast({"event": "target_changed", "seat": chooser.index, "card": item.card.name, "to": label})

    def _target_label(self, target: Any) -> str:
        return self.label(target) if isinstance(target, Permanent) else f"Player: {target.name} (seat {target.index})"

    def label(self, permanent: Permanent) -> str:
        """How a permanent is shown in choices: "Grizzly Bears 2/2 (seat 1, #3)"."""
        seat = self.controller(permanent)
        n = next(i for i, p in enumerate(seat.battlefield) if p is permanent) + 1
        stats = ""
        if "Creature" in permanent.card.type_line:
            current = self.toughness(permanent)
            stats = f" {self.power(permanent)}/{permanent.card.toughness if current is None else current}"
        host = permanent.attached_to
        attached = f" attached to {host.card.name}" if host is not None and self.on_battlefield(host) else ""
        return f"{permanent.card.name}{stats}{attached} (seat {seat.index}, #{n})"

    def controller_of(self, permanent: Permanent) -> Seat | None:
        return self._board_view().controller.get(id(permanent))

    def controller(self, permanent: Permanent) -> Seat:
        """The controller of a permanent the caller knows is on the battlefield (it was just found there, or just checked)."""
        return _checked(self.controller_of(permanent))

    def owner_of(self, permanent: Permanent) -> Seat:
        """Whose card the permanent is: the seat it entered under, else whoever controls it, else whoever last did."""
        return _checked(permanent.owner or self.controller_of(permanent) or permanent.last_controller)

    def on_battlefield(self, permanent: Permanent) -> bool:
        return self.controller_of(permanent) is not None

    def turn_order_from_active(self) -> list[Seat]:
        return [s for s in self._turn_order(self.active) if not s.lost]

    def protected_from(self, permanent: Permanent, colors: frozenset[str]) -> bool:
        """Whether the permanent has protection from a source with these qualities (color letters, card types,
        "monocolored" and so on; see source_qualities), by its own text or because something gave it: it can't be
        targeted, damaged, blocked, enchanted or equipped by it."""
        if not colors:
            return False
        held = set(printed_protection(permanent.card))
        for modifier in self.modifiers(permanent):
            for keyword in modifier.keywords:
                if keyword.startswith("protection from "):
                    held |= protection_tokens(keyword)
        if "outside_identity" in held and (controller := self.controller_of(permanent)) is not None:  # Commander's Plate
            held |= set("WUBRG") - set(controller.color_identity)
        return "everything" in held or bool(held & colors)

    def is_legal_target(self, kind: str, target: Any, caster: Seat, colors: frozenset[str] = frozenset()) -> bool:
        for _, option in self.target_options(kind, caster, colors):
            if option is target:
                return True
            if (isinstance(option, GraveyardTarget) and isinstance(target, GraveyardTarget)
                    and option.seat is target.seat and option.card == target.card):
                return True  # identical copies are interchangeable
        return False

    # --- things effects do ---------------------------------------------------

    def draw(self, seat: Seat, count: int, announce: bool = True) -> None:
        if count > 0:  # Quantum Riddler: "you draw that many cards plus one instead", once for each (CR 614.5)
            count += sum(1 for p in seat.battlefield if not self.loses_abilities(p)
                         and (most := replacement_effects(p.card).draw_plus_one_at_most) is not None and len(seat.hand) <= most)
        for _ in range(count):
            for _ in range(self._cards_per_draw(seat)):
                if not self._draw_one(seat, announce):
                    return

    def _cards_per_draw(self, seat: Seat) -> int:
        """How many cards one draw becomes: "If you would draw a card, draw two cards instead." (Thought Reflection) multiplies, and
        each replacement applies once (CR 614.5), so two of them make four."""
        factor = 1
        for permanent in seat.battlefield:
            if self.loses_abilities(permanent):
                continue
            for kind in replacement_effects(permanent.card).draw_double:
                if kind == "always" or (kind == "extra" and not self._draw_step_draw) or (kind == "empty" and not seat.hand):
                    factor *= 2
        return factor

    def _draw_one(self, seat: Seat, announce: bool) -> bool:
        """One card drawn (or dredged); False if the draw ended the player's drawing because the library was empty."""
        if seat.drawn_turn == self.turn and seat.drawn_cards and any(
                key == "draw_limit:each" or (key == "draw_limit:opponents" and owner is not seat) for owner, _, key in self._static_rules()):
            return False  # Narset, Parter of Veils: no second card this turn (and so nothing to replace with dredge)
        if self._dredge(seat):
            return True
        if not seat.library:
            if any(replacement_effects(p.card).win_on_empty_draw for p in seat.battlefield if not self.loses_abilities(p)):
                seat.wins_game = True  # Laboratory Maniac
                self.broadcast({"event": "wins_game", "seat": seat.index})
            else:
                seat.drew_from_empty = True
            return False
        card = seat.library.pop(0)
        seat.hand.append(card)
        if seat.drawn_turn != self.turn:
            seat.drawn_turn, seat.drawn_cards = self.turn, []
        seat.drawn_cards.append(card)
        if len(seat.drawn_cards) == 1 and miracle_cost(card) is not None:  # Miracle (CR 702.94): the first card drawn this turn
            self._miracle(seat, card)
        if announce:
            seat.player.notify({"event": "draw", "card": card.name})
            self.broadcast({"event": "drew", "seat": seat.index, "hand_size": len(seat.hand)}, skip=seat)
            if seat.draw_turn != self.turn:
                seat.draw_turn, seat.draw_count = self.turn, 0
            seat.draw_count += 1
            self.happened("drew", seat, *(["extra"] if not self._draw_step_draw else []),
                          *(["second"] if seat.draw_count == 2 else []), *(["third"] if seat.draw_count == 3 else []))
            if seat.draw_count == 3:
                self._graveyard_returns(seat, "third_draw")  # Sneaky Snacker
        return True

    def _miracle(self, seat: Seat, card: Card) -> None:
        """Miracle (CR 702.94): the first card drawn this turn may be revealed, and its owner may cast it for its miracle cost. As for
        madness, the choice is made at once, not from a trigger; a card that can't be paid for (or has no legal target) stays in hand."""
        way = AlternativeCost(f"Miracle {miracle_cost(card)}", mana_cost=_checked(miracle_cost(card)))
        if self._payment(seat, card, alternative=way) is None or seat.player.choose(MIRACLE_PROMPT(card.name), YES_NO) != 0:
            return
        self.broadcast({"event": "revealed", "seat": seat.index, "card": card.name})
        self._cast(seat, card, seat.hand, madness=way)

    def _dredge(self, seat: Seat) -> bool:
        """Dredge: instead of drawing, the player may mill N cards and return a card with "Dredge N" from the graveyard to their
        hand (it takes a library of at least N cards). Whether a draw was replaced."""
        dredgers = [c for c in _unique(seat.graveyard) if (n := dredge_of(c)) is not None and n <= len(seat.library)]
        if not dredgers:
            return False
        pick = seat.player.choose(DREDGE_PROMPT, ["Draw a card"] + [f"Dredge {dredge_of(c)}: {c.name}" for c in dredgers])
        if pick == 0:
            return False
        card = dredgers[pick - 1]
        self.mill(seat, _checked(dredge_of(card)))
        seat.graveyard.remove(card)
        seat.hand.append(card)
        self.broadcast({"event": "dredged", "seat": seat.index, "card": card.name})
        return True

    def sylvan_library(self, seat: Seat, life: int) -> None:
        """Sylvan Library: the player may draw two more cards; if they do they choose two cards of those drawn this turn (the
        draw step's own card too), and for each either pays life or puts it back on top of the library."""
        if seat.player.choose(SYLVAN_PROMPT, ["Yes", "No"]) != 0:
            return
        self.draw(seat, 2)
        remaining = list(seat.hand)
        pool = []
        for card in seat.drawn_cards:  # those still in hand (equal cards are interchangeable)
            if card in remaining:
                remaining.remove(card)
                pool.append(card)
        chosen = []
        for _ in range(min(2, len(pool))):
            pick = pool.pop(seat.player.choose(SYLVAN_CHOOSE_PROMPT, [c.name for c in pool]))
            chosen.append(pick)
        for card in chosen:
            options = ["Put it on top of your library"] + ([f"Pay {life} life"] if seat.life > life else [])
            if seat.player.choose(SYLVAN_PAY_PROMPT(card.name), options) == 0:
                seat.hand.remove(card)
                seat.library.insert(0, card)
            else:
                self.change_life(seat, -life)

    def change_life(self, seat: Seat, amount: int) -> None:
        if seat.life_locked:  # Teferi's Protection: no life is gained or lost
            return
        if amount > 0 and (seat.no_life_gain or self.has_rule("no_life_gain")):  # Screaming Nemesis; Sunspine Lynx: "Players can't gain life."
            return
        if amount > 0:  # Pest Rescuer: "you gain that much life plus 1 instead"; then The Wind Crystal: "twice that much"
            amount += sum(replacement_effects(p.card).life_gain_plus for p in seat.battlefield)
            amount *= self._factor(seat, "life_gain_factor")
            if seat.life <= 5:  # Phial of Galadriel: "while you have 5 or less life", looked at before the life is gained
                amount *= self._factor(seat, "life_gain_factor_low")
        if amount < 0:  # Bloodletter of Aclazotz: "twice that much life" during its controller's turn
            active = self.seats[self.active]
            if active is not seat and 0 < active.speed < 4 and active.speed_turn != self.turn:  # CR 702.179: an opponent loses life on your turn
                active.speed, active.speed_turn = active.speed + 1, self.turn
            if active is not seat:
                for p in active.battlefield:
                    if not self.loses_abilities(p):
                        amount *= replacement_effects(p.card).opponent_loss_factor
        seat.life += amount
        self.broadcast({"event": "life", "seat": seat.index, "change": amount, "life": seat.life})
        if amount == -1:  # Ob Nixilis, Captive Kingpin: "Whenever one or more opponents each lose exactly 1 life"
            self._opponent_lost_one(seat)
        if amount:  # "Whenever you gain life" / "Whenever you lose life": once per event, not per point
            first_loss = amount < 0 and seat.life_lost_turn != self.turn
            first_gain = amount > 0 and seat.life_gained_turn != self.turn
            if amount < 0:
                if seat.life_lost_turn != self.turn:
                    seat.life_lost_amount = 0
                seat.life_lost_amount -= amount
                seat.life_lost_turn = self.turn
            else:
                if seat.life_gained_turn != self.turn:
                    seat.life_gained_amount = 0
                seat.life_gained_amount += amount
                seat.life_gained_turn = self.turn
            self.happened("life_gained" if amount > 0 else "life_lost", seat, *(["first"] if first_loss or first_gain else []),
                          x=abs(amount))  # x: "that much life"

    def damage(self, target: Seat | Permanent, amount: int, source: Permanent | None = None,
               combat: bool = False) -> None:
        if isinstance(target, Permanent) and not self.on_battlefield(target):
            return  # Jeskai Revelation returned it to its owner's hand before dealing the damage: nothing is dealt
        colors = source_qualities(source.card) if source is not None else self.resolving_colors
        if isinstance(target, Permanent) and self.protected_from(target, colors):
            self.broadcast({"event": "damage_prevented", "card": target.card.name, "amount": amount})
            return
        if isinstance(target, Seat) and target.protected:  # protection from everything
            self.broadcast({"event": "damage_prevented", "seat": target.index, "amount": amount})
            return
        if isinstance(target, Seat) and (shield := self._source_shield(target, source)) is not None and amount > 0 \
                and not self._unpreventable(source, combat):
            self.source_shields.remove(shield)  # CR 615.7: it prevents the next damage from that source, once
            self.broadcast({"event": "damage_prevented", "seat": target.index, "amount": amount})
            return
        amount, prevented = self._damage_replaced(target, amount, source, combat)
        if prevented:
            self.broadcast({"event": "damage_prevented", "amount": prevented,
                            **({"card": target.card.name} if isinstance(target, Permanent) else {"seat": target.index})})
            if amount <= 0:
                return
        controller = self.controller_of(source) if source else None
        infect = source is not None and self.has_keyword(source, "infect")  # to a player: poison counters; to a creature: wither
        wither = infect or (source is not None and self.has_keyword(source, "wither"))
        if not wither and not combat and isinstance(target, Permanent) and "Creature" in target.card.type_line:
            dealer = controller or (self.resolving_item.controller if self.resolving_item is not None else None)
            wither = dealer is not None and self.controller_of(target) is not dealer and any(
                key == "noncombat_wither" and owner is dealer for owner, _, key in self._static_rules())  # Soul-Scar Mage
        if isinstance(target, Seat) and combat and target.combat_shield_turn == self.turn:  # Inkshield
            self.broadcast({"event": "damage_prevented", "seat": target.index, "amount": amount})
            if target.combat_shield_token is not None and amount > 0:
                self.create_tokens(target, target.combat_shield_token, amount)
            return
        if isinstance(target, Seat):
            if amount > 0 and not combat:
                target.noncombat_damage_turn = self.turn
            if amount > 0 and combat:
                target.combat_damage_turn = self.turn
            if amount > 0:
                target.damage_taken = (target.damage_taken if target.damage_taken_turn == self.turn else 0) + amount
                target.damage_taken_turn = self.turn
            if infect:
                self.give_poison(target, amount, by=controller)
            else:
                self.change_life(target, -amount)
            if amount > 0 and source is not None:  # Curiosity: "Whenever enchanted creature deals damage to an opponent"
                for holder in self.live_seats():
                    for attachment in list(holder.battlefield) if holder is not target else ():
                        if attachment.attached_to is source:
                            self.trigger("host_damage_opponent", attachment, holder, source, player=target)
                            if combat:
                                self.trigger("host_combat_damage_opponent", attachment, holder, source, player=target)
            if amount > 0 and source is not None and source.paired is not None and controller is not None and controller is not target:  # Tandem Lookout
                for lookout in (source, source.paired):
                    self.trigger("paired_damage_opponent", lookout, controller, source, player=target)
            dealer = controller or (self.resolving_item.controller if self.resolving_item is not None else None)  # a spell's damage has no permanent
            if amount > 0 and not combat:
                self._opponent_dealt_noncombat_damage(target)
            if amount > 0 and not combat and dealer is not None and dealer is not target:  # Niv-Mizzet, Visionary
                for permanent in list(dealer.battlefield):
                    self.trigger("ally_noncombat_damage", permanent, dealer, subject=source, x=amount)
            if combat and amount > 0 and source is not None and not self.loses_abilities(source) \
                    and (toxic := toxic_of(source.card) + sum(int(k[6:]) for m in self.modifiers(source) for k in m.keywords
                                                              if re.fullmatch(r"toxic \d+", k))):  # Skrelv: a toxic granted
                self.give_poison(target, toxic, by=controller)  # Toxic N: that many poison counters in addition to the damage
            if combat and controller and source is not None:  # (a controller means there is a source)
                self.happened("combat_damaged", target, subject=source)  # "Whenever a creature deals combat damage to one of your opponents"
                self.trigger("combat_damage_to_player", source, controller, player=target, x=amount)
                self.trigger("combat_damage_to_player_or_walker", source, controller, player=target, x=amount)
                if target is self.monarch and controller is not target:  # CR 725.2
                    self.become_monarch(controller)
                if target is self.initiative and controller is not target:  # CR 726.2
                    self.take_initiative(controller)
                for holder in self.live_seats():  # "Whenever equipped (enchanted) creature deals combat damage to a player"
                    for attachment in list(holder.battlefield):
                        if attachment.attached_to is source:
                            self.trigger("host_combat_damage", attachment, holder, source, player=target, x=amount)
                if controller.surge is not None and controller.surge[0] == self.turn:  # Surge to Victory
                    self._queue(TriggeredAbility("ally_combat_damage", (CastExiledCopy(controller.surge[1]),), True,
                                                 "Surge to Victory"), source, controller)
                for watched, watcher, effect in list(self.combat.damage_watches):  # "Whenever that creature deals ... this combat"
                    if watched is source and self.on_battlefield(watcher):
                        self._queue(TriggeredAbility("ally_combat_damage", (effect.then,), False, effect.text), watcher,
                                    self.controller(watcher))
                self._observe("combat_damage_dealt", source.card, controller, subject=source, player=target, x=amount)  # "Whenever a Ninja you control deals ...", x: "create that many"
                enchanted = self._qualifies("enchanted", source)
                modified = self._is_modified(source, controller)
                for permanent in list(controller.battlefield):  # "Whenever a creature (token) you control deals ..."
                    self.trigger("ally_combat_damage", permanent, controller, subject=source, x=amount,  # x: "draw that many cards"
                                 player=target)  # Grenzo, Havoc Raiser: "that player"
                    if permanent is source or enchanted:  # Calix: "Whenever Calix or an enchanted creature you control deals ..."
                        self.trigger("self_or_enchanted_combat_damage", permanent, controller, subject=source)
                    if _is_token(source.card):
                        self.trigger("token_combat_damage", permanent, controller, subject=source, x=amount)
                    if modified:  # Kodama of the West Tree: "Whenever a modified creature you control deals ..."
                        self.trigger("modified_combat_damage", permanent, controller, subject=source, x=amount)
            if combat and controller and source is not None and source.card.name in controller.commander_names and self.format.commander_damage is not None:
                key = (controller.index, source.card.name)
                target.commander_damage[key] = target.commander_damage.get(key, 0) + amount
                self.broadcast({"event": "commander_damage", "seat": target.index, "from_seat": controller.index,
                                "commander": source.card.name, "total": target.commander_damage[key]})
        else:
            if "Creature" in target.card.type_line:
                if amount > 0 and self.resolving_item is not None:
                    self.resolving_damaged.append(target)
                if wither and amount > 0:
                    self.put_counters(target, MINUS, amount)  # CR 702.80, 702.90: -1/-1 counters, not marked damage
                else:
                    if amount > 0 and heals_before_damage(target.card) and not self.loses_abilities(target):
                        target.damage, target.deathtouched = 0, False  # Wolverine: the damage already dealt to him is healed
                    target.damage += amount
                if source and self.has_keyword(source, "deathtouch"):
                    target.deathtouched = True
            if target.loyalty is not None:
                target.loyalty -= amount
            if combat and amount > 0 and controller is not None and source is not None and "Planeswalker" in target.card.type_line:
                self.trigger("combat_damage_to_player_or_walker", source, controller, player=self.controller_of(target), x=amount)
            self.broadcast({"event": "damage", "card": target.card.name, "amount": amount,
                            "source": source.card.name if source else None})
            if amount > 0 and "Creature" in target.card.type_line:  # Enrage (CR 120.2): any damage dealt to it, however much
                self.trigger("damaged", target, _checked(self.controller_of(target)), subject=source, x=amount)  # x: "that much damage"
                if "Dinosaur" in subtypes_of(target.card):  # Wrathful Raptors
                    owner = _checked(self.controller_of(target))
                    for watcher in list(owner.battlefield):
                        self.trigger("dinosaur_damaged", watcher, owner, subject=target, x=amount)
        if source is not None and amount > 0:  # "Whenever that creature deals combat damage to a player this turn, ..."
            victim = "player" if isinstance(target, Seat) else "creature" if "Creature" in target.card.type_line else "planeswalker"
            self._remembered(source, {"damage"} | ({f"combat_{victim}"} if combat else set()), amount, target if isinstance(target, Seat) else None)
        if controller and source is not None and self.has_keyword(source, "lifelink"):
            self.change_life(controller, amount)
        if source is not None and amount > 0:  # Spirit Link: "Whenever enchanted creature deals damage, you gain that much life."
            if (dealer := self.controller_of(source)) is not None:  # Exalted Angel: "Whenever this creature deals damage, ..."
                self.trigger("deals_damage", source, dealer, x=amount)
            for holder in self.live_seats():
                for attachment in [p for p in holder.battlefield if p.attached_to is source]:
                    self.trigger("host_damage", attachment, holder, source, x=amount)

    def _damage_modifiers(self, target: Seat | Permanent, source: Permanent | None, combat: bool) -> list[tuple[Permanent, DamageModifier]]:
        """The replacement effects that double, triple or add to this damage (CR 614.1): "If a source you control would deal damage to
        a permanent or player, it deals double that damage instead.", each with the permanent that has it."""
        dealer = self.controller_of(source) if source is not None else (self.resolving_item.controller if self.resolving_item else None)
        victim_seat = target if isinstance(target, Seat) else self.controller_of(target)
        found = []
        for seat in self.live_seats():
            for permanent in seat.battlefield:
                if self.loses_abilities(permanent):
                    continue
                for mod in damage_modifiers(permanent.card):
                    if (mod.kind == "combat" and not combat) or (mod.kind == "noncombat" and combat):
                        continue
                    if mod.source == "you" and dealer is not seat:
                        continue
                    if mod.source == "creature" and (source is None or dealer is not seat or "Creature" not in source.card.type_line):
                        continue
                    if mod.source == "self" and source is not permanent:
                        continue
                    if mod.victim in ("opponent", "opponent_player") and (victim_seat is None or victim_seat is seat):
                        continue
                    if mod.victim in ("opponent_player", "player") and not isinstance(target, Seat):
                        continue
                    if (mod.groups or mod.another or mod.spell) and not self._source_fits(mod, permanent, source):
                        continue
                    found.append((permanent, mod))
        return found

    def _source_fits(self, mod: DamageModifier, owner: Permanent, source: Permanent | None) -> bool:
        """Whether the thing dealing the damage is what the modifier names: a permanent, or the spell that is resolving (a damage
        spell's source is the spell). `owner` is the permanent with the modifier, for "another"."""
        if source is None and (self.resolving_item is None or self.resolving_item.ability):
            return False
        card = source.card if source is not None else _checked(self.resolving_item).card
        if (mod.spell and source is not None) or (mod.another and source is owner):
            return False
        qualities = source_qualities(card)
        subtypes = subtypes_of(card)
        return all(any(_COLOR_LETTERS.get(word, word.lower()) in qualities or word in subtypes for word in group) for group in mod.groups)

    def _damage_replaced(self, target: Seat | Permanent, amount: int, source: Permanent | None, combat: bool) -> tuple[int, int]:
        """(the damage that is dealt, the damage prevented) once the replacement and prevention effects that apply to `amount` damage
        have been applied. They are all replacement effects, so the player being dealt the damage (or the controller of the permanent)
        chooses the order (CR 616.1): doubling before a shield of 2 against 3 damage is 4, a shield before the doubling is 2. The player is
        asked only when the order changes the result; the least damage is listed first."""
        if amount <= 0:
            return amount, 0
        mods = self._damage_modifiers(target, source, combat)
        if not mods:
            after = self._damage_after_prevention(target, amount, source, combat)
            after -= self._partial_prevention(target, source, after, combat)  # Gisela, Guardian Seraph
            return after, amount - after
        capacity = self._prevention_capacity(target, source, combat)
        steps: list[tuple[str, int, int]] = [(p.card.name, m.factor, m.plus) for p, m in mods]  # (name, factor, plus)
        if capacity:
            steps.append(("prevention", 0, 0))
        if self._partial_prevention(target, source, amount, combat):  # Gisela's half: the affected player orders it with the doubling
            steps.append(("partial", 0, 0))
        outcomes: dict[int, tuple[list[str], int]] = {}  # damage dealt -> (the order, the damage prevented)
        for order in itertools.permutations(steps):
            dealt, stopped = amount, 0
            for name, factor, plus in order:
                if name == "prevention":
                    used = min(dealt, capacity)
                    dealt, stopped = dealt - used, stopped + used
                elif name == "partial":
                    cut = self._partial_prevention(target, source, dealt, combat)
                    dealt, stopped = dealt - cut, stopped + cut
                elif dealt > 0:  # nothing is left to replace once it is all prevented
                    dealt = dealt * factor + plus
            if dealt not in outcomes or stopped < outcomes[dealt][1]:  # the same damage: the order that keeps more of the shield
                outcomes[dealt] = ([name for name, _, _ in order], stopped)
        ordered = sorted(outcomes)
        pick = 0
        if len(ordered) > 1:
            who = target if isinstance(target, Seat) else self.controller_of(target)
            label = f"player {target.index}" if isinstance(target, Seat) else self.label(target)
            options = [f"{n} damage ({' then '.join(outcomes[n][0])})" for n in ordered]
            pick = (who or self.seats[0]).player.choose(DAMAGE_ORDER_PROMPT(label), options)
        dealt = ordered[pick]
        self._use_shields(target, outcomes[dealt][1])
        return dealt, outcomes[dealt][1]

    def change_energy(self, seat: Seat, amount: int) -> None:
        """`seat` gets (or pays) energy counters, {E} (CR 122.1, 107.14)."""
        seat.player_counters["energy"] = seat.player_counters.get("energy", 0) + amount
        self.broadcast({"event": "energy", "seat": seat.index, "change": amount, "total": seat.player_counters["energy"]})

    def _counters_among(self, seat: Seat, source: Permanent | None) -> list[tuple[Permanent, str, int]]:
        """The counters on `seat`'s other artifacts, creatures and planeswalkers, as (permanent, kind, how many); loyalty counts."""
        held = []
        for permanent in seat.battlefield:
            if permanent is source or not any(t in permanent.card.type_line for t in ("Artifact", "Creature", "Planeswalker")):
                continue
            held += [(permanent, kind, n) for kind, n in permanent.counters.items() if n > 0]
            if permanent.loyalty and "Planeswalker" in permanent.card.type_line:
                held.append((permanent, "loyalty", permanent.loyalty))
        return held

    def choose_color(self, seat: Seat, name: str) -> str:
        """ "Choose a color.": the color letter `seat` chooses, for the card named `name`."""
        names = {"White": "W", "Blue": "U", "Black": "B", "Red": "R", "Green": "G"}
        return names[list(names)[seat.player.choose(CHOOSE_COLOR_PROMPT(name), list(names))]]

    def give_poison(self, seat: Seat, count: int, by: Seat | None = None) -> None:
        count = self._counters_put_by(by, count)
        if count > 0:
            seat.player_counters["poison"] = seat.player_counters.get("poison", 0) + count
            self.broadcast({"event": "poison", "seat": seat.index, "added": count, "total": seat.player_counters["poison"]})

    def shield(self, what: Seat | Permanent, amount: int) -> None:
        """Prevent the next `amount` damage that would be dealt to `what` this turn."""
        self.shields.append([what, amount, self.turn])

    def _prevention_capacity(self, target: Seat | Permanent, source: Permanent | None, combat: bool) -> int:
        """How much of this damage can be prevented: none if it can't be prevented, everything for a Fog this turn or a static "prevent
        all damage that would be dealt to this creature", else what the shields made this turn still hold."""
        everyone = [p for s in self.live_seats() for p in s.battlefield if not self.loses_abilities(p)]
        if self._unpreventable(source, combat):
            return 0
        if combat and self.fog_turn == self.turn:
            return EVERYTHING
        if self.creature_fog_turn == self.turn and source is not None and "Creature" in source.card.type_line:  # Ethereal Haze
            return EVERYTHING
        for turn, who, kind, subject, combat_only in self.prevention_rules:
            if turn == self.turn and (combat or not combat_only) and self._prevention_rule_applies(kind, self.seats[who], subject, target, source):
                return EVERYTHING
        for p in everyone:  # statics about another permanent: Fog Bank, Muzzle, Ghostly Possession, Dolmen Gate (CR 615)
            rules = damage_prevention(p.card)
            host = p.attached_to
            if combat and "self:to_and_by:combat" in rules and (target is p or source is p):
                return EVERYTHING
            if host is not None and source is host and "attached:by" in rules:
                return EVERYTHING
            if combat and host is not None and (target is host or source is host) and "attached:to_and_by:combat" in rules:
                return EVERYTHING
            if not combat and rules & {"noncombat:you_and_others", "noncombat:you_and_creatures", "noncombat:other_creatures"}:
                owner = self.controller_of(p)
                if isinstance(target, Seat):
                    if target is owner and rules & {"noncombat:you_and_others", "noncombat:you_and_creatures"}:
                        return EVERYTHING
                elif self.controller_of(target) is owner and (
                        ("noncombat:you_and_others" in rules and target is not p)
                        or ("Creature" in target.card.type_line and ("noncombat:you_and_creatures" in rules
                                                                     or ("noncombat:other_creatures" in rules and target is not p)))):
                    return EVERYTHING
            if combat and "attacking_yours:combat" in rules and isinstance(target, Permanent) \
                    and self.controller_of(target) is self.controller_of(p) and any(a.attacker is target for a in self.combat.attacks):
                return EVERYTHING
        if isinstance(target, Permanent):
            rules = damage_prevention(target.card) if not self.loses_abilities(target) else frozenset()
            if "self:all" in rules or ("self:combat" in rules and combat) \
                    or ("self:creatures" in rules and source is not None and "Creature" in source.card.type_line):
                return EVERYTHING
        elif any("you:all" in damage_prevention(p.card) for p in target.battlefield if not self.loses_abilities(p)):
            return EVERYTHING
        return sum(entry[1] for entry in self.shields if entry[0] is target and entry[2] == self.turn and entry[1] > 0)

    def _unpreventable(self, source: Permanent | None, combat: bool) -> bool:
        """Whether this damage can't be prevented: "Damage can't be prevented." on any permanent, "this turn" (Impractical Joke), a source's
        own "can't be prevented", or Frenzied Baloth's "Combat damage can't be prevented." for combat damage."""
        everyone = [p for s in self.live_seats() for p in s.battlefield if not self.loses_abilities(p)]
        return (any("unpreventable" in damage_prevention(p.card) for p in everyone)
                or (source is not None and "unpreventable:self" in damage_prevention(source.card))
                or self.no_prevention_turn == self.turn
                or (combat and any("unpreventable:combat" in damage_prevention(p.card) for p in everyone)))

    def _partial_prevention(self, target: Seat | Permanent, source: Permanent | None, amount: int, combat: bool) -> int:
        """How much of `amount` the statics that prevent part of it take away: Gisela's half, rounded up, of damage to you or your
        permanents; Guardian Seraph's 1 of a damage an opponent's source deals to you; Temple Altisaur's all but 1 to another Dinosaur."""
        if amount <= 0 or self._unpreventable(source, combat):
            return 0
        dealer = self.controller_of(source) if source is not None else (self.resolving_item.controller if self.resolving_item else None)
        left = amount
        for p in [p for s in self.live_seats() for p in s.battlefield if not self.loses_abilities(p)]:
            rules = damage_prevention(p.card)
            if not rules & {"half:you_and_yours", "opp_to_you:1", "all_but_1:other:Dinosaur"}:
                continue
            owner = self.controller_of(p)
            yours = target is owner or (isinstance(target, Permanent) and self.controller_of(target) is owner)
            if "half:you_and_yours" in rules and yours:
                left -= (left + 1) // 2
            if "opp_to_you:1" in rules and target is owner and dealer is not None and dealer is not owner:
                left -= min(1, left)
            if "all_but_1:other:Dinosaur" in rules and isinstance(target, Permanent) and target is not p and yours \
                    and "Dinosaur" in self.subtypes(target):
                left = min(left, 1)
        return amount - left

    def shield_from_source(self, seat: Seat, quality: str, circle: Permanent | None) -> None:
        """Circle of Protection: `seat` chooses a source of `quality` (a color letter, "artifact", or "chosen": the color the Circle chose),
        a permanent or a spell on the stack; the next time it would deal damage to `seat` this turn, that damage is prevented."""
        if quality == "chosen":
            quality = circle.chosen_color if circle is not None and circle.chosen_color else ""
        if not quality:
            return
        options: list[tuple[str, Any]] = [(self.label(p), p) for s in self.live_seats() for p in s.battlefield
                                          if quality in source_qualities(p.card)]
        options += [(f"Spell: {i.card.name} (seat {i.controller.index})", i.card) for i in self.stack
                    if not i.ability and quality in source_qualities(i.card)]
        if not options:
            return
        pick = seat.player.choose(CHOOSE_SOURCE_PROMPT(circle.card.name if circle is not None else ""), [label for label, _ in options])
        self.source_shields = [e for e in self.source_shields if e[0] == self.turn] + [(self.turn, seat.index, options[pick][1])]

    def _source_shield(self, target: Seat | Permanent, source: Permanent | None) -> tuple | None:
        """A Circle of Protection's shield for this damage to `target`: the chosen source is the permanent dealing it, or the spell
        resolving that deals it."""
        if not isinstance(target, Seat):
            return None
        spell = self.resolving_item.card if source is None and self.resolving_item is not None and not self.resolving_item.ability else None
        return next((e for e in self.source_shields if e[0] == self.turn and e[1] == target.index
                     and ((source is not None and e[2] is source) or (spell is not None and e[2] is spell))), None)

    def prevent_this_turn(self, seat: Seat, kind: str, subject: Permanent | None = None, combat: bool = False) -> None:
        """Add a "prevent all ... damage ... this turn" of `seat`'s (see _prevention_rule_applies); those of earlier turns are dropped."""
        self.prevention_rules = [r for r in self.prevention_rules if r[0] == self.turn] + [(self.turn, seat.index, kind, subject, combat)]

    def _prevention_rule_applies(self, kind: str, seat: Seat, subject: Permanent | None, target: Seat | Permanent,
                                 source: Permanent | None) -> bool:
        """Whether a "prevent all damage that would be dealt ... this turn" of `seat`'s covers this damage."""
        if kind == "to_you":  # Riot Control
            return target is seat
        if kind == "to_players":  # Commencement of Festivities
            return isinstance(target, Seat)
        if kind == "to_your_creatures":  # Divine Light
            return isinstance(target, Permanent) and "Creature" in target.card.type_line and self.controller_of(target) is seat
        if kind == "by_opponents_creatures":  # Obscuring Haze
            return source is not None and "Creature" in source.card.type_line and self.controller_of(source) not in (seat, None)
        if kind == "to_and_by":  # Maze of Ith
            return subject is not None and (target is subject or source is subject)
        if kind == "by":  # Restrain, Kor Haven
            return subject is not None and source is subject
        raise ValueError(f"unknown prevention {kind}")

    def _use_shields(self, target: Seat | Permanent, used: int) -> None:
        """Use up `used` points of the shields on `target`, in the order they were made."""
        for entry in self.shields:
            if used > 0 and entry[0] is target and entry[2] == self.turn and entry[1] > 0:
                taken = min(used, entry[1])
                entry[1] -= taken
                used -= taken

    def _damage_after_prevention(self, target: Seat | Permanent, amount: int, source: Permanent | None, combat: bool) -> int:
        """How much of `amount` damage is still dealt after prevention."""
        if amount <= 0:
            return amount
        used = min(amount, self._prevention_capacity(target, source, combat))
        self._use_shields(target, used)
        return amount - used

    def prevent_combat_damage(self, seat: Seat, token: Card | None) -> None:
        """Inkshield: no combat damage is dealt to `seat` this turn; `token` is created for each point prevented."""
        seat.combat_shield_turn, seat.combat_shield_token = self.turn, token
        self.broadcast({"event": "combat_shield", "seat": seat.index})

    def destroy(self, permanent: Permanent, no_regen: bool = False) -> None:
        if self.has_keyword(permanent, "indestructible"):
            return
        if self._saved_from_destruction(permanent, no_regen):
            return
        self._leave_battlefield(permanent, "destroyed")

    def _saved_from_destruction(self, permanent: Permanent, no_regen: bool = False) -> bool:
        """Whether a regeneration shield or an Aura with umbra armor stands in for `permanent` being destroyed (the shield
        unless it "can't be regenerated")."""
        return (not no_regen and self._regenerated(permanent)) or self._umbra_armor(permanent)

    def _umbra_armor(self, permanent: Permanent) -> bool:
        """Umbra armor: instead of being destroyed the permanent loses all damage, and the Aura is destroyed."""
        aura = next((a for other in self.seats for a in other.battlefield
                     if a.attached_to is permanent and "umbra_armor" in rules_statics(a.card)), None)
        if aura is None:
            return False
        permanent.damage = 0
        permanent.deathtouched = False
        self._leave_battlefield(aura, "destroyed")
        self.broadcast({"event": "umbra_armor", "card": permanent.card.name, "aura": aura.card.name})
        return True

    def regenerate(self, permanent: Permanent) -> None:
        """Give `permanent` a regeneration shield until end of turn."""
        permanent.regeneration += 1
        self.broadcast({"event": "regeneration_shield", "card": permanent.card.name})

    def _regenerated(self, permanent: Permanent) -> bool:
        """Use up a regeneration shield, if it has one, instead of letting `permanent` be destroyed: it taps,
        loses all damage and is removed from combat (CR 701.19a)."""
        if permanent.regeneration <= 0:
            return False
        permanent.regeneration -= 1
        self.tap(permanent)
        permanent.damage = 0
        permanent.deathtouched = False
        self.combat.attacks = [a for a in self.combat.attacks if a.attacker is not permanent]
        for attack in self.combat.attacks:
            attack.blockers = [b for b in attack.blockers if b is not permanent]
        self.broadcast({"event": "regenerated", "card": permanent.card.name})
        return True

    def mass_targets(self, kind: str, caster: Seat, restriction: MassFilter | None = None) -> list[Permanent]:
        """Every permanent an "all"/"each" effect of `kind` affects, e.g. "creature",
        "artifact or enchantment", "creature you don't control", narrowed by a restriction such as
        "with flying". Nothing is targeted."""
        wanted = parse_filter(kind)  # ... "nonland permanent with mana value 2 or less"
        found: list[Permanent] = []
        for seat in self.live_seats():
            if (wanted.controller == "opponent" and seat is caster) or (wanted.controller == "you" and seat is not caster):
                continue
            found += [p for p in seat.battlefield
                      if wanted.matches(p.card) and self._in_state(p, wanted.state) and self._passes(p, restriction)]
        return found

    def _passes(self, permanent: Permanent, restriction: MassFilter | None) -> bool:
        if restriction is None:
            return True
        if restriction.keyword and self.has_keyword(permanent, restriction.keyword) != restriction.keyword_wanted:
            return False
        if restriction.stat:
            if restriction.stat == "mana_value":
                value = permanent.card.cmc
            else:
                value = self.power(permanent) if restriction.stat == "power" else self.toughness(permanent)
                if value is None or "Creature" not in permanent.card.type_line:
                    return False
            at_most = None if restriction.at_most is None else self.amount(restriction.at_most)
            if (restriction.at_least is not None and value < restriction.at_least) or \
                    (at_most is not None and value > at_most):
                return False
        if restriction.color and (restriction.color in permanent.card.colors) == restriction.other_color:
            return False
        card = permanent.card
        if ((restriction.token is not None and _is_token(card) != restriction.token)
                or (restriction.legendary is not None and ("Legendary" in card.type_line) != restriction.legendary)
                or (restriction.basic is not None and ("Basic" in card.type_line) != restriction.basic)
                or (restriction.tapped is not None and permanent.tapped != restriction.tapped)
                or (restriction.attacking is not None
                    and any(a.attacker is permanent for a in self.combat.attacks) != restriction.attacking)
                or (restriction.has_type and restriction.has_type not in card.type_line)):
            return False
        if restriction.enchanted is not None and restriction.enchanted != any(
                a.attached_to is permanent and "Aura" in a.card.type_line for seat in self.seats for a in seat.battlefield):
            return False
        if restriction.colors_are:
            count = len(card.colors)
            if not {"one or more colors": count >= 1, "colorless": count == 0, "multicolored": count >= 2,
                    "monocolored": count == 1}[restriction.colors_are]:
                return False
        has = permanent.counters.get(restriction.counter, 0) > 0 if restriction.counter else any(n > 0 for n in permanent.counters.values())
        if restriction.counters is not None and has != restriction.counters:
            return False
        if restriction.entered_this_turn and permanent.entered_turn != self.turn:
            return False
        if restriction.exclude is not None and self._spared(permanent, restriction.exclude):
            return False
        return True

    def _in_state(self, permanent: Permanent, state: str) -> bool:
        """Whether a permanent is "attacking", "attacking or blocking", "tapped" or "untapped" (any permanent, if no state is asked for)."""
        if state == "attacking":
            return any(a.attacker is permanent for a in self.combat.attacks)
        if state == "attacking or blocking":  # Eiganjo
            return any(a.attacker is permanent or permanent in a.blockers for a in self.combat.attacks)
        if state == "entered this turn":  # Octomancer
            return permanent.entered_turn == self.turn
        if state == "suspected":  # Deadly Complication: "target suspected creature you control"
            return permanent.suspected
        return {"tapped": permanent.tapped, "untapped": not permanent.tapped}.get(state, True)

    def _spared(self, permanent: Permanent, spared: MassFilter) -> bool:
        """Whether an "except for ..." filter describes this permanent (so it is left alone)."""
        return self._passes(permanent, spared)

    def destroy_all(self, permanents: list[Permanent], no_regen: bool = False, gives: GiveBack | None = None,
                    caster: Seat | None = None) -> list[Permanent]:
        """Destroy them all at once; indestructible ones survive, and so do ones with a regeneration shield
        unless they "can't be regenerated". `gives`: tokens for what was destroyed (see _give_back). Returns what was destroyed."""
        doomed = [p for p in permanents if not self.has_keyword(p, "indestructible")
                  and not self._saved_from_destruction(p, no_regen)]
        self._leave_together([(p, "destroyed") for p in doomed])
        self._give_back(doomed, gives, caster)
        return [p for p in doomed if not self.on_battlefield(p)]

    def exile_all(self, permanents: list[Permanent], gives: GiveBack | None = None, caster: Seat | None = None) -> None:
        self._leave_together([(p, "exiled") for p in permanents], destination="exile")
        self._give_back(permanents, gives, caster)

    def _give_back(self, gone: list[Permanent], gives: GiveBack | None, caster: Seat | None) -> None:
        """"For each creature destroyed this way, its controller creates a token": for each one that left. Ceaseless
        Conflict pays only `caster`, for their own nontoken creatures; Oversimplify gives every player one token with a
        +1/+1 counter per point of power (as it last was) of the creatures they lost."""
        if gives is None:
            return
        left = [p for p in gone if p.last_controller is not None and not self.on_battlefield(p)
                and not (gives.nontoken and _is_token(p.card))]
        if gives.who == "each player":
            for seat in self.turn_order_from_active():
                power = sum(p.last_power for p in left if p.last_controller is seat) if gives.power_counters else 0
                self.create_tokens(seat, gives.token, self.amount(gives.count), (power, "+1/+1") if power else None)
            return
        for permanent in left:
            if gives.who == "you" and permanent.last_controller is not caster:
                continue
            self.create_tokens(_checked(caster) if gives.who == "you" else _checked(permanent.last_controller), gives.token, self.amount(gives.count))

    def return_to_hand(self, permanent: Permanent) -> None:
        """Bounce: a permanent goes to its owner's hand (a token just stops existing)."""
        self._leave_together([(permanent, "returned")], destination="hand")

    def return_all_to_hand(self, permanents: list[Permanent]) -> None:
        self._leave_together([(p, "returned") for p in permanents], destination="hand")

    def return_from_graveyard(self, target: GraveyardTarget, controller: Seat, to: str, tapped: bool = False,
                              finality: bool = False, enchantment: bool = False, transformed: bool = False, counter: str = "",
                              zombie: bool = False) -> Permanent | None:
        """Move a card out of a graveyard to its owner's hand, or onto the battlefield under
        `controller`'s control (it stays its owner's card). The permanent it became, if it went onto the battlefield. `zombie`:
        Liliana, Death's Majesty's "That creature is a black Zombie in addition to its other colors and types."."""
        seat, card = target.seat, target.card
        if card not in seat.graveyard:
            return None
        if to not in ("hand", "library_top", "library_bottom") and self.caged(card):  # Grafdigger's Cage: it stays in the graveyard
            return None
        seat.graveyard.remove(card)
        self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": to})
        self._left_graveyard(seat, [card])
        if to == "hand":
            seat.hand.append(card)
            return None
        if to in ("library_top", "library_bottom"):
            seat.library.insert(0, card) if to == "library_top" else seat.library.append(card)
            return None
        if finality:
            permanent = self._finality_spirit(card, seat)
        elif transformed and card.flip is not None:  # a werewolf that died comes back on its other face
            permanent = self._transformed_permanent(card, seat, tapped)
        elif enchantment:  # the Enduring cycle: back as an enchantment that is no longer a creature
            permanent = Permanent(dataclasses.replace(card, power=None, toughness=None, type_line="Enchantment"),
                                  sick=True, owner=seat, real_card=card)
        elif zombie:  # CR 205.1b: the types and color are added; it is still the same card when it leaves (`real_card`)
            head, dash, tail = card.type_line.partition("\u2014")
            type_line = (card.type_line if "Zombie" in tail.split() else f"{head.strip()} \u2014 {tail.strip()} Zombie" if dash
                         else f"{card.type_line} \u2014 Zombie")
            became = dataclasses.replace(card, type_line=type_line,
                                         colors=card.colors if "B" in card.colors else (*card.colors, "B"))
            permanent = Permanent(became, sick=True, tapped=tapped, owner=seat, real_card=card)
        else:
            permanent = Permanent(card, sick=True, tapped=tapped, loyalty=_starting_loyalty(card), owner=seat,
                                  counters={counter: 1} if counter else {})
        self._enter(controller, permanent)
        return permanent

    def _finality_spirit(self, card: Card, owner: Seat) -> Permanent:
        """Excava, the Risen Past: the card returns with a finality counter, as a 1/1 Spirit creature with flying in addition to its
        other types. It is still the same card when it leaves (`real_card`)."""
        head, dash, tail = card.type_line.partition("\u2014")
        types = head.split()
        if "Creature" not in types:
            types.append("Creature")
        became = dataclasses.replace(card, power="1", toughness="1", type_line=" ".join(types) + f" {dash} {tail.strip()} Spirit".rstrip()
                                     if dash else " ".join(types) + " \u2014 Spirit",
                                     oracle_text=(card.oracle_text + "\nFlying").strip())
        return Permanent(became, sick=True, owner=owner, real_card=card, counters={"finality": 1})

    def return_all_from_graveyard(self, seat: Seat, kind: str, to: str, tapped: bool = False) -> None:
        """"Return all enchantment cards from your graveyard to the battlefield.": they all come back at once."""
        for card in [c for c in seat.graveyard if _card_matches(kind, c)]:
            self.return_from_graveyard(GraveyardTarget(card, seat), seat, to, tapped)

    def return_all_from_all_graveyards(self, controller: Seat, kind: str) -> None:
        """Rise of the Dark Realms: every graveyard's cards of `kind` onto the battlefield under `controller`'s control (they stay their
        owners' cards)."""
        for seat in self.live_seats():
            for card in [c for c in seat.graveyard if _card_matches(kind, c)]:
                self.return_from_graveyard(GraveyardTarget(card, seat), controller, "battlefield")

    def living_death(self) -> None:
        """Living Death: each player exiles all creature cards from their graveyard, then sacrifices all creatures they control, then puts
        the cards they exiled onto the battlefield (CR 608.2c: in that order, so the creatures sacrificed stay in the graveyard)."""
        exiled: list[tuple[Seat, list[Card]]] = []
        for seat in self.live_seats():
            cards = [c for c in seat.graveyard if "Creature" in c.type_line]
            seat.graveyard = [c for c in seat.graveyard if c not in cards]
            seat.exile.extend(cards)
            if cards:
                self._left_graveyard(seat, cards)
                self._exiled_from_library_or_graveyard(seat)
            exiled.append((seat, cards))
        for seat in self.live_seats():
            self.sacrifice(seat, "creature", None)
        for seat, cards in exiled:
            for card in cards:
                if any(c is card for c in seat.exile):
                    seat.exile = [c for c in seat.exile if c is not card]
                    self._enter(seat, Permanent(card, sick=True, loyalty=_starting_loyalty(card), owner=seat))

    def graveyard_target(self, card: Card, seat: Seat) -> "GraveyardTarget":
        return GraveyardTarget(card, seat)

    def _graveyard_of(self, card: Card) -> Seat | None:
        return next((s for s in self.seats if any(c is card for c in s.graveyard)), None)

    def return_dead_to_battlefield(self, dead: Permanent, controller: Seat, under_owner: bool, tapped: bool = False,
                                   enchantment: bool = False, transformed: bool = False, counter: str = "") -> None:
        """A creature that just died comes back from its owner's graveyard, under `controller`'s control unless
        `under_owner`."""
        holder = self._graveyard_of(dead.card)
        if holder is not None:
            self.return_from_graveyard(GraveyardTarget(dead.card, holder), holder if under_owner else controller,
                                       "battlefield", tapped, enchantment=enchantment, transformed=transformed, counter=counter)

    def _entering_loyalty(self, card: Card, item: StackItem) -> int | None:
        """The loyalty a planeswalker spell enters with: CR 702.150b (Compleated), two fewer counters for each Phyrexian mana symbol
        of its cost that was paid with life."""
        loyalty = _starting_loyalty(card)
        if loyalty is not None and item.phyrexian_life and has_keyword(card, "compleated"):
            return max(0, loyalty - 2 * item.phyrexian_life)
        return loyalty

    def get_emblem(self, seat: Seat, text: str) -> None:
        """CR 114.1: an emblem with `text` goes to `seat`'s command zone and stays there for the rest of the game. It is named after
        the card that made it, as Scryfall names them, and held as a Permanent that is never on the battlefield."""
        source = self.resolving_item.card.name if self.resolving_item is not None else "Emblem"
        card = Card(name=f"{source} Emblem", type_line="Emblem", oracle_text=text)
        seat.emblems.append(Permanent(card, owner=seat))
        self.broadcast({"event": "emblem", "seat": seat.index, "card": card.name, "text": text})

    def put_onto_battlefield(self, seat: Seat, card: Card) -> None:
        """A card taken from the library (or revealed from its top) enters under `seat`'s control, and everyone is told."""
        self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": card.name, "tapped": False})
        self._enter(seat, Permanent(card, sick=True, owner=seat, loyalty=_starting_loyalty(card)))

    def each_puts_from_hand(self, kind: str) -> None:
        """Show and Tell: "Each player may put an artifact, creature, enchantment, or land card from their hand onto the battlefield."
        Each player chooses in turn order, then the chosen cards enter at the same time (CR 101.4)."""
        chosen: list[tuple[Seat, Card]] = []
        for seat in self.turn_order_from_active():
            options = _unique([c for c in seat.hand if _card_matches(kind, c)
                               and ("Aura" not in c.type_line or self._can_put_attachment(seat, c))])
            if options and (choice := seat.player.choose(SHOW_AND_TELL_PROMPT, [c.name for c in options] + [NONE_TAKEN])) < len(options):
                chosen.append((seat, options[choice]))
        for seat, card in chosen:
            seat.hand.remove(card)
        for seat, card in chosen:
            if "Aura" in card.type_line:
                self.put_attachment_onto_battlefield(seat, card)
            else:
                self.put_onto_battlefield(seat, card)

    def three_way_split(self, seat: Seat, count: int, play: bool) -> None:
        """Expressive Iteration: look at the top `count` cards; one to your hand, one to the bottom of your library, one
        exiled (and playable this turn, if `play`)."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        if not top:
            return
        hand = top.pop(seat.player.choose(SPLIT_HAND_PROMPT, [c.name for c in top]) if len(top) > 1 else 0)
        seat.hand.append(hand)
        bottom = top.pop(seat.player.choose(SPLIT_BOTTOM_PROMPT, [c.name for c in top]) if len(top) > 1 else 0) if top else None
        if bottom is not None:
            seat.library.append(bottom)
        for exiled in top:
            self._move_card(seat, exiled, "exile")
            if play and exiled in seat.exile:
                seat.exile_play.append((exiled, self.turn))
        self.broadcast({"event": "split_top", "seat": seat.index, "count": count})

    def manifest(self, seat: Seat) -> None:
        """Manifest the top card of the library: it enters face down as a 2/2 creature with no abilities. A creature card
        can be turned face up (TURN_UP) for its mana cost; it goes to the graveyard as itself."""
        if seat.library:
            self._manifest_card(seat, seat.library.pop(0))

    def _manifest_card(self, seat: Seat, real: Card) -> Permanent:
        self.broadcast({"event": "manifested", "seat": seat.index})
        entering = Permanent(FACE_DOWN, sick=True, real_card=real, manifested=True, owner=seat)
        self._enter(seat, entering)
        return entering

    def manifest_dread(self, seat: Seat) -> Permanent | None:
        """Look at the top two cards of the library: one is manifested, the other goes to the graveyard. Returns the creature."""
        top = seat.library[:2]
        if not top:
            return None
        chosen = seat.player.choose(MANIFEST_DREAD_PROMPT, [c.name for c in top]) if len(top) > 1 else 0
        del seat.library[:len(top)]
        for index, card in enumerate(top):
            if index != chosen:
                self._move_card(seat, card, "graveyard")
        return self._manifest_card(seat, top[chosen])

    def _turn_up_options(self, seat: Seat) -> list[Permanent]:
        """Face-down creatures of `seat` (manifested, or cast with morph) that it can afford to turn face up."""
        return [p for p in seat.battlefield if p.manifested and p.real_card is not None
                and "Creature" in p.real_card.type_line and self._payment(seat, self._turn_up_card(p)) is not None
                and self._morph_payable(seat, p)]

    @staticmethod
    def _turn_up_card(permanent: Permanent) -> Card:
        """The card to pay for when turning `permanent` face up: its morph cost, or a manifested card's own mana cost."""
        real = _checked(permanent.real_card)
        return dataclasses.replace(real, mana_cost=permanent.turn_up_cost.mana or "{0}") if permanent.turn_up_cost else real

    def _morph_payable(self, seat: Seat, permanent: Permanent) -> bool:
        """Whether `seat` can pay the part of a morph cost that isn't mana: a sacrifice, a card to reveal or discard, a return, life."""
        cost = permanent.turn_up_cost
        if cost is None:
            return True
        if cost.sacrifice and len(self._morph_permanents(seat, permanent, cost.sacrifice)) < cost.count:
            return False
        if cost.bounce and len(self._morph_permanents(seat, permanent, cost.bounce)) < cost.count:
            return False
        if cost.discard and not any(_card_matches(cost.discard, c) for c in seat.hand):
            return False
        return (not cost.reveal or any(cost.reveal in c.colors for c in seat.hand)) and cost.life <= seat.life

    @staticmethod
    def _morph_permanents(seat: Seat, permanent: Permanent, kind: str) -> list[Permanent]:
        """The permanents of `kind` ("another creature", "Mountain") that can pay for turning `permanent` face up."""
        return [p for p in seat.battlefield if p is not permanent and _permanent_matches(kind.removeprefix("another "), p.card)]

    def _pay_morph(self, seat: Seat, permanent: Permanent) -> None:
        cost = permanent.turn_up_cost
        if cost is None:
            return
        for _ in range(cost.count if cost.sacrifice else 0):
            options = self._morph_permanents(seat, permanent, cost.sacrifice)
            self._leave_together([(options[seat.player.choose(SACRIFICE_COST_PROMPT(_checked(permanent.real_card).name),
                                                               [self.label(p) for p in options])], "sacrificed")])
        for _ in range(cost.count if cost.bounce else 0):
            options = self._morph_permanents(seat, permanent, cost.bounce)
            self.return_to_hand(options[seat.player.choose(MORPH_RETURN_PROMPT(_checked(permanent.real_card).name), [self.label(p) for p in options])])
        if cost.discard:
            options = [c for c in seat.hand if _card_matches(cost.discard, c)]
            discarded = options[seat.player.choose(DISCARD_PROMPT, [c.name for c in options])]
            seat.hand.remove(discarded)
            self.broadcast({"event": "discard", "seat": seat.index, "card": discarded.name})
            self._discard_into_zone(seat, discarded)
        if cost.reveal:
            revealed = next(c for c in seat.hand if cost.reveal in c.colors)
            self.broadcast({"event": "revealed", "seat": seat.index, "card": revealed.name})
        if cost.life:
            self.change_life(seat, -cost.life)

    def turn_face_up(self, seat: Seat, permanent: Permanent) -> None:
        self._spend_mana(seat, _checked(self._payment(seat, self._turn_up_card(permanent))))
        self._pay_morph(seat, permanent)
        permanent.card, permanent.real_card, permanent.manifested = _checked(permanent.real_card), None, False
        if is_leveler(permanent.card):  # CR 711.2: a leveler turned face up reads as the band its level counters are in
            permanent.real_card, permanent.card = permanent.card, leveler_view(permanent.card, permanent.counters.get("level", 0))
        self.broadcast({"event": "turned_face_up", "seat": seat.index, "card": permanent.card.name})
        if permanent.megamorph:
            self.put_counters(permanent, "+1/+1", 1)
        self.trigger("turned_face_up", permanent, seat)  # "When this creature is turned face up, ..."

    def dance_with_calamity(self, seat: Seat, limit: int) -> None:
        """Shuffle, exile the top card as many times as you choose; if the total mana value is `limit` or less, cast any
        number of the spells among them for free. Cards not cast stay exiled."""
        self.rng.shuffle(seat.library)
        exiled: list[Card] = []
        while seat.library:
            total = int(sum(c.cmc for c in exiled))
            if seat.player.choose(DANCE_PROMPT(f"({len(exiled)} exiled, total mana value {total})"), YES_NO) != 0:
                break
            card = seat.library.pop(0)
            exiled.append(card)
            self._move_card(seat, card, "exile")
        if exiled and sum(c.cmc for c in exiled) <= limit:
            for card in [c for c in exiled if not is_land(c)]:
                if card in seat.exile and seat.player.choose(DANCE_CAST_PROMPT(card.name), YES_NO) == 0:
                    self._cast(seat, card, seat.exile, free=True)

    def copy_attacking(self, seat: Seat, source: Permanent) -> None:
        """A token that's a copy of `source`, tapped and attacking whom it attacks."""
        attack = next((a for a in self.combat.attacks if a.attacker is source), None)
        for made in self.create_tokens(seat, copy_of(source.card, as_token=True), 1):
            made.tapped = True
            if attack is not None:
                self.combat.attacks.append(Attack(made, seat, attack.defender, walker=attack.walker))
                self.broadcast({"event": "attack", "seat": seat.index, "card": made.card.name, "defender": attack.defender.index})

    def tokens_join_attack(self, seat: Seat, source: Permanent, token: Card, count: int, sacrifice_at_end: bool) -> None:
        """Mobilize: `count` tokens, tapped and attacking whom `source` attacks; they were never declared, so attack triggers don't
        see them. With `sacrifice_at_end` they are sacrificed as the next end step begins."""
        attack = next((a for a in self.combat.attacks if a.attacker is source), None)
        made = self.create_tokens(seat, token, count)
        for permanent in made:
            permanent.tapped = True
            if attack is not None:
                self.combat.attacks.append(Attack(permanent, seat, attack.defender, walker=attack.walker))
                self.broadcast({"event": "attack", "seat": seat.index, "card": permanent.card.name, "defender": attack.defender.index})
        if sacrifice_at_end:
            self.leave_at_next_end_step(made, "sacrificed", "graveyard")

    def token_attacking(self, seat: Seat, token: Card, defender: Seat) -> None:
        """A token created for `seat`, tapped and attacking `defender`; it was never declared, so attack triggers don't see it."""
        for made in self.create_tokens(seat, token, 1):
            made.tapped = True
            self.combat.attacks.append(Attack(made, seat, defender))
            self.broadcast({"event": "attack", "seat": seat.index, "card": made.card.name, "defender": defender.index})

    def exile_dead_copy(self, seat: Seat, dead: Permanent, changes: CopyChanges | None) -> None:
        """Nightmare Shepherd, Hofri Ghostforge: exile the creature that just died from its owner's graveyard; if that works, `seat`
        creates a token that's a copy of it with `changes`. A copy given Hofri's "return the exiled card" ability sends the exiled
        card back to the graveyard when it leaves."""
        owner = self.owner_of(dead)
        if owner is None or not self.exile_from_graveyard(GraveyardTarget(dead.card, owner)):
            return
        card = dead.card
        for made in self.create_tokens(seat, copy_of(card, changes, as_token=True), 1):
            if changes and any("return the exiled card to its owner's graveyard" in ability for ability in changes.abilities):
                made.exiled_with.append((owner, card))

    def become_card(self, permanent: Permanent, card: Card) -> None:
        """A lasting "becomes" that sets every characteristic (The Irencrag becomes Everflame): `permanent` is `card` from now on, but
        what leaves the battlefield is still the card it was (`real_card`)."""
        permanent.real_card = permanent.real_card or permanent.card
        was, permanent.card = permanent.card, card
        self.broadcast({"event": "became", "seat": self.controller(permanent).index, "card": was.name, "as": card.name})

    def put_linked_exile_into_graveyards(self, source: Permanent) -> int:
        """Pinnacle Starcage: the cards `source` holds in exile "until it leaves the battlefield" go to their owners' graveyards
        instead of coming back; how many did."""
        held, source.linked_exile = source.linked_exile, []
        moved = 0
        for owner, card in held:
            if any(c is card for c in owner.exile):
                owner.exile = [c for c in owner.exile if c is not card]
                self._move_card(owner, card, "graveyard")
                moved += 1
        return moved

    def return_exiled_with_to_graveyard(self, leaver: Permanent) -> None:
        """The exiled card a Hofri Ghostforge token was made from goes to its owner's graveyard."""
        for owner, card in leaver.exiled_with:
            if any(c is card for c in owner.exile):
                owner.exile = [c for c in owner.exile if c is not card]
                self._move_card(owner, card, "graveyard")
        leaver.exiled_with = []

    def copy_entered_tokens_attacking(self, seat: Seat, source: Permanent) -> None:
        """Redoubled Stormsinger: for each creature token `seat` controls that entered this turn, a tapped and attacking copy
        attacks whom `source` attacks; the copies are sacrificed as the next end step begins."""
        attack = next((a for a in self.combat.attacks if a.attacker is source), None)
        originals = [p for p in seat.battlefield if "Creature" in p.card.type_line and _is_token(p.card) and p.entered_turn == self.turn]
        copies = []
        for original in originals:
            for made in self.create_tokens(seat, original.card, 1):
                made.tapped = True
                if attack is not None:
                    self.combat.attacks.append(Attack(made, seat, attack.defender, walker=attack.walker))
                    self.broadcast({"event": "attack", "seat": seat.index, "card": made.card.name, "defender": attack.defender.index})
                copies.append(made)
        if copies:
            self.leave_at_next_end_step(copies, "sacrificed", "graveyard")

    def put_from_hand(self, seat: Seat, kind: str, tapped: bool = False) -> None:
        """"You may put a creature card from your hand onto the battlefield.": you choose one, or none."""
        options = [c for c in seat.hand if _card_matches(kind, c)]
        if not options:
            return
        pick = seat.player.choose(PUT_FROM_HAND_PROMPT, [c.name for c in options] + [DECLINE])
        if pick < len(options):
            card = options[pick]
            seat.hand.remove(card)
            self._enter(seat, Permanent(card, sick=True, tapped=tapped, loyalty=_starting_loyalty(card)))

    def return_chosen(self, seat: Seat, kind: str, to: str) -> None:
        """"Return a creature card from your graveyard to your hand.": you choose, nothing is targeted."""
        options = [c for c in seat.graveyard if _card_matches(kind, c)]
        if not options:
            return
        card = options[0] if len(options) == 1 else options[seat.player.choose(RETURN_CHOSEN_PROMPT, [c.name for c in options])]
        self.return_from_graveyard(GraveyardTarget(card, seat), seat, to)

    def return_aura(self, source: Permanent, controller: Seat, when: str, host: Permanent | None) -> None:
        """An Aura in a graveyard comes back to the battlefield, right away ("now") or as the next end step begins.
        It enters attached to what `controller` chooses, or to `host` (the creature that died, if it is back)."""
        card = source.card

        def bring_back() -> None:
            holder = self._graveyard_of(card)
            if holder is None or controller.lost:
                return
            if host is not None:  # the creature came back as a new object
                options = [("", p) for s in self.live_seats() for p in s.battlefield if p.card is host.card]
            else:
                options = self.target_options(aura_kind(card) or "creature", controller, source_qualities(card))
            if not options:
                return  # nothing to enchant: it stays in the graveyard
            pick = controller.player.choose(f"Enchant which permanent with {card.name}? ", [name for name, _ in options])                 if len(options) > 1 else 0
            target = options[pick][1]
            holder.graveyard = [c for c in holder.graveyard if c is not card]
            self.broadcast({"event": "left_graveyard", "seat": holder.index, "card": card.name, "to": "battlefield"})
            self._left_graveyard(holder, [card])
            self._enter(controller, self._aura_on(card, target, owner=holder))
            self.broadcast({"event": "attached", "card": card.name, "to": target.card.name})

        if when == "now":
            bring_back()
        else:
            fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
            self.at_end_step.append((fire_turn, bring_back))

    def exile_own_graveyard(self, seat: Seat, count: int) -> bool:
        """Exile `count` cards of the player's choice from their graveyard; False (and nothing happens) if they have fewer."""
        if len(seat.graveyard) < count:
            return False
        for _ in range(count):
            card = seat.graveyard[seat.player.choose(EXILE_COST_PROMPT, [c.name for c in seat.graveyard])]
            seat.graveyard.remove(card)
            self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": "exile"})
            self._move_card(seat, card, "exile")
        if count:
            self._left_graveyard(seat)
            self._exiled_from_library_or_graveyard(seat)
        return True

    def shuffle_into_library(self, seat: Seat, targets: list[GraveyardTarget]) -> None:
        """The chosen cards of a graveyard go into their owner's library, which is then shuffled."""
        owners = []
        for target in targets:
            if target.card in target.seat.graveyard:
                target.seat.graveyard.remove(target.card)
                target.seat.library.append(target.card)
                self.broadcast({"event": "left_graveyard", "seat": target.seat.index, "card": target.card.name, "to": "library"})
                owners.append(target.seat)
        for owner in dict.fromkeys(owners):
            self.rng.shuffle(owner.library)
            self._left_graveyard(owner, [t.card for t in targets if t.seat is owner])

    def graveyard_to_bottom(self, seat: Seat) -> None:
        """Endurance: `seat` puts all the cards from their graveyard on the bottom of their library in a random order."""
        cards = list(seat.graveyard)
        if not cards:
            return
        seat.graveyard = []
        self.rng.shuffle(cards)
        seat.library += cards
        for card in cards:
            self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": "library"})
        self._left_graveyard(seat, cards)

    def exile_from_graveyard(self, target: GraveyardTarget) -> bool:
        """Exile the card from its graveyard; whether it was still there."""
        seat, card = target.seat, target.card
        if card not in seat.graveyard:
            return False
        seat.graveyard.remove(card)
        self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": "exile"})
        self._move_card(seat, card, "exile")
        self._note_exiled_with(seat, card)
        self._left_graveyard(seat, [card])
        self._exiled_from_library_or_graveyard(seat)
        return True

    def _note_exiled_with(self, owner: Seat, card: Card) -> None:
        """The card in `owner`'s exile was exiled by the ability that is resolving: "a card exiled with this artifact"."""
        source = self.resolving_source
        if source is not None and not _is_token(card) and any(c is card for c in owner.exile):
            source.exiled_with.append((owner, card))

    def _left_graveyard(self, seat: Seat, cards: list[Card] | tuple = ()) -> None:
        """One or more cards just left `seat`'s graveyard, as one event. `cards` are those that left, when the caller
        knows them (Spirit of Resilience copies one); a cost paid by exiling cards does not say."""
        seat.graveyard_left_turn = self.turn
        self.happened("graveyard_leave", seat, spell=tuple(cards))
        for card in cards:
            seat.discarded_on.pop(id(card), None)  # CR 400.7: back in the graveyard, it is a new object that wasn't discarded (Mayhem)
            if _is_instant_or_sorcery(card):  # Murktide Regent: one trigger for each such card
                self.happened("instant_sorcery_left_graveyard", seat, spell=card)
            self._observe("card_left_graveyard", card, seat)  # Syr Konrad: "a creature card leaves your graveyard"

    def _exiled_from_library_or_graveyard(self, seat: Seat) -> None:
        """One or more of `seat`'s cards were just put into exile from its library and/or graveyard, as one event (Laelia)."""
        self.happened("exile_library_graveyard", seat)

    def tutor(self, seat: Seat, card_type: str, to: str, reveal: bool, count: int = 1, distinct: bool = False,
              not_self: bool = False, counters: int = 0) -> list[Card]:
        """Search the library for a card of `card_type`: it goes to the hand (`to` is "hand"), to the battlefield, to the graveyard
        or to the top of the library ("top") after shuffling. Only "reveal" shows others which card. With a `count` above one, up
        to that many cards are found (Buried Alive), and the searcher may stop early; several put on top go in the order the
        searcher chooses (Goblin Recruiter). `distinct`: "that each have different names"; `not_self`: "not named CARDNAME".
        "exile" exiles it (Beseech the Mirror). The cards found are returned."""
        chosen: list[Card] = []
        card_type = card_type.replace("mv<=x", f"mv<={self.x_value}")  # Chord of Calling
        if "mv=self" in card_type and self.resolving_item is not None:  # Transmute: the mana value of the card that was discarded
            card_type = card_type.replace("mv=self", f"mv={int(self.resolving_item.card.cmc)}")
        if m := re.search(r"mv(=|<=)sacrificed\+(\d+)", card_type):  # Repurposing Bay: "equal to 1 plus the sacrificed artifact's mana
            value = self.resolving_item.sacrificed_value if self.resolving_item is not None else 0  # value"; Eldritch Evolution: "X or
            card_type = card_type.replace(m[0], f"mv{m[1]}{value + int(m[2])}")  # less, where X is 2 plus the sacrificed creature's ..."
        if "mv<power" in card_type:  # Sisay, Weatherlight Captain: less than the source's power as the ability resolves
            source = self.resolving_item.source if self.resolving_item is not None else None
            power = self.power(source) if source is not None and self.on_battlefield(source) else 0
            card_type = card_type.replace("mv<power", f"mv<{max(power, 0)}")
        excluded = {self.resolving_item.card.name} if not_self and self.resolving_item is not None else set()
        for _ in range(count):
            matches = _unique([c for c in seat.library if _card_matches(card_type, c) and c.name not in excluded
                               and not (to == "battlefield" and self.caged(c))])  # Grafdigger's Cage: it couldn't enter
            if not matches:
                break
            options = [c.name for c in matches] + ([DONE] if count > 1 else [])
            choice = self._searcher(seat).choose(SEARCH_CARD_PROMPT, options)
            if choice >= len(matches):
                break
            seat.library.remove(matches[choice])
            chosen.append(matches[choice])
            if distinct:
                excluded.add(matches[choice].name)
        chosen = [c for c in chosen if not self._found(seat, c)]
        self.rng.shuffle(seat.library)
        self._searched(seat)
        if not chosen:
            self.broadcast({"event": "searched", "seat": seat.index, "found": False})
            return chosen
        if to == "top":
            seat.library[0:0] = self._ordered(seat, chosen) if len(chosen) > 1 else chosen
        for found in chosen:
            if to == "hand":
                seat.hand.append(found)
            elif to == "battlefield":
                self._enter(seat, Permanent(found, sick=True, owner=seat, extra_counters=counters))  # Neoform: +1/+1 counters
            elif to in ("graveyard", "exile"):
                self._move_card(seat, found, to)
            self.broadcast({"event": "searched", "seat": seat.index, "found": True, "to": to,
                            **({"card": found.name} if reveal else {})}, skip=seat)
            seat.player.notify({"event": "searched", "seat": seat.index, "found": True, "to": to, "card": found.name})
        return chosen

    def search_library_or_graveyard(self, seat: Seat, card_type: str) -> None:
        """Finale of Devastation: "Search your library and/or graveyard for a creature card with mana value X or less and put it onto
        the battlefield. If you search your library this way, shuffle." A card from the graveyard is offered as "<name> (graveyard)"; the
        library is shuffled unless the card came from the graveyard."""
        card_type = card_type.replace("mv<=x", f"mv<={self.x_value}")
        library = _unique([c for c in seat.library if _card_matches(card_type, c) and not self.caged(c)])
        graveyard = _unique([c for c in seat.graveyard if _card_matches(card_type, c) and not self.caged(c)])
        options = [c.name for c in library] + [f"{c.name} (graveyard)" for c in graveyard] + [DONE]
        choice = self._searcher(seat).choose(SEARCH_CARD_PROMPT, options)
        found, from_graveyard = None, choice >= len(library) and choice < len(library) + len(graveyard)
        if choice < len(library):
            found = library[choice]
            seat.library.remove(found)
            if self._found(seat, found):
                found = None
        elif from_graveyard:
            found = graveyard[choice - len(library)]
            seat.graveyard.remove(found)
            self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": found.name, "to": "battlefield"})
            self._left_graveyard(seat, [found])
        if not from_graveyard:  # "If you search your library this way, shuffle."
            self.rng.shuffle(seat.library)
            self._searched(seat)
        if found is not None:
            self._enter(seat, Permanent(found, sick=True, owner=seat))

    def exploit(self, source: Permanent, seat: Seat) -> None:
        """Exploit (CR 702.110): `seat` may sacrifice a creature, `source` itself among them; if it does, `source` exploited it."""
        options = [p for p in seat.battlefield if "Creature" in p.card.type_line]
        if not options:
            return
        pick = seat.player.choose(EXPLOIT_PROMPT(source.card.name), [self.label(p) for p in options] + [NO_EXPLOIT])
        if pick == len(options):
            return
        self._leave_together([(options[pick], "sacrificed")])
        self.trigger("exploits", source, seat, subject=options[pick])

    def sacrifice(self, seat: Seat, kind: str = "creature", count: int | None = 1, greatest: bool = False,
                  exclude: Permanent | None = None) -> list[Permanent]:
        """`seat` chooses `count` of its permanents of `kind` (a creature, artifact, land, ...) and sacrifices them
        (all of them if `count` is None); with `greatest`, only a creature with the greatest power among its creatures
        can be chosen. No targeting, so hexproof and indestructible don't help. Returns what was sacrificed."""
        state = kind.split(" ")[0] if kind.split(" ")[0] in ("attacking", "tapped", "untapped") else ""
        base = kind.removeprefix(state + " ") if state else kind
        options = [p for p in seat.battlefield if _permanent_matches(base, p.card) and self._in_state(p, state) and p is not exclude]
        if count is None:
            self._leave_together([(p, "sacrificed") for p in options])
            return options
        sacrificed = []
        for _ in range(count):
            options = [p for p in options if self.on_battlefield(p)]
            if greatest and options:
                top = max(self.power(p) for p in options)
                options = [p for p in options if self.power(p) == top]
            if not options:
                return sacrificed
            prompt = SACRIFICE_PROMPT if kind == "creature" else f"Choose a {kind} to sacrifice"
            choice = options[seat.player.choose(prompt, [self.label(p) for p in options])]
            self._leave_together([(choice, "sacrificed")])
            sacrificed.append(choice)
        return sacrificed

    # --- characteristics -----------------------------------------------------

    def count_yours(self, seat: Seat, kind: str) -> int:
        """How many permanents of `kind` ("Faerie") `seat` controls."""
        return sum(_permanent_matches(kind, p.card) for p in seat.battlefield)

    def subtypes(self, permanent: Permanent) -> list[str]:
        """Its creature types: the printed ones, plus those an Aura gives it ("is an Angel in addition")."""
        printed = subtypes_of(permanent.card)
        added = [buff.subtype for a in self._board_view().attached.get(id(permanent), ()) for buff in attached_abilities(a.card) if buff.subtype]
        return printed + added

    verify_views = False  # tests turn this on: every reuse of the board view is checked against the full state (see _identity_key)

    def _identity_key(self) -> tuple:
        """Which permanents and graveyard cards there are and where, what card each permanent is and what it is attached to."""
        return tuple((tuple(map(id, bf)), [id(p.card) for p in bf], [id(p.attached_to) for p in bf], tuple(map(id, seat.graveyard)),
                      tuple(map(id, seat.emblems)))
                     for seat in self.seats for bf in (seat.battlefield,))

    def _board_view(self) -> _BoardView:
        """The board-wide facts that `modifiers` and `_static_rules` start from: the same for every permanent asked about, and asked for
        hundreds of thousands of times a game while the board changes a few hundred times. So it is built once and reused while the
        epoch counter stands still (see `_Epoch`: it moves when a battlefield or graveyard changes, or a permanent's card or attachment).
        With `verify_views` on, every reuse is compared with the full state, so a change that did not move the counter fails a test
        instead of quietly giving a stale answer."""
        view = self._view
        if view is not None and view.epoch == _Epoch.n:
            if self.verify_views and view.key != self._identity_key():
                raise AssertionError("the board view is stale: something it depends on changed without moving the epoch counter")
            return view
        # (almost no board has an Aura or Equipment that takes away abilities, Infinite Coursework; then nothing is stripped)
        stripped = self._stripped() if any(_strips_abilities(p.card) or p.loses_abilities_while is not None
                                           for s in self.seats for p in s.battlefield) else set()
        pairs = [(s, p) for s in self.seats for p in s.battlefield] + [(s, e) for s in self.seats for e in s.emblems] \
            + [(s, Permanent(c)) for s in self.seats for c in s.graveyard if graveyard_statics(c)]
        sources = [(owner, source, buffs) for owner, source in pairs if id(source) not in stripped and (buffs := static_abilities(source.card))]
        attached: dict[int, list[Permanent]] = {}  # what is attached to each permanent (by id), in battlefield order
        controller: dict[int, Seat] = {}  # who has each permanent on their battlefield (by id)
        for seat in self.seats:
            for permanent in seat.battlefield:
                controller.setdefault(id(permanent), seat)
                if permanent.attached_to is not None:
                    attached.setdefault(id(permanent.attached_to), []).append(permanent)
        # (building a graveyard source above moved the counter; the view is stamped with it now, after that)
        self._view = view = _BoardView(_Epoch.n, self._identity_key() if self.verify_views else None, sources, stripped, attached, controller)
        if any(granted_creature_types(p.card) for s in self.seats for p in s.battlefield):  # Maskwood Nexus: every type check asks
            filters.type_view = self._type_line
        elif filters.type_view == self._type_line:
            filters.type_view = None
        return view

    def _type_line(self, card: Card) -> str | None:
        """The type line a permanent's effect gives `card` in whatever zone it is (CR 613.1d), or None when it keeps its own. Maskwood
        Nexus adds every creature type, Arcane Adaptation the one chosen, Biotransference Artifact; Conspiracy makes the chosen type its
        only creature type. Each applies to the creatures its controller controls, the creature spells they control and the creature
        cards they own that aren't on the battlefield, in the order the permanents are on the battlefield (for their timestamps,
        CR 613.7). A card is found by identity; the same card object in two players' zones (only in tests) takes what either is given."""
        if self._grants_epoch != _Epoch.n:
            self._grants_epoch = _Epoch.n
            self._grants = [(seat, kind, p.chosen_type or "") for seat in self.seats for p in seat.battlefield
                            if (kind := granted_creature_types(p.card)) and (kind in ("every", "artifact") or p.chosen_type)]
        if not self._grants or "Creature" not in card.type_line:
            return None
        head, _, tail = card.type_line.partition("\u2014")
        types, subtypes = head.split(), tail.split()
        changed = False
        for seat, kind, chosen in self._grants:
            if not (any(p.card is card for p in seat.battlefield) or any(item.card is card and item.ability is None and item.controller is seat
                                                                         for item in self.stack)
                    or any(c is card for zone in (seat.hand, seat.library, seat.graveyard, seat.exile, seat.command_zone) for c in zone)):
                continue
            changed = True
            if kind == "artifact":
                types = types if "Artifact" in types else [*types[:-1], "Artifact", types[-1]] if types[-1] == "Creature" else ["Artifact", *types]
            elif kind == "every":
                subtypes += [t for t in CREATURE_TYPES if t not in subtypes]
            elif kind == "only chosen":
                subtypes = [t for t in subtypes if t not in _CREATURE_TYPE_SET] + [chosen]
            elif chosen not in subtypes:
                subtypes.append(chosen)
        return f"{' '.join(types)} \u2014 {' '.join(subtypes)}" if changed else None

    def modifiers(self, permanent: Permanent) -> list[Modifier]:
        """Everything currently changing a permanent: its "until end of turn" effects, plus
        static abilities of permanents its controller controls ("Creatures you control get +1/+1")."""
        controller = self.controller_of(permanent)
        mods = [m for m in permanent.until_end_of_turn + permanent.until_next_turn
                if not m.your_turn or self.seats[self.active] is controller]
        if controller is not None and (cda := power_toughness_amount(permanent.card)) is not None \
                and not self.loses_abilities(permanent):  # CR 613.1f: abilities are lost in layer 6, before the CDA in 7a
            amount, both = cda
            size = self.evaluate(amount, controller)  # CR 604.3, 613.4a: Overbeing of Myth's base power and toughness, or Suki's power
            printed = permanent.card.toughness or ""
            mods = [Modifier(set_pt=(size, size if both else int(printed) if printed.lstrip("-").isdigit() else 0))] + mods
        if controller is None:
            return mods
        creature = "Creature" in permanent.card.type_line
        subtypes = self.subtypes(permanent)
        for owner, source, buffs in self._board_view().sources:
            for buff in buffs:
                if not creature and not buff.permanents:
                    continue  # (only "Other permanents you control have indestructible" reaches a land or an artifact)
                if buff.opponents:  # Elesh Norn: only the other players' creatures
                    if owner is controller:
                        continue
                elif owner is not controller and not buff.everyone:
                    continue
                if buff.plus_counter and not permanent.counters.get("+1/+1"):
                    continue
                if buff.with_counters and not any(permanent.counters.values()):
                    continue
                wanted = source.chosen_type if buff.subtype == "chosen" else buff.subtype
                if wanted == "Commander":  # Guardian Augmenter: not a creature type, a role
                    if _is_token(permanent.card) or not any(permanent.card.name in s.commander_names for s in self.seats):
                        continue
                elif wanted == "Legendary":  # Jodah, the Unifier: a supertype, not a creature type
                    if "Legendary" not in permanent.card.type_line:
                        continue
                elif wanted == "Nontoken":  # Thraben Watcher: "Other nontoken creatures you control"
                    if _is_token(permanent.card) or (buff.other and source is permanent):
                        continue
                elif wanted == "Artifact":  # Master of Etherium: "Other artifact creatures you control", a card type
                    if "Artifact" not in permanent.card.type_line.partition("\u2014")[0] or (buff.other and source is permanent):
                        continue
                elif wanted == "Enchantment":  # Sterling Grove: "Other enchantments you control", a card type
                    if "Enchantment" not in permanent.card.type_line.partition("\u2014")[0] or (buff.other and source is permanent):
                        continue
                elif wanted == "Enchanted":  # Greater Auramancy: "Enchanted creatures you control", an Aura on it
                    if not any("Aura" in a.card.type_line for a in self._board_view().attached.get(id(permanent), ())):
                        continue
                elif wanted == "Equipped":  # Zamriel, Seraph of Steel: "Equipped creatures you control", not a creature type
                    if not any("Equipment" in a.card.type_line for a in self._board_view().attached.get(id(permanent), ())):
                        continue
                elif (buff.other and source is permanent) or (wanted and not any(w in subtypes for w in wanted.split("|"))) or (buff.subtype == "chosen" and not wanted):
                    continue
                if buff.self_only and source is not permanent:
                    continue
                if buff.color and (source.chosen_color if buff.color == "chosen" else buff.color) not in permanent.card.colors:
                    continue
                if buff.token and not _is_token(permanent.card):
                    continue
                if buff.attacking and not any(a.attacker is permanent for a in self.combat.attacks):
                    continue
                if buff.condition and not self.condition_holds(buff.condition, owner, source):
                    continue
                mods.append(self._scaled(buff.modifier, buff.per, permanent, controller, source))
        if not creature:
            return mods
        for attachment in self._board_view().attached.get(id(permanent), ()):  # Equipment and Auras attached to it
            mods.extend(self._chosen_protection(self._scaled(buff.modifier, buff.per, permanent, controller, attachment), attachment)
                        for buff in attached_abilities(attachment.card)
                        if not buff.host_is or parse_filter(buff.host_is + " creature").matches(permanent.card))  # Champion's Helm
        return mods

    @staticmethod
    def _chosen_protection(modifier: Modifier, attachment: Permanent) -> Modifier:
        """Flickering Ward: "protection from the chosen color" is protection from the color its Aura chose."""
        if PROTECTION_CHOSEN not in modifier.keywords:
            return modifier
        name = {"W": "white", "U": "blue", "B": "black", "R": "red", "G": "green"}.get(attachment.chosen_color or "")
        kept = modifier.keywords - {PROTECTION_CHOSEN}
        return dataclasses.replace(modifier, keywords=kept | ({f"protection from {name}"} if name else set()))

    def _scaled(self, modifier: Modifier, per: tuple[str, str] | None, permanent: Permanent, controller: Seat,
                source: Permanent | None = None) -> Modifier:
        """A "for each ..." bonus times how many there are right now."""
        if per is None:
            return modifier
        what, kind = per
        if what == "permanent":
            count = sum(has_type(p.card, kind) for p in controller.battlefield)
        elif what == "commander_casts":
            count = sum(controller.commander_casts.values())
        elif what == "commander_casts":
            count = sum(controller.commander_casts.values())
        elif what == "graveyard":
            count = sum(_card_matches(kind, c) for c in controller.graveyard)
        elif what == "colors":  # Faeburrow Elder: each color among the permanents its controller controls
            count = len(self.colors_among(controller))
        elif what == "colors_other_legendary":  # Sisay: each color among the other legendary permanents its controller controls
            count = len({c for p in controller.battlefield if p is not permanent and "Legendary" in p.card.type_line for c in p.card.colors})
        elif what == "source_counters":  # Door of Destinies: for each charge counter on the permanent that gives the bonus
            count = source.counters.get(kind, 0) if source is not None else 0
        elif what == "others_anywhere":  # Ancestral Mask: "for each other enchantment on the battlefield"
            count = sum(has_type(p.card, kind) for s in self.seats for p in s.battlefield if p is not source)
        elif what == "auras_on_it":
            count = sum(1 for s in self.seats for p in s.battlefield
                        if p.attached_to is permanent and "Aura" in p.card.type_line)
        else:  # "auras_on_creatures": Auras you control that are attached to a creature
            count = sum(1 for p in controller.battlefield if "Aura" in p.card.type_line and p.attached_to is not None
                        and "Creature" in p.attached_to.card.type_line)
        return Modifier(modifier.power * count, modifier.toughness * count, modifier.keywords)

    @staticmethod
    def colors_among(seat: Seat) -> frozenset[str]:
        """The colors among the permanents `seat` controls (Bloom Tender's mana, Faeburrow Elder's bonus)."""
        return frozenset(c for p in seat.battlefield for c in p.card.colors)

    def goader_of(self, permanent: Permanent) -> Seat | None:
        """Who is goading this creature: the player who goaded it, or the controller of an Aura that says it is goaded."""
        if permanent.goad_forever:
            return permanent.goad_forever
        if permanent.goaded_by:
            return permanent.goaded_by
        for seat in self.seats:
            for attachment in seat.battlefield:
                if attachment.attached_to is permanent and any(b.goaded for b in attached_abilities(attachment.card)):
                    return seat
        return None

    def power(self, permanent: Permanent) -> int:
        return characteristics.power(permanent, self.modifiers(permanent))

    def toughness(self, permanent: Permanent) -> int | None:
        return characteristics.toughness(permanent, self.modifiers(permanent))

    def base_power(self, permanent: Permanent) -> int:
        return characteristics.base_power(permanent, self.modifiers(permanent))

    def has_keyword(self, permanent: Permanent, keyword: str) -> bool:
        """Printed or granted ("gains flying until end of turn", "Creatures you control have haste")."""
        mods = self.modifiers(permanent)
        if keyword in ("hexproof", "shroud") and any(LOSES_HEXPROOF in m.keywords for m in mods):
            return False  # Arcane Lighthouse
        if any(LOSES + keyword in m.keywords for m in mods):
            return False  # CR 613.1f: a later "loses flying" (Colossus Hammer) wins over the printed or granted keyword
        printed = has_keyword(permanent.card, keyword) and not self.loses_abilities(permanent)
        return printed or permanent.counters.get(keyword, 0) > 0 or any(keyword in m.keywords for m in mods) \
            or (keyword == "haste" and (permanent.blitzed or permanent.rioted)) \
            or (permanent.suspected and keyword in ("menace", CANT_BLOCK))  # CR 122.1b: a keyword counter; CR 702.152a, 702.136a; CR 701.60c

    def _stripped(self) -> set[int]:
        """`id`s of the permanents an Aura or Equipment takes every ability from (Infinite Coursework): one pass over the board
        instead of a pass per permanent."""
        here = {id(p) for s in self.seats for p in s.battlefield}
        return {id(a.attached_to) for s in self.seats for a in s.battlefield if a.attached_to is not None
                and any(LOSES_ALL in b.modifier.keywords for b in attached_abilities(a.card))} \
            | {id(p) for s in self.seats for p in s.battlefield if id(p.loses_abilities_while) in here}  # The Wondrous Wasp

    def strip_while(self, permanent: Permanent, source: Permanent | None) -> None:
        """The Wondrous Wasp, Tishana's Tidebinder: `permanent` "loses all abilities for as long as" `source` remains on the battlefield
        (nothing, if the source has already left: `_stripped` only counts a source on the battlefield)."""
        permanent.loses_abilities_while = source
        _Epoch.n += 1  # the board view's stripped permanents change

    def loses_abilities(self, permanent: Permanent) -> bool:
        """Whether an Aura or Equipment on it takes away all its abilities (Infinite Coursework), or a permanent that took them for as long
        as it remains (The Wondrous Wasp) is still on the battlefield. Abilities that other effects give it are kept; the order effects were
        made in is not tracked."""
        return id(permanent) in self._board_view().stripped

    def annihilator(self, permanent: Permanent) -> int:
        """N of the creature's Annihilator N, printed or granted (Eldrazi Conscription); they add up."""
        granted = [int(k.split()[1]) for m in self.modifiers(permanent) for k in m.keywords if k.startswith("annihilator ")]
        return annihilator_of(permanent.card) + sum(granted)

    def modify_until_end_of_turn(self, permanent: Permanent, modifier: Modifier) -> None:
        permanent.until_end_of_turn.append(modifier)
        self.broadcast({"event": "modified", "card": permanent.card.name, "power": modifier.power,
                        "toughness": modifier.toughness, "keywords": sorted(modifier.keywords)})

    def gain_control(self, permanent: Permanent, seat: Seat, aura: Permanent | None = None, until_eot: bool = False,
                     untap: bool = False, haste: bool = False, keeper: Permanent | None = None, keeper_any_controller: bool = False) -> None:
        """`seat` takes control of `permanent` (CR 110.2): it moves to their battlefield, is summoning sick under
        them, and leaves combat. `aura` holds control for as long as it stays attached; `until_eot` gives it back
        at end of turn; `keeper`, for as long as `seat` controls that permanent (with `keeper_any_controller`, for as long as it
        remains on the battlefield: Sower of Temptation). Its owner doesn't change."""
        current = self.controller_of(permanent)
        if current is None:
            return
        if current is not seat:
            permanent.owner = permanent.owner or current  # whose card it is doesn't change
            current.battlefield = [p for p in current.battlefield if p is not permanent]
            seat.battlefield.append(permanent)
            permanent.sick = True
            if permanent.control_origin is None:
                permanent.control_origin = current
            self.combat.attacks = [a for a in self.combat.attacks if a.attacker is not permanent]
            for attack in self.combat.attacks:
                attack.blockers = [b for b in attack.blockers if b is not permanent]
            self.broadcast({"event": "gained_control", "seat": seat.index, "card": permanent.card.name})
        if aura is not None:
            permanent.control_aura = aura
        if until_eot:
            permanent.control_eot = True
        if keeper is not None:
            permanent.control_keeper, permanent.keeper_any_controller = keeper, keeper_any_controller
        if untap:
            self.untap(permanent)
        if haste:
            self.modify_until_end_of_turn(permanent, Modifier(0, 0, frozenset({"haste"})))

    def _return_control(self, permanent: Permanent) -> None:
        """A control-change effect ended: `permanent` goes back to the player who controlled it before."""
        origin, now = permanent.control_origin, self.controller_of(permanent)
        permanent.control_origin, permanent.control_aura, permanent.control_eot, permanent.control_keeper = None, None, False, None
        permanent.keeper_any_controller = False
        if origin is None or origin.lost or now is None or now is origin:
            return
        now.battlefield = [p for p in now.battlefield if p is not permanent]
        origin.battlefield.append(permanent)
        permanent.sick = True
        self.combat.attacks = [a for a in self.combat.attacks if a.attacker is not permanent]
        self.broadcast({"event": "control_returned", "seat": origin.index, "card": permanent.card.name})

    def proliferate(self, seat: Seat) -> None:
        """`seat` proliferates (CR 701.27): once, or twice for each Tekuthal they control ("If you would proliferate, proliferate twice
        instead."); each time sets off "Whenever you proliferate"."""
        for _ in range(self._factor(seat, "proliferate_factor")):
            self._proliferate_once(seat)
            self.happened("proliferate", seat)
            self._graveyard_returns(seat, "proliferate")  # Voidwing Hybrid

    def _proliferate_once(self, seat: Seat) -> None:
        """`seat` chooses any permanents with counters (or planeswalkers); each gets one more of every kind of
        counter it has."""
        candidates = [p for s in self.live_seats() for p in s.battlefield
                      if any(n > 0 for n in p.counters.values()) or p.loyalty is not None]
        chosen: list[Permanent] = []
        while len(chosen) < len(candidates):
            rest = [p for p in candidates if p not in chosen]
            pick = seat.player.choose(PROLIFERATE_PROMPT, [self.label(p) for p in rest] + [DONE])
            if pick == len(rest):
                break
            chosen.append(rest[pick])
        for permanent in chosen:
            for counter, count in list(permanent.counters.items()):
                if count > 0:
                    self.put_counters(permanent, counter, 1)
            if permanent.loyalty is not None:
                permanent.loyalty += 1
                self.broadcast({"event": "counters", "card": permanent.card.name, "counter": "loyalty",
                                "added": 1, "total": permanent.loyalty})

    def fight(self, first: Permanent, second: Permanent, one_sided: bool = False) -> None:
        """Two creatures each deal damage equal to their power to the other at the same time (CR 701.14). With
        `one_sided`, only `first` deals damage."""
        if isinstance(second, Seat):  # "deals damage equal to its power to any target" aimed at a player
            if self.on_battlefield(first):
                self.damage(second, self.power(first), source=first)
            return
        if not (self.on_battlefield(first) and self.on_battlefield(second)):
            return
        hit_second, hit_first = self.power(first), self.power(second)
        self.broadcast({"event": "fight", "card": first.card.name, "against": second.card.name})
        self.damage(second, hit_second, source=first)
        if not one_sided:
            self.damage(first, hit_first, source=second)

    def return_with_counter(self, dead: Permanent | None, counter: str, tapped: bool = False, suspect: bool = False) -> None:
        """Persist and undying: put the card that just died back onto the battlefield with a counter, under its
        owner's control, if it is still in the graveyard (a token or a commander sent elsewhere isn't)."""
        if dead is None:
            return
        seat = dead.owner or dead.last_controller
        if seat is None:
            return
        if dead.card in seat.exile:  # an earthbent land that was exiled
            seat.exile.remove(dead.card)
            self.broadcast({"event": "returned_from_exile", "seat": seat.index, "card": dead.card.name})
        elif dead.card in seat.graveyard and not self.caged(dead.card):  # (Grafdigger's Cage: persist and undying fail)
            seat.graveyard.remove(dead.card)
            self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": dead.card.name, "to": "battlefield"})
            self._left_graveyard(seat, [dead.card])
        else:
            return
        returned = Permanent(dead.card, sick=True, tapped=tapped, loyalty=_starting_loyalty(dead.card), counters={counter: 1} if counter else {})
        self._enter(seat, returned)
        if suspect:  # Presumed Dead: "... and suspect it."
            self.suspect(returned)

    def _unearth(self, seat: Seat, card: Card) -> None:
        """Unearth: pay its cost and return it from the graveyard (it is not cast); it has haste, and is exiled at the beginning
        of the next end step or instead of leaving the battlefield some other way."""
        tapped = _checked(self._keyword_payment(seat, card, _checked(unearth_cost(card))))
        self._spend_mana(seat, tapped)
        seat.graveyard.remove(card)
        self.broadcast({"event": "unearth", "seat": seat.index, "card": card.name})
        self._left_graveyard(seat, [card])
        permanent = Permanent(card, sick=True, unearthed=True)
        self._enter(seat, permanent)
        self.modify_until_end_of_turn(permanent, Modifier(keywords=frozenset({"haste"})))
        fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
        self.at_end_step.append((fire_turn, lambda: self._leave_together(
            [(permanent, "exiled")] if self.on_battlefield(permanent) else [], "exile")))

    def _encore(self, seat: Seat, card: Card) -> None:
        """Encore: pay its cost and exile it from the graveyard; for each opponent, a token copy with haste attacks that
        opponent this turn if able and is sacrificed at the beginning of the next end step."""
        tapped = _checked(self._keyword_payment(seat, card, _checked(encore_cost(card))))
        self._spend_mana(seat, tapped)
        seat.graveyard.remove(card)
        self.broadcast({"event": "encore", "seat": seat.index, "card": card.name})
        self._move_card(seat, card, "exile")
        self._left_graveyard(seat, [card])
        self.attacking_tokens(seat, copy_of(card, as_token=True), 1, True, "sacrificed")

    def _eternalize(self, seat: Seat, card: Card) -> None:
        """Eternalize: pay its cost and exile it from the graveyard; create a token copy that is a 4/4 black Zombie with no mana
        cost (CR 702.129a). The token is a copy of the card as it is in the graveyard, so it keeps the card's other types."""
        tapped = _checked(self._keyword_payment(seat, card, _checked(eternalize_cost(card))))
        self._spend_mana(seat, tapped)
        if eternalize_discards(card):  # "Eternalize\u2014{3}{U}{U}, Discard a card."
            self.discard(seat, 1)
        self._zombie_copy(seat, card, "eternalize", "B", "4", "4")

    def _embalm(self, seat: Seat, card: Card) -> None:
        """Embalm: pay its cost and exile it from the graveyard; create a token copy that is a white Zombie with no mana cost, its
        power and toughness the card's own (CR 702.128a)."""
        self._spend_mana(seat, _checked(self._keyword_payment(seat, card, _checked(embalm_cost(card)))))
        self._zombie_copy(seat, card, "embalm", "W", card.power, card.toughness)

    def _zombie_copy(self, seat: Seat, card: Card, event: str, color: str, power: str | None, toughness: str | None) -> None:
        """Eternalize and embalm, once paid: `card` is exiled from the graveyard and a token copy of it made that is a Zombie in addition
        to its other types, of only `color`, with no mana cost and the given power and toughness."""
        seat.graveyard.remove(card)
        self.broadcast({"event": event, "seat": seat.index, "card": card.name})
        self._move_card(seat, card, "exile")
        self._left_graveyard(seat, [card])
        kind, _, subtypes = card.type_line.partition(" \u2014 ")
        token = dataclasses.replace(card, type_line=f"Token {kind} \u2014 Zombie {subtypes}".strip(), mana_cost="", cmc=0, colors=(color,),
                                    power=power, toughness=toughness)
        self.create_tokens(seat, token, 1)

    def attacking_tokens(self, seat: Seat, token: Card, count: int, haste: bool, at_end: str | None) -> None:
        """For each opponent, `count` tokens that attack that opponent this turn if able (Encore, Furygale Flocking);
        with `haste` until end of turn, and `at_end` ("sacrificed" or "exiled") at the beginning of the next end step."""
        made = []
        for opponent in self.opponents(seat):
            for _ in range(count * self._factor(seat, "tokens")):
                copy = Permanent(token, sick=True, must_attack=opponent)
                self.broadcast({"event": "token_created", "seat": seat.index, "card": token.name,
                                "type_line": token.type_line, "power": token.power, "toughness": token.toughness})
                self._enter(seat, copy)
                if haste:
                    self.modify_until_end_of_turn(copy, Modifier(keywords=frozenset({"haste"})))
                made.append(copy)
        if at_end:
            fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
            self.at_end_step.append((fire_turn, lambda: self._leave_together(
                [(p, at_end) for p in made if self.on_battlefield(p)], "exile" if at_end == "exiled" else "graveyard")))

    def tokens_become_copies(self, seat: Seat, until_end_of_turn: bool = False) -> None:
        """Brudiclad: `seat` may choose a token they control; each other token they control becomes a copy of it, for good or
        (the older wording) until end of turn, when like a crewed Vehicle the card comes back at cleanup. Counters and damage
        stay where they are."""
        tokens = [p for p in seat.battlefield if _is_token(p.card)]
        if not tokens:
            return
        pick = seat.player.choose(CLONE_PROMPT("tokens"), [self.label(p) for p in tokens] + [NOT_A_COPY])
        if pick == len(tokens):
            return
        chosen = tokens[pick]
        for permanent in tokens:
            if permanent is not chosen:
                was = permanent.card
                if until_end_of_turn:
                    permanent.original = permanent.original or permanent.card
                permanent.card = chosen.card
                self.broadcast({"event": "copied_permanent", "seat": seat.index, "card": was.name,
                                "as": chosen.card.name})

    def become_copy_until_end_of_turn(self, permanent: Permanent, copied: Permanent, keyword: str, seat: Seat | None = None) -> None:
        """`permanent` becomes a copy of `copied`, except it has `keyword`, until end of turn (the card comes back at cleanup).
        Counters and damage stay where they are."""
        permanent.original = permanent.original or permanent.card
        card = copied.card
        permanent.card = copy_of(card, CopyChanges(abilities=(keyword,)))
        self.broadcast({"event": "copied_permanent", "seat": (seat or self.controller(permanent)).index,
                        "card": permanent.original.name, "as": card.name})

    def may_become_copy(self, seat: Seat, permanent: Permanent, cards: list[Card]) -> None:
        """`permanent` may become a copy of one of `cards` until end of turn (like a crewed Vehicle, its card comes back at
        cleanup). Counters and damage stay where they are."""
        pick = seat.player.choose(CLONE_PROMPT(permanent.card.name), [c.name for c in cards] + [NOT_A_COPY])
        if pick == len(cards):
            return
        permanent.original = permanent.original or permanent.card
        permanent.card = cards[pick]
        self.broadcast({"event": "copied_permanent", "seat": seat.index, "card": permanent.original.name, "as": cards[pick].name})

    def grant_abilities(self, permanent: Permanent, text: str) -> None:
        """The permanent gains the abilities written in `text` until end of turn (Backup); like a crewed Vehicle, its
        card is replaced and comes back at end of turn."""
        permanent.original = permanent.original or permanent.card
        permanent.card = dataclasses.replace(permanent.card, oracle_text=permanent.card.oracle_text + "\n" + text)
        self.broadcast({"event": "gained_abilities", "card": permanent.card.name, "text": text})

    def _fixed_kind(self, kind: str, source: Permanent | None, x: int | None = None) -> str:
        """A target kind with "mv<=power" turned into the source creature's power right now, or "mv<=x" into the X the
        ability carries (Venerable Warsinger: the damage dealt)."""
        if ("mv<=power" in kind or "mv<power" in kind) and source is not None:  # (Narset, Enlightened Exile: "less than CARDNAME's power")
            power = self.power(source) if self.on_battlefield(source) else source.last_power
            return kind.replace("mv<=power", f"mv<={max(power, 0)}").replace("mv<power", f"mv<{max(power, 0)}")
        if "mv<=x" in kind:
            return kind.replace("mv<=x", f"mv<={max(self.targeting_x if x is None else x, 0)}")
        return kind

    def put_counters(self, permanent: Permanent, counter: str, count: int, by: Seat | None = None) -> None:
        """Put `count` counters on `permanent`. `by` is the player putting them (the resolving spell's or ability's controller when
        not said), whose Vorinclex doubles them and whose opponents' Vorinclex halves them."""
        holder = self.controller_of(permanent)
        if holder is not None:
            count = self._counters_to_add(holder, permanent.card, counter, count, permanent)
        count = self._counters_put_by(by, count)
        if not count and counter not in permanent.counters:  # halved to none: no counter, and nothing to report
            return
        permanent.counters[counter] = permanent.counters.get(counter, 0) + count
        self.broadcast({"event": "counters", "card": permanent.card.name, "counter": counter,
                        "added": count, "total": permanent.counters[counter]})
        if counter == "level":
            self._relevel(permanent)
        self._plus_counters_put(permanent, counter, count)

    def become_monstrous(self, permanent: Permanent, count: int) -> None:
        """Monstrosity N (CR 701.37a): N +1/+1 counters, and it is monstrous; "When this creature becomes monstrous" knows N as X."""
        self.put_counters(permanent, "+1/+1", count)
        permanent.monstrous = True
        self.broadcast({"event": "monstrous", "card": permanent.card.name})
        if (holder := self.controller_of(permanent)) is not None:
            self.trigger("becomes_monstrous", permanent, holder, x=count)

    def _plus_counters_put(self, permanent: Permanent, counter: str, count: int) -> None:
        """"Whenever one or more +1/+1 counters are put on this creature" (CR 122.6): put, moved onto it, or arriving with it."""
        if counter == "+1/+1" and count > 0 and (holder := self.controller_of(permanent)) is not None:
            self.trigger("plus_counters_put", permanent, holder, x=count)
            self._observe("plus_counters_put_on", permanent.card, holder, subject=permanent, x=count)  # "... on a creature you control"

    def _relevel(self, permanent: Permanent) -> None:
        """A leveler reads as the band its level counters are in now (CR 711.2)."""
        if permanent.real_card is not None and is_leveler(permanent.real_card) and not permanent.manifested:
            permanent.card = leveler_view(permanent.real_card, permanent.counters.get("level", 0))

    def remove_counters(self, permanent: Permanent, counter: str | None, count: int | None) -> None:
        """Remove `count` counters of one kind (all of them if None), or every counter if `counter` is None."""
        for kind in [counter] if counter else list(permanent.counters):
            removed = min(permanent.counters.get(kind, 0), permanent.counters.get(kind, 0) if count is None else count)
            if removed:
                permanent.counters[kind] -= removed
                if not permanent.counters[kind]:
                    del permanent.counters[kind]
                self.broadcast({"event": "counters", "card": permanent.card.name, "counter": kind,
                                "added": -removed, "total": permanent.counters.get(kind, 0)})
                if kind == "level":
                    self._relevel(permanent)

    def conjure(self, seat: Seat, name: str) -> None:
        """Alchemy: create the named card, from the cards this player's deck can conjure, onto the battlefield. A card the
        deck has no definition for is not conjured."""
        card = seat.conjurable.get(name)
        if card is None:
            self.broadcast({"event": "conjure_failed", "seat": seat.index, "card": name})
            return
        self.broadcast({"event": "conjure", "seat": seat.index, "card": name})
        self._enter(seat, Permanent(dataclasses.replace(card, conjured=True), sick=True))
        self.happened("conjure", seat)

    def create_tokens(self, seat: Seat, token: Card, count: int, counters: tuple[int, str] | None = None,
                      tapped: bool = False) -> list[Permanent]:
        return self.create_token_batch(seat, [token] * count, counters, tapped)

    def create_token_batch(self, seat: Seat, tokens: list[Card], counters: tuple[int, str] | None = None,
                           tapped: bool = False) -> list[Permanent]:
        outer = self._batch
        self._batch = set() if outer is None else outer
        try:
            return self._create_token_batch_now(seat, tokens, counters, tapped)
        finally:
            self._batch = outer

    def _create_token_batch_now(self, seat: Seat, tokens: list[Card], counters: tuple[int, str] | None,
                                tapped: bool) -> list[Permanent]:
        """Create tokens at once, each as many times as the replacement effects say (Doubling Season). Watchers of "one or
        more creature tokens" see the whole batch as one event."""
        made = []
        seat.token_turn = self.turn  # "if you created a token this turn" (Idol of Oblivion)
        if any(replacement_effects(p.card).manufactor for p in seat.battlefield):  # Academy Manufactor
            tokens = [t for token in tokens for t in ((CLUE, FOOD, TREASURE) if token.name in ("Clue", "Food", "Treasure") else (token,))]
        for p in seat.battlefield:  # Xorn: each one adds one Treasure to a batch that has a Treasure (CR 614.1a)
            if replacement_effects(p.card).extra_treasure and any(t.name == "Treasure" for t in tokens):
                tokens = tokens + [TREASURE]
        for p in seat.battlefield:  # Chatterfang: each one applies once, to the tokens the one before left
            if replacement_effects(p.card).squirrels:
                tokens = tokens + [SQUIRREL] * len(tokens)
        for token in tokens:
            for _ in range(self._factor(seat, "tokens")):
                self.broadcast({"event": "token_created", "seat": seat.index, "card": token.name,
                                "type_line": token.type_line, "power": token.power, "toughness": token.toughness})
                permanent = Permanent(token, sick=True, tapped=tapped, entered_with=made)  # (made is complete before any trigger resolves)
                self._enter(seat, permanent)
                if counters:
                    self.put_counters(permanent, counters[1], counters[0])
                made.append(permanent)
        if any("Creature" in p.card.type_line for p in made):
            self.happened("tokens_created", seat)
        if made:
            self.happened("tokens_enter", seat)
        return made

    def _warp_exile(self, permanent: Permanent, owner: Seat) -> None:
        """Warp: the creature is exiled at the beginning of the next end step; its owner may cast it from exile on a later turn."""
        card = permanent.card
        self._leave_together([(permanent, "exiled")], "exile")
        if card in owner.exile:
            owner.exile_play.append((card, FOREVER))

    def leave_at_next_end_step(self, permanents: list[Permanent], reason: str, destination: str) -> None:
        """They leave the battlefield (exiled, sacrificed) as the next end step begins."""
        fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
        self.at_end_step.append((fire_turn, lambda: self._leave_together(
            [(p, reason) for p in permanents if self.on_battlefield(p)], destination)))

    def sacrifice_at_your_next_end_step_unless(self, seat: Seat, permanents: list[Permanent], cost: str) -> None:
        """Ashling, the Limitless: "At the beginning of your next end step, sacrifice it unless you pay {W}{U}{B}{R}{G}." Another player's
        end step passes it by."""
        def due() -> None:
            if self.seats[self.active] is not seat:
                self.at_end_step.append((self.turn + 1, due))
                return
            kept = [p for p in permanents if self.on_battlefield(p) and p in seat.battlefield]
            if kept and not self.pays_unless(seat, cost, kept[0].card):
                self._leave_together([(p, "sacrificed") for p in kept], "graveyard")
        self.at_end_step.append((self.turn + 1 if self.step in ("end", "cleanup") else self.turn, due))

    def copy_tokens(self, seat: Seat, sources: list[Permanent], haste: bool, exile_at_end: bool) -> None:
        """Twinflame: a token that's a copy of each of `sources`, except it has haste, exiled as the next end step begins."""
        cards = []
        for source in sources:
            cards.append(copy_of(source.card, CopyChanges(keywords=("haste",)) if haste else None, as_token=True))
        made = self.create_token_batch(seat, cards)
        if made and exile_at_end:
            fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
            self.at_end_step.append((fire_turn, lambda: self._leave_together(
                [(p, "exiled") for p in made if self.on_battlefield(p)], "exile")))

    def exile(self, permanent: Permanent) -> None:
        self._leave_battlefield(permanent, "exiled", destination="exile")

    def exile_chosen(self, seat: Seat, kind: str = "creature") -> None:
        """"Target opponent exiles a creature they control.": `seat` chooses one of its permanents of `kind` and exiles it, as for
        an edict (no targeting: hexproof and indestructible don't help). Nothing happens when it has none."""
        options = [p for p in seat.battlefield if _permanent_matches(kind, p.card)]
        if not options:
            return
        source = self.resolving_item.card.name if self.resolving_item is not None else "the ability"
        self.exile(options[seat.player.choose(EXILE_CHOICE_PROMPT(source), [self.label(p) for p in options])])

    def copies_of_creature(self, seat: Seat, original: Permanent, count: int, not_legendary: bool, exile: bool = False) -> None:
        """Orthion, Tempestra, Rionya: `count` tokens that are copies of `original` with haste (not legendary for Tempestra),
        sacrificed (or exiled, for Rionya) as the next end step begins."""
        card = copy_of(original.card, CopyChanges(keywords=("haste",), not_legendary=not_legendary), as_token=True)
        made = self.create_token_batch(seat, [card] * count)
        if made:
            self.leave_at_next_end_step(made, "exiled" if exile else "sacrificed", "exile" if exile else "graveyard")

    def goaded_copies_for_opponents(self, seat: Seat, original: Permanent) -> None:
        """Life of the Party: each opponent gets a token copy, goaded by `seat` for the rest of the game."""
        card = copy_of(original.card, as_token=True)
        for opponent in self.opponents(seat):
            for made in self.create_token_batch(opponent, [card]):
                made.goad_forever = seat

    def return_at_next_upkeep(self, dead: Permanent) -> None:
        """Phytotitan: its card comes back tapped at the beginning of its owner's next upkeep."""
        owner = self.owner_of(dead)
        card = dead.card
        self.at_owner_upkeep.append((owner, self.turn, lambda: self._return_card_tapped(owner, card)))

    def _return_card_tapped(self, owner: Seat, card: Card) -> None:
        if any(c is card for c in owner.graveyard):
            self.return_from_graveyard(GraveyardTarget(card, owner), owner, "battlefield", tapped=True)

    def put_creature_from_hand(self, seat: Seat, reduction: int) -> None:
        """Flash: put a creature card from hand onto the battlefield; sacrifice it unless its mana cost, reduced, is paid."""
        options = [c for c in _unique(seat.hand) if "Creature" in c.type_line]
        if not options:
            return
        pick = seat.player.choose(PUT_CREATURE_PROMPT, [c.name for c in options] + [NONE_TAKEN])
        if pick == len(options):
            return
        card = options[pick]
        seat.hand.remove(card)
        entering = Permanent(card, sick=True, loyalty=_starting_loyalty(card))
        self._enter(seat, entering)
        cost = cost_of(card.mana_cost).reduced(reduction) if card.mana_cost else Cost()
        paid = self._pay_cost(seat, cost) if cost.generic or cost.colored else []
        if paid is not None and (not paid or seat.player.choose(UNLESS_PROMPT(card.name), ["Pay the reduced cost", "Sacrifice it"]) == 0):
            self._spend_mana(seat, paid)
        else:
            self._leave_battlefield(entering, "sacrificed")

    def mill_then_return(self, seat: Seat, count: int, kinds: tuple[str, ...], to: str, tapped: bool, optional: bool = False) -> None:
        """Mill, then return a card of each kind from the graveyard (the player picks, among everything there; with `optional`
        ("then you may return") they may take none)."""
        self.mill(seat, count)
        for kind in kinds:
            options = [c for c in _unique(seat.graveyard) if _card_matches(kind, c)]
            if not options:
                continue
            pick = seat.player.choose(RETURN_CARD_PROMPT(kind), [c.name for c in options] + ([NONE_TAKEN] if optional else []))
            if pick < len(options):
                self.return_from_graveyard(GraveyardTarget(options[pick], seat), seat, to, tapped)

    def return_up_to_total_mana_value(self, seat: Seat, count: int, kind: str, total: int) -> None:
        """Lively Dirge: return up to `count` cards of `kind` with total mana value `total` or less from `seat`'s graveyard to the
        battlefield. The cards are chosen first and return together."""
        chosen: list[Card] = []
        remaining, left = list(seat.graveyard), total
        while len(chosen) < count:
            options = [c for c in _unique(remaining) if _card_matches(kind, c) and c.cmc <= left]
            if not options:
                break
            pick = seat.player.choose(RETURN_CARD_PROMPT(f"{kind} (mana value {left} or less left)"), [c.name for c in options] + [NONE_TAKEN])
            if pick >= len(options):
                break
            chosen.append(options[pick])
            remaining.remove(options[pick])
            left -= int(options[pick].cmc)
        for card in chosen:
            self.return_from_graveyard(GraveyardTarget(card, seat), seat, "battlefield")

    def exile_noting(self, target: Permanent, source: Permanent | None) -> None:
        """Exile `target` and remember the card on `source` ("the exiled card's owner ..."). Tokens are not remembered."""
        owner = self.owner_of(target)
        card, before = target.transformed_from or target.real_card or target.card, len(owner.exile)  # a clone's own card is what goes
        self.exile(target)
        if source is not None and not _is_token(card) and len(owner.exile) > before:
            source.exiled_with.append((owner, card))

    def imprint_dead(self, source: Permanent, dead: Permanent) -> None:
        """Mimic Vat: the card of the creature that died is exiled with `source` (if it is still in its owner's graveyard), and each
        other card exiled with `source` goes back to its owner's graveyard."""
        owner = self.owner_of(dead)
        card = dead.transformed_from or dead.card
        if not any(card is c for c in owner.graveyard):
            return
        owner.graveyard.remove(card)
        owner.exile.append(card)
        for other_owner, other in source.exiled_with:
            if any(other is c for c in other_owner.exile):
                other_owner.exile.remove(other)
                self._move_card(other_owner, other, "graveyard")
        source.exiled_with = [(owner, card)]
        self.broadcast({"event": "exiled_from_graveyard", "seat": owner.index, "cards": [card.name]})

    def copy_exiled_with(self, seat: Seat, source: Permanent, changes: CopyChanges | None = None) -> list[Permanent]:
        """Mimic Vat: a token that's a copy of the card exiled with `source` (it keeps only one, `imprint_dead`), if it is still exiled."""
        cards = [card for owner, card in source.exiled_with if any(card is c for c in owner.exile)]
        return self.create_tokens(seat, copy_of(cards[-1], changes, as_token=True), 1) if cards else []

    def exile_until_leaves(self, target: Permanent, source: Permanent | None) -> None:
        """Exile `target` until `source` leaves the battlefield. If the source is already gone, nothing
        is exiled. A token is exiled for good, since it would stop existing anyway."""
        if source is not None and not self.on_battlefield(source):
            return
        owner = self.owner_of(target)
        card, before = target.card, len(owner.exile)
        self.exile(target)
        if source is not None and not _is_token(card) and len(owner.exile) > before:  # not sent to the command zone
            source.linked_exile.append((owner, card))

    def transform(self, permanent: Permanent, by_day_night: bool = False) -> None:
        """A double-faced permanent turns over to its other face (CR 701.28); the same permanent, with its counters, damage and
        Auras. A permanent with daybound or nightbound is turned over only by the day/night rule. Anything else (a token, a
        single-faced card, a copy) is left alone."""
        if not self.on_battlefield(permanent):
            return
        front = permanent.transformed_from
        if front is None and (permanent.card.flip is None or _is_token(permanent.card)):
            return
        if not by_day_night and day_night_face(permanent.card) is not None:
            return
        seat = self.controller(permanent)
        if front is None:
            permanent.transformed_from, permanent.card = permanent.card, _checked(permanent.card.flip)
        else:
            permanent.card, permanent.transformed_from = front, None
        permanent.loyalty = _starting_loyalty(permanent.card) if "Planeswalker" in permanent.card.type_line and permanent.loyalty is None \
            else permanent.loyalty if "Planeswalker" in permanent.card.type_line else None
        self.broadcast({"event": "transformed", "seat": seat.index, "card": permanent.card.name})
        self.trigger("transformed", permanent, seat)

    def _transformed_permanent(self, card: Card, owner: Seat, tapped: bool = False) -> Permanent:
        """A new permanent that is `card` on its back face: a Saga that comes back as a creature, a werewolf that died."""
        back = _checked(card.flip)
        return Permanent(back, sick=True, tapped=tapped, loyalty=_starting_loyalty(back), owner=owner, transformed_from=card)

    def _update_day_night(self) -> None:
        """As a turn begins (CR 726.3): day becomes night if the previous turn's player cast no spells, night becomes day if they
        cast two or more."""
        if self.day_night is None or self.previous_player is None:
            return
        cast = sum(1 for turn, _ in self.previous_player.cast_log if turn == self.turn - 1)
        if self.day_night == "day" and cast == 0:
            self._set_day_night("night")
        elif self.day_night == "night" and cast >= 2:
            self._set_day_night("day")

    def _set_day_night(self, new: str) -> None:
        """It becomes day or night: every permanent with the face that goes with the other side turns over."""
        self.day_night = new
        self.broadcast({"event": "day_night", "now": new})
        for seat in self.live_seats():
            for permanent in list(seat.battlefield):
                face = day_night_face(permanent.card)
                if (new == "night" and face == "day") or (new == "day" and face == "night"):
                    self.transform(permanent, by_day_night=True)

    def flicker(self, target: Permanent, controller: Seat, when: str, to: str, under_owner: bool, transformed: bool = False,
                counters: int = 0, tapped: bool = False, counter_if: str = "") -> None:
        """Exile `target`, then return it to the battlefield (or its owner's hand) right away (`when` is "now") or as the
        next end step begins ("end_step"). A token is gone for good; it comes back under `controller`'s control if
        the card says "under your control", otherwise under its owner's, with `counters` +1/+1 counters (Daydream), and one more if
        the card is of the creature type `counter_if` (Essence Flux: "If it's a Spirit, ...": the card that returns, CR 400.7)."""
        owner = self.owner_of(target)
        card, before = target.transformed_from or target.real_card or target.card, len(owner.exile)  # a clone's own card is what goes
        if counter_if and counter_if.lower() in [t.lower() for t in subtypes_of(card)]:
            counters += 1
        self.exile(target)
        if _is_token(card) or len(owner.exile) <= before:  # a token ceases to exist; a commander went to the command zone
            return

        def bring_back() -> None:
            if card not in owner.exile:
                return
            if to == "hand":
                owner.exile.remove(card)
                owner.hand.append(card)
                self.broadcast({"event": "returned_from_exile", "seat": owner.index, "card": card.name, "to": "hand"})
            else:
                self._return_from_exile(owner if under_owner else controller, card, owner, transformed, counters, tapped)

        if when == "now":
            bring_back()
        else:
            fire_turn = self.turn + 1 if self.step in ("end", "cleanup") else self.turn
            self.at_end_step.append((fire_turn, bring_back))

    def _return_from_exile(self, seat: Seat, card: Card, owner: Seat | None = None, transformed: bool = False, counters: int = 0,
                           tapped: bool = False) -> None:
        """A card exiled "until" comes back as a new permanent under its owner's control."""
        holder = owner or seat  # the exile zone it is in belongs to its owner, who may not be the one it returns to
        if seat.lost or card not in holder.exile:
            return
        holder.exile.remove(card)
        self.broadcast({"event": "returned_from_exile", "seat": seat.index, "card": card.name})
        self._enter(seat, self._transformed_permanent(card, holder) if transformed and card.flip is not None
                    else Permanent(card, sick=True, tapped=tapped, loyalty=_starting_loyalty(card), owner=holder, extra_counters=counters))

    def exile_graveyard(self, seat: Seat) -> None:
        cards, seat.graveyard = seat.graveyard, []
        self.broadcast({"event": "graveyard_exiled", "seat": seat.index, "cards": [c.name for c in cards]})
        for card in cards:
            self._move_card(seat, card, "exile")
        if cards:
            self._left_graveyard(seat, cards)

    def counter(self, item: StackItem, exile: bool = False) -> None:
        self.stack.remove(item)
        self.broadcast({"event": "countered", "seat": item.controller.index, "card": item.card.name,
                        "ability": _shown(item.ability.text, item.card) if item.ability else None})
        if not item.ability and not item.is_copy:  # countering an ability doesn't touch its source; a copy just ends
            self._move_card(item.home, item.physical, "exile" if exile or item.exile_after else "graveyard")
        if not item.ability and self.resolving_item is not None:  # Baral: a spell or ability its controller controls countered a spell
            self.happened("countered_spell", self.resolving_item.controller)

    def exile_spell(self, item: StackItem) -> None:
        """Mindbreak Trap: the spell leaves the stack for exile, so it never resolves (a copy just stops existing). A target that left the
        stack is dropped before this (CR 608.2b)."""
        self.stack.remove(item)
        self.broadcast({"event": "exiled_spell", "seat": item.controller.index, "card": item.card.name})
        if not item.is_copy:
            self._move_card(item.home, item.physical, "exile")

    def return_spell_to_hand(self, item: StackItem) -> None:
        """Narset's Reversal: the spell leaves the stack for its owner's hand, so it never resolves (a copy just stops existing)."""
        if item not in self.stack:
            return
        self.stack.remove(item)
        self.broadcast({"event": "returned_spell", "seat": item.controller.index, "card": item.card.name})
        if not item.ability and not item.is_copy:
            self._move_card(item.home, item.physical, "hand")

    def _targets_chosen(self, item: StackItem) -> None:
        """`item` (a spell or ability) was just put on the stack with its targets: valiant, and a crime."""
        self._valiant(item)
        targets = [t for chosen in item.targets for t in (chosen if isinstance(chosen, list) else [chosen])]
        opponents = {id(seat) for seat in self.opponents(item.controller)}
        if any(id(t) in opponents or (isinstance(t, Permanent) and id(self.controller_of(t)) in opponents)
               or (isinstance(t, GraveyardTarget) and id(t.seat) in opponents) or (isinstance(t, StackItem) and id(t.controller) in opponents)
               for t in targets):  # committing a crime: targeting an opponent, anything they control or a card in their graveyard
            self.happened("commit_crime", item.controller)

    def _valiant(self, item: StackItem) -> None:
        """Valiant: "Whenever this creature becomes the target of a spell or ability you control for the first time each turn", which
        `item` (a spell or ability just put on the stack) may be."""
        for target in {id(t): t for chosen in item.targets for t in (chosen if isinstance(chosen, list) else [chosen])}.values():
            if isinstance(target, Permanent) and self.controller_of(target) is item.controller \
                    and target.triggered_turn.get("valiant") != self.turn:
                target.triggered_turn["valiant"] = self.turn
                self.trigger("valiant", target, item.controller)

    def _check_ward(self, item: StackItem) -> None:
        """Whenever a permanent with ward becomes the target of an opponent's spell or ability, a ward trigger
        goes on the stack above it (CR 702.21a)."""
        for target in item.targets:
            if not isinstance(target, Permanent):
                continue
            owner = self.controller_of(target)
            cost = self.ward_of(target)
            if owner is None or owner is item.controller or not cost:
                continue
            ability = TriggeredAbility("ward", (WardCounter(cost),), False, f"Ward {cost}")
            self.stack.append(StackItem(target.card, owner, list(ability.effects), [], ability, target, warding=item))
            self.broadcast({"event": "trigger", "seat": owner.index, "card": target.card.name,
                            "ability": ability.text, "targets": []})

    def ward_of(self, permanent: Permanent) -> str | None:
        """The ward cost the permanent has: its own, or one a static ability gives it ("Creatures you control have ward {1}")."""
        return ward_cost(permanent.card) or next((keyword.removeprefix("ward ") if keyword.startswith("ward ") else keyword[5:].capitalize()
                                                  for modifier in self.modifiers(permanent) for keyword in modifier.keywords
                                                  if keyword.startswith(("ward ", "ward\u2014"))), None)  # "ward\u2014pay 2 life": "Pay 2 life"

    def _ward_payment(self, payer: Seat, fields: dict) -> Payment | None:
        """The permanents to tap for a ward cost's mana (none if it has no mana), or None if it can't be paid. "Ward—Waterbend {4}"
        (The Unagi of Kyoshi Island): the payer's artifacts and creatures can be tapped for {1} each."""
        if not fields.get("mana_cost"):
            return Payment()
        self.payer._waterbending = bool(fields.get("waterbend"))
        try:
            return self._pay_cost(payer, cost_of(fields["mana_cost"]))
        finally:
            self.payer._waterbending = False

    def can_pay_ward(self, payer: Seat, cost_text: str) -> bool:
        fields = ward_fields(cost_text) or {}
        return (self._ward_payment(payer, fields) is not None
                and payer.life >= fields.get("life", 0) and (not fields.get("discard") or bool(payer.hand))
                and (not fields.get("sacrifice_other")
                     or any(_permanent_matches(fields["sacrifice_other"], p.card) for p in payer.battlefield)))

    def pay_ward(self, payer: Seat, cost_text: str) -> None:
        fields = ward_fields(cost_text) or {}
        self._spend_mana(payer, self._ward_payment(payer, fields) or [])
        if fields.get("life"):
            self.change_life(payer, -fields["life"])
        if fields.get("discard"):
            self.discard(payer, 1)
        if fields.get("sacrifice_other"):
            self.sacrifice(payer, fields["sacrifice_other"])

    def grant_protection_of_choice(self, permanent: Permanent, chooser: Seat) -> None:
        """"... gains protection from the color of your choice until end of turn." """
        source = self.resolving_item.card.name if self.resolving_item else permanent.card.name
        names = list(COLOR_NAMES.values())
        name = names[chooser.player.choose(PROTECTION_PROMPT(source), names)]
        self.modify_until_end_of_turn(permanent, Modifier(0, 0, frozenset({f"protection from {name}"})))

    def resolve_ward(self, cost_text: str) -> None:
        """The spell or ability that targeted a warded permanent is countered unless its controller pays."""
        ward = self.resolving_item
        item = ward.warding if ward else None
        if ward is None or item is None or item not in self.stack:
            return
        payer = item.controller
        shown = f"Pay {cost_text}" if cost_text.startswith("{") else cost_text
        if self.can_pay_ward(payer, cost_text) and payer.player.choose(WARD_PROMPT(item.card.name),
                                                                       [shown, "Don't pay"]) == 0:
            self.pay_ward(payer, cost_text)
            self.broadcast({"event": "ward_paid", "seat": payer.index, "card": ward.card.name, "cost": cost_text})
            return
        self.counter(item)

    def exile_attackers(self, victim: Seat) -> None:
        """Settle the Wreckage: "Exile all attacking creatures target player controls. That player may search their library for that many
        basic land cards, put those cards onto the battlefield tapped, then shuffle." """
        attackers = [a.attacker for a in self.combat.attacks if a.controller is victim]
        for creature in attackers:
            self.exile(creature)
        if attackers and victim.player.choose(SEARCH_OPTIONAL_PROMPT, YES_NO) == 0:
            for _ in attackers:
                self.fetch_basic_land(victim)

    def fetch_basic_land(self, seat: Seat, optional: bool = False, untap_if: "Condition | None" = None,
                         tapped: bool = True, subtypes: tuple[str, ...] | None = None, stun: bool = False) -> None:
        """Search for a basic land card; with `subtypes`, for any land card with one of those land types (Boseiju); with `stun`, it
        enters with a stun counter on it (Magmatic Hellkite)."""
        if optional and seat.player.choose(SEARCH_OPTIONAL_PROMPT, YES_NO) != 0:
            return
        basics = _unique([c for c in seat.library if (_is_searched_land(c, subtypes) if subtypes
                                                       else "Basic" in c.type_line and "Land" in c.type_line)])
        if basics:
            choice = basics[self._searcher(seat).choose(SEARCH_PROMPT, [c.name for c in basics])]
            seat.library.remove(choice)
            if not self._found(seat, choice):
                self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": choice.name, "tapped": tapped})
                land = Permanent(choice, tapped=tapped, counters={"stun": 1} if stun else {})
                self._enter(seat, land)
                if untap_if and self.condition_holds(untap_if, seat, self.resolving_source):
                    land.tapped = False
        self.rng.shuffle(seat.library)
        self._searched(seat)

    def search_for_lands(self, seat: Seat, count: int, subtypes: tuple[str, ...], battlefield: int,
                         tapped: bool, reveal: bool, basic_only: bool = False, share_type: bool = False, each_type: bool = False) -> None:
        """Search for up to `count` lands (basic lands, or any land with one of `subtypes`): the first
        `battlefield` go onto the battlefield and the rest into the hand, then the library is shuffled. With `share_type`
        every land after the first has a land type the first one has (Myriad Landscape); with `each_type` the nth land has the nth of
        `subtypes` (Krosan Verge's "a Forest card and a Plains card")."""
        to_battlefield: list[Card] = []
        to_hand: list[Card] = []
        for n in range(count):
            wanted = (subtypes[n],) if each_type else subtypes
            matches = _unique([c for c in seat.library if _is_searched_land(c, wanted) and (not basic_only or "Basic" in c.type_line)])
            if share_type and n:
                first_types = set((to_battlefield + to_hand)[0].type_line.partition("\u2014")[2].split())
                matches = [c for c in matches if first_types & set(c.type_line.partition("\u2014")[2].split())]
            if not matches:
                if each_type:
                    continue  # no Forest: the Plains is still found
                break
            onto = n < battlefield
            card = matches[self._searcher(seat).choose(SEARCH_LAND_PROMPT if onto else SEARCH_LAND_HAND_PROMPT,
                                                       [c.name for c in matches])]
            seat.library.remove(card)
            if not self._found(seat, card):
                (to_battlefield if onto else to_hand).append(card)
        self.rng.shuffle(seat.library)
        for card in to_battlefield:
            self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": card.name, "tapped": tapped})
            self._enter(seat, Permanent(card, tapped=tapped))
        for card in to_hand:
            seat.hand.append(card)
            self.broadcast({"event": "revealed" if reveal else "searched", "seat": seat.index,
                            **({"card": card.name} if reveal else {"found": True, "to": "hand"})}, skip=None if reveal else seat)
            if not reveal:
                seat.player.notify({"event": "searched", "seat": seat.index, "found": True, "to": "hand", "card": card.name})
        if not (to_battlefield or to_hand):
            self.broadcast({"event": "searched", "seat": seat.index, "found": False})
        self._searched(seat)

    def sacrifice_lands_then_search(self, seat: Seat) -> None:
        """Scapeshift: sacrifice any number of lands, then search for up to that many land cards and put them onto the battlefield tapped."""
        name = self.resolving_item.card.name if self.resolving_item is not None else ""
        lands = sum("Land" in p.card.type_line for p in seat.battlefield)
        wanted = seat.player.choose(SCAPESHIFT_PROMPT(name), [str(n) for n in range(lands + 1)])
        gone = self.sacrifice(seat, "land", wanted) if wanted else []
        self.search_for_lands(seat, len(gone), ("*",), len(gone), True, False)

    def exile_top_of_other(self, seat: Seat, victim: Seat, count: int = 1, free: bool = False, forever: bool = False,
                           any_mana: bool = False, spells_only: bool = False, choose_one: bool = False, next_turn: bool = False) -> None:
        """Ragavan: exile the top card of `victim`'s library; `seat` may cast it until the turn ends. Fallen Shinobi: the top `count`,
        played without paying their mana costs (`free`). Brainstealer Dragon: for as long as it remains exiled (`forever`), with mana as
        though of any color (`any_mana`); Stolen Strategy: spells only, not a land (`spells_only`). You Find Some Prisoners: only the card
        `seat` chooses (`choose_one`), until the end of its next turn (`next_turn`)."""
        cards = victim.library[:count]
        chosen = cards[seat.player.choose(CHOOSE_EXILED_PROMPT, [c.name for c in cards])] if choose_one and len(cards) > 1 else None
        until = FOREVER if forever else self.turn + ((seat.index - self.active) % len(self.seats) or len(self.seats)) if next_turn else self.turn
        for card in cards:
            victim.library.remove(card)
            seat.exile.append(card)
            seat.borrowed.append((card, victim))
            if not (spells_only and is_land(card)) and (chosen is None or card is chosen):
                seat.exile_play.append((card, until))
            if free:
                seat.exile_free.append(card)
            if any_mana:
                seat.exile_any_mana.append(card)
            self.broadcast({"event": "exiled_from_library", "seat": victim.index, "cards": [card.name], "may_play": True})

    def exile_top_of_each_cast_free(self, seat: Seat) -> None:
        """Etali, Primal Storm: exile the top card of each library; `seat` may cast any number of the spells among them free."""
        exiled = []
        for owner in self.turn_order_from_active():
            if owner.library:
                card = owner.library.pop(0)
                owner.exile.append(card)
                exiled.append((owner, card))
                self.broadcast({"event": "exiled_from_library", "seat": owner.index, "cards": [card.name], "may_play": True})
        while True:
            options = [(o, c) for o, c in exiled if not is_land(c) and any(x is c for x in o.exile)]
            if not options:
                return
            choice = seat.player.choose(CAST_FREE_PROMPT, [c.name for _, c in options] + [NONE_TAKEN])
            if choice >= len(options):
                return
            owner, card = options[choice]
            self._cast(seat, card, owner.exile, free=True)
            exiled = [(o, c) for o, c in exiled if c is not card]

    def connive(self, seat: Seat, permanent: Permanent) -> None:
        """Connive: draw a card, then discard a card; if it wasn't a land the creature gets a +1/+1 counter."""
        self.draw(seat, 1)
        if not seat.hand:
            return
        card = seat.hand.pop(seat.player.choose(DISCARD_CARD_PROMPT, [c.name for c in seat.hand]))
        self.broadcast({"event": "discard", "seat": seat.index, "card": card.name})
        self._discard_into_zone(seat, card)
        self._discarded(seat, card)
        if not is_land(card) and self.on_battlefield(permanent):
            self.put_counters(permanent, "+1/+1", 1)

    def amass(self, seat: Seat, count: int, kind: str) -> None:
        """Amass N: N +1/+1 counters on an Army you control (a 0/0 black Army token first, if you control none); it is also `kind`."""
        armies = [p for p in seat.battlefield if "Army" in subtypes_of(p.card)]
        if not armies:
            armies = self.create_tokens(seat, Card(name=f"{kind or 'Army'} Army", type_line="Token Creature \u2014 Army", colors=("B",),
                                                   power="0", toughness="0"), 1)
        army = armies[0] if len(armies) == 1 else armies[seat.player.choose(AMASS_PROMPT, [self.label(p) for p in armies])]
        if kind and kind not in army.card.type_line.split():
            army.card = dataclasses.replace(army.card, type_line=f"{army.card.type_line} {kind}")
        self.put_counters(army, "+1/+1", count)

    def imprint_from_hand(self, seat: Seat, source: Permanent, instant_max_mv: int | None = None) -> None:
        """Chrome Mox: exile a nonartifact, nonland card from the hand and keep it with `source` (its colors are the mana).
        Isochron Scepter: an instant card with mana value `instant_max_mv` or less instead."""
        if instant_max_mv is None:
            options = [c for c in seat.hand if "Artifact" not in c.type_line and not is_land(c)]
        else:
            options = [c for c in seat.hand if "Instant" in c.type_line and c.cmc <= instant_max_mv]
        if not options:
            return
        card = options[seat.player.choose(IMPRINT_PROMPT, [c.name for c in options])]
        seat.hand.remove(card)
        self._move_card(seat, card, "exile")
        source.exiled_with.append((seat, card))
        self.broadcast({"event": "imprint", "seat": seat.index, "card": card.name})

    def add_devotion_mana(self, seat: Seat) -> None:
        """Nyx Lotus: choose a color; add that much mana of it as your devotion to it."""
        names = {"White": "W", "Blue": "U", "Black": "B", "Red": "R", "Green": "G"}
        color = names[list(names)[seat.player.choose(MANA_COLOR_PROMPT, list(names))]]
        self.add_mana(seat, (frozenset(color),) * self.evaluate(Amount("devotion", color), seat))

    def look_top_take_chosen(self, seat: Seat, source: Permanent | None, creature: bool) -> None:
        """Look at the top card; if it is of the type `source` chose (and a creature card, for Herald's Horn), `seat` may take it."""
        if source is None or not seat.library:
            return
        top = seat.library[0]
        if source.chosen_type not in subtypes_of(top) or (creature and "Creature" not in top.type_line):
            return
        if seat.player.choose(REVEAL_CHOSEN_PROMPT(top.name), YES_NO) == 0:
            seat.library.pop(0)
            seat.hand.append(top)
            self.broadcast({"event": "revealed", "seat": seat.index, "card": top.name})

    def reveal_top_land_or_draw(self, seat: Seat, scry: int, tapped: bool, to_hand: bool = False) -> None:
        """Scry, then reveal the top card: a land goes onto the battlefield, anything else is drawn (or, `to_hand`, put into the hand:
        not a draw, CR 121.1)."""
        self.scry(seat, scry)
        if to_hand and not seat.library:
            return
        if not seat.library:
            seat.drew_from_empty = True  # nothing to reveal, so the "otherwise" draw comes up empty
            return
        card = seat.library[0]
        self.broadcast({"event": "revealed", "seat": seat.index, "card": card.name})
        if "Land" in card.type_line:
            seat.library.pop(0)
            self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": card.name, "tapped": tapped})
            self._enter(seat, Permanent(card, tapped=tapped))
        elif to_hand:
            seat.hand.append(seat.library.pop(0))
        else:
            self.draw(seat, 1)

    def scry(self, seat: Seat, count: int) -> None:
        """Look at the top `count` cards and put any of them on the bottom; the rest stay on top in
        their order. Only the scrying player sees the cards."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        kept, bottom = [], []
        for card in top:
            choice = seat.player.choose(SCRY_PROMPT(card.name), [KEEP_ON_TOP, PUT_ON_BOTTOM])
            (kept if choice == 0 else bottom).append(card)
        seat.library = self._ordered(seat, kept) + seat.library + bottom
        self.broadcast({"event": "scry", "seat": seat.index, "count": len(top)}, skip=seat)
        seat.player.notify({"event": "scry", "seat": seat.index, "count": len(top), "bottom": [c.name for c in bottom]})
        if top:  # CR 701.22b: scry 0 is no scry event
            self.happened("scried", seat)

    def _ordered(self, seat: Seat, cards: list[Card]) -> list[Card]:
        """Let the player choose the order of the cards they keep on top (first asked goes on top)."""
        cards, ordered = list(cards), []
        while len(cards) > 1:
            ordered.append(cards.pop(seat.player.choose(ORDER_TOP_PROMPT, [c.name for c in cards])))
        return ordered + cards

    def _devour(self, seat: Seat, permanent: Permanent) -> None:
        """Devour N: sacrifice any number of other creatures as it enters; it gets N +1/+1 counters for each."""
        eaten = 0
        while True:
            options = [p for p in seat.battlefield if "Creature" in p.card.type_line and p is not permanent]
            if not options:
                break
            pick = seat.player.choose(DEVOUR_PROMPT(permanent.card.name), [self.label(p) for p in options] + [DEVOUR_DONE])
            if pick == len(options):
                break
            self._leave_together([(options[pick], "sacrificed")])
            eaten += 1
        if eaten:
            permanent.counters[PLUS] = permanent.counters.get(PLUS, 0) + eaten * devour(permanent.card)
            self.broadcast({"event": "devoured", "seat": seat.index, "card": permanent.card.name, "creatures": eaten})


    def living_weapon(self, equipment: Permanent, token: Card | None = None) -> None:
        """Create a 0/0 black Phyrexian Germ token (Job select: `token`, a 1/1 Hero) and attach the Equipment to it."""
        seat = self.controller_of(equipment)
        if seat is None:
            return
        token = token or GERM
        germ = Permanent(token, sick=True)
        self.broadcast({"event": "token_created", "seat": seat.index, "card": token.name, "type_line": token.type_line,
                        "power": token.power, "toughness": token.toughness})
        self._enter(seat, germ)
        self.attach(equipment, germ)

    def villainous_choice(self, seat: Seat, facing: Seat, labels: tuple[str, str], options: tuple[tuple, tuple]) -> None:
        """`facing` faces a villainous choice from `seat` (CR 701.56): they choose one of the two options, which then happens, "they" and
        "that player" being `facing`."""
        pick = facing.player.choose(VILLAINOUS_PROMPT(_checked(self.resolving_item).card.name if self.resolving_item else ""), list(labels))
        self.broadcast({"event": "villainous_choice", "seat": facing.index, "choice": labels[pick]})
        for effect in options[pick]:
            effect.resolve(self, seat, facing)

    def exile_until_nonland_may_cast(self, seat: Seat, owner: Seat) -> None:
        """Ensnared by the Mara: `owner` exiles cards from the top of their library until they exile a nonland card; `seat` may cast that
        card without paying its mana cost. The exiled cards stay exiled."""
        found = None
        while owner.library and found is None:
            card = owner.library.pop(0)
            owner.exile.append(card)
            found = None if is_land(card) else card
        if found is not None and seat.player.choose(CASCADE_PROMPT(found.name), YES_NO) == 0:
            self._cast(seat, found, owner.exile, free=True)

    def exile_top_damage_by_value(self, owner: Seat, count: int) -> None:
        """Ensnared by the Mara: `owner` exiles the top `count` cards of their library and is dealt damage equal to their total mana value
        by the resolving spell."""
        exiled = owner.library[:count]
        del owner.library[:count]
        owner.exile.extend(exiled)
        self.broadcast({"event": "exiled_from_library", "seat": owner.index, "cards": [c.name for c in exiled], "may_play": False})
        if total := sum(int(c.cmc) for c in exiled):
            self.damage(owner, total, source=self.resolving_source)

    def cascade(self, seat: Seat, value: int | None, kind: str = "nonland", owner: Seat | None = None, reveal: bool = False) -> None:
        """Exile cards from the top of the library until a nonland card that costs less than `value` is exiled; the
        player may cast it for free, and the rest go to the bottom of the library in a random order. Jodah, the Unifier: a `kind`
        "legendary nonland" card; Gríma, Saruman's Footman: an "instant or sorcery" card from `owner`'s library, with no cap.
        `reveal` (Treasure Keeper: "reveal cards ... until you reveal"): nothing is exiled, the card is cast from the library."""
        owner = owner or seat
        passed: list[Card] = []
        found = None
        while owner.library:
            card = owner.library.pop(0)
            if not is_land(card) and (value is None or card.cmc < value) and (kind == "nonland" or _card_matches(kind, card)):
                found = card
                break
            passed.append(card)
        self.broadcast({"event": "cascade", "seat": owner.index, "exiled": len(passed) + (found is not None),
                        **({"card": found.name} if found else {})})
        if found is not None:
            zone = owner.library if reveal else owner.exile
            if reveal:
                zone.insert(0, found)
            else:
                zone.append(found)
            if seat.player.choose(CASCADE_PROMPT(found.name), YES_NO) == 0:
                self._cast(seat, found, zone, free=True)
            if any(c is found for c in zone):  # not cast: it goes to the bottom too
                del zone[next(i for i, c in enumerate(zone) if c is found)]
                passed.append(found)
        self.rng.shuffle(passed)
        owner.library += passed

    def discover(self, seat: Seat, value: int) -> None:
        """Discover `value` (CR 701.57): exile cards from the top of the library until a nonland card with mana value `value` or less is
        exiled; cast it without paying its mana cost, or else put it into the hand. The rest go on the bottom in a random order."""
        passed: list[Card] = []
        found = None
        while seat.library:
            card = seat.library.pop(0)
            if not is_land(card) and card.cmc <= value:
                found = card
                break
            passed.append(card)
        self.broadcast({"event": "discover", "seat": seat.index, "exiled": len(passed) + (found is not None),
                        **({"card": found.name} if found else {})})
        if found is not None:
            seat.exile.append(found)
            if not self._cast_barred(seat, found) and seat.player.choose(DISCOVER_PROMPT(found.name), YES_NO) == 0:
                self._cast(seat, found, seat.exile, free=True)
            if found in seat.exile:  # not cast: into the hand (CR 701.57a)
                seat.exile.remove(found)
                seat.hand.append(found)
        self.rng.shuffle(passed)
        seat.library += passed

    def _delve_max(self, seat: Seat, card: Card) -> int:
        """Delve: how many cards in the graveyard could help pay for `card` (one for each generic mana)."""
        if not has_keyword(card, "delve"):
            return 0
        cost = parse_cost(card.mana_cost)
        return min(len(seat.graveyard), cost.generic) if cost is not None else 0

    def put_attacking_from_hand(self, seat: Seat, defender: Seat, types: tuple[str, ...]) -> None:
        """Kaalia of the Vast: a creature card of one of `types` from the hand enters tapped and attacking `defender`."""
        options = [c for c in _unique(seat.hand) if "Creature" in c.type_line and any(t in c.type_line for t in types)]
        if not options or self.combat is None:
            return
        card = options[seat.player.choose(PUT_ATTACKING_PROMPT, [c.name for c in options])]
        seat.hand.remove(card)
        entering = Permanent(card, sick=True, tapped=True, loyalty=_starting_loyalty(card))
        self._enter(seat, entering)
        self.combat.add_attacker(entering, seat, defender)
        self.broadcast({"event": "attack", "seat": seat.index, "card": card.name, "defender": defender.index})

    def _add_delayed_mana(self, seat: Seat) -> None:
        """Mana Drain: {C} for the spell it countered arrives at the beginning of your next main phase."""
        if seat.delayed_mana:
            self.add_mana(seat, (frozenset("C"),) * seat.delayed_mana)
            seat.delayed_mana = 0

    def shuffle_from_graveyard(self, seat: Seat, count: int) -> None:
        """Stream of Thought: `seat` shuffles up to `count` cards of its choice from its graveyard into its library."""
        chosen: list[Card] = []
        while len(chosen) < count:
            options = [c for c in seat.graveyard if not any(c is x for x in chosen)]
            if not options:
                break
            pick = seat.player.choose(SHUFFLE_BACK_PROMPT, [c.name for c in options] + [DONE])
            if pick == len(options):
                break
            chosen.append(options[pick])
        for card in chosen:
            seat.graveyard = [c for c in seat.graveyard if c is not card]
            seat.library.append(card)
        if chosen:
            self._left_graveyard(seat, chosen)
        self.rng.shuffle(seat.library)

    def put_second_or_bottom(self, permanent: Permanent) -> None:
        """Deem Inferior: the permanent's owner chooses second from the top of their library or the bottom."""
        owner = self.owner_of(permanent)
        pick = owner.player.choose(SECOND_OR_BOTTOM_PROMPT(permanent.card.name), ["Second from the top", "On the bottom"])
        self._leave_together([(permanent, "returned")], destination="library_second" if pick == 0 else "library")

    def put_on_library_top(self, permanent: Permanent) -> None:
        """Sensei's Divining Top: the permanent goes on top of its owner's library (a token just ceases to exist)."""
        self._leave_together([(permanent, "returned")], destination="library_top")

    def guff_rewrites_history(self, seat: Seat, permanents: list[Permanent]) -> None:
        """Guff Rewrites History: the owners of `permanents` shuffle them into their libraries; each player who controlled one exiles
        cards from the top of their library until a nonland card, puts the rest on the bottom in a random order, and may cast that card
        without paying its mana cost (in turn order)."""
        controllers = []
        for permanent in permanents:
            if self.on_battlefield(permanent):
                controllers.append(self.controller(permanent))
                owner = self.owner_of(permanent)
                self._leave_together([(permanent, "returned")], destination="library")
                self.rng.shuffle(owner.library)
        found: list[tuple[Seat, Card]] = []
        for player in [p for p in self.turn_order_from_active() if p in controllers]:
            passed: list[Card] = []
            while player.library:
                card = player.library.pop(0)
                if not is_land(card):
                    player.exile.append(card)
                    found.append((player, card))
                    break
                passed.append(card)
            self.rng.shuffle(passed)
            player.library.extend(passed)
        for player, card in found:
            if player.player.choose(CASCADE_PROMPT(card.name), YES_NO) == 0:
                self._cast(player, card, player.exile, free=True)

    def chaos_warp(self, permanent: Permanent) -> None:
        """Its owner shuffles it into their library, reveals the top card and puts it onto the battlefield if it is a
        permanent card (an Aura stays on top: it would have nothing to enchant)."""
        owner = self.owner_of(permanent)
        self._leave_together([(permanent, "returned")], destination="library")
        self.rng.shuffle(owner.library)
        if not owner.library:
            return
        top = owner.library[0]
        self.broadcast({"event": "revealed", "seat": owner.index, "card": top.name})
        if _is_permanent(top) and not aura_kind(top):
            owner.library.pop(0)
            self._enter(owner, Permanent(top, sick=True, loyalty=_starting_loyalty(top)))

    def _pay_upkeep_costs(self, seat: Seat) -> None:
        """Cumulative upkeep: an age counter, then pay the cost once for each counter or sacrifice the permanent."""
        for permanent in list(seat.battlefield):
            if permanent.echo_pending and (echo := echo_cost(permanent.card)):  # Echo: pay once, or sacrifice it
                permanent.echo_pending = False
                paid = self._pay_cost(seat, cost_of(echo))
                if paid is not None and seat.player.choose(UPKEEP_PROMPT(permanent.card.name), YES_NO) == 0:
                    self._spend_mana(seat, paid)
                else:
                    self._leave_battlefield(permanent, "sacrificed")
                continue
            base = cumulative_upkeep(permanent.card)
            if not base:
                continue
            permanent.counters["age"] = permanent.counters.get("age", 0) + 1
            cost = parse_cost(base * permanent.counters["age"])
            tapped = self._pay_cost(seat, cost) if cost is not None else None
            if tapped is not None and seat.player.choose(UPKEEP_PROMPT(permanent.card.name), YES_NO) == 0:
                self._spend_mana(seat, tapped)
                self.broadcast({"event": "upkeep_paid", "seat": seat.index, "card": permanent.card.name,
                                "age": permanent.counters["age"]})
            else:
                self._leave_battlefield(permanent, "sacrificed")

    def rearrange_top(self, seat: Seat, count: int, may_shuffle: bool) -> None:
        """Ponder: look at the top `count` cards, put them back in any order, and maybe shuffle the library."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        seat.library = self._ordered(seat, top) + seat.library
        self.broadcast({"event": "looked", "seat": seat.index, "count": len(top)}, skip=seat)
        if may_shuffle and seat.player.choose(SHUFFLE_PROMPT, YES_NO) == 0:
            self.rng.shuffle(seat.library)

    def put_back_from_hand(self, seat: Seat, count: int, bottom: bool = False) -> None:
        """Brainstorm: choose cards from your hand and put them on top of your library in the order you choose (on the bottom: Jace,
        Multiverse Architect)."""
        chosen: list[Card] = []
        for _ in range(min(count, len(seat.hand))):
            card = seat.hand[seat.player.choose(PUT_BACK_PROMPT, [c.name for c in seat.hand])]
            seat.hand.remove(card)
            chosen.append(card)
        seat.library = seat.library + chosen if bottom else self._ordered(seat, chosen) + seat.library
        self.broadcast({"event": "put_back", "seat": seat.index, "count": len(chosen)})

    def bottom_any_from_hand(self, seat: Seat) -> int:
        """Valakut Awakening: put any number of cards from your hand on the bottom of your library (one at a time, until DONE); how
        many went."""
        chosen: list[Card] = []
        while seat.hand:
            pick = seat.player.choose(BOTTOM_FROM_HAND_PROMPT, [c.name for c in seat.hand] + [DONE])
            if pick >= len(seat.hand):
                break
            chosen.append(seat.hand.pop(pick))
        seat.library = seat.library + chosen
        self.broadcast({"event": "put_back", "seat": seat.index, "count": len(chosen)})
        return len(chosen)

    def look_at_top(self, seat: Seat, count: int, card_type: str | None, to: str = "hand", take: int = 1, rest: str = "bottom") -> None:
        """Look at the top `count` cards: take one (or `take`) into the hand (a card of `card_type` if given, and then
        only if the player wants it), or put it onto the battlefield (`to`); the rest go to the bottom in a random order, or into
        the graveyard (`rest`, Glimpse the Future)."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        taken: list[Card] = []
        each_type = card_type == EACH_CARD_TYPE  # Atraxa: "For each card type, you may put a card of that type ... into your hand."
        for kind in CARD_TYPES if each_type else [card_type] * take:
            matches = _unique([c for c in top if (kind is None or _card_matches(kind, c))
                               and not (to == "battlefield" and self.caged(c))])  # Grafdigger's Cage
            if not matches:
                if each_type:
                    continue
                break
            options = [c.name for c in matches] + ([NONE_TAKEN] if kind else [])
            choice = seat.player.choose(LOOK_PROMPT, options) if len(options) > 1 else 0
            if choice >= len(matches):
                if each_type:
                    continue
                break
            card = matches[choice]
            top.remove(card)
            taken.append(card)
            if to == "battlefield":
                self.put_onto_battlefield(seat, card)
            else:
                seat.hand.append(card)
        if rest == "graveyard":
            for card in top:
                self._move_card(seat, card, "graveyard")
                self.broadcast({"event": "milled", "seat": seat.index, "card": card.name})
        else:
            self.rng.shuffle(top)
            seat.library += top
        looked = len(top) + len(taken)
        self.broadcast({"event": "looked", "seat": seat.index, "count": looked,
                        **({"card": taken[0].name} if taken and card_type else {})}, skip=seat)
        seat.player.notify({"event": "looked", "seat": seat.index, "count": looked,
                            "card": taken[0].name if taken else None})

    def _can_put_attachment(self, seat: Seat, card: Card) -> bool:
        """Whether an Aura or Equipment card could be put onto the battlefield (an Aura needs something to enchant)."""
        if "Equipment" in card.type_line:
            return True
        return "Aura" in card.type_line and bool(self.target_options(aura_kind(card) or "creature", seat, source_qualities(card)))

    def put_attachment_onto_battlefield(self, seat: Seat, card: Card) -> None:
        """Put an Aura or Equipment card (already out of its zone) onto the battlefield without casting it. An Aura enters
        attached to what `seat` chooses; an Equipment may then be attached to a creature `seat` controls."""
        self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": card.name, "tapped": False})
        if "Aura" in card.type_line:
            options = self.target_options(aura_kind(card) or "creature", seat, source_qualities(card))
            host = options[seat.player.choose(f"Enchant which permanent with {card.name}? ", [n for n, _ in options])
                           if len(options) > 1 else 0][1]
            self._enter(seat, self._aura_on(card, host, owner=seat))
            self.broadcast({"event": "attached", "card": card.name, "to": host.card.name})
            return
        equipment = Permanent(card, sick=True, owner=seat)
        self._enter(seat, equipment)
        creatures = [p for p in seat.battlefield if "Creature" in p.card.type_line and p is not equipment]
        if creatures:
            pick = seat.player.choose(EQUIP_PROMPT(card.name), [self.label(p) for p in creatures] + [DECLINE])
            if pick < len(creatures):
                self.attach(equipment, creatures[pick])

    def look_and_put_attachment(self, seat: Seat, count: int) -> None:
        """Armored Skyhunter: look at the top `count` cards; you may put an Aura or Equipment card from among them onto the
        battlefield; the rest go to the bottom in a random order."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        options = _unique([c for c in top if self._can_put_attachment(seat, c)])
        if options:
            choice = seat.player.choose(PUT_ATTACHMENT_PROMPT, [c.name for c in options] + [NONE_TAKEN])
            if choice < len(options):
                top.remove(options[choice])
                self.put_attachment_onto_battlefield(seat, options[choice])
        self.rng.shuffle(top)
        seat.library += top
        self.broadcast({"event": "looked", "seat": seat.index, "count": len(top)}, skip=seat)

    def cast_exiled_with_free(self, seat: Seat, source: Permanent, bottom_after: bool) -> None:
        """Quintorius: you may cast a card exiled with `source` without paying its mana cost (this turn; it is done as the ability
        resolves). A spell that would go to a graveyard goes to the bottom of its owner's library when `bottom_after`."""
        options = [(owner, card) for owner, card in source.exiled_with if any(c is card for c in owner.exile)]
        if not options:
            return
        pick = seat.player.choose(CHOOSE_EXILED_WITH_PROMPT, [card.name for _, card in options] + [NONE_TAKEN])
        if pick >= len(options):
            return
        owner, card = options[pick]
        source.exiled_with = [pair for pair in source.exiled_with if pair[1] is not card]
        self._cast(seat, card, owner.exile, free=True, bottom_after=bottom_after)

    def each_player_exiles_graveyard_card(self, starting: Seat) -> int:
        """Augusta, Order Returned: each player exiles a card from their graveyard (their choice); returns how many of the cards
        exiled were nonland."""
        nonland = 0
        for seat in [s for s in self._turn_order(starting.index) if not s.lost]:
            if not seat.graveyard:
                continue
            card = seat.graveyard[seat.player.choose(EXILE_COST_PROMPT, [c.name for c in seat.graveyard])]
            self.exile_card_from_graveyard(seat, card, False)
            nonland += "Land" not in card.type_line
        return nonland

    def class_level_up(self, permanent: Permanent) -> None:
        """A Class gains its next level: it reads as the abilities of that level from now on."""
        if permanent.real_card is None or not self.on_battlefield(permanent):
            return
        permanent.level += 1
        permanent.card = class_view(permanent.real_card, permanent.level)
        self.broadcast({"event": "class_level", "seat": self.controller(permanent).index, "card": permanent.real_card.name,
                        "level": permanent.level})
        if permanent.level in (2, 3):  # Stormchaser's Talent: "When this Class becomes level 2, ..."
            self.trigger("class_level_2" if permanent.level == 2 else "class_level_3", permanent, self.controller(permanent))

    def put_exiled_with_into_graveyard(self, seat: Seat, source: Permanent) -> Card | None:
        """Currency Converter: a card exiled with `source` (the player chooses) goes to its owner's graveyard; returns it."""
        options = [(owner, card) for owner, card in source.exiled_with if any(c is card for c in owner.exile)]
        if not options:
            return None
        pick = 0 if len(options) == 1 else seat.player.choose(CHOOSE_EXILED_WITH_PROMPT, [card.name for _, card in options])
        owner, card = options[pick]
        owner.exile = [c for c in owner.exile if c is not card]
        source.exiled_with = [pair for pair in source.exiled_with if pair[1] is not card]
        self._move_card(owner, card, "graveyard")
        return card

    def phase_out(self, permanent: Permanent) -> None:
        """The permanent, and every Aura and Equipment attached to it, phase out: they are not on the battlefield (nothing leaves it) until
        their controller's next untap step, when they come back as the same objects."""
        seat = self.controller_of(permanent)
        if seat is None:
            return
        together = [permanent] + [a for s in self.seats for a in s.battlefield if a.attached_to is permanent]
        for one in together:
            holder = self.controller(one)
            holder.battlefield = [p for p in holder.battlefield if p is not one]
            holder.phased_out.append(one)
        left = {id(p) for p in together}
        self.combat.attacks = [a for a in self.combat.attacks if id(a.attacker) not in left]
        self.broadcast({"event": "phased_out", "seat": seat.index, "card": permanent.card.name})

    def create_attached_token(self, seat: Seat, token: Card, host: Permanent) -> None:
        """An Aura token created attached to `host`, under `seat`'s control."""
        self.broadcast({"event": "token_created", "seat": seat.index, "card": token.name, "type_line": token.type_line,
                        "power": token.power, "toughness": token.toughness})
        self._enter(seat, Permanent(token, sick=True, attached_to=host, owner=seat))

    def tragic_arrogance(self, chooser: Seat) -> None:
        """Tragic Arrogance: `chooser` picks, from each player's permanents, an artifact, a creature, an enchantment and a planeswalker
        to keep; every other nonland permanent is sacrificed."""
        keep: list[Permanent] = []
        for seat in self.turn_order_from_active():
            for kind in ("Artifact", "Creature", "Enchantment", "Planeswalker"):
                options = [p for p in seat.battlefield if kind in p.card.type_line]
                if options:
                    pick = 0 if len(options) == 1 else chooser.player.choose(f"Choose a {kind.lower()} {seat.name} keeps", [self.label(p) for p in options])
                    keep.append(options[pick])
        doomed = [p for s in self.live_seats() for p in s.battlefield if "Land" not in p.card.type_line and not any(p is k for k in keep)]
        self._leave_together([(p, "sacrificed") for p in doomed])

    def may_return_permanent_card(self, seat: Seat, other_than: list[Card]) -> None:
        """Deadly Brew: you may return a permanent card from your graveyard to your hand, another one than `other_than`."""
        options = _unique([c for c in seat.graveyard if _is_permanent(c) and not any(c is o for o in other_than)])
        if not options:
            return
        pick = seat.player.choose(RETURN_CHOSEN_PROMPT, [c.name for c in options] + [NONE_TAKEN])
        if pick < len(options):
            self.return_from_graveyard(GraveyardTarget(options[pick], seat), seat, "hand")

    def reveal_lands(self, seat: Seat, count: int, until_lands: bool, untap_if: "Condition | None") -> None:
        """Animist's Awakening and Open the Way: reveal the top `count` cards (or cards until `count` lands); the lands go onto the
        battlefield tapped (untapped, if `untap_if` holds), the rest to the bottom of the library in a random order."""
        revealed, found = [], []
        while seat.library and (len(found) < count if until_lands else len(revealed) + len(found) < count):
            card = seat.library.pop(0)
            (found if "Land" in card.type_line else revealed).append(card)
        self.broadcast({"event": "revealed", "seat": seat.index, "count": len(found) + len(revealed),
                        "cards": [c.name for c in found + revealed]})
        entered = []
        for card in found:
            self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": card.name, "tapped": True})
            permanent = Permanent(card, tapped=True)
            self._enter(seat, permanent)
            entered.append(permanent)
        if untap_if is not None and self.condition_holds(untap_if, seat, self.resolving_source):
            for permanent in entered:
                permanent.tapped = False
        self.rng.shuffle(revealed)
        seat.library += revealed

    def reveal_until_aura(self, seat: Seat) -> None:
        """Songbirds' Blessing: reveal cards from the top until an Aura; you may put it onto the battlefield, else it goes to
        your hand; the rest go to the bottom in a random order."""
        revealed, aura = [], None
        while seat.library:
            card = seat.library.pop(0)
            if "Aura" in card.type_line:
                aura = card
                break
            revealed.append(card)
        self.broadcast({"event": "revealed", "seat": seat.index, "card": aura.name if aura else None,
                        "count": len(revealed) + (aura is not None)})
        if aura is not None:
            if self._can_put_attachment(seat, aura) and seat.player.choose(PUT_ATTACHMENT_PROMPT(f": {aura.name}?"), YES_NO) == 0:
                self.put_attachment_onto_battlefield(seat, aura)
            else:
                seat.hand.append(aura)
        self.rng.shuffle(revealed)
        seat.library += revealed

    def reveal_until_put(self, seat: Seat, kind: str) -> None:
        """Jace, Multiverse Architect: reveal cards from the top until one of `kind`, which is put onto the battlefield; the rest go to the
        bottom in a random order."""
        revealed, found = [], None
        while seat.library:
            card = seat.library.pop(0)
            if _card_matches(kind, card):
                found = card
                break
            revealed.append(card)
        self.broadcast({"event": "revealed", "seat": seat.index, "card": found.name if found else None, "count": len(revealed) + (found is not None)})
        if found is not None:
            self.put_onto_battlefield(seat, found)
        self.rng.shuffle(revealed)
        seat.library += revealed

    def exile_top_cast_aura(self, seat: Seat, count: int) -> None:
        """Herald of Amity: exile the top `count` cards; you may cast an Aura spell from among them without paying its mana
        cost; the rest (the Aura too, if it wasn't cast) go to the bottom of the library in a random order."""
        exiled = self.exile_top(seat, count, None)
        auras = _unique([c for c in exiled if "Aura" in c.type_line])
        if auras:
            choice = seat.player.choose(CAST_FREE_PROMPT, [c.name for c in auras] + [NONE_TAKEN])
            if choice < len(auras):
                self._cast(seat, auras[choice], seat.exile, free=True)
        rest = [c for c in exiled if any(c is e for e in seat.exile)]
        for card in rest:
            seat.exile = [e for e in seat.exile if e is not card]
        self.rng.shuffle(rest)
        seat.library += rest

    def return_attachment_to(self, seat: Seat, host: Permanent) -> None:
        """Forum Filibuster: return up to one Aura or Equipment card from `seat`'s graveyard to the battlefield attached to
        `host` (an Aura only if it could enchant it)."""
        def fits(card: Card) -> bool:
            if "Equipment" in card.type_line:
                return True
            return "Aura" in card.type_line and any(
                p is host for _, p in self.target_options(aura_kind(card) or "creature", seat, source_qualities(card)))
        options = _unique([c for c in seat.graveyard if fits(c)])
        if not options:
            return
        choice = seat.player.choose(RETURN_CHOSEN_PROMPT, [c.name for c in options] + [NONE_TAKEN])
        if choice >= len(options):
            return
        card = options[choice]
        seat.graveyard.remove(card)
        self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": "battlefield"})
        self._left_graveyard(seat, [card])
        self._enter(seat, Permanent(card, sick=True, attached_to=host, owner=seat))
        self.broadcast({"event": "attached", "card": card.name, "to": host.card.name})

    def look_and_put_permanents(self, seat: Seat, count: int, total_mv: int) -> None:
        """Ao, the Dawn Sky: look at the top `count` cards; put any number of nonland permanent cards with total mana value
        `total_mv` or less from among them onto the battlefield; the rest go to the bottom in a random order."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        left = total_mv
        while True:
            options = _unique([c for c in top if "Land" not in c.type_line and c.cmc <= left and not self.caged(c)  # (Grafdigger's Cage)
                               and _card_matches("permanent", c) and ("Aura" not in c.type_line or self._can_put_attachment(seat, c))])
            if not options:
                break
            choice = seat.player.choose(PUT_PERMANENT_PROMPT(f" (mana value {left} or less left)"), [c.name for c in options] + [NONE_TAKEN])
            if choice >= len(options):
                break
            card = options[choice]
            top.remove(card)
            left -= int(card.cmc)
            if "Aura" in card.type_line:
                self.put_attachment_onto_battlefield(seat, card)
            else:
                self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": card.name, "tapped": False})
                self._enter(seat, Permanent(card, sick=True, loyalty=_starting_loyalty(card)))
        self.rng.shuffle(top)
        seat.library += top
        self.broadcast({"event": "looked", "seat": seat.index, "count": len(top)}, skip=seat)

    def look_and_put_up_to(self, seat: Seat, count: int, up_to: int, kind: str, mv_max: int) -> None:
        """Collected Company: look at the top `count` cards; put up to `up_to` cards of `kind` with mana value `mv_max` or less from
        among them onto the battlefield; the rest go to the bottom in a random order."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        for _ in range(up_to):
            options = _unique([c for c in top if c.cmc <= mv_max and _card_matches(kind, c) and not self.caged(c)  # (Grafdigger's Cage)
                               and ("Aura" not in c.type_line or self._can_put_attachment(seat, c))])
            if not options:
                break
            choice = seat.player.choose(PUT_PERMANENT_PROMPT(f" (mana value {mv_max} or less)"), [c.name for c in options] + [NONE_TAKEN])
            if choice >= len(options):
                break
            card = options[choice]
            top.remove(card)
            if "Aura" in card.type_line:
                self.put_attachment_onto_battlefield(seat, card)
            else:
                self.broadcast({"event": "put_onto_battlefield", "seat": seat.index, "card": card.name, "tapped": False})
                self._enter(seat, Permanent(card, sick=True, loyalty=_starting_loyalty(card)))
        self.rng.shuffle(top)
        seat.library += top
        self.broadcast({"event": "looked", "seat": seat.index, "count": len(top)}, skip=seat)

    def exile_until_nonland_and_cast(self, seat: Seat, casts: int | None, set_aside: bool = True) -> None:
        """Plargg and Nassari: each player exiles cards from the top of their library until they exile a nonland card; an
        opponent of `seat` chooses one of those nonland cards (`set_aside`); `seat` may cast up to `casts` spells (None: any
        number, Etali) from among the others without paying their mana costs. Cards not cast stay exiled."""
        found: list[tuple[Seat, Card]] = []
        for player in self.live_seats():
            while player.library:
                card = player.library.pop(0)
                self.broadcast({"event": "exiled_from_library", "seat": player.index, "cards": [card.name], "may_play": False})
                self._move_card(player, card, "exile")
                if "Land" not in card.type_line:
                    found.append((player, card))
                    break
        others = list(found)
        chooser = next(iter(self.opponents(seat)), None)
        if set_aside and len(found) > 1 and chooser is not None:
            aside = chooser.player.choose(SET_ASIDE_PROMPT, [card.name for _, card in found])
            others.pop(aside)
        for _ in range(len(others) if casts is None else casts):
            options = [(owner, card) for owner, card in others if any(c is card for c in owner.exile)]
            if not options:
                return
            choice = seat.player.choose(CAST_FREE_EXILED_PROMPT, [card.name for _, card in options] + [NONE_TAKEN])
            if choice >= len(options):
                return
            owner, card = options[choice]
            others = [pair for pair in others if pair[1] is not card]
            self._cast(seat, card, owner.exile, free=True)

    def add_combat(self, main: bool) -> None:
        """An additional combat phase (and main phase) right after the current phase (CR 500.8)."""
        at = self._plan_index
        if self.step in ("beginning_of_combat", "declare_attackers", "declare_blockers", "first_strike_damage",
                         "combat_damage", "end_of_combat"):
            at = self._plan.index("end_of_combat", at)
        extra = ["beginning_of_combat", "declare_attackers", "declare_blockers", "combat_damage", "end_of_combat"]
        self._plan[at + 1:at + 1] = extra + (["main2"] if main else [])

    def become_monarch(self, seat: Seat) -> None:
        if self.monarch is seat:  # already the monarch: nothing changes, so nothing triggers
            return
        self.monarch = seat
        self.broadcast({"event": "monarch", "seat": seat.index})
        self.happened("became_monarch", seat)

    def pay_at_next_upkeep_or_lose(self, seat: Seat, cost_text: str) -> None:
        """The Pacts: "At the beginning of your next upkeep, pay {3}{U}{U}. If you don't, you lose the game." (a delayed trigger, CR 603.7;
        losing, CR 104.3e). It is paid when it can be: not paying only loses."""
        def due() -> None:
            payment = self._pay_cost(seat, cost_of(cost_text))
            if payment is None:
                seat.lost_by_effect = True
                self._check_state()
                return
            self._spend_mana(seat, payment)
            self.broadcast({"event": "paid_upkeep", "seat": seat.index, "cost": cost_text})
        self.at_owner_upkeep.append((seat, self.turn, due))  # its controller's next upkeep, not another player's

    def pays_unless(self, payer: Seat, cost_text: str, source: Card) -> bool:
        """"... unless that player pays {1}": whether `payer` can and chooses to pay the cost (and pays it)."""
        payment = self._pay_cost(payer, cost_of(cost_text))
        if payment is None or payer.player.choose(UNLESS_PROMPT(source.name), [f"Pay {cost_text}", "Don't pay"]) != 0:
            return False
        self._spend_mana(payer, payment)
        self.broadcast({"event": "paid_unless", "seat": payer.index, "card": source.name, "cost": cost_text})
        return True

    def transmute_artifact(self, seat: Seat) -> None:
        """Transmute Artifact: sacrifice an artifact; if you do, search for an artifact card. One of mana value no greater than the
        sacrificed one's goes onto the battlefield; a greater one does if the difference is paid in generic mana, else into the graveyard.
        Then shuffle."""
        gone = self.sacrifice(seat, "artifact", 1)
        if not gone:
            return
        sacrificed = int(gone[0].card.cmc)
        matches = _unique([c for c in seat.library if _card_matches("artifact", c)])
        choice = self._searcher(seat).choose(SEARCH_CARD_PROMPT, [c.name for c in matches]) if matches else None
        found = matches[choice] if choice is not None else None
        if found is not None:
            seat.library.remove(found)
        if found is not None and not self._found(seat, found):
            name = self.resolving_item.card if self.resolving_item is not None else None
            if int(found.cmc) <= sacrificed or self.pays_optional(seat, "{%d}" % (int(found.cmc) - sacrificed), name):
                self._enter(seat, Permanent(found, sick=True, owner=seat))
            else:
                self._move_card(seat, found, "graveyard")
        self.rng.shuffle(seat.library)
        self._searched(seat)

    def pays_optional(self, payer: Seat, cost_text: str, source: Card | None) -> bool:
        """ "You may pay {2}. If you do, ...": whether `payer` can and chooses to pay the cost (and pays it)."""
        payment = self._pay_cost(payer, cost_of(cost_text))
        name = source.name if source is not None else ""
        if payment is None or payer.player.choose(MAY_PAY_PROMPT(name), [f"Pay {cost_text}", "Don't pay"]) != 0:
            return False
        self._spend_mana(payer, payment)
        self.broadcast({"event": "paid_unless", "seat": payer.index, "card": name, "cost": cost_text})
        return True

    def take_initiative(self, seat: Seat) -> None:
        """Taking the initiative ventures into the Undercity (CR 726.2); already having it does nothing."""
        if self.initiative is seat:
            return
        self.initiative = seat
        self.broadcast({"event": "initiative", "seat": seat.index})
        self.venture(seat)

    def venture(self, seat: Seat) -> None:
        """Move `seat`'s marker into the next room of the Undercity (the first room if it has none yet); leaving the
        last room completes the dungeon, and the venture starts a fresh one. The room's ability is put on the stack."""
        room = seat.undercity_room
        options: tuple[str, ...] = ROOMS[room].leads_to if room else (START,)
        if not options:
            self.broadcast({"event": "dungeon_completed", "seat": seat.index, "dungeon": "Undercity"})
            seat.dungeons_completed += 1
            options = (START,)
        entered = options[seat.player.choose(VENTURE_PROMPT, list(options)) if len(options) > 1 else 0]
        seat.undercity_room = entered
        self.broadcast({"event": "venture", "seat": seat.index, "room": entered})
        effects = (ThroneOfTheDeadThree(),) if entered == "Throne of the Dead Three" else tuple(line_effects(ROOMS[entered].text) or ())
        ability = TriggeredAbility("venture", effects, False, ROOMS[entered].text)
        self.pending.append(PendingTrigger(ability, None, seat, card=Card(name=entered, type_line="Dungeon Room")))

    def throne_of_the_dead_three(self, seat: Seat) -> None:
        """Reveal the top ten cards; a creature among them enters with three +1/+1 counters and hexproof until
        the controller's next turn; the library is shuffled."""
        top = seat.library[:10]
        self.broadcast({"event": "revealed", "seat": seat.index, "cards": [c.name for c in top]})
        creatures = _unique([c for c in top if "Creature" in c.type_line])
        if creatures:
            card = creatures[seat.player.choose(THRONE_PROMPT, [c.name for c in creatures])]
            seat.library.remove(card)
            permanent = Permanent(card, sick=True)
            self._enter(seat, permanent)
            self.put_counters(permanent, "+1/+1", 3)
            permanent.until_next_turn.append(Modifier(0, 0, frozenset({"hexproof"})))
        self.rng.shuffle(seat.library)

    def vote(self, starter: Seat, options: list[str]) -> list[int]:
        """Each player votes, starting with `starter` and going in turn order; the votes are public. Returns the
        number of votes for each option."""
        source = self.resolving_item.card.name if self.resolving_item else ""
        counts = [0] * len(options)
        for seat in self._turn_order(starter.index):
            if seat.lost:
                continue
            for _ in range(1 + sum(extra_votes(p.card) for p in seat.battlefield)):  # "you may vote an additional time"
                choice = seat.player.choose(VOTE_PROMPT(source), options)
                counts[choice] += 1
                self.broadcast({"event": "vote", "seat": seat.index, "choice": options[choice]})
        return counts

    def vote_to_exile(self, starter: Seat) -> None:
        """Council's Judgment: each player votes for a nonland permanent `starter` doesn't control; each permanent
        with the most votes, or tied for the most, is exiled."""
        voted = [p for seat in self.opponents(starter) for p in seat.battlefield if not is_land(p.card)]
        if not voted:
            return
        counts = self.vote(starter, [self.label(p) for p in voted])
        for permanent, count in zip(voted, counts):
            if count == max(counts) and self.on_battlefield(permanent):
                self.exile(permanent)

    def goad(self, permanent: Permanent, goader: Seat) -> None:
        permanent.goaded_by = goader
        self.broadcast({"event": "goaded", "card": permanent.card.name, "by": goader.index})

    def surveil(self, seat: Seat, count: int) -> None:
        """Look at the top `count` cards and put any of them into the graveyard (which everyone sees)."""
        top = seat.library[:count]
        del seat.library[:len(top)]
        kept, binned = [], []
        for card in top:
            choice = seat.player.choose(SURVEIL_PROMPT(card.name), [KEEP_ON_TOP, PUT_IN_GRAVEYARD])
            (kept if choice == 0 else binned).append(card)
        seat.library = self._ordered(seat, kept) + seat.library
        self.broadcast({"event": "surveil", "seat": seat.index, "count": len(top), "graveyard": [c.name for c in binned]})
        for card in binned:
            self._move_card(seat, card, "graveyard")
        self._from_library_to_graveyard(seat, binned)
        if top:  # surveil 0 is no surveil event either
            self.happened("surveilled", seat)

    def kinship(self, seat: Seat, source: Permanent, reward: tuple, play_free: bool) -> None:
        """Kinship: `seat` looks at the top card of their library; if it shares a creature type with `source` (its last known types once it
        has left the battlefield, CR 608.2h), they may reveal it, and if they do the reward happens: its effects, those about this
        creature on `source` while it is still there; or, `play_free`, the card cast without paying its mana cost (Leaf-Crowned Elder)."""
        if not seat.library:
            return
        card = seat.library[0]
        seat.player.notify({"event": "look", "seat": seat.index, "cards": [card.name]})
        kinds = set(subtypes_of(card)) if "Creature" in card.type_line or "Kindred" in card.type_line else set()
        mine = set(self.subtypes(source) if self.on_battlefield(source) else subtypes_of(source.card))
        if not kinds & mine or seat.player.choose(KINSHIP_PROMPT(source.card.name), ["Reveal", "Don't reveal"]) != 0:
            return
        self.broadcast({"event": "revealed", "seat": seat.index, "card": card.name})
        if play_free:
            if not is_land(card) and not self._cast_barred(seat, card) \
                    and seat.player.choose(CAST_FREE_EXILED_PROMPT, [card.name, NONE_TAKEN]) == 0:
                self._cast(seat, card, seat.library, free=True)
            return
        for effect in reward:
            effect.resolve(self, seat, source if binding(effect) == SOURCE and self.on_battlefield(source) else None)

    def explore(self, seat: Seat, creature: Permanent) -> None:
        """`creature` explores (CR 701.44a): `seat` reveals the top card of their library; a land card goes into their hand, anything else
        (or no card) puts a +1/+1 counter on the creature, and a nonland card may then go into the graveyard. A creature that has left the
        battlefield still explores, without the counter (CR 701.44)."""
        top = seat.library[0] if seat.library else None
        if top is not None:
            self.broadcast({"event": "revealed", "seat": seat.index, "card": top.name})
        if top is not None and "Land" in top.type_line:
            seat.library.pop(0)
            seat.hand.append(top)
            return
        if self.on_battlefield(creature):
            self.put_counters(creature, "+1/+1", 1, seat)
        if top is not None and seat.player.choose(EXPLORE_PROMPT(top.name), [KEEP_ON_TOP, PUT_IN_GRAVEYARD]) == 1:
            seat.library.pop(0)
            self._move_card(seat, top, "graveyard")

    def discard_unless(self, seat: Seat, count: int, kinds: tuple[str, ...]) -> None:
        """ "Discard two cards unless you discard an artifact card.": the first card discarded is chosen; if it is of one of `kinds`, that
        is all, otherwise `count` - 1 more are discarded."""
        if not seat.hand:
            return
        first = seat.hand[seat.player.choose(DISCARD_UNLESS_PROMPT, [c.name for c in seat.hand])]
        seat.hand.remove(first)
        self.broadcast({"event": "discard", "seat": seat.index, "card": first.name})
        self._discard_into_zone(seat, first)
        self._discarded(seat, first)
        if not any(_card_matches(kind, first) for kind in kinds):
            self.discard(seat, count - 1)

    def may_discard_or_sacrifice_land_to_draw(self, seat: Seat, draw: int) -> None:
        """Highway Robbery: "You may discard a card or sacrifice a land. If you do, draw two cards." """
        options = ([DISCARD_A_CARD] if seat.hand else []) + ([SACRIFICE_A_LAND] if any("Land" in p.card.type_line for p in seat.battlefield)
                                                              else []) + [DO_NEITHER]
        choice = options[seat.player.choose(DISCARD_OR_SACRIFICE_PROMPT, options)]
        if choice == DISCARD_A_CARD:
            self.discard(seat, 1)
        elif choice == SACRIFICE_A_LAND:
            self.sacrifice(seat, "land")
        else:
            return
        self.draw(seat, draw)

    def may_discard_then(self, seat: Seat, then: tuple, reflexive: bool, text: str) -> None:
        """ "You may discard a card. If you do, <then>." With `reflexive` ("When you do, ..."), `then` is a reflexive trigger that
        chooses its targets as it goes on the stack (CR 603.12)."""
        name = self.resolving_source.card.name if self.resolving_source is not None else ""
        if not seat.hand or seat.player.choose(MAY_DISCARD_PROMPT(name), YES_NO) != 0:
            return
        self.discard(seat, 1)
        if reflexive:
            self.reflexive_trigger(seat, then, None, text)
        else:
            for effect in then:
                effect.resolve(self, seat, None)

    def may_loot(self, seat: Seat, draw: int = 1, mill: int = 0) -> None:
        """ "You may discard a card. If you do, draw a card." (and maybe then mill some)"""
        if seat.hand and seat.player.choose(LOOT_PROMPT, YES_NO) == 0:
            self.discard(seat, 1)
            self.draw(seat, draw)
            if mill:
                self.mill(seat, mill)

    def may_exile_from_graveyard(self, seat: Seat, kind: str, other_than: Card | None = None) -> bool:
        """ "You may exile a creature card from your graveyard." Whether one was exiled (Masked Vandal; Ichorid: "other than this card")."""
        options = _unique([c for c in seat.graveyard if _card_matches(kind, c) and c is not other_than])
        if not options:
            return False
        choice = seat.player.choose(EXILE_COST_PROMPT("an exile from your graveyard"), [c.name for c in options] + [NONE_TAKEN])
        if choice >= len(options):
            return False
        seat.graveyard.remove(options[choice])
        self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": options[choice].name, "to": "exile"})
        self._move_card(seat, options[choice], "exile")
        self._left_graveyard(seat, [options[choice]])
        return True

    def may_sacrifice(self, seat: Seat, kind: str, exclude: Permanent | None = None) -> bool:
        """ "You may sacrifice a permanent." Whether they did (they need one to sacrifice, and to want to). `exclude`: "another", not this."""
        if any(_permanent_matches(kind, p.card) and p is not exclude for p in seat.battlefield) \
                and seat.player.choose(SACRIFICE_DRAW_PROMPT, YES_NO) == 0:
            gone = self.sacrifice(seat, kind, 1, exclude=exclude)
            if self.resolving_item is not None and gone:  # "the sacrificed creature's power", as it last was (CR 608.2h)
                self.resolving_item.sacrificed_power = gone[0].last_power
            return True
        return False

    def sacrifice_or_pay(self, seat: Seat, kind: str, life: int) -> None:
        """Braids, Arisen Nightmare: `seat` may sacrifice a permanent of `kind`. If they do, each opponent may sacrifice one that shares a
        card type with it; for each who doesn't, that player loses `life` and `seat` draws a card."""
        if not any(_permanent_matches(kind, p.card) for p in seat.battlefield) or seat.player.choose(SACRIFICE_DRAW_PROMPT, YES_NO) != 0:
            return
        gone = self.sacrifice(seat, kind, 1)
        if not gone:
            return
        front = gone[0].card.type_line.partition("\u2014")[0].lower().split()
        shared = " or ".join(t for t in CARD_TYPES if t in front)  # "artifact or creature" for an artifact creature
        name = self.resolving_source.card.name if self.resolving_source is not None else ""
        for opponent in self.opponents(seat):
            if any(_permanent_matches(shared, p.card) for p in opponent.battlefield) \
                    and opponent.player.choose(SHARE_SACRIFICE_PROMPT(name), YES_NO) == 0:
                self.sacrifice(opponent, shared, 1)
                continue
            self.change_life(opponent, -life)
            self.draw(seat, 1)

    def may_sacrifice_draw(self, seat: Seat, kind: str, draw: int) -> None:
        """ "You may sacrifice a permanent. If you do, draw two cards." """
        if self.may_sacrifice(seat, kind):
            self.draw(seat, draw)

    def draw_at_next_upkeep(self, seat: Seat, count: int, up_to: bool) -> None:
        """"... draw a card at the beginning of the next turn's upkeep": with `up_to`, the player picks how many when it happens."""
        def draw() -> None:
            if up_to and count > 1:
                number = seat.player.choose(DRAW_UP_TO_PROMPT, [str(n) for n in range(count + 1)])
            else:
                number = count if not up_to else seat.player.choose(DRAW_UP_TO_PROMPT, ["0", "1"])
            self.draw(seat, number)
        self.at_upkeep.append((self.turn, draw))

    def may_remove_counter_draw(self, seat: Seat, source: Permanent, counter: str, draw: int) -> None:
        """ "You may remove a +1/+1 counter from it. If you do, draw a card." """
        if source.counters.get(counter, 0) and seat.player.choose(REMOVE_COUNTER_PROMPT(source.card.name), YES_NO) == 0:
            self.remove_counters(source, counter, 1)
            self.draw(seat, draw)

    def may_wheel(self, count: int) -> None:
        """ "Each player may discard their hand and draw seven cards." """
        for seat in self.turn_order_from_active():
            if seat.player.choose(WHEEL_PROMPT, YES_NO) == 0:
                self.discard(seat, None)
                self.draw(seat, count)

    def tap_or_untap(self, seat: Seat, target: Permanent) -> None:
        pick = seat.player.choose(TAP_OR_UNTAP_PROMPT(target.card.name), ["Tap", "Untap", "Neither"])
        if pick < 2:
            target.tapped = pick == 0

    def punish(self, seat: Seat, life: int, kind: str, source: str) -> None:
        """Rottenmouth Viper: `seat` loses `life` life unless it sacrifices a `kind` of its choice or discards a card."""
        options = [f"Lose {life} life"]
        if any(_permanent_matches(kind, p.card) for p in seat.battlefield):
            options.append(f"Sacrifice a {kind}")
        if seat.hand:
            options.append("Discard a card")
        choice = options[seat.player.choose(PUNISHER_PROMPT(source), options)]
        if choice.startswith("Sacrifice"):
            self.sacrifice(seat, kind)
        elif choice.startswith("Discard"):
            self.discard(seat, 1)
        else:
            self.change_life(seat, -life)

    def discard(self, seat: Seat, count: int | None, random: bool = False) -> list[Card]:
        """Discard `count` cards (the whole hand if None); the player chooses which unless it says "at random". Returns them."""
        discarded = []
        for _ in range(len(seat.hand) if count is None else min(count, len(seat.hand))):
            if count is None:
                card = seat.hand.pop(0)  # all of them go, so there is nothing to choose
            elif random:
                card = seat.hand.pop(self.rng.randrange(len(seat.hand)))
            else:
                card = seat.hand.pop(seat.player.choose(DISCARD_CARD_PROMPT, [c.name for c in seat.hand]))
            self.broadcast({"event": "discard", "seat": seat.index, "card": card.name})
            self._discard_into_zone(seat, card)
            discarded.append(card)
            self._discarded(seat, card, together=True)
        self._discarded_nonland(seat, discarded)
        return discarded

    def blight(self, seat: Seat, count: int, name: str) -> None:
        """Blight N: put N -1/-1 counters on a creature `seat` controls, chosen by its player (the ability's reminder text)."""
        options = [p for p in seat.battlefield if _permanent_matches("creature", p.card)]
        chosen = options[seat.player.choose(BLIGHT_PROMPT(name), [self.label(p) for p in options])]
        self.put_counters(chosen, MINUS, count, by=seat)

    def tap_and_stun_up_to(self, seat: Seat, many: int, kind: str, name: str) -> None:
        """Seasoned Cryomancer: "tap up to that many target creatures and put a stun counter on each of them", the creatures chosen
        once `many` is known (as the reflexive trigger would choose them, CR 603.12), one at a time, with the choice to stop."""
        chosen: list[Permanent] = []
        for _ in range(many):
            options = [(label, p) for label, p in self.target_options(kind, seat, self.resolving_colors) if p not in chosen]
            if not options:
                break
            pick = seat.player.choose(TARGET_PROMPT(name), [label for label, _ in options] + [NO_MORE_TARGETS])
            if pick == len(options):
                break
            chosen.append(options[pick][1])
        for permanent in chosen:
            self.tap(permanent)
            self.put_counters(permanent, "stun", 1)

    def _discard_into_zone(self, seat: Seat, card: Card) -> None:
        """A card that was just discarded goes to the graveyard. With madness it goes to exile, and its owner may cast it for
        its madness cost; if it isn't cast it goes to the graveyard then. (The choice is made at once, not from a trigger.)"""
        seat.discarded_on[id(card)] = self.turn  # Mayhem: "if you discarded it this turn"
        cost = madness_cost(card)
        if cost is None:
            self._move_card(seat, card, "graveyard")
            return
        seat.exile.append(card)
        self.broadcast({"event": "madness", "seat": seat.index, "card": card.name})
        way = AlternativeCost(f"Madness {cost}", mana_cost=cost)
        if self._payment(seat, card, alternative=way) is not None and seat.player.choose(MADNESS_PROMPT(card.name), YES_NO) == 0:
            self._cast(seat, card, seat.exile, madness=way)
        if any(c is card for c in seat.exile):  # not cast (declined, or no legal target): into the graveyard
            seat.exile.remove(card)
            self._move_card(seat, card, "graveyard")

    def reveal_and_discard(self, chooser: Seat, victim: Seat, excluded: tuple[str, ...], max_mv: int | None, exile: bool = False,
                           only: tuple[str, ...] = (), holder: Permanent | None = None) -> None:
        """Thoughtseize: `victim` reveals their hand and `chooser` picks a card from it that isn't one of the
        `excluded` types (is one of the `only` types, if any) and costs at most `max_mv`; the victim discards it, or it is exiled
        (Thought-Knot Seer)."""
        self.broadcast({"event": "revealed_hand", "seat": victim.index, "cards": [c.name for c in victim.hand]})
        eligible = _unique([c for c in victim.hand if not any(t.capitalize() in c.type_line for t in excluded)
                            and (not only or any(t.capitalize() in c.type_line for t in only))
                            and (max_mv is None or c.cmc <= max_mv)])
        if not eligible:
            return
        card = eligible[chooser.player.choose(CHOOSE_DISCARD_PROMPT, [c.name for c in eligible])]
        victim.hand.remove(card)
        if exile:
            self.broadcast({"event": "exiled_from_hand", "seat": victim.index, "card": card.name})
            self._move_card(victim, card, "exile")
            if holder is not None and self.on_battlefield(holder):  # Mesmeric Fiend: until it leaves, then back to the hand
                holder.held_from_hand.append((victim, card))
            return
        self.broadcast({"event": "discard", "seat": victim.index, "card": card.name})
        self._discard_into_zone(victim, card)
        self._discarded(victim, card)

    def flip_coin(self, seat: Seat) -> bool:
        """`seat` flips a coin (CR 705): whether they won."""
        won = self.rng.random() < 0.5
        self.broadcast({"event": "coin_flip", "seat": seat.index, "won": won})
        if won:  # "Whenever a player wins a coin flip" (Zndrsplt, Okaun)
            for hearer in self.live_seats():
                for permanent in list(hearer.battlefield):
                    self.trigger("coin_flip_won", permanent, hearer)
        return won

    def roll_die(self, seat: Seat, sides: int) -> int:
        """`seat` rolls a die with that many sides (CR 706): the result, kept for "equal to the result" (`die_result`)."""
        self.die_result = self.rng.randint(1, sides)
        self.broadcast({"event": "die_roll", "seat": seat.index, "sides": sides, "result": self.die_result})
        return self.die_result

    def delina_roll(self, seat: Seat, source: Permanent, creature: Permanent) -> None:
        """Delina, Wild Mage: roll a d20; each roll makes a token that's a copy of `creature`, except it isn't legendary, tapped and
        attacking whom `source` attacks and exiled at end of combat ("At end of combat, exile this token."); on 15 or more, `seat` may roll
        again (CR 706.2)."""
        attack = next((a for a in self.combat.attacks if a.attacker is source), None)
        while True:
            result = self.roll_die(seat, 20)
            for made in self.create_tokens(seat, copy_of(creature.card, CopyChanges(not_legendary=True), as_token=True), 1):
                made.tapped = True
                self.combat.exile_at_end.append(made)
                if attack is not None:
                    self.combat.attacks.append(Attack(made, seat, attack.defender, walker=attack.walker))
            if result < 15 or seat.player.choose(ROLL_AGAIN_PROMPT(source.card.name), YES_NO) != 0:
                return

    def copy_attacking_creature(self, seat: Seat, creature: Permanent) -> None:
        """Flamerush Rider: a token that's a copy of `creature`, tapped and attacking whom it attacks, exiled at end of combat."""
        attack = next((a for a in self.combat.attacks if a.attacker is creature), None)
        for made in self.create_tokens(seat, copy_of(creature.card, as_token=True), 1):
            made.tapped = True
            self.combat.exile_at_end.append(made)
            if attack is not None:
                self.combat.attacks.append(Attack(made, seat, attack.defender, walker=attack.walker))

    def become_copy(self, permanent: Permanent, card: Card, changes: CopyChanges, until_end_of_turn: bool) -> None:
        """`permanent` becomes a copy of `card` with the changes of an except clause (CR 707.2, 707.9): until end of turn (its card comes
        back at cleanup, like Muddle's) or for good (`become_card`: what leaves the battlefield is still its own card). "Its name is CARDNAME"
        keeps its own name."""
        own = permanent.original or permanent.real_card or permanent.card
        if changes.name == "CARDNAME":
            changes = dataclasses.replace(changes, name=own.name)
        copy = copy_of(card, changes, as_token=_is_token(own))
        if not until_end_of_turn:
            self.become_card(permanent, copy)
            return
        permanent.original = permanent.original or permanent.card
        permanent.card = copy
        self.broadcast({"event": "copied_permanent", "seat": self.controller(permanent).index, "card": own.name, "as": card.name})

    def saw_in_half(self, creature: Permanent) -> None:
        """Saw in Half: destroy `creature`; if it dies this way, its controller creates two tokens that are copies of it, except their
        power and toughness are half its own, rounded up (as it last existed on the battlefield)."""
        controller = self.controller(creature)
        power, toughness = self.power(creature) or 0, self.toughness(creature) or 0
        self.destroy(creature)
        if not self.on_battlefield(creature):
            half = CopyChanges(power_toughness=(str(-(-power // 2)), str(-(-toughness // 2))))
            self.create_tokens(controller, copy_of(creature.card, half, as_token=True), 2)

    def flip_until_lose(self, seat: Seat) -> int:
        """"Flip a coin until you lose a flip.": how many flips `seat` won, kept for "for each flip you won" (`flips_won`)."""
        self.flips_won = 0
        while self.flip_coin(seat):
            self.flips_won += 1
        return self.flips_won

    def mill_until_land(self, seat: Seat) -> None:
        """Balustrade Spy: `seat` reveals cards from the top of its library until a land card, then puts them all into its graveyard."""
        count = next((i + 1 for i, card in enumerate(seat.library) if is_land(card)), len(seat.library))
        self.broadcast({"event": "revealed", "seat": seat.index, "cards": [c.name for c in seat.library[:count]]})
        self.mill(seat, count)

    def mill(self, seat: Seat, count: int) -> list[Card]:
        """Put the top `count` cards of the library into the graveyard (fewer if there aren't that many); the cards milled."""
        milled = [seat.library.pop(0) for _ in range(min(count, len(seat.library)))]
        self.broadcast({"event": "milled", "seat": seat.index, "cards": [c.name for c in milled]})
        for card in milled:
            self._move_card(seat, card, "graveyard")
        self._from_library_to_graveyard(seat, milled)
        return milled

    def _from_library_to_graveyard(self, seat: Seat, cards: list[Card]) -> None:
        """Cards just put into `seat`'s graveyard from their library: "When this card is put into your graveyard from your library"
        (Narcomoeba, Creeping Chill) triggers from the graveyard."""
        for card in cards:
            if any(c is card for c in seat.graveyard):
                self.trigger("library_to_graveyard", Permanent(card), seat)

    def return_chosen_from(self, seat: Seat, among: list[Card], kind: str, to: str) -> None:
        """"Put a creature card from among them onto the battlefield.": one of `among` that is still in the graveyard."""
        options = [c for c in among if c in seat.graveyard and _card_matches(kind, c)]
        if options:
            card = options[0] if len(options) == 1 else options[seat.player.choose(RETURN_CHOSEN_PROMPT, [c.name for c in options])]
            self.return_from_graveyard(GraveyardTarget(card, seat), seat, to)

    # --- helpers -------------------------------------------------------------

    def _enter(self, seat: Seat, permanent: Permanent, x: int = 0, mana_spent: int = 0) -> None:
        if (face := day_night_face(permanent.card)) is not None:  # daybound: it is day if it was neither; at night it enters transformed
            if self.day_night is None:
                self._set_day_night(face)
            elif face == "day" and self.day_night == "night" and permanent.card.flip is not None and permanent.transformed_from is None:
                permanent.transformed_from, permanent.card = permanent.card, _checked(permanent.card.flip)
        if is_class(permanent.card):  # a Class enters at level 1: it reads as the abilities of that level
            permanent.real_card, permanent.card, permanent.level = permanent.card, class_view(permanent.card, 1), 1
        elif is_leveler(permanent.card) and permanent.real_card is None:  # CR 711.2: it reads as the band its level counters are in
            permanent.real_card, permanent.card = permanent.card, leveler_view(permanent.card, permanent.counters.get("level", 0))
        extra_when_copy = ""
        if keyword := temporary_clone_keyword(permanent.card):  # Cursed Mirror
            self._become_temporary_copy(seat, permanent, keyword)
        elif clone := clone_rule(permanent.card):  # "You may have it enter as a copy of ...": decided as it enters
            extra_when_copy = clone.changes.extra_counters
            self._become_copy(seat, permanent, clone, mana_spent)
        counters = {counter: (x if count == "X" else 2 * x if count == "2X" else int(count))
                    for counter, count in enters_with_counters(permanent.card, permanent.kicked, permanent.escaped, any(
                        o.damage_taken_turn == self.turn for o in self.opponents(seat)),
                        seat.attackers_turn == self.turn and seat.most_attackers > 0, permanent.delved_spells).items()}  # Raid
        if (per := entering_counters_amount(permanent.card)) is not None and (n := self.evaluate_for(per, seat, permanent)):
            counters["+1/+1"] = counters.get("+1/+1", 0) + n  # Golgari Grave-Troll: counted as it enters
        if permanent.extra_counters:  # Opal Palace: mana spent on the commander
            counters["+1/+1"] = counters.get("+1/+1", 0) + permanent.extra_counters
        if has_sunburst(permanent.card) and (colors := colors_spent(permanent.mana_types_spent)):  # CR 702.44a: none if it wasn't cast
            kind = "+1/+1" if "Creature" in permanent.card.type_line else "charge"
            counters[kind] = counters.get(kind, 0) + colors
        if (n := amplify_of(permanent.card)) is not None:  # Amplify (CR 702.38a): as it enters, reveal cards sharing a creature type
            kinds = set(subtypes_of(permanent.card))
            sharing = [c for c in seat.hand if c is not permanent.card and ("Creature" in c.type_line or "Kindred" in c.type_line)
                       and kinds & set(subtypes_of(c))]
            shown = 0
            while sharing:  # one card at a time, the player's choice of which (a bot reveals them all, the first option)
                pick = seat.player.choose(AMPLIFY_PROMPT(permanent.card.name), [c.name for c in sharing] + [AMPLIFY_DONE])
                if pick >= len(sharing):
                    break
                self.broadcast({"event": "revealed", "seat": seat.index, "card": sharing.pop(pick).name})
                shown += 1
            if shown:
                counters["+1/+1"] = counters.get("+1/+1", 0) + n * shown
        if riots(permanent.card):  # Riot (CR 702.136a): the controller chooses as it enters; the haste is the effect's, kept for good
            if seat.player.choose(RIOT_PROMPT(permanent.card.name), [RIOT_COUNTER, RIOT_HASTE]) == 0:
                counters["+1/+1"] = counters.get("+1/+1", 0) + 1
            else:
                permanent.rioted = True
        if unleashes(permanent.card) and seat.player.choose(UNLEASH_PROMPT(permanent.card.name), [UNLEASHED, NOT_UNLEASHED]) == 0:
            counters["+1/+1"] = counters.get("+1/+1", 0) + 1  # Unleash (CR 702.98a): the controller chooses as it enters
        if extra_when_copy and permanent.real_card is not None and "Creature" in permanent.card.type_line:
            counters["+1/+1"] = counters.get("+1/+1", 0) + (x if extra_when_copy == "X" else int(extra_when_copy))  # Altered Ego, Spark Double, Moritte
        if "Creature" in permanent.card.type_line:  # Metallic Mimic: other creatures of the type it named come with a counter
            kinds = subtypes_of(permanent.card)
            counters["+1/+1"] = counters.get("+1/+1", 0) + sum(
                replacement_effects(p.card).enter_counter_chosen for p in seat.battlefield
                if p.chosen_type is not None and p.chosen_type in kinds)
            if not counters["+1/+1"]:
                del counters["+1/+1"]
        if "Creature" in permanent.card.type_line:  # Giada: one more for each creature of the type its controller already controls
            kinds = self.subtypes(permanent)  # (it isn't on the battlefield yet, so "other" and "already" leave it out by themselves)
            for giver in seat.battlefield:
                kind = replacement_effects(giver.card).enter_per_kind
                if kind and kind in kinds and (already := sum(kind in self.subtypes(p) for p in seat.battlefield)):
                    counters["+1/+1"] = counters.get("+1/+1", 0) + already
        if "Creature" in permanent.card.type_line and (per_loss := sum(replacement_effects(p.card).enter_counters_per_opponent_loss
                                                                        for p in seat.battlefield)):
            losers = sum(o.life_lost_turn == self.turn for o in self.opponents(seat))  # Gev, Scaled Scorch
            if losers:
                counters["+1/+1"] = counters.get("+1/+1", 0) + per_loss * losers
        if "Creature" in permanent.card.type_line and not _is_token(permanent.card) and seat.died_turn == self.turn:
            bonus = sum(replacement_effects(p.card).enter_counters_per_death for p in seat.battlefield) * seat.died
            if bonus:  # Gorma, the Gullet
                counters["+1/+1"] = counters.get("+1/+1", 0) + bonus
        for counter, amount in counters.items():  # CR 614.1c: it arrives with them, put by its controller
            number = self._counters_put_by(seat, self._counters_to_add(seat, permanent.card, counter, amount, permanent))
            if number:  # (halved to none: no counter)
                permanent.counters[counter] = permanent.counters.get(counter, 0) + number
        permanent.owner = permanent.owner or seat
        permanent.entered_turn = self.turn
        if any(c is permanent.card for c in seat.paragon_marked):  # Serra Paragon's permission
            seat.paragon_marked = [c for c in seat.paragon_marked if c is not permanent.card]
            permanent.paragon_life = (seat, next((found[1] for p in seat.battlefield if (found := graveyard_permission(p.card))), 2))
        if chooses_creature_type(permanent.card):
            permanent.chosen_type = self._choose_creature_type(seat, permanent.card)
            if is_chosen_type_itself(permanent.card):  # Roaming Throne: it is that type too
                head, dash, tail = permanent.card.type_line.partition("\u2014")
                permanent.real_card = permanent.real_card or permanent.card
                permanent.card = dataclasses.replace(permanent.card, type_line=f"{head.strip()} \u2014 {tail.strip()} {permanent.chosen_type}"
                                                     if dash else f"{head.strip()} \u2014 {permanent.chosen_type}")
        if chooses_basic_land_type(permanent.card):  # Multiversal Passage: it is the chosen type and nothing else (CR 305.7), so it
            types = {"Plains": "W", "Island": "U", "Swamp": "B", "Mountain": "R", "Forest": "G"}  # taps for that color (CR 305.6)
            chosen = list(types)[seat.player.choose(CHOOSE_LAND_TYPE_PROMPT(permanent.card.name), list(types))]
            permanent.chosen_type = chosen
            permanent.real_card = permanent.real_card or permanent.card  # it leaves the battlefield as the printed card
            permanent.card = dataclasses.replace(permanent.card, type_line=f"{permanent.card.type_line.partition(chr(0x2014))[0].strip()} \u2014 {chosen}",
                                                 produced_mana=(types[chosen],))
        if chooses_card_name(permanent.card):
            permanent.chosen_name = self._choose_card_name(seat, permanent.card)
        if chooses_siege_mode(permanent.card):  # a Siege keeps only the chosen ability; it leaves as the printed card
            other = ("Dragons", "Khans")[seat.player.choose(CHOOSE_SIEGE_PROMPT(permanent.card.name), ["Khans", "Dragons"])]
            permanent.real_card = permanent.real_card or permanent.card
            permanent.card = dataclasses.replace(permanent.card, oracle_text="\n".join(
                line for line in permanent.card.oracle_text.splitlines() if not line.startswith(f"\u2022 {other} \u2014 ")))
        if chooses_color(permanent.card):
            names = {"White": "W", "Blue": "U", "Black": "B", "Red": "R", "Green": "G"}
            names = {name: letter for name, letter in names.items() if letter != color_choice_excludes(permanent.card)}
            permanent.chosen_color = names[list(names)[seat.player.choose(CHOOSE_COLOR_PROMPT(permanent.card.name), list(names))]]
        if enters_prepared(permanent.card):
            permanent.prepared = True
        if echo_cost(permanent.card):
            permanent.echo_pending = True
        if devour(permanent.card):
            self._devour(seat, permanent)
        rule = enters_tapped_rule(permanent.card)
        if rule and self._enters_tapped(seat, rule, permanent.card):
            permanent.tapped = True
        if any(key.startswith("enter_tapped:opp:") and owner is not seat and _permanent_matches(key.rpartition(":")[2].replace(",", " or "), permanent.card)
               for owner, _, key in self._static_rules()):
            permanent.tapped = True  # Authority of the Consuls, Blind Obedience
        if saga_chapters(permanent.card):  # a Saga arrives with a lore counter, which triggers chapter I
            permanent.counters["lore"] = permanent.counters.get("lore", 0) + 1
        if seat.index == self.active:  # Kaito entering on its controller's turn (cast, or ninjutsu): a creature already
            self._your_turn_creature(permanent)
        seat.battlefield.append(permanent)
        if self.board_limit is not None and sum(len(s.battlefield) for s in self.seats) > self.board_limit:
            raise BoardLimitReached(self.board_limit)
        if "Land" in permanent.card.type_line:
            seat.land_entered_turn = self.turn
        if "Creature" in permanent.card.type_line and not _is_token(permanent.card):
            if seat.creatures_entered_turn != self.turn:
                seat.creatures_entered_turn, seat.creatures_entered = self.turn, 0
            seat.creatures_entered += 1
        self.trigger("enters", permanent, seat, x=x)  # the X it was cast with ("destroy ... with mana value X or less")
        self._plus_counters_put(permanent, "+1/+1", permanent.counters.get("+1/+1", 0))  # CR 122.6: entering with them
        if not permanent.tapped:
            self.trigger("enters_untapped", permanent, seat)
        if saga_chapters(permanent.card):
            self.trigger(f"chapter_{permanent.counters['lore']}", permanent, seat)
        self._observe("permanent_enters", permanent.card, seat, subject=permanent)
        if permanent.owner is not None and permanent.owner is not seat and not is_land(permanent.card):  # Brainstealer Dragon
            for watcher in list(seat.battlefield):
                self.trigger("opponent_owned_enters", watcher, seat, subject=permanent)
        if "Creature" in permanent.card.type_line:
            self._soulbond(seat, permanent)

    def _graveyard_returns(self, seat: Seat, event: str) -> None:
        """The cards in `seat`'s graveyard whose `event` ability returns them from there ("At the beginning of your upkeep" for Squee,
        "of combat on your turn" for Arclight Phoenix) trigger."""
        for card in list(seat.graveyard):
            for ability in triggered_abilities(card):
                if ability.event == event and any(isinstance(e, ReturnThisFromGraveyard) or isinstance(getattr(e, "then", None), ReturnThisFromGraveyard)
                                                  for e in ability.effects):  # Ichorid: after "you may exile ... If you do,"
                    self._queue(ability, Permanent(card), seat)

    def _soulbond(self, seat: Seat, entering: Permanent) -> None:
        """Soulbond (CR 702.95): when it enters, a soulbond creature may pair with another unpaired creature, and when another creature
        enters, an unpaired soulbond creature may pair with it. Taken as the creature enters, not through the stack."""
        def unpaired(p: Permanent) -> bool:
            return p.paired is None and "Creature" in p.card.type_line and self.on_battlefield(p)
        if self.has_keyword(entering, "soulbond") and unpaired(entering):
            self._offer_pair(seat, entering, [p for p in seat.battlefield if p is not entering and unpaired(p)])
        for holder in [p for p in seat.battlefield if p is not entering and self.has_keyword(p, "soulbond") and unpaired(p)]:
            if unpaired(entering) and unpaired(holder):
                self._offer_pair(seat, holder, [entering])

    def _offer_pair(self, seat: Seat, holder: Permanent, options: list[Permanent]) -> None:
        if not options:
            return
        pick = seat.player.choose(PAIR_PROMPT(holder.card.name), [self.label(p) for p in options] + [NO_PAIR])
        if pick < len(options):
            holder.paired, options[pick].paired = options[pick], holder
            self.broadcast({"event": "paired", "card": holder.card.name, "with": options[pick].card.name})

    def _choose_card_name(self, seat: Seat, card: Card, kind: str = "") -> str | None:
        """The card name `seat` names as `card` enters (Pithing Needle): one of the cards in view, those of its opponents' permanents with
        an activated ability that isn't a mana ability first. With `kind` "land", only land cards' names (Petrified Hamlet). None if no
        card is in view."""
        def rank(c: Card) -> int:
            if any(c is p.card for o in self.opponents(seat) for p in o.battlefield):
                return 0 if activated_abilities(c) else 1  # (mana abilities are not among them)
            return 2
        seen = [c for o in self.opponents(seat) for c in [*(p.card for p in o.battlefield), *o.graveyard, *o.exile, *o.command_zone]]
        seen += [c for c in [*(p.card for s in self.live_seats() for p in s.battlefield), *seat.graveyard] if c not in seen]
        options = list(dict.fromkeys(c.name for c in sorted(seen, key=rank) if kind != "land" or "Land" in c.type_line))
        return options[seat.player.choose(CHOOSE_NAME_PROMPT(card.name), options)] if options else None

    def has_rule(self, key: str) -> bool:
        """Whether a permanent on the battlefield has the rules static `key` (see rules_statics)."""
        return any(k == key for _, _, k in self._static_rules())

    def caged(self, card: Card) -> bool:
        """Grafdigger's Cage: `card`, a creature card in a graveyard or library, can't enter the battlefield from there (it stays put)."""
        return "Creature" in card.type_line and any(key == "cage_enter" for _, _, key in self._static_rules())

    def casts_from_graveyards_barred(self) -> bool:
        """Grafdigger's Cage: "Players can't cast spells from graveyards or libraries." """
        return any(key == "cage_cast" for _, _, key in self._static_rules())

    def name_gives_colorless(self, card: Card) -> bool:
        """Petrified Hamlet: "Lands with the chosen name have "{T}: Add {C}."" """
        return any(key == "name_mana_c" and p.chosen_name == card.name for _, p, key in self._static_rules())

    def name_locked(self, card: Card) -> bool:
        """Pithing Needle: a permanent on the battlefield chose `card`'s name, so its activated abilities that aren't mana abilities can't
        be activated, wherever it is."""
        return any(key == "name_lock" and p.chosen_name == card.name for _, p, key in self._static_rules())

    def _choose_creature_type(self, seat: Seat, card: Card) -> str:
        """The creature type `seat` names as `card` enters: one of those in its cards, the most common first."""
        counts: dict[str, int] = {}
        for owned in [*seat.library, *seat.hand, *seat.graveyard, *seat.command_zone, *(p.card for p in seat.battlefield)]:
            if "Creature" in owned.type_line:
                for kind in subtypes_of(owned):
                    counts[kind] = counts.get(kind, 0) + 1
        options = sorted(counts, key=lambda kind: (-counts[kind], kind)) or ["Human"]
        return options[seat.player.choose(CHOOSE_TYPE_PROMPT(card.name), options)]

    def prepare(self, permanent: Permanent) -> None:
        """A creature with a prepare spell becomes prepared (nothing happens if it already is)."""
        if self.on_battlefield(permanent) and permanent.card.prepare and not permanent.prepared:
            permanent.prepared = True
            self.broadcast({"event": "prepared", "card": permanent.card.name})

    def unprepare(self, permanent: Permanent) -> None:
        if permanent.prepared:
            permanent.prepared = False
            self.broadcast({"event": "unprepared", "card": permanent.card.name})

    def _become_temporary_copy(self, seat: Seat, permanent: Permanent, keyword: str) -> None:
        """Cursed Mirror: as it enters, it may become a copy of any creature on the battlefield until end of turn, except it has
        `keyword`."""
        options = [p for s in self.live_seats() for p in s.battlefield if "Creature" in p.card.type_line]
        if not options:
            return
        pick = seat.player.choose(CLONE_PROMPT(permanent.card.name), [self.label(p) for p in options] + [NOT_A_COPY])
        if pick < len(options):
            self.become_copy_until_end_of_turn(permanent, options[pick], keyword, seat)

    def _become_copy(self, seat: Seat, permanent: Permanent, rule: CloneRule, mana_spent: int = 0) -> None:
        """Clone: choose a permanent on the battlefield (or a card in a graveyard) and enter as a copy of it. A copy gets the other
        card's printed characteristics (not its counters, damage or changes), and what the card's except clause changes (CR 707.9);
        a token's copy isn't a token. `mana_spent` is what was paid to cast the clone (Mockingbird)."""
        if rule.zone == "graveyard":  # Body Double: a card, which stays where it is (Superior Spider-Man exiles it)
            options = [(f"{card.name} (seat {s.index} graveyard)", card, s) for s in self.live_seats() for card in _unique(s.graveyard)
                       if _card_matches(rule.kind, card)]
        else:
            options = [(self.label(p), p.card, s) for s in self.live_seats() if (not rule.yours or s is seat) and (not rule.opponents or s is not seat)
                       for p in s.battlefield
                       if _permanent_matches(rule.kind, p.card)
                       and (not rule.min_power or (p.card.power or "").lstrip("-").isdigit() and int(p.card.power or 0) >= rule.min_power)
                       and (not rule.entered_this_turn or p.entered_turn == self.turn)
                       and (not rule.mana_spent_cap or p.card.cmc <= mana_spent)]
        if not options:
            return
        pick = seat.player.choose(CLONE_PROMPT(permanent.card.name), [label for label, _, _ in options] + [NOT_A_COPY])
        if pick == len(options):
            return
        _, copied, owner = options[pick]
        permanent.real_card = permanent.card
        permanent.card = copy_of(copied, rule.changes)
        if rule.changes.name == "CARDNAME":  # "except its name is Superior Spider-Man": the clone's own name
            permanent.card = dataclasses.replace(permanent.card, name=permanent.real_card.name)
        if rule.changes.own_abilities:  # Sakashima of a Thousand Faces: "except it has CARDNAME's other abilities"
            own = [line for line in rules_lines(permanent.real_card) if not is_clone_line(line)]
            permanent.card = dataclasses.replace(permanent.card, oracle_text="\n".join([permanent.card.oracle_text, *own]).strip())
        if rule.exile_copied and copied in owner.graveyard:  # Mind Swap: "When you do, exile that card."
            self.exile_from_graveyard(GraveyardTarget(copied, owner))
        if "Planeswalker" in permanent.card.type_line:  # Spark Double: the copy starts at the planeswalker's loyalty
            permanent.loyalty = (_starting_loyalty(permanent.card) or 0) + rule.changes.extra_loyalty
        if rule.tapped:
            permanent.tapped = True
        self.broadcast({"event": "copied_permanent", "seat": seat.index, "card": permanent.real_card.name,
                        "as": permanent.card.name})

    def copy_ability(self, item: StackItem, controller: Seat, new_targets: bool = False, times: int = 1) -> None:
        """Put `times` copies of an ability on the stack under `controller`'s control; they resolve first, with the same
        targets and X, or (`new_targets`) targets `controller` chooses again (CR 707.10c)."""
        if item not in self.stack:
            return
        for _ in range(times):
            targets = list(item.targets)
            if new_targets and (chosen := self._choose_targets(controller, item.effects, item.card.name, item.source,
                                                               source_qualities(item.card))):
                targets = chosen[0]
            self.stack.append(StackItem(item.card, controller, item.effects, targets, item.ability, item.source, x=item.x,
                                        sacrificed_power=item.sacrificed_power, sacrificed_toughness=item.sacrificed_toughness,
                                        sacrificed_value=item.sacrificed_value, sacrificed_cards=item.sacrificed_cards,
                                        sacrificed_suspected=item.sacrificed_suspected, tapped_power=item.tapped_power))
            self.broadcast({"event": "copied_ability", "seat": controller.index, "card": item.card.name})

    def copy_spell_for_each_other_creature(self, item: StackItem, caster: Seat, source: Permanent) -> None:
        """Mirrorwing Dragon: `caster` copies the spell once for each other creature they control that it could target; each
        copy targets that creature instead of `source`."""
        if item not in self.stack:
            return
        kind = next((target_kind(e) for e in item.effects or () if target_kind(e)), None)
        if kind is None:
            return
        legal = [p for _, p in self.target_options(kind, caster, source_qualities(item.card))]
        for creature in [p for p in caster.battlefield if "Creature" in p.card.type_line and p is not source and p in legal]:
            targets = [[creature if t is source else t for t in target] if isinstance(target, list) else
                       creature if target is source else target for target in item.targets]
            self.stack.append(StackItem(item.card, caster, item.effects, targets, x=item.x, kicked=item.kicked,
                                        kickers=item.kickers, is_copy=True))
            self.broadcast({"event": "copied_spell", "seat": caster.index, "card": item.card.name})
            self._observe("copy", item.card, caster)
        self._additional_copies(item, caster)

    def copy_spell(self, item: StackItem, controller: Seat, new_targets: bool = False, color: str | None = None,
                   changes: CopyChanges | None = None, extra: bool = True) -> None:
        """Put a copy of a spell on the stack under `controller`'s control; it resolves first. It isn't cast, and it
        stops existing instead of going to the graveyard. With `new_targets` the copy's controller chooses its
        targets again (the old ones are still legal choices). Fork's copy is red (`color`); Double Major's has an except clause."""
        if (item not in self.stack and item is not self.resolving_item) or item.ability:  # (a spell may copy itself as it resolves)
            return
        targets = list(item.targets)
        if new_targets and (chosen := self._choose_targets(controller, item.effects, item.card.name,
                                                           colors=source_qualities(item.card))):
            targets = chosen[0]
        card = dataclasses.replace(item.card, colors=(color,)) if color else item.card
        self.stack.append(StackItem(apply_copy_changes(card, changes), controller, item.effects, targets, x=item.x, kicked=item.kicked,
                                    kickers=item.kickers, is_copy=True))
        self.broadcast({"event": "copied_spell", "seat": controller.index, "card": item.card.name})
        self._observe("copy", item.card, controller)
        if extra:  # the last copy of this copying: Twinning Staff adds its own
            self._additional_copies(item, controller, color, changes)

    def _additional_copies(self, item: StackItem, controller: Seat, color: str | None = None, changes: CopyChanges | None = None) -> None:
        """Twinning Staff: "If you would copy a spell one or more times, instead copy it that many times plus an additional time. You may
        choose new targets for the additional copy." (CR 614.1a: once for each Staff, on the whole copying, not on each copy)"""
        for _ in range(sum("twinning" in rules_statics(p.card) for p in controller.battlefield if not self.loses_abilities(p))):
            self.copy_spell(item, controller, new_targets=True, color=color, changes=changes, extra=False)

    def _enters_tapped(self, seat: Seat, rule: EntersTapped, card: Card) -> bool:
        """Whether a permanent entering under `seat`'s control enters tapped, given the lands it sees
        (it isn't on the battlefield yet, so "other lands" are all the lands there)."""
        lands = sum(1 for p in seat.battlefield if is_land(p.card))
        if rule.kind == "always":
            return True
        if rule.kind == "unless_land_types":
            return not any(t in p.card.type_line for p in seat.battlefield for t in rule.types)
        if rule.kind == "unless_lands_at_most":
            return lands > rule.count
        if rule.kind == "unless_lands_at_least":
            return lands < rule.count
        if rule.kind == "unless_opponents":
            return len(self.opponents(seat)) < rule.count
        if rule.kind == "unless_basic_lands":
            return sum(1 for p in seat.battlefield if "Basic" in p.card.type_line and is_land(p.card)) < rule.count
        if rule.kind == "unless_land_type_count":
            return sum(1 for p in seat.battlefield if rule.types[0] in p.card.type_line) < rule.count
        if rule.kind == "unless_opponent_lands":
            return sum(1 for o in self.opponents(seat) for p in o.battlefield if is_land(p.card)) < rule.count
        if rule.kind == "unless_control":  # a planeswalker, a basic land, a Mountain, a legendary creature, a Mount or Vehicle
            return not any(any(all(has_type(p.card, word) for word in alternative.split("+")) for alternative in rule.types)
                           for p in seat.battlefield)
        if rule.kind == "unless_a_player_life":
            return not any(s.life <= rule.count for s in self.live_seats())
        if rule.kind == "if_lands_at_least":
            return lands >= rule.count
        if rule.kind == "if_starting_player":
            return seat.index == self.starting_seat
        if rule.kind in ("unless_condition", "if_condition"):  # any condition of the intervening-if grammar (#569)
            assert rule.condition is not None
            return self.condition_holds(rule.condition, seat) == (rule.kind == "if_condition")
        if rule.kind == "reveal":  # a Snarl: show a matching card from your hand or enter tapped
            matching = [c for c in seat.hand if any(t in c.type_line for t in rule.types)]
            if matching and seat.player.choose(REVEAL_PROMPT(card.name), [f"Reveal {matching[0].name}", "Enter tapped"]) == 0:
                self.broadcast({"event": "revealed", "seat": seat.index, "card": matching[0].name})
                return False
            return True
        # Shock land: you may pay life. (You can only pay life you have to spare.)
        if seat.life > rule.life and seat.player.choose(SHOCK_PROMPT(card.name),
                                                        [f"Pay {rule.life} life", "Enter tapped"]) == 0:
            self.change_life(seat, -rule.life)
            return False
        return True

    def hideaway(self, seat: Seat, source: Permanent, count: int) -> None:
        """Hideaway N: look at the top N cards, exile one face down (remembered by `source`), the rest go to the bottom of
        the library in a random order."""
        top = seat.library[:count]
        if not top:
            return
        pick = seat.player.choose(HIDEAWAY_PROMPT(source.card.name), [c.name for c in top]) if len(top) > 1 else 0
        chosen = top[pick]
        rest = [c for i, c in enumerate(top) if i != pick]
        del seat.library[:len(top)]
        self.rng.shuffle(rest)
        seat.library.extend(rest)
        seat.exile.append(chosen)
        source.exiled_with.append((seat, chosen))
        self.broadcast({"event": "hideaway", "seat": seat.index, "card": source.card.name})  # face down: no name

    def play_hideaway(self, seat: Seat, source: Permanent) -> None:
        """"You may play the exiled card without paying its mana cost": a land needs a land drop; a spell is cast free."""
        found = next(((owner, card) for owner, card in source.exiled_with if any(c is card for c in owner.exile)), None)
        if found is None:
            return
        owner, card = found
        is_a_land = is_land(card)
        if is_a_land and seat.lands_played >= self._land_drops(seat):
            return  # it stays hidden away until a land can be played
        if seat.player.choose(HIDEAWAY_PLAY_PROMPT(card.name), ["Play it", "Don't"]) != 0:
            return
        source.exiled_with.remove(found)
        if is_a_land:
            owner.exile = [c for c in owner.exile if c is not card]
            self._enter(seat, Permanent(card, sick=True))
            self._land_played(seat)
            self.broadcast({"event": "play_land", "seat": seat.index, "card": card.name, "from": "exile"})
        else:
            self._cast(seat, card, owner.exile, free=True)

    def karoo(self, seat: Seat, source: Permanent, land_type: str) -> None:
        """The Karoo cycle: return an untapped land of the type you control to its owner's hand, or sacrifice the Karoo."""
        if not self.on_battlefield(source):
            return
        options = [p for p in seat.battlefield if p is not source and not p.tapped and has_type(p.card, land_type)]
        if options:
            pick = seat.player.choose(KAROO_PROMPT(source.card.name),
                                      [f"Return {self.label(p)}" for p in options] + [SACRIFICE_IT])
            if pick < len(options):
                self.return_to_hand(options[pick])
                return
        self._leave_battlefield(source, "sacrificed")

    def _leave_battlefield(self, permanent: Permanent, reason: str, destination: str = "graveyard") -> None:
        self._leave_together([(permanent, reason)], destination)

    def _leave_together(self, leaving: list[tuple[Permanent, str]], destination: str = "graveyard") -> None:
        outer = self._batch
        self._batch = set() if outer is None else outer  # watchers of "one or more" hear of it once
        try:
            self._leave_together_now(leaving, destination)
        finally:
            self._batch = outer

    def _leave_together_now(self, leaving: list[tuple[Permanent, str]], destination: str) -> None:
        """Permanents leave the battlefield at the same moment (a board wipe, or several
        creatures with lethal damage). They all see each other go (CR 603.10a), so a creature
        that watches for deaths triggers for every other creature that died with it."""
        leaving = [(p, reason) for p, reason in leaving if self.on_battlefield(p)]
        for permanent, _ in leaving:
            permanent.last_power = self.power(permanent)
            permanent.last_controller = self.controller_of(permanent)
            permanent.last_auras = {s.index: n for s in self.seats
                                    if (n := sum(p.attached_to is permanent and "Aura" in p.card.type_line for p in s.battlefield))}
        for permanent, _ in leaving:
            owner = _checked(permanent.last_controller)
            owner.battlefield = [p for p in owner.battlefield if p is not permanent]
            owner.permanent_left_turn = self.turn
        left = {id(permanent) for permanent, _ in leaving}  # an attacker that leaves is removed from combat
        self.combat.attacks = [a for a in self.combat.attacks if id(a.attacker) not in left]
        gone = [(permanent, _checked(permanent.last_controller)) for permanent, _ in leaving]
        for permanent, reason in leaving:
            self.broadcast({"event": reason, "seat": _checked(permanent.last_controller).index, "card": permanent.card.name})
        # Sacrifice triggers look back in time, so what was sacrificed sees itself go.
        everyone = [(p, s) for s in self.live_seats() for p in s.battlefield] + gone
        for permanent, reason in leaving:
            if reason != "sacrificed":
                continue
            controller = _checked(permanent.last_controller)
            if controller.sacrificed_turn != self.turn:
                controller.sacrificed, controller.sacrificed_turn = 0, self.turn
            controller.sacrificed += 1
            for watcher, watcher_seat in everyone:
                if watcher_seat is controller and "Creature" in permanent.card.type_line:
                    self.trigger("sacrifice_creature", watcher, controller)
                if watcher_seat is controller:
                    self.trigger("sacrifice_permanent", watcher, controller)
                if watcher_seat is controller and not _is_token(permanent.card):  # "Whenever you sacrifice a nontoken Elemental"
                    subtypes = subtypes_of(permanent.card)
                    for ability in self._triggers_of(watcher):
                        kind = re.match(r"Whenever you sacrifice a nontoken ([A-Z][a-z]+), ", ability.text)
                        if ability.event == "sacrifice_nontoken_type" and kind and kind[1] in subtypes:
                            self.trigger("sacrifice_nontoken_type", watcher, controller, subject=permanent, text=ability.text)
                if watcher_seat is not controller and "Creature" in permanent.card.type_line:
                    self.trigger("opponent_sacrifice_creature", watcher, watcher_seat, player=controller)
                self.trigger("any_sacrifice", watcher, watcher_seat)
                if watcher is not permanent:
                    self.trigger("other_sacrifice", watcher, watcher_seat)
            self._observe("sacrifice", permanent.card, controller, subject=permanent, extra=gone)  # Tireless Tracker, Mirkwood Bats
        destination_all = destination
        for permanent, _ in leaving:
            controller = _checked(permanent.last_controller)
            destination = ("exile" if destination_all == "graveyard" and permanent.counters.get("finality")
                           and "Creature" in permanent.card.type_line else destination_all)  # a finality counter: exiled, not dying
            if destination == "graveyard" and replacement_effects(permanent.card).graveyard_self:
                destination = "exile"  # the back of a Disturb card: exiled instead of going to a graveyard
            if destination == "graveyard" and replacement_effects(permanent.card).graveyard_shuffle:
                destination = SHUFFLED  # Blightsteel Colossus: shuffled into its library, so it never dies
            if destination == "graveyard" and "Creature" in permanent.card.type_line and self._dies_exiled(permanent, controller):
                destination = "exile"  # Lava Coil, Liesa, Gloomshrieker: exiled instead of dying
            if permanent.unearthed:
                destination = "exile"  # unearth: exiled if it would leave the battlefield, so it never dies or goes to a hand
            if destination == "graveyard":
                if self.graveyarded_turn != self.turn:
                    self.graveyarded_turn, self.graveyarded_count = self.turn, 0
                self.graveyarded_count += 1
            self.trigger("leaves", permanent, controller)  # "When this creature leaves the battlefield" (Soulgorger Orgg)
            if destination == "exile" and permanent.earthbent:  # an earthbent land: "When it ... is exiled, return it to the battlefield tapped."
                self._queue(RETURN_WHEN_EXILED, permanent, controller)
            if destination == "graveyard":  # Rancor: "put into a graveyard from the battlefield"; a token does too (CR 111.7)
                self.trigger("put_into_graveyard", permanent, controller)
                self._observe("permanent_to_graveyard", permanent.card, controller, subject=permanent, extra=gone)
            if destination == "graveyard" and "Creature" in permanent.card.type_line:
                if self._is_modified(permanent, controller):
                    controller.modified_died_turn = self.turn
                if self.deaths_turn != self.turn:
                    self.deaths_turn, self.deaths_count = self.turn, 0
                self.deaths_count += 1
                if controller.died_turn != self.turn:
                    controller.died_turn, controller.died = self.turn, 0
                controller.died += 1
                self.trigger("dies", permanent, controller)
                if permanent.returns_when_dies == self.turn and permanent.returns_with_counter == "+1/+1":
                    self._queue(RETURN_WHEN_DIES_COUNTER, permanent, controller)
                elif permanent.returns_when_dies == self.turn and permanent.returns_with_counter == "suspect":
                    self._queue(RETURN_WHEN_DIES_SUSPECTED, permanent, controller)
                elif permanent.returns_when_dies == self.turn or permanent.earthbent:
                    self._queue(RETURN_WHEN_DIES, permanent, controller)
                if permanent.blitzed:
                    self._queue(BLITZ_DRAW, permanent, controller)
                for attachment, attachment_seat in everyone:  # "When enchanted creature dies"
                    if attachment.attached_to is permanent:
                        self.trigger("host_dies", attachment, attachment_seat, subject=permanent)
                self._observe("creature_dies", permanent.card, controller, subject=permanent, extra=gone)
            elif destination == "graveyard" and ("Artifact" in permanent.card.type_line or "Planeswalker" in permanent.card.type_line):
                # "creature or artifact ... dies", a token too; Cruel Celebrant: "creature or planeswalker" (CR 700.4: a planeswalker dies)
                self._observe("creature_dies", permanent.card, controller, subject=permanent, extra=gone)
            self._observe("permanent_leaves", permanent.card, controller, subject=permanent, extra=gone)
            if permanent.real_card is not None:  # a Clone goes to the graveyard as itself
                permanent.card, permanent.real_card = permanent.real_card, None
            if permanent.transformed_from is not None:  # a double-faced card is its front face everywhere but the battlefield
                permanent.card, permanent.transformed_from = permanent.transformed_from, None
            if permanent.reconfigured is not None:  # an attached Equipment creature goes back to being just a card
                permanent.card, permanent.reconfigured = permanent.reconfigured, None
            if permanent.original is not None:  # a crewed Vehicle goes back to being just a card
                permanent.card, permanent.original = permanent.original, None
            if permanent.vehicled is not None:  # after the crew: a crewed one's `original` is the Vehicle the Aura made it
                permanent.card, permanent.vehicled = permanent.vehicled, None
            if permanent.ungodded is not None:  # a god goes back to being its own card
                permanent.card, permanent.ungodded = permanent.ungodded, None
            where = destination
            if destination == "graveyard" and permanent.paragon_life is not None:  # "exile it and you gain 2 life"
                where = "exile"
                self.change_life(permanent.paragon_life[0], permanent.paragon_life[1])
            if not _is_token(permanent.card):  # tokens stop existing once they leave (CR 111.7)
                self._move_card(permanent.owner or controller, permanent.card, where, from_battlefield=True)
        for permanent, _ in leaving:  # Animate Dead leaves: "that creature's controller sacrifices it"
            host = permanent.attached_to
            if reanimation_aura(permanent.card) is not None and host is not None and self.on_battlefield(host):
                self._leave_battlefield(host, "sacrificed")
        for permanent, _ in leaving:  # whatever they were holding in exile comes back
            held, permanent.linked_exile = permanent.linked_exile, []
            for seat, card in held:
                self._return_from_exile(seat, card)
            from_hand, permanent.held_from_hand = permanent.held_from_hand, []
            for seat, card in from_hand:  # Mesmeric Fiend: to its owner's hand
                if any(c is card for c in seat.exile):
                    seat.exile = [c for c in seat.exile if c is not card]
                    self._move_card(seat, card, "hand")

    def _dies_exiled(self, creature: Permanent, controller: Seat) -> bool:
        """Whether a creature that would die is exiled instead: marked by a spell this turn, a replacement effect on itself ("If this
        creature would die, exile it instead."), or one on a permanent that exiles an opponent's creatures."""
        if creature.exile_if_dies == self.turn or replacement_effects(creature.card).die_exile == "self":
            return True
        return any(replacement_effects(p.card).die_exile == "opponent" for s in self.live_seats() if s is not controller
                   for p in s.battlefield)

    def _exiled_instead(self, owner: Seat) -> bool:
        """Whether a card of `owner`'s going to the graveyard is exiled instead (Rest in Peace, Leyline of the Void)."""
        for seat in self.live_seats():
            for permanent in seat.battlefield:
                kind = replacement_effects(permanent.card).graveyard
                if kind == "any" or (kind == "opponent" and owner is not seat):
                    return True
        return False

    def _void_instead(self, owner: Seat) -> bool:
        """Whether a card of `owner`'s exiled instead of going to the graveyard gets a void counter (an opponent's Dauthi Voidwalker)."""
        return any(replacement_effects(p.card).void_counter for seat in self.live_seats() if seat is not owner for p in seat.battlefield)

    def play_void_card_free(self, seat: Seat) -> None:
        """Dauthi Voidwalker: "Choose an exiled card an opponent owns with a void counter on it. You may play it this turn without paying
        its mana cost." It is played as the ability resolves, like Quintorius's card; a land only with a land drop left."""
        options = [(owner, card) for owner in self.opponents(seat) for card in owner.exile if any(c is card for c in self.void_exiled)]
        if not options:
            return
        pick = seat.player.choose(CHOOSE_EXILED_WITH_PROMPT, [card.name for _, card in options] + [NONE_TAKEN])
        if pick >= len(options):
            return
        owner, card = options[pick]
        self.void_exiled = [c for c in self.void_exiled if c is not card]
        self._play_exiled_free(seat, owner, card)

    def _play_exiled_free(self, seat: Seat, owner: Seat, card: Card) -> None:
        """`seat` plays `card` from `owner`'s exile without paying its mana cost, now: a spell is cast, a land is played only with a
        land drop left (Dauthi Voidwalker, Gix)."""
        if not is_land(card):
            self._cast(seat, card, owner.exile, free=True)
        elif seat.lands_played < self._land_drops(seat):
            owner.exile.remove(card)
            self._enter(seat, Permanent(card, sick=True, owner=owner))
            self._land_played(seat)
            self.broadcast({"event": "play_land", "seat": seat.index, "card": card.name, "from": "exile"})

    def exile_top_cast_nonland_free(self, seat: Seat, victim: Seat) -> None:
        """Mind's Dilation: `victim` exiles the top card of their library; if it's a nonland card, `seat` may cast it without paying its
        mana cost (as the ability resolves). Otherwise it stays exiled."""
        if not victim.library:
            return
        card = victim.library.pop(0)
        victim.exile.append(card)
        self.broadcast({"event": "exiled_from_library", "seat": victim.index, "cards": [card.name], "may_play": not is_land(card)})
        if not is_land(card) and seat.player.choose(CAST_FREE_EXILED_PROMPT, [card.name, NONE_TAKEN]) == 0:
            self._cast(seat, card, victim.exile, free=True)

    def reveal_top_cast_kindred_free(self, seat: Seat) -> None:
        """Descendants' Path: reveal the top card; a creature card that shares a creature type with a creature `seat` controls may be
        cast without paying its mana cost. If it isn't cast, it goes to the bottom of the library."""
        if not seat.library:
            return
        card = seat.library[0]
        self.broadcast({"event": "revealed", "seat": seat.index, "card": card.name})
        types = set(subtypes_of(card)) if "Creature" in card.type_line else set()
        kindred = any(types & set(self.subtypes(p)) for p in seat.battlefield if "Creature" in p.card.type_line)
        if kindred and seat.player.choose(CAST_FREE_EXILED_PROMPT, [card.name, NONE_TAKEN]) == 0:
            self._cast(seat, card, seat.library, free=True)
        else:
            seat.library.append(seat.library.pop(0))

    def look_top_cast_free_once(self, seat: Seat, source: Permanent) -> None:
        """Planetarium of Wan Shi Tong: look at the top card; `seat` may cast it without paying its mana cost, once each turn (counted
        when a card is cast, on `source`)."""
        if not seat.library or source.activated_turn.get(FREE_TOP) == self.turn:
            return
        card = seat.library[0]
        seat.player.notify({"event": "look", "seat": seat.index, "cards": [card.name]})
        if not is_land(card) and not self._cast_barred(seat, card) \
                and seat.player.choose(CAST_FREE_EXILED_PROMPT, [card.name, NONE_TAKEN]) == 0:
            source.activated_turn[FREE_TOP] = self.turn
            self._cast(seat, card, seat.library, free=True)

    def look_top_cast_one_free(self, seat: Seat, count: int, most: int | None = None) -> None:
        """Aetherworks Marvel: look at the top `count` cards; `seat` may cast a spell from among them without paying its mana cost; the
        rest go to the bottom in a random order. `most`: only a spell with mana value that or less (Sunbird's Invocation, Cosmic Cube)."""
        top = seat.library[:count]
        spells = [c for c in top if not is_land(c) and not self._cast_barred(seat, c) and (most is None or c.cmc <= most)]
        if spells and (pick := seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for c in spells] + [NONE_TAKEN])) < len(spells):
            top.remove(spells[pick])
            self._cast(seat, spells[pick], seat.library, free=True)
        rest = seat.library[:len(top)]  # the cast spell has left the library: the others are still on top
        del seat.library[:len(top)]
        self.rng.shuffle(rest)
        seat.library.extend(rest)

    def tibalts_trickery(self, victim: Seat, name: str) -> None:
        """Tibalt's Trickery, after its counter: 1, 2 or 3 at random; `victim` mills that many, then exiles from the top until a nonland
        card with a name other than `name` (the countered spell's), may cast that card without paying its mana cost, and puts the other
        exiled cards on the bottom in a random order."""
        self.mill(victim, self.rng.choice((1, 2, 3)))
        exiled: list[Card] = []
        found = None
        while victim.library and found is None:
            card = victim.library.pop(0)
            victim.exile.append(card)
            exiled.append(card)
            found = card if not is_land(card) and card.name != name else None
        if found is not None and not self._cast_barred(victim, found) and victim.player.choose(CASCADE_PROMPT(found.name), YES_NO) == 0:
            self._cast(victim, found, victim.exile, free=True)
        rest = [c for c in exiled if any(x is c for x in victim.exile)]
        for card in rest:
            victim.exile.remove(card)
        self.rng.shuffle(rest)
        victim.library.extend(rest)

    def look_top_exile_cast_free(self, seat: Seat, count: int) -> None:
        """The Key to the Vault: look at the top `count` cards; `seat` may exile a nonland card from among them; the rest go to the bottom
        in a random order; then it may cast the exiled card without paying its mana cost. Not cast, the card stays exiled."""
        top = seat.library[:count]
        del seat.library[:count]
        nonland = [c for c in top if not is_land(c)]
        exiled = None
        if nonland and (pick := seat.player.choose(EXILE_FROM_TOP_PROMPT, [c.name for c in nonland] + [NONE_TAKEN])) < len(nonland):
            exiled = nonland[pick]
            top.remove(exiled)
            seat.exile.append(exiled)
        self.rng.shuffle(top)
        seat.library.extend(top)
        if exiled is not None and not self._cast_barred(seat, exiled) and seat.player.choose(CASCADE_PROMPT(exiled.name), YES_NO) == 0:
            self._cast(seat, exiled, seat.exile, free=True)

    def search_cast_free(self, seat: Seat, kind: str) -> None:
        """Sunforger: search the library for a card of `kind` and cast it without paying its mana cost, then shuffle. A card that can't
        be cast is not offered: it stays in the library (CR 608.2g: the search and the cast happen as the ability resolves)."""
        matches = _unique([c for c in seat.library if _card_matches(kind, c) and not is_land(c) and not self._cast_barred(seat, c)])
        if matches and (pick := self._searcher(seat).choose(SEARCH_CARD_PROMPT, [c.name for c in matches] + [DONE])) < len(matches):
            if self._opposing_agent(seat) is not None:  # Opposition Agent: found, it is exiled instead of cast
                seat.library.remove(matches[pick])
                self._found(seat, matches[pick])
            else:
                self._cast(seat, matches[pick], seat.library, free=True)
        self.rng.shuffle(seat.library)
        self._searched(seat)

    def reveal_top_cast_if_lesser(self, seat: Seat, than: int) -> None:
        """Rashmi, Eternities Crafter: reveal the top card; `seat` may cast it without paying its mana cost if it's a spell with mana
        value less than `than`; if it isn't cast, it is put into the hand."""
        if not seat.library:
            return
        card = seat.library[0]
        self.broadcast({"event": "revealed", "seat": seat.index, "cards": [card.name]})
        if not is_land(card) and card.cmc < than and not self._cast_barred(seat, card) \
                and seat.player.choose(CASCADE_PROMPT(card.name), YES_NO) == 0:
            self._cast(seat, card, seat.library, free=True)
        if seat.library and seat.library[0] is card:
            seat.hand.append(seat.library.pop(0))

    def exile_until_nonland_cast_or_take(self, seat: Seat, most: int | None, take: bool = True) -> None:
        """Breaching Dragonstorm: exile cards from the top until a nonland card is exiled; `seat` may cast it without paying its mana cost
        if its mana value is `most` or less (None: any); if it isn't cast, it is put into the hand, or stays exiled if not `take` (Nico
        Minoru, Runaway: "You may cast that card without paying its mana cost."). The others stay exiled."""
        found = None
        while seat.library and found is None:
            card = seat.library.pop(0)
            seat.exile.append(card)
            found = None if is_land(card) else card
        if found is None:
            return
        if (most is None or found.cmc <= most) and seat.player.choose(CASCADE_PROMPT(found.name), YES_NO) == 0:
            self._cast(seat, found, seat.exile, free=True)
        if take and any(c is found for c in seat.exile):
            seat.exile.remove(found)
            seat.hand.append(found)

    def cast_two_free_from_hand_or_graveyard(self, seat: Seat, total: int) -> None:
        """Invoke Calamity: up to two instant and/or sorcery spells with total mana value `total` or less from `seat`'s graveyard and/or
        hand, cast without paying their mana costs; they are exiled instead of going to the graveyard."""
        left = total
        for _ in range(2):
            options = [(zone, c) for zone in (seat.hand, seat.graveyard) for c in zone
                       if ("Instant" in c.type_line or "Sorcery" in c.type_line) and c.cmc <= left]
            if not options:
                return
            pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for _, c in options] + [NONE_TAKEN])
            if pick >= len(options):
                return
            zone, card = options[pick]
            left -= int(card.cmc)
            self._cast(seat, card, zone, free=True, exile_after=True)

    def exile_random_from_opponents_cast(self, seat: Seat) -> None:
        """Kefka, Dancing Mad: exile a card at random from each opponent's graveyard; `seat` may cast any number of spells from among them
        without paying their mana costs; then each player who owns a spell cast this way loses life equal to its mana value."""
        exiled = []
        for opponent in self.opponents(seat):
            if opponent.graveyard:
                card = self.rng.choice(opponent.graveyard)
                if self.exile_from_graveyard(GraveyardTarget(card, opponent)):
                    exiled.append((opponent, card))
        lost: list[tuple[Seat, int]] = []
        while spells := [(o, c) for o, c in exiled if not is_land(c) and any(c is x for x in o.exile)]:
            pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for _, c in spells] + [NONE_TAKEN])
            if pick >= len(spells):
                break
            owner, card = spells[pick]
            exiled = [(o, c) for o, c in exiled if c is not card]
            self._cast(seat, card, owner.exile, free=True)
            lost.append((owner, int(card.cmc)))
        for owner, amount in lost:
            self.change_life(owner, -amount)

    def possibility_storm(self, player: Seat, spell: "StackItem | None") -> None:
        """Possibility Storm: `player` exiles the spell they cast from their hand, then exiles cards from the top of their library until a
        card that shares a card type with it; they may cast that card without paying its mana cost; then every card exiled this way goes
        to the bottom of their library in a random order. A spell no longer on the stack is not exiled, but its types still count."""
        if spell is None:
            return
        exiled: list[Card] = []
        if spell in self.stack:  # (a spell cast from a hand is never a copy)
            self.stack.remove(spell)
            player.exile.append(spell.card)
            exiled.append(spell.card)
        types = set(_nonland_types(spell.card))
        found = None
        while player.library and found is None:
            card = player.library.pop(0)
            player.exile.append(card)
            exiled.append(card)
            if types & set(_nonland_types(card)):
                found = card
        self.broadcast({"event": "exiled_from_library", "seat": player.index, "cards": [c.name for c in exiled], "may_play": True})
        if found is not None and not is_land(found) and player.player.choose(CASCADE_PROMPT(found.name), YES_NO) == 0:
            self._cast(player, found, player.exile, free=True)
        rest = [c for c in exiled if any(c is x for x in player.exile)]
        player.exile = [x for x in player.exile if not any(x is c for c in rest)]
        self.rng.shuffle(rest)
        player.library.extend(rest)

    def cast_any_from_hand_free(self, seat: Seat) -> None:
        """The Great Synthesis: `seat` may cast any number of spells from their hand without paying their mana costs, as it resolves."""
        while spells := [c for c in seat.hand if not is_land(c) and not self._cast_barred(seat, c)]:
            pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for c in spells] + [NONE_TAKEN])
            if pick >= len(spells):
                return
            self._cast(seat, spells[pick], seat.hand, free=True)

    def court_of_locthwain(self, seat: Seat, victim: Seat, source: Permanent | None) -> None:
        """Court of Locthwain: exile the top card of `victim`'s library; `seat` may play it for as long as it remains exiled, and mana of
        any type can be spent to cast it. If `seat` is the monarch, it may cast a spell from among the cards exiled with `source` without
        paying its mana cost (as the ability resolves; the card allows it until end of turn)."""
        if victim.library:
            card = victim.library.pop(0)
            seat.exile.append(card)
            seat.borrowed.append((card, victim))
            seat.exile_play.append((card, FOREVER))
            seat.exile_any_mana.append(card)
            if source is not None:
                source.exiled_with.append((seat, card))
            self.broadcast({"event": "exiled_from_library", "seat": victim.index, "cards": [card.name], "may_play": True})
        if source is None or self.monarch is not seat:
            return
        spells = [(owner, c) for owner, c in source.exiled_with if not is_land(c) and any(c is x for x in owner.exile)]
        if spells and (pick := seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for _, c in spells] + [NONE_TAKEN])) < len(spells):
            owner, card = spells[pick]
            self._cast(seat, card, owner.exile, free=True)

    def cast_commander_free(self, seat: Seat) -> None:
        """Geode Golem: `seat` may cast their commander from the command zone without paying its mana cost; the commander tax is an
        additional cost and is still paid (CR 903.8), so only a commander whose tax `seat` can pay is offered."""
        free = AlternativeCost("Cast without paying its mana cost")
        options = [c for c in seat.command_zone if not self._cast_barred(seat, c)
                   and self._payment(seat, c, from_command_zone=True, alternative=free) is not None]
        if not options:
            return
        pick = seat.player.choose(COMMANDER_FREE_PROMPT, [c.name for c in options] + [NONE_TAKEN])
        if pick < len(options):
            self._cast(seat, options[pick], seat.command_zone, from_command_zone=True, free=True)
            seat.commander_casts[options[pick].name] = seat.commander_casts.get(options[pick].name, 0) + 1

    def exile_top_play_free(self, seat: Seat, victim: Seat, count: int, spells_most: int | None = None) -> None:
        """Gix, Yawgmoth Praetor: exile the top `count` cards of `victim`'s library; `seat` may play lands and cast spells from among
        them without paying their mana costs, as the ability resolves (its ruling). What is not played stays exiled. Villainous
        Wealth: only spells, with mana value `spells_most` or less."""
        exiled = victim.library[:count]
        del victim.library[:count]
        victim.exile.extend(exiled)
        self.broadcast({"event": "exiled_from_library", "seat": victim.index, "cards": [c.name for c in exiled], "may_play": True})
        while True:
            options = exiled if spells_most is None else [c for c in exiled if not is_land(c) and c.cmc <= spells_most]
            if not options:
                return
            pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for c in options] + [NONE_TAKEN])
            if pick >= len(options):
                return
            exiled = [c for c in exiled if c is not options[pick]]
            self._play_exiled_free(seat, victim, options[pick])

    def cast_from_hand_free(self, seat: Seat, victim: Seat) -> None:
        """Silent-Blade Oni: `seat` looks at `victim`'s hand and may cast a spell from among those cards without paying its mana cost."""
        spells = _unique([c for c in victim.hand if not is_land(c)])
        pick = seat.player.choose(CAST_FREE_EXILED_PROMPT, [c.name for c in spells] + [NONE_TAKEN]) if spells else 0
        if pick < len(spells):
            self._cast(seat, spells[pick], victim.hand, free=True)

    def exile_all_graveyards(self) -> None:
        for seat in self.live_seats():
            cards, seat.graveyard = seat.graveyard, []
            for card in cards:
                self.broadcast({"event": "left_graveyard", "seat": seat.index, "card": card.name, "to": "exile"})
                self._move_card(seat, card, "exile")
            if cards:
                self._left_graveyard(seat, cards)

    def _factor(self, seat: Seat, attribute: str) -> int:
        """How many times as many tokens or counters `seat`'s replacement effects make (Doubling Season stacks)."""
        factor = 1
        for permanent in seat.battlefield:
            factor *= getattr(replacement_effects(permanent.card), attribute)
        return factor

    def _counters_put_by(self, actor: Seat | None, count: int) -> int:
        """Counters `actor` (the resolving spell's or ability's controller when not said) puts on anything: Vorinclex, Monstrous
        Raider and Innkeeper's Talent at level 3 double what their controller puts, and each Vorinclex an opponent of the actor controls
        halves it, rounded down (CR 614.1). The doubling is applied before the halving."""
        if actor is None and self.resolving_item is not None:
            actor = self.resolving_item.controller
        if actor is None:
            return count
        count *= self._factor(actor, "counters_you_put")
        for opponent in self.opponents(actor):
            for permanent in opponent.battlefield:
                if replacement_effects(permanent.card).opponents_put_half:
                    count //= 2
        return count

    def _counters_to_add(self, seat: Seat, card: Card, counter: str, count: int,
                         receiver: Permanent | None = None) -> int:
        """Counters going onto a permanent `seat` controls: +1/+1 counters get Hardened Scales' extra one first
        (Benevolent Hydra's only for other creatures), then Doubling Season doubles."""
        if counter == "+1/+1":
            creature = "Creature" in card.type_line
            for p in seat.battlefield:
                replacements = replacement_effects(p.card)
                count += replacements.plus_one_permanents
                if creature or "Artifact" in card.type_line:
                    count += replacements.plus_one_artifacts
                if creature:
                    count += replacements.plus_one + (replacements.plus_one_others if p is not receiver else 0)
                count += sum(p is receiver if kind == "self" else _permanent_matches(kind, card) for kind in replacements.plus_one_kinds)
            if creature:
                count *= self._factor(seat, "plus_one_factor")  # Branching Evolution doubles it after the extra ones
        return count * self._factor(seat, "counters")

    def _trigger_times(self, controller: Seat, event: str, entering: Card | None, cause: Seat | None = None,
                       source: Permanent | None = None) -> int:
        """A triggered ability of `source` triggers once, plus once more for each Harmonic Prodigy (another one) when `source` is a
        Shaman or Wizard, plus what _trigger_times_entering adds."""
        if event in ("enters", "enters_untapped", "permanent_enters") and entering is not None and any(
                key.startswith("no_enter_triggers:") and any(kind in entering.type_line for kind in key.partition(":")[2].split(","))
                for _, _, key in self._static_rules()):
            return 0  # Torpor Orb, Doorkeeper Thrull: the entering is an event (CR 603.2) that these abilities say triggers nothing
        times = self._trigger_times_entering(controller, event, entering, cause)
        if source is not None and {"Shaman", "Wizard"} & set(self.subtypes(source)):
            times += sum(replacement_effects(p.card).extra_trigger == "wizard" for p in controller.battlefield if p is not source)
        if source is not None and "Creature" in source.card.type_line:  # Roaming Throne: another creature of the type it named
            kinds = self.subtypes(source)
            times += sum(replacement_effects(p.card).extra_trigger == "chosen_type" and p.chosen_type in kinds
                         for p in controller.battlefield if p is not source)
        return times

    def _trigger_times_entering(self, controller: Seat, event: str, entering: Card | None, cause: Seat | None = None) -> int:
        """How many times an ability of `controller`'s triggers: once, plus once more for each Panharmonicon when an
        artifact or creature (or any permanent, for Yarok) is entering the battlefield, and for each Veyran when
        `controller` casts or copies an instant or sorcery spell."""
        if event in ("cast", "copy") and entering is not None and cause is controller \
                and ("Instant" in entering.type_line or "Sorcery" in entering.type_line):
            return 1 + sum(replacement_effects(p.card).extra_trigger == "spell" for p in controller.battlefield)
        if event not in ("enters", "permanent_enters") or entering is None:
            return 1
        extra = 0
        for permanent in controller.battlefield:
            kind = replacement_effects(permanent.card).extra_trigger
            if kind == "permanent" or (kind == "artifact or creature"
                                       and ("Artifact" in entering.type_line or "Creature" in entering.type_line)):
                extra += 1
        return 1 + extra

    def _move_card(self, seat: Seat, card: Card, zone: str, from_battlefield: bool = False) -> None:
        """Put a card into its owner's graveyard, exile or hand; a commander may go to the
        command zone instead (CR 903.9). Rest in Peace and its kind send a card to exile instead of a graveyard."""
        if zone == "graveyard" and replacement_effects(card).graveyard_shuffle:
            zone = SHUFFLED  # the card's own replacement effect works from every zone (CR 614.12)
        elif zone == "graveyard" and self._exiled_instead(seat):
            zone = "exile"
            if self._void_instead(seat):  # Dauthi Voidwalker: "instead exile it with a void counter on it"
                self.void_exiled.append(card)
        if card.name in seat.commander_names:
            if seat.player.choose(COMMAND_ZONE_PROMPT, ["Command zone", "Library" if zone == SHUFFLED else zone.capitalize()]) == 0:
                seat.command_zone.append(card)
                self.broadcast({"event": "to_command_zone", "seat": seat.index, "card": card.name})
                return
        if zone == "library_top":
            seat.library.insert(0, card)
            return
        if zone == "library_third":  # Braided Quipu: "into its owner's library third from the top"
            seat.library.insert(2, card)
            return
        if zone == "library_second":  # Deem Inferior
            seat.library.insert(1, card)
            return
        if zone == SHUFFLED:  # revealed, then shuffled into its owner's library
            self.broadcast({"event": "revealed", "seat": seat.index, "card": card.name})
            seat.library.append(card)
            self.rng.shuffle(seat.library)
            return
        {"exile": seat.exile, "hand": seat.hand, "graveyard": seat.graveyard, "library": seat.library}[zone].append(card)
        if zone == "graveyard":  # "Whenever a creature card is put into your graveyard from anywhere"
            self._observe("card_to_graveyard", card, seat, from_battlefield=from_battlefield)

    def _unpair(self) -> None:
        """A pair ends when either creature is gone, is no longer a creature, or when they are no longer under one player's control (CR 702.95e)."""
        for seat in self.seats:
            for p in seat.battlefield:
                partner = p.paired
                if partner is not None and not (partner.paired is p and partner in seat.battlefield
                                                and "Creature" in p.card.type_line and "Creature" in partner.card.type_line):
                    p.paired = None
                    if partner.paired is p:
                        partner.paired = None

    def _vehicles(self) -> None:
        """Swift Reconfiguration: "Enchanted permanent is a Vehicle artifact with crew N and it loses all other card types." While such an
        Aura is attached, the permanent's card is that Vehicle (its supertypes, abilities and power and toughness kept, with "Crew N"
        added); once no such Aura is, its real card is back (CR 205.1a, 613.1d: a type-changing effect lasts while the Aura does)."""
        crews = {id(a.attached_to): n for s in self.seats for a in s.battlefield
                 if a.attached_to is not None and (n := vehicle_crew(a.card))}
        for seat in self.seats:
            for permanent in seat.battlefield:
                n = crews.get(id(permanent), 0)
                if n and permanent.vehicled is None:
                    real = permanent.original or permanent.card
                    supertypes = [w for w in real.type_line.partition("\u2014")[0].split() if w in ("Legendary", "Snow", "Basic", "World")]
                    permanent.vehicled, permanent.original = real, None
                    permanent.card = dataclasses.replace(real, type_line=" ".join(supertypes + ["Artifact \u2014 Vehicle"]),
                                                         oracle_text=f"{real.oracle_text}\nCrew {n}".lstrip())
                    self.broadcast({"event": "became_vehicle", "card": real.name, "crew": n})
                elif not n and permanent.vehicled is not None:
                    permanent.card, permanent.vehicled, permanent.original = permanent.vehicled, None, None

    def _devotion_gods(self) -> None:
        """The Theros gods: "As long as your devotion to red is less than five, CARDNAME isn't a creature." While the devotion is short its
        card is the same card without the creature type (and so without power and toughness in play); once it is enough, its real card is
        back (CR 700.5: devotion counts the mana symbols in the costs of the permanents its controller controls, the god's own too). A god
        that stops being a creature leaves combat (CR 506.4)."""
        for seat in self.seats:
            for permanent in list(seat.battlefield):
                real = permanent.ungodded or permanent.card
                if (rule := devotion_god(real)) is None:
                    continue
                short = self.evaluate(Amount("devotion", rule[0]), seat) < rule[1]
                if short and permanent.ungodded is None and "Creature" in real.type_line:
                    permanent.ungodded = real
                    permanent.card = dataclasses.replace(real, type_line=re.sub(r"\bCreature ", "", real.type_line, count=1))
                    self.combat.attacks = [a for a in self.combat.attacks if a.attacker is not permanent]
                    self.broadcast({"event": "not_a_creature", "card": real.name})
                elif not short and permanent.ungodded is not None:
                    permanent.card, permanent.ungodded = permanent.ungodded, None
                    self.broadcast({"event": "is_a_creature", "card": real.name})

    def _check_state(self) -> None:
        """State-based actions (CR 704.5): losing the game, lethal damage, zero toughness or loyalty."""
        while True:
            changed = False
            self._unpair()
            self._vehicles()
            self._devotion_gods()
            for seat in self.live_seats():
                if seat.speed == 0 and any(self.has_keyword(p, "start your engines!") for p in seat.battlefield):  # CR 702.179: speed starts at 1
                    seat.speed = 1
                if (not seat.citys_blessing and len(seat.battlefield) >= 10
                        and any(has_keyword(p.card, "ascend") for p in seat.battlefield)):
                    seat.citys_blessing = True
                    self.broadcast({"event": "citys_blessing", "seat": seat.index})
                if (not seat.enduring_story and any(storied(p.card) for p in seat.battlefield)
                        and sum("Artifact" in p.card.type_line or "Legendary" in p.card.type_line or "Saga" in p.card.type_line
                                for p in seat.battlefield) >= 3):
                    seat.enduring_story = True  # Storied: "for the rest of the game"
                    self.broadcast({"event": "enduring_story", "seat": seat.index})
                reason = ("opponent_won" if any(o.wins_game for o in self.seats if o is not seat)
                          else "life" if seat.life <= 0
                          else "empty_library" if seat.drew_from_empty
                          else "effect" if seat.lost_by_effect
                          else "poison" if seat.player_counters.get("poison", 0) >= POISON_LIMIT
                          else "commander_damage" if self.format.commander_damage is not None and any(d >= self.format.commander_damage for d in seat.commander_damage.values())
                          else None)
                if reason:
                    seat.lost = True
                    seat.battlefield = []  # CR 800.4a: their objects leave the game
                    self.stack = [item for item in self.stack if item.controller is not seat]
                    self.combat.attacks = [a for a in self.combat.attacks
                                           if a.defender is not seat and a.controller is not seat]
                    self.broadcast({"event": "player_lost", "seat": seat.index, "reason": reason})
                    if self.monarch is seat:  # CR 725.4: the active player takes it, if they're still in
                        self.monarch = None
                        if not self.seats[self.active].lost:
                            self.become_monarch(self.seats[self.active])
                    if self.initiative is seat:  # CR 726.4: the active player takes it, if they're still in
                        self.initiative = None
                        if not self.seats[self.active].lost:
                            self.take_initiative(self.seats[self.active])
                    changed = True
            dying: list[tuple[Permanent, str]] = []
            for seat in self.live_seats():
                for permanent in list(seat.battlefield):
                    counters = permanent.counters
                    cancel = min(counters.get(PLUS, 0), counters.get(MINUS, 0))
                    if cancel:  # CR 704.5q
                        counters[PLUS] -= cancel
                        counters[MINUS] -= cancel
                    holder = permanent.control_aura  # Control Magic let go of it: it goes back
                    if holder is not None and (not self.on_battlefield(holder) or holder.attached_to is not permanent):
                        self._return_control(permanent)
                        changed = True
                    keeper = permanent.control_keeper  # Roil Elemental left, or its controller lost control of it: it goes back
                    if keeper is not None and (self.controller_of(keeper) is None if permanent.keeper_any_controller
                                               else self.controller_of(keeper) is not seat):
                        self._return_control(permanent)
                        changed = True
                    host = permanent.attached_to
                    if host is not None and aura_controls(permanent.card) and self.on_battlefield(host) \
                            and self.controller_of(host) is not seat:  # Control Magic takes control of its creature
                        self.gain_control(host, seat, aura=permanent)
                        changed = True
                    if host is not None and (not self.on_battlefield(host)
                                             or self.protected_from(host, source_qualities(permanent.card))
                                             and not keeps_its_protection_aura(permanent.card)  # Flickering Ward stays
                                             and not any(a.attached_to is host and spares_your_attachments(a.card)
                                                         for a in seat.battlefield)):  # Benevolent Blessing spares its controller's
                        self.detach(permanent)  # CR 704.5n: Equipment stays, unattached
                        host = None
                    if "Aura" in permanent.card.type_line and host is None and permanent.enchanted_player is not None \
                            and not permanent.enchanted_player.lost:
                        pass  # a Curse on a player still in the game (CR 704.5m: it is put into the graveyard once that player leaves)
                    elif "Aura" in permanent.card.type_line and host is None:
                        if permanent.bestowed_from is not None:  # CR 702.103f: it becomes a creature again
                            permanent.card, permanent.bestowed_from = permanent.bestowed_from, None
                            self.broadcast({"event": "bestow_ended", "card": permanent.card.name})
                            changed = True
                        else:
                            dying.append((permanent, "unattached"))  # CR 704.5m
                            continue
                    chapters = saga_chapters(permanent.card)
                    if (chapters and permanent.counters.get("lore", 0) >= max(chapters)
                            and not self._chapter_pending(permanent)):  # CR 714.4: done once the last chapter has resolved
                        dying.append((permanent, "saga_done"))
                        continue
                    current = self.toughness(permanent)
                    creature = current is not None
                    if (creature and current <= 0) or (permanent.loyalty is not None and permanent.loyalty <= 0):
                        dying.append((permanent, "died"))
                    elif (creature and (permanent.damage >= current or permanent.deathtouched)
                          and not self.has_keyword(permanent, "indestructible")):
                        if not self._saved_from_destruction(permanent):
                            dying.append((permanent, "destroyed"))
            dying += self._legend_rule({id(p) for p, _ in dying})
            if dying:  # all at once (CR 704.3)
                self._leave_together(dying)
                changed = True
            if not changed:
                self._state_triggers()
                return

    def _state_triggers(self) -> None:
        """CR 603.8: a state trigger ("When you control no Islands, sacrifice this creature.") triggers whenever the state is true, but
        only once until it has resolved or left the stack."""
        for seat in self.live_seats():
            for permanent in list(seat.battlefield):
                for ability in self._triggers_of(permanent):
                    if ability.event != "control_none" or self.loses_abilities(permanent):
                        continue
                    land = re.match(r"When you control no (\w+?)s?,", ability.text, re.I)
                    if land is None or any(land[1] in self.subtypes(p) for p in seat.battlefield):
                        continue
                    if any(i.source is permanent and i.ability is ability for i in self.stack) \
                            or any(t.permanent is permanent and t.ability is ability for t in self.pending):
                        continue
                    self._queue(ability, permanent, seat)

    def _legend_rule(self, leaving: set[int]) -> list[tuple["Permanent", str]]:
        """CR 704.5j: a player who controls two or more legendary permanents with the same name chooses one of them, and the rest are put
        into their owners' graveyards (not destroyed: indestructible doesn't help). Not for a player with Sakashima of a Thousand Faces's
        "The "legend rule" doesn't apply to permanents you control." """
        exempt = {id(owner) for owner, _, key in self._static_rules() if key == "no_legend_rule"}
        dying: list[tuple[Permanent, str]] = []
        for seat in self.live_seats():
            if id(seat) in exempt:
                continue
            named: dict[str, list[Permanent]] = {}
            for permanent in seat.battlefield:
                if "Legendary" in permanent.card.type_line and id(permanent) not in leaving:
                    named.setdefault(permanent.card.name, []).append(permanent)
            for name, same in named.items():
                if len(same) > 1:
                    keep = seat.player.choose(LEGEND_PROMPT(name), [self.label(p) for p in same])
                    dying += [(p, "legend_rule") for i, p in enumerate(same) if i != keep]
        return dying

    def _chapter_pending(self, saga: Permanent) -> bool:
        """Whether a chapter ability of `saga` is waiting to go on the stack or is on it."""
        return any(i.source is saga for i in self.stack) or any(t.permanent is saga for t in self.pending)

    def _turn_order(self, start: int) -> list[Seat]:
        return [self.seats[(start + i) % len(self.seats)] for i in range(len(self.seats))]

    def _next_live_seat(self, index: int) -> int:
        for seat in self._turn_order(index)[1:]:
            if not seat.lost:
                return seat.index
        return index

    def broadcast(self, event: dict, skip: Seat | None = None) -> None:
        for seat in self.seats:
            if seat is not skip:
                seat.player.notify(event)
        for spectator in self.spectators:
            spectator.notify(event)



def _watch_type_matches(kind: str, card: Card) -> bool:
    """Whether `card` is what a watch looks for: "creature", "land", ..., or for casts
    "spell", "creature spell", "noncreature spell", "instant or sorcery spell", "red spell",
    "historic spell", "aura, equipment, or vehicle spell", ..."""
    if m := re.fullmatch(r"(.+ or .+) permanent spell", kind):  # "a Faerie or Wizard permanent spell": either type, and a permanent
        return not ("Instant" in card.type_line or "Sorcery" in card.type_line) and any(parse_filter(n).matches(card) for n in m[1].split(" or "))
    if kind == "spell with {x} in its mana cost":
        return "{X}" in card.mana_cost
    if kind == "permanent spell with a mana cost that contains {x}":
        return "{X}" in card.mana_cost and not ("Instant" in card.type_line or "Sorcery" in card.type_line)
    if kind == "instant or sorcery spell with {x} in its mana cost":
        return "{X}" in card.mana_cost and ("Instant" in card.type_line or "Sorcery" in card.type_line)
    return parse_filter(kind).matches(card)


def _is_searched_land(card: Card, subtypes: tuple[str, ...]) -> bool:
    """A basic land card, or (with `subtypes`) any land card with one of those land types."""
    if "Land" not in card.type_line:
        return False
    if not subtypes:
        return "Basic" in card.type_line
    if subtypes == ("*",):  # "a land card"
        return True
    if subtypes == ("nonbasic",):  # "a nonbasic land card"
        return "Basic" not in card.type_line
    return any(sub in card.type_line for sub in subtypes)


def _starting_loyalty(card: Card) -> int | None:
    return int(card.loyalty) if card.loyalty and card.loyalty.isdigit() else None


def _card_matches(kind: str, card: Card) -> bool:
    """Whether a card in a library or graveyard is of `kind`: "card", "permanent", "creature|mv<=3", "basic land", ... (filters.py)."""
    if kind == "instant or flash":  # Mystical Teachings: "an instant card or a card with flash" (the flash is the other card's own)
        return "Instant" in card.type_line or has_keyword(card, "flash")
    return parse_filter(kind).matches(card)


def _shown(ability_text: str, card: Card) -> str:
    """An ability's rules text as players see it: the card's name, not the CARDNAME placeholder."""
    return ability_text.replace("CARDNAME", card.name)


def _is_token(card: Card) -> bool:
    return card.type_line.startswith("Token")


def _is_permanent(card: Card) -> bool:
    return any(t in card.type_line for t in PERMANENT_TYPES)


def _effects(card: Card) -> list | None:
    """Spell effects for instants and sorceries. A permanent spell has none (it just enters the
    battlefield) except an Aura, which has to target what it will enchant."""
    if _is_permanent(card):
        kind = aura_kind(card)
        return [AttachAura(kind)] if kind else []
    return spell_effects(card)


def _spell_matches(kind: str, card: Card) -> bool:
    """Whether a spell is the kind a cost reduction names: a color letter, "spell", "noncreature",
    "instant and sorcery", or a card type."""
    if kind == "spell":
        return True
    if kind == "targets a creature":  # Killian, Ink Duelist
        return _targets_a_creature(card)
    return parse_filter(kind).matches(card)


def _targets_a_creature(card: Card) -> bool:
    """Whether casting the card means choosing a creature as a target: an Aura that enchants one, or a spell with such a target."""
    if (enchants := aura_kind(card)) is not None:
        return "creature" in enchants
    return any("creature" in (target_kind(e) or "") for e in (_effects(card) or []))


COMBAT_STEPS = {"beginning_of_combat", "declare_attackers", "declare_blockers", "combat_damage", "end_of_combat"}


def _flash_covers(kind: str, card: Card) -> bool:
    """Whether "You may cast <kind> spells as though they had flash" covers `card`: "spell" is any, "creature", "sorcery", or a
    creature type ("spirit"), or "noncreature" (Valley Floodcaller)."""
    types = card.type_line.lower().replace("\u2014", " ").split()
    return kind == "spell" or (kind.removeprefix("non") not in types if kind.startswith("non") else kind in types)


def _instant_speed(card: Card) -> bool:
    return "Instant" in card.type_line or has_keyword(card, "flash")


def _permanent_matches(kind: str, card: Card) -> bool:
    """Whether a permanent's card is of `kind` ("creature", "nonland permanent", "black creature", "Elf", ...): see filters.py."""
    return parse_filter(kind).matches(card)


def _without_creature(card: Card) -> Card:
    """Impending: the card as it is while it has time counters, its types without Creature."""
    head, dash, tail = card.type_line.partition(" \u2014 ")
    return dataclasses.replace(card, type_line=" ".join(w for w in head.split() if w != "Creature") + (f" \u2014 {tail}" if dash else ""))


def _card_type_count(cards: list[Card]) -> int:
    """How many card types there are among `cards` (CR 205.2a; Kindred counts, as for delirium)."""
    return len({t for c in cards for t in ("Artifact", "Battle", "Creature", "Enchantment", "Instant", "Kindred", "Land", "Planeswalker",
                                         "Sorcery") if t in c.type_line.partition("\u2014")[0]})


def _is_instant_or_sorcery(card: Card) -> bool:
    return "Instant" in card.type_line or "Sorcery" in card.type_line


def _take(cards: list[Card], name: str) -> Card:
    card = next(c for c in cards if c.name == name)
    cards.remove(card)
    return card


def _take_face(cards: list[Card], name: str) -> Card:
    """The card named `name` leaves the list; if it is the back face of a double-faced card, that face comes out."""
    card = next(c for c in cards if c.name == name or (c.back and c.back.name == name))
    cards.remove(card)
    return card.back if card.back and card.back.name == name else card


def _extra_text(cost) -> str:
    """How an additional cost is shown when there is a choice of two."""
    return (f"Sacrifice a {cost.sacrifice}" if cost.sacrifice else "Discard a card" if cost.discard
            else f"Pay {cost.life} life" if cost.life else f"Blight {cost.blight}" if cost.blight
            else f"Pay {cost.mana}" if cost.mana else "Pay nothing more")


def _unique(cards: list[Card]) -> list[Card]:
    return list({c.name: c for c in cards}.values())
