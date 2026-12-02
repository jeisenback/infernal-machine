"""Rules text that is always on: static abilities, replacement effects, protection, restrictions, grants."""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from ..creature_types import CREATURE_TYPES
from ..cards import Card
from ..characteristics import LOSES, Modifier

from .common import (
    CANT_ATTACK,
    CANT_BE_BLOCKED,
    CANT_BLOCK,
    MUST_ATTACK,
    PROTECTION,
    PROTECTION_CHOSEN,
    _COLOR_LETTER,
    _COUNTER,
    _KEYWORDS,
    _KEYWORDS_BARE,
    _KW,
    _LAND_TYPE,
    _N,
    _N_FIXED,
    _NUM,
    _PT,
    _SELF,
    _WARD_MANA,
    _count,
    _number,
    _counter_name,
    _keyword_list,
    _modifier,
    _protection_keywords,
    _signed,
    protection_tokens,
    rules_lines,
)
from .outcomes import Amount, Condition, CopyChanges, EntersTapped, _copy_changes, _CLASS_LEVEL_LINE, _ENCHANT, _amount, _condition
from .activated import ActivatedAbility, _ACTIVATED, _cost_fields, _parse_activated
from .triggers import _ABILITY_WORD, FADING, VANISHING, TriggeredAbility, triggered_abilities
from .mana import _ADD_ANY, _ADD_EITHER, _ADD_SYMBOLS, _mana_from_line, is_mana_ability


_ENTERS_WITH = re.compile(rf"{_SELF} enters (?:tapped )?with (twice X|{_N}) {_COUNTER} on it\.", re.I)


_ESCAPES_WITH = re.compile(rf"{_SELF} escapes with {_N_FIXED} {_COUNTER} on it\.", re.I)  # Woe Strider


_IF_KICKED = re.compile(rf"if {_SELF} was kicked, ", re.I)


_IF_BLOODTHIRSTY = re.compile(r"if an opponent was dealt damage this turn, ", re.I)  # Bloodthirst
_IF_ATTACKED = re.compile(r" if you attacked this turn\.$", re.I)  # Raid: "This creature enters with a +1/+1 counter on it if you attacked this turn."


_ENTERS_PER_KICK = re.compile(rf"{_SELF} enters with an? {_COUNTER} on it for each time it was kicked\.", re.I)


def enters_with_counters(card: Card, kicked: int = 0, escaped: bool = False, bloodthirsty: bool = False,
                         raided: bool = False, delved_spells: int = 0) -> dict[str, int | str]:
    """Counters from "This creature enters with N (or X) +1/+1 counters on it.", plus, when `kicked` (the number
    of times), "If this creature was kicked, it enters with N +1/+1 counters on it." and multikicker's
    "... enters with a +1/+1 counter on it for each time it was kicked."; and, when `bloodthirsty`, "If an opponent
    was dealt damage this turn, this creature enters with N +1/+1 counters on it."; and, when `raided` (the controller attacked
    this turn), "This creature enters with N +1/+1 counters on it if you attacked this turn." """
    counters: dict[str, int | str] = {}

    def add(name: str, number: int) -> None:
        held = counters.get(name, 0)
        assert isinstance(held, int)  # "X" and "2X" stand alone
        counters[name] = held + number

    for line in rules_lines(card):
        if b := _IF_BLOODTHIRSTY.match(line):
            if not bloodthirsty:
                continue
            line = line[b.end():]
        if r := _IF_ATTACKED.search(line):
            if not raided:
                continue
            line = _ABILITY_WORD.sub("", line[:r.start()] + ".")  # "Raid — ": the word only labels the condition
        if kicked and (k := _IF_KICKED.match(line)):
            line = line[k.end():]
        if m := _ENTERS_WITH.fullmatch(line):
            name = _counter_name(m[3])
            count = "2X" if m[1].lower() == "twice x" else _count(m[2])  # "2X": twice the X paid
            if isinstance(count, int):
                add(name, count)
            else:
                counters[name] = count
        elif escaped and (m := _ESCAPES_WITH.fullmatch(line)):
            name = _counter_name(m[2])
            add(name, _number(m[1]))
        elif kicked and (m := _ENTERS_PER_KICK.fullmatch(line)):
            name = _counter_name(m[1])
            add(name, kicked)
        elif delved_spells and _ENTERS_PER_DELVED.fullmatch(line):  # Murktide Regent
            add("+1/+1", delved_spells)
        elif v := VANISHING.fullmatch(line):  # CR 702.63a: "This permanent enters with N time counters on it."
            add("time", int(v[1]))
        elif f := FADING.fullmatch(line):  # CR 702.32a: "This permanent enters with N fade counters on it."
            add("fade", int(f[1]))
    return counters


_ENTERS_PER_DELVED = re.compile(r"This creature enters with a \+1/\+1 counter on it for each instant and sorcery card exiled with it\.")


# Golgari Grave-Troll, Diregraf Colossus: "This creature enters with a +1/+1 counter on it for each creature card in your graveyard."
_ENTERS_PER_AMOUNT = re.compile(rf"{_SELF} enters with a \+1/\+1 counter on it for each (.+)\.", re.I)


SUNBURST = re.compile(r"Sunburst")  # CR 702.44a: a counter for each color of mana spent to cast it (Game._enter)


def has_sunburst(card: Card) -> bool:
    """Sunburst: "This enters with a +1/+1 counter on it for each color of mana spent to cast it if it's a creature, and with a charge
    counter on it for each color otherwise." (CR 702.44a)"""
    return any(SUNBURST.fullmatch(line) for line in rules_lines(card))


@lru_cache(maxsize=None)
def entering_counters_amount(card: Card) -> "Amount | None":
    """How many +1/+1 counters the card enters with by an amount the game works out as it enters, or None."""
    return next((a for line in rules_lines(card) if (m := _ENTERS_PER_AMOUNT.fullmatch(_ABILITY_WORD.sub("", line))) and (a := _amount(m[1]))),
                None)  # (Converge — : the ability word is only a label)


def is_enters_with_counters(line: str) -> bool:
    if k := _IF_KICKED.match(line) or _IF_BLOODTHIRSTY.match(line):
        line = line[k.end():]
    line = _ABILITY_WORD.sub("", line) if _ENTERS_PER_AMOUNT.fullmatch(_ABILITY_WORD.sub("", line)) else line  # Crystalline Crawler: "Converge — ..."
    if r := _IF_ATTACKED.search(line):
        line = _ABILITY_WORD.sub("", line[:r.start()] + ".")
    return (_ENTERS_WITH.fullmatch(line) is not None or _ENTERS_PER_KICK.fullmatch(line) is not None or SUNBURST.fullmatch(line) is not None
            or RIOT.fullmatch(line) is not None or AMPLIFY.fullmatch(line) is not None
            or _ESCAPES_WITH.fullmatch(line) is not None or _ENTERS_PER_DELVED.fullmatch(line) is not None
            or ((m := _ENTERS_PER_AMOUNT.fullmatch(line)) is not None and _amount(m[1]) is not None))


@lru_cache(maxsize=None)
def printed_protection(card: Card) -> frozenset[str]:
    """What a card has protection from (color letters, card types, "everything") by its own keyword line, such as
    "Flying, protection from red and from blue". An ability that gives protection to something
    else ("Equipped creature has protection from red") doesn't count."""
    letters: set[str] = set()
    for line in rules_lines(card):
        if PROTECTION.search(line) and re.fullmatch(rf"{_KW}(?:, {_KW})*", line, re.I):
            for keyword in _protection_keywords(line):
                letters |= protection_tokens(keyword)
    return frozenset(letters)


_WARD = re.compile(rf"(?:^|, )ward ({_WARD_MANA})(?:,|$)", re.I)


_WARD_DASH = re.compile(r"ward\u2014(.+?)\.?", re.I)  # "Ward\u2014Pay 3 life."


def ward_fields(cost: str) -> dict[str, Any] | None:
    """A ward cost as the fields of an activated ability's cost: only mana, life, discarding and sacrificing."""
    fields = _cost_fields(cost[:1].upper() + cost[1:])  # the report reads lowercased text
    if fields is None or any(fields.get(key) for key in ("tap", "sacrifice", "exile_graveyard", "tap_creatures", "exile_source",
                                                         "bounce_source", "life_identity")):
        return None
    if fields.get("discard", 0) > 1 or fields.get("sacrifice_count", 1) > 1:  # ward pays one card or permanent
        return None
    return fields


@lru_cache(maxsize=None)
def ward_cost(card: Card) -> str | None:
    """The cost of ward: "{2}" for "Ward {2}", or "Pay 3 life" for "Ward\u2014Pay 3 life." (or None)."""
    for line in rules_lines(card):
        if m := _WARD.search(line):
            return m[1]
        if (m := _WARD_DASH.fullmatch(line)) and ward_fields(m[1]) is not None:
            return m[1]
    return None


def is_ward_line(text: str) -> bool:
    return (re.fullmatch(rf"ward {_WARD_MANA}", text, re.I) is not None
            or ((m := _WARD_DASH.fullmatch(text)) is not None and ward_fields(m[1]) is not None))


_ATTACK_TAX = re.compile(r"Each creature with one or more counters on it can't attack you or planeswalkers you control unless "
                         r"its controller pays \{X\}, where X is the number of counters on that creature\.")


@lru_cache(maxsize=None)
def attack_tax_per_counter(card: Card) -> int:
    """Nils, Discipline Enforcer: how many times the card taxes each counter on a creature that attacks its controller."""
    return sum(_ATTACK_TAX.fullmatch(line) is not None for line in rules_lines(card))


def is_attack_tax_line(line: str) -> bool:
    return _ATTACK_TAX.fullmatch(line) is not None or _attack_tax(line) is not None


@dataclass(frozen=True)
class AttackTax:
    """What each creature that attacks this card's controller costs its controller: the `cost` ({2}, {W/P}), or `amount` generic mana
    when the cost is {X} and X is a count the card's controller works out ("the number of enchantments you control")."""
    cost: str = ""
    amount: Amount | None = None


_FLAT_ATTACK_TAX = re.compile(r"Creatures can't attack you(?: or planeswalkers you control)? unless their controller pays "
                              r"(\{\d+\}|\{[WUBRG]/P\}|\{X\}) for each (?:creature they control that's attacking you(?: or planeswalkers you control)?"
                              r"|of those creatures)(?:, where X is (.+))?\.")


def _attack_tax(line: str) -> AttackTax | None:
    """The tax a "Creatures can't attack you unless their controller pays ..." line sets, or None if it isn't one we understand."""
    if not (m := _FLAT_ATTACK_TAX.fullmatch(line)):
        return None
    if m[1] == "{X}":
        amount = _amount(m[2]) if m[2] else None
        return AttackTax(amount=amount) if amount is not None else None
    return AttackTax(cost=m[1]) if not m[2] else None


def attack_taxes(card: Card) -> list[AttackTax]:
    """Ghostly Prison, Baird, Norn's Annex, Sphere of Safety: the tax on each creature attacking the card's controller."""
    return [tax for line in rules_lines(card) if (tax := _attack_tax(line)) is not None]


@dataclass(frozen=True)
class CombatRestriction:
    """A static ability that limits who attacks or blocks: `kind` is "no_attack_tribe" (Inklings can't attack you),
    "no_attack_enchanted" (creatures enchanted by an Aura you control can't attack you), "block_only_flying" (Brazen Borrower)
    "weaker_cant_block" (Elusive Otter: creatures with less power can't block it) or "unleashed" (it can't block while it has a +1/+1
    counter on it). The blocking ones take a creature test
    in `what` ("power<=2", "type:Artifact", "color:U", "keyword:flying"): "not_blocked_by" (can't be blocked by creatures that
    pass it), "only_blocked_by" (can't be blocked except by creatures that pass it), "cant_block" (can't block attackers that pass
    it); and a number in `what`: "max_blockers" (can't be blocked by more than N creatures), "min_blockers" (can't be blocked
    except by N or more creatures), "extra_blocks" (it can block N more attackers than one); "as_unblocked" (its controller may have it assign its combat
    damage as though it weren't blocked)."""
    kind: str
    what: str = ""  # the creature type for "no_attack_tribe"; for "unless", what it can't do: "attack", "block" or "attack or block"
    condition: "Condition | None" = None  # "unless": "This creature can't attack or block unless you have the city's blessing."


_COLORS = "|".join(_COLOR_LETTER)


def _power_test(m: re.Match, first: int) -> str:
    return f"power{'<=' if m[first + 1].lower() == 'less' else '>='}{m[first]}"


UNLEASH = re.compile(r"Unleash")  # CR 702.98a: it may enter with a +1/+1 counter (Game), and can't block while it has one


AMPLIFY = re.compile(r"Amplify (\d+)")  # CR 702.38a: N +1/+1 counters for each card revealed from the hand that shares a creature type
RIOT = re.compile(r"Riot")  # CR 702.136a: as it enters, a +1/+1 counter or haste, its controller's choice (Game._enter)


def amplify_of(card: Card) -> int | None:
    """Amplify N: "As this creature enters, put N +1/+1 counters on it for each card you reveal that shares a creature type with it in
    your hand." (CR 702.38a) The N, or None."""
    return next((int(m[1]) for line in rules_lines(card) if (m := AMPLIFY.fullmatch(line))), None)


def riots(card: Card) -> bool:
    """Riot: "You may have this creature enter with a +1/+1 counter on it. If you don't, it gains haste." (CR 702.136a)"""
    return any(RIOT.fullmatch(line) for line in rules_lines(card))


def unleashes(card: Card) -> bool:
    """Unleash: "You may have this creature enter with a +1/+1 counter on it." (CR 702.98a)"""
    return any(UNLEASH.fullmatch(line) for line in rules_lines(card))


_COMBAT_RESTRICTIONS = [
    (re.compile(rf"{_SELF} can't attack unless defending player controls an? (Island|Swamp|Mountain|Forest|Plains|creature with flying"
                r"|(?:white|blue|black|red|green) permanent)\.", re.I),  # Serpent of the Endless Sea, Whimwader, Lurking Green Dragon
     lambda m: CombatRestriction("unless_defender_controls", m[1])),
    (re.compile(rf"{_SELF} can't (attack|block|attack or block) unless (.+)\.", re.I),  # Wayward Swordtooth, Topiary Stomper, Slumbering Dragon
     lambda m: CombatRestriction("unless", m[1].lower(), c) if (c := _condition(m[2])) is not None else None),
    (re.compile(rf"{_SELF} can't be blocked by creatures with power (\d+) or (less|greater)\.", re.I),
     lambda m: CombatRestriction("not_blocked_by", _power_test(m, 1))),
    (re.compile(rf"{_SELF} can't be blocked by (artifact creatures|Walls)\.", re.I),
     lambda m: CombatRestriction("not_blocked_by", "type:" + ("Artifact" if m[1].lower().startswith("a") else "Wall"))),
    (re.compile(rf"{_SELF} can't be blocked by ({_COLORS}) creatures\.", re.I),
     lambda m: CombatRestriction("not_blocked_by", "color:" + _COLOR_LETTER[m[1].lower()])),
    (re.compile(rf"{_SELF} can't be blocked by creatures with flying\.", re.I),
     lambda m: CombatRestriction("not_blocked_by", "keyword:flying")),
    (re.compile(rf"{_SELF} can't be blocked except by ({_COLORS}) creatures\.", re.I),
     lambda m: CombatRestriction("only_blocked_by", "color:" + _COLOR_LETTER[m[1].lower()])),
    (re.compile(rf"{_SELF} can't be blocked except by creatures with flying\.", re.I),
     lambda m: CombatRestriction("only_blocked_by", "keyword:flying")),
    (re.compile(rf"{_SELF} can't block creatures with power (\d+) or (less|greater)\.", re.I),
     lambda m: CombatRestriction("cant_block", _power_test(m, 1))),
    (re.compile(r"All creatures able to block (?:this creature|CARDNAME) do so\.", re.I),
     lambda m: CombatRestriction("all_must_block")),
    (re.compile(r"All creatures able to block (?:enchanted|equipped) creature do so\.", re.I),
     lambda m: CombatRestriction("host_must_be_blocked_by_all")),  # Lure, Nemesis Mask
    (re.compile(rf"{_SELF} must be blocked if able\.", re.I), lambda m: CombatRestriction("must_be_blocked")),
    (re.compile(rf"{_SELF} can't be blocked by more than {_NUM} creatures?\.", re.I),
     lambda m: CombatRestriction("max_blockers", str(_number(m[1])))),
    (re.compile(rf"You may have {_SELF} assign its combat damage as though it weren't blocked\.", re.I),
     lambda m: CombatRestriction("as_unblocked")),  # Thorn Elemental (CR 510.1c)
    (re.compile(rf"{_SELF} can block an additional creature each combat\.", re.I),
     lambda m: CombatRestriction("extra_blocks", "1")),  # Ghastbark Twins (CR 509.1a)
    (re.compile(rf"{_SELF} can't be blocked except by {_NUM} or more creatures\.", re.I),
     lambda m: CombatRestriction("min_blockers", str(_number(m[1])))),
    (re.compile(r"((?-i:[A-Z][a-z]+))s can't attack you or planeswalkers you control\.", re.I),
     lambda m: CombatRestriction("no_attack_tribe", m[1])),
    (re.compile(r"Each creature that's enchanted by an Aura you control can't attack you or planeswalkers you control\."),
     lambda m: CombatRestriction("no_attack_enchanted")),
    (re.compile(rf"{_SELF} can block only creatures with flying\.", re.I), lambda m: CombatRestriction("block_only_flying")),
    (UNLEASH, lambda m: CombatRestriction("unleashed")),  # CR 702.98a: "It can't block as long as it has a +1/+1 counter on it."
    (re.compile(rf"Creatures with power less than {_SELF}'s power can't block it\.|"
                r"Creatures with power less than this creature's power can't block it\.", re.I),
     lambda m: CombatRestriction("weaker_cant_block")),
    (re.compile(rf"Creatures with power less than (?:{_SELF}'s|this creature's) power can't block creatures you control\.", re.I),
     lambda m: CombatRestriction("weaker_cant_block_yours")),  # Champion of Lambholt
]


_BASIC_LAND_TYPES = "Swamp|Forest|Island|Mountain|Plains"


_RULES_STATICS = [
    (re.compile(r"Your opponents can't cast spells during your turn\.", re.I), "opp_no_cast:turn"),
    (re.compile(r"Your opponents can't cast spells during combat\.", re.I), "opp_no_cast:combat"),
    (re.compile(r"During your turn, your opponents can't cast spells or activate abilities of artifacts, creatures, or enchantments\.", re.I),
     "opp_no_cast:turn|opp_lock:Artifact,Creature,Enchantment"),
    (re.compile(r"Each player can't cast more than one spell each turn\.", re.I), "one_spell:each"),
    (re.compile(r"You can't cast more than one spell each turn\.", re.I), "one_spell:you"),
    (re.compile(r"Each player can't cast more than one noncreature spell each turn\.", re.I), "one_noncreature:each"),  # Deafening Silence
    (re.compile(r"You can't cast (creature|noncreature) spells\.", re.I), "no_cast_kind"),
    (re.compile(r"Activated abilities of (artifacts|creatures|artifacts and creatures|artifacts, creatures, and planeswalkers) can't be activated\.", re.I),
     "lock"),  # Stony Silence; Clarion Conqueror: the types, as "lock:Artifact,Creature,Planeswalker"
    (re.compile(r"Activated abilities of artifacts your opponents control can't be activated\.", re.I), "lock_opp:Artifact"),  # Karn, the Great Creator
    (re.compile(r"Activated abilities of creatures your opponents control can't be activated\.", re.I), "lock_opp:Creature"),  # Linvala, Keeper of Silence
    (re.compile(r"Each opponent can't draw more than one card each turn\.", re.I), "draw_limit:opponents"),  # Narset, Parter of Veils
    (re.compile(r"The \"legend rule\" doesn't apply to permanents you control\.", re.I), "no_legend_rule"),  # Sakashima, Mirror Box:
    # Game._legend_rule (CR 704.5j) skips their controller
    (re.compile(r"Each player can't draw more than one card each turn\.", re.I), "draw_limit:each"),
    (re.compile(r"Creature spells you control can't be countered\.", re.I), "uncounterable:creature"),
    (re.compile(r"Spells you control can't be countered\.", re.I), "uncounterable:spell"),
    (re.compile(r"You may cast (spells|creature spells|noncreature spells|sorcery spells|Spirit spells) as though they had flash\.", re.I),
     "flash"),  # Valley Floodcaller: "noncreature"
    (re.compile(rf"Each land is an? ({_BASIC_LAND_TYPES}) in addition to its other land types\.", re.I), "land_type"),
    (re.compile(r"Lands you control are every basic land type in addition to their other types\.", re.I), "land_type:all_yours"),
    (re.compile(r"You may play (an|two|three) additional lands? on each of your turns\.", re.I), "extra_land"),
    (re.compile(r"Each player may play an additional land on each of their turns\.", re.I), "extra_land:all"),  # Rites of Flourishing
    (re.compile(r"You may play lands from your graveyard\.", re.I), "graveyard_lands"),
    (re.compile(r"Untap all permanents you control during each other player's untap step\.", re.I), "untap_others"),  # Seedborn Muse
    (re.compile(r"Untap all artifacts you control during each other player's untap step\.", re.I), "untap_others:artifact"),  # Unwinding Clock
    (re.compile(rf"Untap (?:{_SELF}|this artifact) during each other player's untap step\.", re.I), "untap_others:self"),  # Bender's Waterskin
    (re.compile(r"(Creatures|Artifacts and creatures|Nonbasic lands|Artifacts|Creatures and nonbasic lands) your opponents control enter "
                r"tapped\.", re.I), "enter_tapped:opp"),  # Manglehorn; Thalia, Heretic Cathar  # Authority of the Consuls, Archon of Emeria
    (re.compile(r"You may look at the top card of your library any time\.", re.I), "look_top"),  # information only: nothing changes
    (re.compile(r"(Creatures|Artifacts and creatures) entering(?: the battlefield)? don't cause abilities to trigger\.", re.I),
     "no_enter_triggers"),  # Torpor Orb; Doorkeeper Thrull: "no_enter_triggers:Artifact,Creature"
    (re.compile(r"If a source you control would deal noncombat damage to a creature an opponent controls, put that many -1/-1 counters "
                r"on that creature instead\.", re.I), "noncombat_wither"),  # Soul-Scar Mage
    (re.compile(r"Umbra armor", re.I), "umbra_armor"),  # Auras: an enchanted creature that would be destroyed is saved by one
    (re.compile(rf"{_SELF} doesn't untap during your untap step\.", re.I), "no_untap"),  # Basalt Monolith, Mana Vault
    (re.compile(r"Activated abilities of sources with the chosen name can't be activated unless they're mana abilities\.", re.I),
     "name_lock"),  # Pithing Needle, Disruptor Flute: the name its permanent chose as it entered
    (re.compile(r'Lands with the chosen name have "\{T\}: Add \{C\}\."', re.I), "name_mana_c"),  # Petrified Hamlet
    (re.compile(r"Creature cards in graveyards and libraries can't enter the battlefield\.", re.I), "cage_enter"),  # Grafdigger's Cage
    (re.compile(r"Players can't cast spells from graveyards or libraries\.", re.I), "cage_cast"),
    (re.compile(r"If a land is tapped for two or more mana, it produces \{C\} instead of any other type and amount\.", re.I),
     "damp_lands"),  # Damping Sphere
    (re.compile(r"Each spell a player casts costs \{1\} more to cast for each other spell that player has cast this turn\.", re.I),
     "spell_count_tax"),  # Damping Sphere
    (re.compile(r"Players can't gain life\.", re.I), "no_life_gain"),  # Sunspine Lynx, Erebos
    (re.compile(r"Your opponents can't cast spells from anywhere other than their hands\.", re.I), "opp_hand_only"),  # Drannith Magistrate
    (re.compile(r"You have hexproof\.", re.I), "you_hexproof"),  # Leyline of Sanctity (CR 702.11c): Game._player_untargetable
    (re.compile(r"You have shroud\.", re.I), "you_shroud"),  # Ivory Mask (CR 702.18c)
    (re.compile(r"Each opponent can cast spells only any time they could cast a sorcery\.", re.I), "opp_sorcery_speed"),  # Teferi, Time Raveler
    (re.compile(r"Activated abilities of artifact tokens you control cost \{1\} less to activate\.", re.I), "token_ability_discount"),  # Mutagen Man
    (re.compile(r"Instant and sorcery spells you cast have storm\.", re.I), "grant_storm"),  # Ral, Crackling Wit's emblem
    (re.compile(r"Noncreature spells you cast from exile have convoke\.", re.I), "exile_convoke"),  # Party Thrasher
    (re.compile(r"If you would copy a spell one or more times, instead copy it that many times plus an additional time\. You may choose "
                r"new targets for the additional copy\.", re.I), "twinning"),  # Twinning Staff
    (re.compile(r"Creatures you control but don't own are Mercenaries in addition to their other types\.", re.I),
     "unowned_mercenaries"),  # Laughing Jasper Flint
    (re.compile(r"You may cast spells from your hand without paying their mana costs\.", re.I), "free_from_hand"),  # Omniscience
    (re.compile(r"You may cast ((?-i:[A-Z][a-z]+)) spells without paying their mana costs\.", re.I),
     "free_type"),  # Dracogenesis: from anywhere it may be cast
    (re.compile(r"((?-i:[A-Z][a-z]+)) permanent spells you cast from your hand gain evoke ((?:\{[^}]+\})+) as you cast them\.", re.I),
     "grant_evoke"),  # Ashling, the Limitless
    (re.compile(r"Once during each of your turns, you may cast a spell from your hand or the top of your library without paying its "
                r"mana cost\.", re.I), "free_once"),  # One with the Multiverse
]


_LAND_TYPE_MANA = {"swamp": "B", "forest": "G", "island": "U", "mountain": "R", "plains": "W"}


@lru_cache(maxsize=None)
def rules_statics(card: Card) -> tuple[str, ...]:
    """What a permanent's static rules-changing abilities do, as keys: "opp_no_cast:turn" / ":combat" (its controller's opponents
    can't cast spells during its controller's turn / during combat), "opp_lock:Artifact,Creature,Enchantment" (on its controller's
    turn their abilities of those can't be activated), "one_spell:each" / ":you" (one spell a turn), "no_cast_kind:creature" /
    ":noncreature" (its controller can't cast those), "lock:Artifact" / "lock:Artifact,Creature,Planeswalker" (nobody can activate abilities of those), "lock_opp:Artifact" (its controller's opponents can't activate the abilities of their artifacts), "draw_limit:opponents" / ":each"
    (its controller's opponents, or every player, can't draw more than one card each turn), "uncounterable:spell"
    / ":creature" (its controller's), "flash:spell" / ":creature" / ":sorcery" / ":Spirit" (its controller may cast those at instant
    speed), "land_type:B" (every land taps for that color: Urborg), "land_type:all_yours" (its controller's lands tap for any basic),
    "extra_land" (its controller may play one more land a turn), "graveyard_lands" (its controller may play lands from the graveyard),
    "no_untap" (it stays tapped through its controller's untap step), "damp_lands" (a land tapped for two or more mana makes one {C}),
    "spell_count_tax" (a spell costs {1} more for each other spell its caster cast this turn), "no_life_gain" (nobody gains life), "opp_sorcery_speed" (its
    controller's opponents cast spells only at sorcery speed), "token_ability_discount" (the activated abilities of its controller's artifact tokens cost {1} less), "grant_storm" (its controller's instant and sorcery spells have storm), "exile_convoke" (its controller's noncreature spells cast from exile have convoke), "twinning" (each time its controller copies a spell, one copy more, which may have new targets), "unowned_mercenaries" (the creatures its controller controls but doesn't own are Mercenaries: counted as such and as outlaws among what they control), "cage_enter" / "cage_cast" (Grafdigger's Cage: no creature card
    enters the battlefield from a graveyard or library, and no spell is cast from one), "name_lock" (nobody can activate the non-mana abilities of sources
    with the name the permanent chose), "name_mana_c" (lands with that name also tap for {C}), "free_from_hand" (its controller may cast spells from their hand without paying their
    mana costs), "free_once" (once during each of its controller's turns, one from the hand or the top of the library), "free_type:Dragon" (its
    controller's spells of that subtype, from anywhere they may be cast), "umbra_armor" (an Aura that saves what it enchants from being destroyed), "untap_others" (its controller's permanents untap in every other player's untap step; ":artifact" its artifacts, ":self" it
    alone), "enter_tapped:opp:creature" / ":artifact,creature" / ":nonbasic land" (those its controller's opponents control enter tapped), "no_enter_triggers:Creature" /
    ":Artifact,Creature" (those entering trigger no abilities), "noncombat_wither" (its controller's noncombat damage to an opponent's
    creature is -1/-1 counters instead), "look_top" (its controller may look at their top card: no
    change to the game, and no player here uses it)."""
    found = []
    for line in rules_lines(card):
        for pattern, key in _RULES_STATICS:
            if m := pattern.fullmatch(line):
                if key == "no_cast_kind":
                    key = f"no_cast_kind:{m[1].lower()}"
                elif key == "lock":  # "artifacts, creatures, and planeswalkers" -> "lock:Artifact,Creature,Planeswalker"
                    key = "lock:" + ",".join(t.capitalize().removesuffix("s") for t in re.split(r", and |, | and ", m[1].lower()))
                elif key == "flash":
                    key = "flash:" + ("spell" if m[1].lower() == "spells" else m[1].lower().removesuffix(" spells"))
                elif key == "free_type":
                    key = f"free_type:{m[1]}"
                elif key == "grant_evoke":
                    key = f"grant_evoke:{m[1]}:{m[2]}"
                elif key == "land_type":
                    key = f"land_type:{_LAND_TYPE_MANA[m[1].lower()]}"
                elif key == "enter_tapped:opp":
                    key += {"creatures": ":creature", "nonbasic lands": ":nonbasic land", "artifacts": ":artifact",
                            "creatures and nonbasic lands": ":creature,nonbasic land"}.get(m[1].lower(), ":artifact,creature")
                elif key == "no_enter_triggers":
                    key += ":Creature" if m[1].lower() == "creatures" else ":Artifact,Creature"
                elif key == "extra_land":  # Azusa: two additional lands, which is two more land drops
                    key = "|".join(["extra_land"] * {"an": 1, "two": 2, "three": 3}[m[1].lower()])
                found.extend(key.split("|"))
    return tuple(found)


def is_rules_static_line(line: str) -> bool:
    return any(pattern.fullmatch(line) for pattern, _ in _RULES_STATICS)


_PREVENTION_STATICS = [
    (re.compile(rf"Prevent all damage that would be dealt to {_SELF}\.", re.I), "self:all"),
    (re.compile(rf"Prevent all combat damage that would be dealt to {_SELF}\.", re.I), "self:combat"),
    (re.compile(rf"Prevent all damage that would be dealt to {_SELF} by creatures\.", re.I), "self:creatures"),
    (re.compile(r"Prevent all damage that would be dealt to you\.", re.I), "you:all"),
    (re.compile(r"Damage can't be prevented\.", re.I), "unpreventable"),
    (re.compile(r"Combat damage can't be prevented\.", re.I), "unpreventable:combat"),  # Frenzied Baloth
    (re.compile(r"If a source would deal damage to you or a permanent you control, prevent half that damage, rounded up\.", re.I),
     "half:you_and_yours"),  # Gisela, Blade of Goldnight
    (re.compile(r"If a source an opponent controls would deal damage to you, prevent 1 of that damage\.", re.I), "opp_to_you:1"),  # Guardian Seraph
    (re.compile(r"If a source would deal damage to another Dinosaur you control, prevent all but 1 of that damage\.", re.I),
     "all_but_1:other:Dinosaur"),  # Temple Altisaur
    (re.compile(rf"Prevent all combat damage that would be dealt to and dealt by {_SELF}\.", re.I), "self:to_and_by:combat"),  # Fog Bank
    (re.compile(r"Prevent all combat damage that would be dealt to and dealt by enchanted creature\.", re.I), "attached:to_and_by:combat"),
    (re.compile(r"Prevent all damage that would be dealt by enchanted creature\.", re.I), "attached:by"),  # Muzzle, Defang
    (re.compile(r"Prevent all combat damage that would be dealt to attacking creatures you control\.", re.I), "attacking_yours:combat"),  # Dolmen Gate
    (re.compile(r"Prevent all noncombat damage that would be dealt to you and other permanents you control\.", re.I),
     "noncombat:you_and_others"),  # The Wanderer
    (re.compile(r"Prevent all noncombat damage that would be dealt to you and creatures you control\.", re.I),
     "noncombat:you_and_creatures"),  # Blessed Sanctuary
    (re.compile(r"Prevent all noncombat damage that would be dealt to other creatures you control\.", re.I),
     "noncombat:other_creatures"),  # Tajic, Legion's Edge
    (re.compile(rf"Damage that would be dealt by {_SELF} can't be prevented\.", re.I), "unpreventable:self"),
]


@lru_cache(maxsize=None)
def damage_prevention(card: Card) -> frozenset[str]:
    """What a permanent's own text prevents or stops from being prevented: "self:all", "self:combat", "self:creatures" (damage dealt
    to it), "you:all" (to its controller), "unpreventable" (nobody's damage can be prevented), "unpreventable:self" (its own)."""
    return frozenset(key for line in rules_lines(card) for pattern, key in _PREVENTION_STATICS if pattern.fullmatch(line))


def is_prevention_line(line: str) -> bool:
    return any(pattern.fullmatch(line) for pattern, _ in _PREVENTION_STATICS)


@lru_cache(maxsize=None)
def combat_restrictions(card: Card) -> tuple[CombatRestriction, ...]:
    found = []
    for line in rules_lines(card):
        for pattern, build in _COMBAT_RESTRICTIONS:
            if (m := pattern.fullmatch(line)) and (restriction := build(m)) is not None:
                found.append(restriction)
    return tuple(found)


def is_combat_restriction_line(line: str) -> bool:
    return any((m := pattern.fullmatch(line)) and build(m) is not None for pattern, build in _COMBAT_RESTRICTIONS)


_QUEST_UNTAP = re.compile(r"As long as there are (\w+) or more (\w+) counters on this enchantment, untap all creatures you "
                          r"control during each other player's untap step\.")


_ALWAYS_UNTAP = re.compile(r"Untap all creatures you control during each other player's untap step\.")  # Drumbellower


@lru_cache(maxsize=None)
def untaps_in_other_untap_steps(card: Card) -> tuple[str, int] | None:
    """Quest for Renewal: (the counter, how many of it) while which your creatures untap in everyone's untap step.
    Drumbellower does it always: ("", 0), which any permanent satisfies."""
    for line in rules_lines(card):
        if m := _QUEST_UNTAP.fullmatch(line):
            return m[2], _number(m[1])
        if _ALWAYS_UNTAP.fullmatch(line):
            return "", 0
    return None


def is_quest_untap_line(line: str) -> bool:
    return _QUEST_UNTAP.fullmatch(line) is not None or _ALWAYS_UNTAP.fullmatch(line) is not None


_ANNIHILATOR = re.compile(r"Annihilator (\d+)", re.I)


@lru_cache(maxsize=None)
def annihilator_of(card: Card) -> int:
    """The N of the card's own "Annihilator N" keyword lines."""
    return sum(int(m[1]) for line in rules_lines(card) for part in line.split(", ") if (m := _ANNIHILATOR.fullmatch(part)))


_TOXIC = re.compile(r"Toxic (\d+)", re.I)


@lru_cache(maxsize=None)
def toxic_of(card: Card) -> int:
    """The N of the card's own "Toxic N" keywords; each one gives that many poison counters."""
    return sum(int(m[1]) for line in rules_lines(card) for part in line.split(", ") if (m := _TOXIC.fullmatch(part)))


@lru_cache(maxsize=None)
def day_night_face(card: Card) -> str | None:
    """"day" for a card with Daybound, "night" for one with Nightbound (a permanent that flips with the day/night rule)."""
    lines = rules_lines(card)
    return "day" if "Daybound" in lines else "night" if "Nightbound" in lines else None


_DREDGE = re.compile(r"Dredge (\d+)", re.I)


@lru_cache(maxsize=None)
def dredge_of(card: Card) -> int | None:
    """The N of the card's own "Dredge N" keyword: from the graveyard it may replace a draw by milling N cards."""
    return next((int(m[1]) for line in rules_lines(card) if (m := _DREDGE.fullmatch(line))), None)


@lru_cache(maxsize=None)
def graveyard_statics(card: Card) -> bool:
    """Whether the card has a static ability that works from the graveyard ("As long as this card is in your graveyard ...")."""
    return any(b.condition is not None and b.condition.kind == "in_graveyard"
               or b.condition is not None and b.condition.also is not None and b.condition.also.kind == "in_graveyard"
               for b in static_abilities(card))


@dataclass(frozen=True)
class StaticBuff:
    """ "(Other) (Elf) creatures you control get +1/+1 (and have flying)." while its source is on the battlefield."""
    modifier: Modifier
    other: bool  # "Other ...": not the source itself
    subtype: str | None  # "Elf" in "Other Elf creatures you control"
    text: str
    self_only: bool = False  # "CARDNAME gets +1/+1 as long as ...": only the source itself
    condition: "Condition | None" = None  # "As long as you control an artifact, ...": applies only while it holds
    color: str | None = None  # "Other red creatures you control": a color letter
    attacking: bool = False  # "Attacking Pests you control": only while they are attacking
    per: tuple[str, str] | None = None  # "... for each artifact you control": (what to count, its type); see Game.modifiers
    everyone: bool = False  # "White creatures get +1/+1": every player's, not just its controller's
    token: bool = False  # "Creature tokens you control have haste": only tokens
    with_counters: bool = False  # "Creatures you control with counters on them have trample"
    plus_counter: bool = False  # "Each creature you control with a +1/+1 counter on it has vigilance": that counter only
    permanents: bool = False  # "Other permanents you control have indestructible": any permanent, not only creatures (Avacyn)
    opponents: bool = False  # "Creatures your opponents control get -2/-2" (Elesh Norn): only the other players' creatures


_CHOOSE_TYPE = re.compile(r"As (?:CARDNAME|this [a-z]+) enters, choose a creature type\.")


@lru_cache(maxsize=None)
def chooses_creature_type(card: Card) -> bool:
    """Patchwork Banner: "As this artifact enters, choose a creature type." """
    return any(_CHOOSE_TYPE.fullmatch(line) for line in rules_lines(card))


def is_choose_type_line(line: str) -> bool:
    return _CHOOSE_TYPE.fullmatch(line) is not None


_CHOSEN_SELF = re.compile(r"This (?:creature|artifact|enchantment|land) is the chosen type in addition to its other types\.")


_CHOOSE_BASIC_TYPE = re.compile(rf"As this land enters, choose a basic land type\.(?: Then you may pay {_N_FIXED} life\. If you don't, it enters tapped\.)?")
_CHOSEN_LAND_SELF = re.compile(r"This land is the chosen type\.")  # Multiversal Passage: that type alone, so it taps for its color (CR 305.6)


@lru_cache(maxsize=None)
def chooses_basic_land_type(card: Card) -> bool:
    """Multiversal Passage: "As this land enters, choose a basic land type." (the shock clause after it is the enters-tapped rule's)."""
    return any(_CHOOSE_BASIC_TYPE.fullmatch(line) for line in rules_lines(card))


def is_choose_basic_type_line(line: str) -> bool:
    return _CHOOSE_BASIC_TYPE.fullmatch(line) is not None


_GRANTS_TYPES = re.compile(r"Creatures you control are (every creature type|the chosen type in addition to their other types|the chosen type|"
                           r"artifacts in addition to their other types)\. The same is true "
                           r"for creature spells you control and creature cards you own that aren't on the battlefield\.")


@lru_cache(maxsize=None)
def granted_creature_types(card: Card) -> str | None:
    """Maskwood Nexus: "Creatures you control are every creature type. The same is true for creature spells you control and creature
    cards you own that aren't on the battlefield." ("every"); Arcane Adaptation: "... are the chosen type in addition to their other
    types. ..." ("chosen"); Conspiracy: "... are the chosen type. ..." ("only chosen", instead of their creature types); Biotransference:
    "... are artifacts in addition to their other types. ..." ("artifact")."""
    for line in rules_lines(card):
        if m := _GRANTS_TYPES.fullmatch(line):
            return {"every creature type": "every", "the chosen type": "only chosen",
                    "artifacts in addition to their other types": "artifact"}.get(m[1], "chosen")
    return None


def is_chosen_self_line(line: str) -> bool:
    """It is the chosen type, or it makes the creatures of its controller a type (Maskwood Nexus, Arcane Adaptation)."""
    return _CHOSEN_SELF.fullmatch(line) is not None or _CHOSEN_LAND_SELF.fullmatch(line) is not None or _GRANTS_TYPES.fullmatch(line) is not None


@lru_cache(maxsize=None)
def is_chosen_type_itself(card: Card) -> bool:
    """Roaming Throne, Metallic Mimic, Adaptive Automaton: it is also the creature type it chose as it entered."""
    return any(_CHOSEN_SELF.fullmatch(line) for line in rules_lines(card))


_AFFECTED = (r"(?:Other c|C)reatures you control of the chosen (?:type|color)|Creatures of the chosen type|Creatures your opponents control|(?:Other )?enchantments you control"
             r"|Permanents you control with counters on them|(?:Other )?permanents you control|Creature tokens you control|Creatures you control with counters on them|Each creature you control with a \+1/\+1 counter on it|(?:Other )?(?:Attacking )?(?:(?:white|blue|black|red|green) )?(?:[A-Z][\w'-]* |artifact |nontoken )?[Cc]reatures you control"
             r"|(?:Other |Attacking )?[A-Z][\w'-]*s(?: and [A-Z][\w'-]*s)? you control|Other [A-Z][\w'-]*s|(?:White|Blue|Black|Red|Green|All) creatures"
             r"|Other [A-Z][\w'-]* creatures|Other Merfolk(?: you control)?|All [A-Z][\w'-]* creatures|All [A-Z][\w'-]*s|[A-Z][\w'-]* tokens you control|Creatures you control with \+1/\+1 counters on them")


_COMMANDER_SCALED = re.compile(rf"({_AFFECTED}) get {_PT} for each time you've cast your commander from the command zone "
                               r"this game\.")


_COUNTER_SCALED = re.compile(rf"({_AFFECTED}) get {_PT} for each ([a-z]+) counter on (?:this artifact|CARDNAME|this creature)\.")  # Door of Destinies


_LEGENDARY_SCALED = re.compile(r"Legendary creatures you control get \+X/\+X, where X is the number of legendary creatures you control\.")
_STATIC = re.compile(rf"({_AFFECTED}) (?:get {_PT}(?: and have {_KEYWORDS})?|(?:have|has) {_KEYWORDS}|(?P<unblockable>can't be blocked))\.")  # Herald of Secret Streams


_AFFECTED_WHO = re.compile(r"(?P<chosen>(?P<other_chosen>Other c|C)reatures (?:you control )?of the chosen (?P<chosen_what>type|color))"
                  r"|(?P<opps>Creatures your opponents control)|(?P<enchantments>(?P<other_ench>Other )?enchantments you control)|(?P<perms_counters>Permanents you control with counters on them)|(?P<perms>(?P<other_perms>Other )?permanents you control)|(?P<tokens>Creature tokens you control)|(?P<counters>Creatures you control with counters on them)|(?P<plus>Each creature you control with a \+1/\+1 counter on it)|(?P<other>Other )?(?P<attacking>Attacking )?(?:(?P<color>white|blue|black|red|green) )?"
                  r"(?:(?P<sub>[A-Z][\w'-]*|artifact|nontoken) )?[Cc]reatures you control"  # Master of Etherium: "Other artifact creatures"
                  r"|(?P<other2>Other )?(?P<attacking2>Attacking )?(?P<tribe>[A-Z][\w'-]*)s(?: and (?P<tribe2>[A-Z][\w'-]*)s)? you control"
                  r"|(?P<other3>Other )(?P<tribe3>[A-Z][\w'-]*)s"  # Goblin King, Lord of Atlantis: every player's, not only its controller's
                  r"|(?P<global>White|Blue|Black|Red|Green|All) creatures"  # Concordant Crossroads: "All creatures have haste."
                  r"|(?P<other4>Other )(?P<sub4>[A-Z][\w'-]*) creatures|(?P<other5>Other )(?P<sub5>Merfolk)(?P<merfolk_yours> you control)?"  # Elvish Champion, Lord of Atlantis: every player's; Svyelun: yours
                  r"|All (?P<sub7>[A-Z][\w'-]*) creatures"  # Muscle Sliver: "All Sliver creatures get +1/+1.", every player's
                  r"|All (?P<tribe6>[A-Z][\w'-]*)s"  # Crystalline Sliver: "All Slivers have shroud."
                  r"|(?P<subtokens>[A-Z][\w'-]*) tokens you control"  # Eternal Skylord: "Zombie tokens you control have flying."
                  r"|(?P<plus2>Creatures you control with \+1/\+1 counters on them)")  # Badgermole


_PER = {"artifact you control": ("permanent", "artifact"), "creature you control": ("permanent", "creature"),
        "Aura you control": ("permanent", "Aura"), "creature card in your graveyard": ("graveyard", "creature"),
        "Aura attached to it": ("auras_on_it", ""), "Aura you control that's attached to a creature": ("auras_on_creatures", ""),
        "land you control": ("permanent", "land"), "artifact and/or enchantment you control": ("permanent", "artifact or enchantment"),
        "color among permanents you control": ("colors", ""),  # Faeburrow Elder
        "color among other legendary permanents you control": ("colors_other_legendary", ""),  # Sisay, Weatherlight Captain
        "enchantment you control": ("permanent", "enchantment"),  # Ethereal Armor
        "other enchantment on the battlefield": ("others_anywhere", "enchantment"),
        "+1/+1 counter on this Aura": ("source_counters", "+1/+1"),
        "charge counter on CARDNAME": ("source_counters", "charge"),  # Excalibur II
        "creature and/or enchantment you control": ("permanent", "creature or enchantment")}  # Strength of the Harvest  # Nyxborn Hydra, bestowed  # Ancestral Mask: every player's, not the Aura itself


_PER_LOWER = {k.lower(): v for k, v in _PER.items()}


_PER_WORDS = "|".join(re.escape(k) for k in _PER)


_SELF_SCALED = re.compile(rf"{_SELF} gets {_PT} for each ({_PER_WORDS})\.", re.I)


# Eidolon of Countless Battles: both the creature and the one it enchants, for two counts added together.
_BOTH_SCALED = re.compile(rf"This creature and enchanted creature each get {_PT} for each creature you control and {_PT} "
                          r"for each Aura you control\.")


_ATTACHED_SCALED = re.compile(rf"(?:Enchanted|Equipped) creature gets {_PT} for each ({_PER_WORDS})(?: and has ({_KEYWORDS_BARE}))?\.")


# Whispersilk Cloak, Aqueous Form: "can't be blocked" (a pseudo-keyword the combat code asks for), perhaps with real keywords too.
_ATTACHED_UNBLOCKABLE = re.compile(rf"(?:Enchanted|Equipped) creature can't be blocked(?: and has ({_KEYWORDS_BARE}))?\.")
_ATTACHED_PT_UNBLOCKABLE = re.compile(rf"(?:Enchanted|Equipped) creature gets {_PT} and can't be blocked\.")  # Aether Tunnel
_ATTACHED_TYPED_UNBLOCKABLE = re.compile(rf"(?:Enchanted|Equipped) creature has ({_KW}), is an? ([A-Z][a-z]+) in addition to its other "
                                         r"types, and can't be blocked\.")  # Brotherhood Regalia


_ATTACHED_TYPED = re.compile(rf"Enchanted creature gets {_PT}, has ({_KW}(?: and {_KW})*), and is an? ([A-Z][a-z]+) in addition "
                             r"to its other types\.")


_ATTACHED_GOADED = re.compile(rf"Enchanted creature gets {_PT}(?:, has ({_KW}),)? and is goaded\.")


_CANT = re.compile(rf"{_SELF} can't (attack or block|attack|block|be blocked|block and can't be blocked)\.", re.I)


_MUST_ATTACK = re.compile(rf"{_SELF} attacks each combat if able\.", re.I)


_SELF_STATIC = re.compile(rf"{_SELF} (?:gets {_PT}(?: and has {_KEYWORDS})?|has {_KEYWORDS})\.", re.I)
_SELF_STATIC_CANT_BLOCK = re.compile(rf"{_SELF} gets {_PT} and can't block\.", re.I)  # Putrid Imp (with threshold)
_SELF_STATIC_MUST_ATTACK = re.compile(rf"{_SELF} (?:gets {_PT}, has {_KEYWORDS}|has {_KEYWORDS}), and attacks each combat if able\.", re.I)


_AS_LONG_AS_FIRST = re.compile(r"As long as (.+?), (.+\.)")


_AS_LONG_AS_LAST = re.compile(r"(.+?) as long as (.+)\.")


def _conditional(line: str) -> tuple[str, str] | None:
    """Split "As long as X, Y." or "Y as long as X." into (Y with its full stop, X)."""
    if m := _AS_LONG_AS_FIRST.fullmatch(line):
        return m[2], m[1]
    if m := _AS_LONG_AS_LAST.fullmatch(line):
        return m[1] + ".", m[2]
    if m := re.fullmatch(rf"({_SELF} has [a-z ]+) during your turn\.", line, re.I):  # Razorkin Needlehead: the same, said the other way round
        line = f"During your turn, {m[1]}."
    if m := re.fullmatch(r"During your turn, (.+)", line):  # Kefka, Dancing Mad: "During your turn, Kefka has indestructible."
        return m[1][:1].upper() + m[1][1:], "it's your turn"
    return None


def _other(who: re.Match) -> bool:
    """Whether the creatures a static ability affects exclude its source: "Other creatures ..."."""
    return who["other"] is not None or (who["other_chosen"] or "").startswith("O") or who["other_perms"] is not None or who["other2"] is not None \
        or who["other_ench"] is not None \
        or who["other3"] is not None or who["other4"] is not None or who["other5"] is not None


def _tribe(stem: str) -> str:
    """The creature type a plural names, given the plural without its "s": "Wolve" (Wolves) is Wolf, "Allie" (Allies) is Ally, "Zombie"
    (Zombies) stays as it is (CR 205.3m: the types are a fixed list)."""
    if stem.endswith("ve"):
        return stem[:-2] + "f"
    if stem.endswith("ie") and stem not in CREATURE_TYPES and stem[:-2] + "y" in CREATURE_TYPES:
        return stem[:-2] + "y"
    return stem


def _who_subtype(who: re.Match) -> str | None:
    """The creature type a static ability affects: "Elf" in "Other Elf creatures", or "Wolf|Werewolf" for "Wolves and Werewolves" (any of them)."""
    if who["enchantments"]:  # Sterling Grove: "Other enchantments you control", a card type
        return "Enchantment"
    if sub := who["sub"] or who["sub4"] or who["sub5"] or who["sub7"] or who["subtokens"]:
        return sub[:1].upper() + sub[1:]
    kinds = [_tribe(t) for t in (who["tribe"], who["tribe2"], who["tribe3"], who["tribe6"]) if t]
    return "|".join(kinds) or None


_KEYWORD_BY_COLOR = re.compile(r"Each creature you control has ([a-z ]+) if it's (white|blue|black|red|green)(?:, ([a-z ]+) if it's "
                               r"(white|blue|black|red|green))*,? and ([a-z ]+) if it's (white|blue|black|red|green)\.")  # Scion of Draco
_EACH_OTHER = re.compile(r"^Each other ([A-Z][\w'-]*) you control gets ([+\-\u2212]\d+/[+\-\u2212]\d+) and has (.+)\.$")
_KEYWORD_IF_COLOR = re.compile(r"(?:, (?:and )?|has |and )([a-z ]+) if it's (white|blue|black|red|green)")
_COLOR_LETTERS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}


_GRANTED_WARD_LIFE = re.compile(r'have "Ward\u2014Pay (\d+) life\."$')  # the quoted ability ends the sentence


_SELF_AND_OTHERS = re.compile(r"(As long as [^,]+, )?(this creature|CARDNAME) gets ([+-]\d+/[+-]\d+) and ((?:other )?creatures you control .+\.)",
                              re.I)  # Thunderfoot Baloth, Angelic Field Marshal: two buffs in one sentence


def _static_sentences(line: str) -> list[str]:
    """The line, or the two sentences "This creature gets +2/+2 and other creatures you control get ..." is made of, each keeping the
    line's "As long as ..." condition."""
    m = _SELF_AND_OTHERS.fullmatch(_ABILITY_WORD.sub("", line))
    if m is None or not m[1]:  # (without a condition, "this creature gets +2/+2" is only its printed size)
        return [line]
    return [f"{m[1]}{m[2]} gets {m[3]}.", f"{m[1]}{m[4][:1].upper()}{m[4][1:]}"]


@lru_cache(maxsize=None)
def static_abilities(card: Card) -> tuple[StaticBuff, ...]:
    buffs = []
    unread: set[str] = set()  # a line of two sentences, one of which gave no buff: none of it is applied
    for line, part, parts in ((line, part, len(split)) for line in rules_lines(card) for split in [_static_sentences(line)] for part in split):
        before = len(buffs)
        _static_buffs(line, part, buffs)
        if parts > 1 and len(buffs) == before:
            unread.add(line)
    return tuple(b for b in buffs if b.text not in unread)


def _static_buffs(line: str, part: str, buffs: list) -> None:
    """The buffs one sentence of a line gives, appended to `buffs` (each keeps the whole line as its text)."""
    bare = _ABILITY_WORD.sub("", part)  # "Threshold — ": the word names the condition but changes nothing
    if _KEYWORD_BY_COLOR.fullmatch(bare):  # one keyword for each color: a buff for each, limited to creatures of that color
        buffs += [StaticBuff(Modifier(keywords=frozenset({keyword})), False, None, line, color=_COLOR_LETTERS[color])
                  for keyword, color in _KEYWORD_IF_COLOR.findall(bare)]
        return
    bare = _GRANTED_WARD_LIFE.sub(lambda m: f"have ward\u2014pay {m[1]} life.", bare)  # Hexing Squelcher: the granted ward, as a keyword
    bare = _EACH_OTHER.sub(lambda m: f"Other {m[1]} creatures you control get {m[2]} and have {m[3]}.", bare)  # Coppercoat Vanguard
    sentence, condition = bare, None
    if split := _conditional(bare):
        sentence, text = split
        if (condition := _condition(text)) is None:
            return
    if m := _STATIC.fullmatch(sentence):
        who = _AFFECTED_WHO.fullmatch(m[1])
        assert who is not None  # _AFFECTED_WHO describes the same phrases as _AFFECTED
        colors = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}
        chosen_color = bool(who["chosen"]) and who["chosen_what"] == "color"
        modifier = Modifier(keywords=frozenset({CANT_BE_BLOCKED})) if m["unblockable"] else _modifier(m, 2)
        buffs.append(StaticBuff(modifier, _other(who),
                                "chosen" if who["chosen"] and not chosen_color else _who_subtype(who), line,
                                condition=condition,
                                color="chosen" if chosen_color else colors.get((who["color"] or who["global"] or "").lower()),
                                attacking=bool(who["attacking"] or who["attacking2"]), everyone=bool(who["global"] or who["other3"] or who["other4"] or (who["other5"] and not who["merfolk_yours"]) or who["tribe6"] or who["sub7"])
                                or (bool(who["chosen"]) and "you control" not in m[1]),
                                token=bool(who["tokens"] or who["subtokens"]),
                                with_counters=bool(who["counters"] or who["perms_counters"]), plus_counter=bool(who["plus"] or who["plus2"]),
                                permanents=bool(who["perms"] or who["enchantments"] or who["perms_counters"]),  # Innkeeper's Talent
                                opponents=bool(who["opps"])))
    elif _LEGENDARY_SCALED.fullmatch(sentence):  # Jodah, the Unifier: +1/+1 for each legendary creature you control
        buffs.append(StaticBuff(Modifier(1, 1), False, "Legendary", line, condition=condition, per=("permanent", "legendary creature")))
    elif m := _COUNTER_SCALED.fullmatch(sentence):  # Door of Destinies: +1/+1 for each charge counter on it
        who = _AFFECTED_WHO.fullmatch(m[1])
        assert who is not None
        buffs.append(StaticBuff(Modifier(_signed(m[2]), _signed(m[3])), _other(who),
                                "chosen" if who["chosen"] else _who_subtype(who), line, condition=condition,
                                per=("source_counters", m[4])))
    elif m := _COMMANDER_SCALED.fullmatch(sentence):  # Vanguard of the Restless
        who = _AFFECTED_WHO.fullmatch(m[1])
        assert who is not None
        buffs.append(StaticBuff(Modifier(_signed(m[2]), _signed(m[3])), who["other"] is not None,
                                _who_subtype(who), line, condition=condition, per=("commander_casts", "")))
    elif m := _BOTH_SCALED.fullmatch(sentence):
        buffs.append(StaticBuff(Modifier(_signed(m[1]), _signed(m[2])), False, None, line, self_only=True, per=_PER["creature you control"]))
        buffs.append(StaticBuff(Modifier(_signed(m[3]), _signed(m[4])), False, None, line, self_only=True, per=_PER["Aura you control"]))
    elif m := _SELF_SCALED.fullmatch(sentence):  # "This creature gets +1/+0 for each artifact you control."
        modifier = Modifier(_signed(m[1]), _signed(m[2]))
        buffs.append(StaticBuff(modifier, False, None, line, self_only=True, condition=condition,
                                per=_PER_LOWER[m[3].lower()]))
    elif m := _CANT.fullmatch(sentence):  # "This creature can't block." (a token's, for one)
        keywords = {"attack": {CANT_ATTACK}, "block": {CANT_BLOCK}, "be blocked": {CANT_BE_BLOCKED},
                    "block and can't be blocked": {CANT_BLOCK, CANT_BE_BLOCKED}}.get(m[1].lower(), {CANT_ATTACK, CANT_BLOCK})
        buffs.append(StaticBuff(Modifier(0, 0, frozenset(keywords)), False, None, line, self_only=True, condition=condition))
    elif _MUST_ATTACK.fullmatch(sentence):
        buffs.append(StaticBuff(Modifier(0, 0, frozenset({MUST_ATTACK})), False, None, line, self_only=True, condition=condition))
    elif condition and (m := _SELF_STATIC.fullmatch(sentence)):  # unconditional ones would just be printed text
        buffs.append(StaticBuff(_modifier(m, 1), False, None, line, self_only=True, condition=condition))
    elif condition and (m := _SELF_STATIC_CANT_BLOCK.fullmatch(sentence)):
        buffs.append(StaticBuff(Modifier(_signed(m[1]), _signed(m[2]), frozenset({CANT_BLOCK})), False, None, line, self_only=True,
                                condition=condition))
    elif condition and (m := _SELF_STATIC_MUST_ATTACK.fullmatch(sentence)):  # Dragon's Rage Channeler
        modifier = _modifier(m, 1)
        buffs.append(StaticBuff(dataclasses.replace(modifier, keywords=modifier.keywords | {MUST_ATTACK}), False, None, line,
                                self_only=True, condition=condition))


@lru_cache(maxsize=None)
def aura_kind(card: Card) -> str | None:
    """What an Aura enchants ("creature", "creature you control", "land", ...), or None if it isn't an Aura."""
    if "Aura" not in card.type_line:
        return None
    return next((m[1].lower() for line in rules_lines(card) if (m := _ENCHANT.fullmatch(line))), None)


_REPLACE_ANY_GRAVEYARD = "If a card or token would be put into a graveyard from anywhere, exile it instead."


_REPLACE_SELF_GRAVEYARD = "If CARDNAME would be put into a graveyard from anywhere, exile it instead."  # the back of a Disturb card


_REPLACE_SHUFFLE_GRAVEYARD = ("If CARDNAME would be put into a graveyard from anywhere, reveal CARDNAME and shuffle it into its "
                              "owner's library instead.")  # Blightsteel Colossus, Progenitus, Nexus of Fate


_REPLACE_OPPONENT_GRAVEYARD = "If a card would be put into an opponent's graveyard from anywhere, exile it instead."
_REPLACE_OPPONENT_GRAVEYARD_VOID = "If a card would be put into an opponent's graveyard from anywhere, instead exile it with a void counter on it."


_DOUBLE_TOKENS = ("If an effect would create one or more tokens under your control, it creates twice that many of "
                  "those tokens instead.")


_DOUBLE_COUNTERS = ("If an effect would put one or more counters on a permanent you control, it puts twice that many "
                    "of those counters on that permanent instead.")


_DOUBLE_COUNTERS_OLD = ("If an effect would put one or more counters on a permanent you control, it puts twice that "
                        "many of those counters instead.")  # the wording before the Oracle update


_DOUBLE_YOU_PUT = ("If you would put one or more counters on a permanent or player, put twice that many of each of those kinds of "
                   "counters on that permanent or player instead.")  # Vorinclex, Monstrous Raider; Innkeeper's Talent at level 3


_HALVE_OPPONENTS_PUT = ("If an opponent would put one or more counters on a permanent or player, they put half that many of each of "
                        "those kinds of counters on that permanent or player instead, rounded down.")


_PROLIFERATE_TWICE = "If you would proliferate, proliferate twice instead."  # Tekuthal, Inquiry Dominus


_DOUBLE_TOKENS_NOW = ("If one or more tokens would be created under your control, twice that many of those tokens are created "
                      "instead.")  # the wording since the 2024 Oracle update (Mondrak, Glory Dominus)


_DOUBLE_LIFE = "If you would gain life, you gain twice that much life instead."


_DOUBLE_PLUS_ONE = ("If one or more +1/+1 counters would be put on a creature you control, twice that many +1/+1 counters are "
                    "put on that creature instead.")  # Branching Evolution
_DOUBLE_PLUS_ONE_IT = _DOUBLE_PLUS_ONE.replace("put on that creature instead", "put on it instead")  # Corpsejack Menace


_SQUIRRELS = ("If one or more tokens would be created under your control, those tokens plus that many 1/1 green Squirrel creature tokens "
              "are created instead.")  # Chatterfang, Squirrel General


_MANUFACTOR = "If you would create a Clue, Food, or Treasure token, instead create one of each."
_EXTRA_TREASURE = "If you would create one or more Treasure tokens, instead create those tokens plus an additional Treasure token."  # Xorn


_DIE_EXILE_OPPONENT = "If a creature an opponent controls would die, exile it instead."


_DIE_EXILE_SELF = re.compile(rf"If {_SELF} would die, exile it instead\.", re.I)


_PLUS_ONE_OTHERS = ("If one or more +1/+1 counters would be put on another creature you control, that many plus one "
                    "+1/+1 counters are put on it instead.")


_ENTER_PER_DEATH = ("Nontoken creatures you control enter with an additional +1/+1 counter on them for each creature that "
                    "died under your control this turn.")


_ENTER_PER_OPPONENT_LOSS = ("Other creatures you control enter with an additional +1/+1 counter on them for each opponent who lost "
                            "life this turn.")  # Gev, Scaled Scorch


_PLUS_ONE_PERMANENTS = ("If one or more +1/+1 counters would be put on a permanent you control, that many plus one "
                        "+1/+1 counters are put on that permanent instead.")


_PLUS_ONE_ARTIFACTS = ("If one or more +1/+1 counters would be put on an artifact or creature you control, that many plus "
                       "one +1/+1 counters are put on it instead.")


_PLUS_ONE_COUNTERS = ("If one or more +1/+1 counters would be put on a creature you control, that many plus one "
                      "+1/+1 counters are put on it instead.")
_PLUS_ONE_COUNTERS_THAT = _PLUS_ONE_COUNTERS.replace("put on it instead", "put on that creature instead")  # Conclave Mentor
_PLUS_ONE_ON = re.compile(r"If one or more \+1/\+1 counters would be put on (CARDNAME|an? (.+?) you control), that many plus one \+1/\+1 "
                          r"counters are put on (?:it|that permanent|that creature) instead\.")  # Solid Ground, Mowu, Caradora, Mauhur


def _plus_one_kind(m: re.Match) -> str:
    """Whom a "that many plus one" replacement is for: "self" (Mowu: "on CARDNAME"), or a kind of permanent ("creature or vehicle",
    Mauhur's "army, goblin, or orc")."""
    return "self" if m[1] == "CARDNAME" else m[2].lower()


_EXTRA_TRIGGER = re.compile(r"If (an artifact or creature|a permanent) entering(?: the battlefield)? causes a triggered "
                            r"ability of a permanent you control to trigger, that ability triggers an additional time\.")


@dataclass(frozen=True)
class Replacements:
    """What a permanent's static replacement effects do (CR 614), as the game applies them."""
    graveyard: str | None = None  # "any": cards go to exile instead of a graveyard; "opponent": only an opponent's
    void_counter: bool = False  # Dauthi Voidwalker: those exiled instead get a void counter
    tokens: int = 1  # how many times as many tokens its controller creates
    counters: int = 1  # how many times as many counters go on its controller's permanents
    plus_one: int = 0  # extra +1/+1 counters on its controller's creatures
    plus_one_others: int = 0  # the same, but not on the permanent itself (Benevolent Hydra)
    enter_counters_per_death: int = 0  # Gorma: nontoken creatures enter with that many extra counters per death this turn
    enter_counters_per_opponent_loss: int = 0  # Gev: other creatures enter with that many extra counters per opponent who lost life
    plus_one_permanents: int = 0  # the same on any permanent you control (Kami of Whispered Hopes)
    plus_one_artifacts: int = 0  # the same on an artifact or creature you control (Ozolith, the Shattered Spire)
    plus_one_kinds: tuple[str, ...] = ()  # the same on each permanent of these kinds you control, or on itself ("self": Mowu)
    opponent_loss_factor: int = 1  # Bloodletter of Aclazotz: opponents lose that many times as much life during its controller's turn
    win_on_empty_draw: bool = False  # Laboratory Maniac
    life_gain_plus: int = 0  # Pest Rescuer: its controller gains that much more life whenever they gain life
    life_gain_factor: int = 1  # how many times as much life its controller gains (The Wind Crystal)
    plus_one_factor: int = 1  # how many times as many +1/+1 counters go on its controller's creatures (Branching Evolution)
    squirrels: bool = False  # Chatterfang: as many 1/1 Squirrels as the tokens its controller creates, besides them
    manufactor: bool = False  # Academy Manufactor: a Clue, Food or Treasure token becomes one of each
    extra_treasure: bool = False  # Xorn: one Treasure more whenever its controller creates Treasures
    graveyard_self: bool = False  # this one is exiled instead of going to a graveyard (a Disturb back)
    draw_double: tuple[str, ...] = ()  # "always", "extra" (not the draw step's first card) or "empty" (no cards in hand): a draw is two cards
    draw_plus_one_at_most: int | None = None  # Quantum Riddler: with this many cards in hand or fewer, a draw of N cards is N + 1
    life_gain_factor_low: int = 1  # how many times as much life its controller gains while they have 5 or less life (Phial of Galadriel)
    graveyard_shuffle: bool = False  # this one is revealed and shuffled into its owner's library instead (CR 614.1)
    die_exile: str | None = None  # "opponent": their creatures are exiled instead of dying (Liesa); "self": this one is
    extra_trigger: str | None = None  # "artifact or creature" or "permanent": those entering trigger abilities twice;
    #                                    "spell": casting or copying an instant or sorcery does
    enter_counter_chosen: int = 0  # Metallic Mimic: other creatures of the type it chose enter with that many more +1/+1 counters
    enter_per_kind: str = ""  # Giada: "Each other Angel you control enters with an additional +1/+1 counter on it for each Angel you
    #                           already control.": that creature type
    counters_you_put: int = 1  # how many times as many counters its controller puts on any permanent or player (Vorinclex, Monstrous Raider)
    opponents_put_half: bool = False  # Vorinclex: an opponent puts half as many counters, rounded down
    proliferate_factor: int = 1  # how many times its controller's proliferate happens (Tekuthal: "proliferate twice instead")


@lru_cache(maxsize=None)
def replacement_effects(card: Card) -> Replacements:
    found: dict[str, Any] = {}
    for line in rules_lines(card):
        if line == _REPLACE_ANY_GRAVEYARD:
            found["graveyard"] = "any"
        elif line == _REPLACE_OPPONENT_GRAVEYARD:
            found.setdefault("graveyard", "opponent")
        elif line == _REPLACE_OPPONENT_GRAVEYARD_VOID:
            found.setdefault("graveyard", "opponent")
            found["void_counter"] = True
        elif line == _REPLACE_SELF_GRAVEYARD:
            found["graveyard_self"] = True
        elif m := _DRAW_PLUS_ONE.fullmatch(line):
            found["draw_plus_one_at_most"] = _number(m[1])
        elif line in (_DOUBLE_DRAW, _DOUBLE_DRAW_EXTRA, _DOUBLE_DRAW_EMPTY):
            found["draw_double"] = (*found.get("draw_double", ()), {_DOUBLE_DRAW: "always", _DOUBLE_DRAW_EXTRA: "extra"}.get(line, "empty"))
        elif line == _DOUBLE_LIFE_LOW:
            found["life_gain_factor_low"] = found.get("life_gain_factor_low", 1) * 2
        elif line == _REPLACE_SHUFFLE_GRAVEYARD:
            found["graveyard_shuffle"] = True
        elif line in (_DOUBLE_TOKENS, _DOUBLE_TOKENS_NOW):
            found["tokens"] = found.get("tokens", 1) * 2
        elif line == _DOUBLE_LIFE:
            found["life_gain_factor"] = found.get("life_gain_factor", 1) * 2
        elif line in (_DOUBLE_PLUS_ONE, _DOUBLE_PLUS_ONE_IT):
            found["plus_one_factor"] = found.get("plus_one_factor", 1) * 2
        elif line == _MANUFACTOR:
            found["manufactor"] = True
        elif line == _EXTRA_TREASURE:
            found["extra_treasure"] = True
        elif line == _SQUIRRELS:
            found["squirrels"] = True
        elif line == _DIE_EXILE_OPPONENT:
            found["die_exile"] = "opponent"
        elif _DIE_EXILE_SELF.fullmatch(line):
            found["die_exile"] = "self"
        elif line in (_DOUBLE_COUNTERS, _DOUBLE_COUNTERS_OLD):
            found["counters"] = found.get("counters", 1) * 2
        elif line == _DOUBLE_YOU_PUT:
            found["counters_you_put"] = found.get("counters_you_put", 1) * 2
        elif line == _HALVE_OPPONENTS_PUT:
            found["opponents_put_half"] = True
        elif line == _PROLIFERATE_TWICE:
            found["proliferate_factor"] = found.get("proliferate_factor", 1) * 2
        elif line in (_PLUS_ONE_COUNTERS, _PLUS_ONE_COUNTERS_THAT):
            found["plus_one"] = found.get("plus_one", 0) + 1
        elif line == _ENTER_PER_DEATH:
            found["enter_counters_per_death"] = found.get("enter_counters_per_death", 0) + 1
        elif line == _ENTER_PER_OPPONENT_LOSS:
            found["enter_counters_per_opponent_loss"] = found.get("enter_counters_per_opponent_loss", 0) + 1
        elif line == _PLUS_ONE_PERMANENTS:
            found["plus_one_permanents"] = found.get("plus_one_permanents", 0) + 1
        elif line == _PLUS_ONE_ARTIFACTS:
            found["plus_one_artifacts"] = found.get("plus_one_artifacts", 0) + 1
        elif line == _PLUS_ONE_OTHERS:
            found["plus_one_others"] = found.get("plus_one_others", 0) + 1
        elif m := _PLUS_ONE_ON.fullmatch(line):
            found["plus_one_kinds"] = found.get("plus_one_kinds", ()) + (_plus_one_kind(m),)
        elif m := _EXTRA_TRIGGER.fullmatch(line):
            found["extra_trigger"] = m[1].removeprefix("an ").removeprefix("a ")
        elif _EXTRA_TRIGGER_SPELL.fullmatch(line):
            found["extra_trigger"] = "spell"
        elif _EXTRA_TRIGGER_WIZARD.fullmatch(line):
            found["extra_trigger"] = "wizard"
        elif _EXTRA_TRIGGER_CHOSEN.fullmatch(line):
            found["extra_trigger"] = "chosen_type"
        elif line == _ENTER_CHOSEN:
            found["enter_counter_chosen"] = found.get("enter_counter_chosen", 0) + 1
        elif m := _ENTER_PER_KIND.fullmatch(line):
            found["enter_per_kind"] = m[1]
        elif line == _DOUBLE_OPPONENT_LOSS:
            found["opponent_loss_factor"] = found.get("opponent_loss_factor", 1) * 2
        elif line == _WIN_ON_EMPTY_DRAW:
            found["win_on_empty_draw"] = True
        elif line == _LIFE_GAIN_PLUS_ONE:
            found["life_gain_plus"] = found.get("life_gain_plus", 0) + 1
    return Replacements(**found)


@dataclass(frozen=True)
class DamageModifier:
    """A static replacement effect on damage (CR 614.1, 616.1): "If a source you control would deal damage to a permanent or player,
    it deals double that damage instead." (Angrath's Marauders), "... noncombat damage to an opponent or a permanent an opponent
    controls, it deals that much damage plus 1 instead." (Tomik), "If another red source you control would deal damage ..." (Torbran)"""
    source: str  # "any" (a source), "you" (a source you control), "creature" (a creature you control), "self" (this creature)
    victim: str  # "any" (a permanent or player), "opponent" (an opponent or a permanent an opponent controls), "player" (a player),
    #              "opponent_player" (an opponent: a player only), "none" (not said: any damage)
    kind: str  # "any", "combat" or "noncombat" damage
    factor: int = 1  # double: 2, triple: 3
    plus: int = 0  # "that much damage plus N"
    groups: tuple[tuple[str, ...], ...] = ()  # what the source must be: every group needs one of its words (color, card type or subtype)
    another: bool = False  # not the permanent with this ability
    spell: bool = False  # the source is a spell ("a red spell")


_WORD = r"(?:[a-z]+|[A-Z][a-z]+)"


_DESC = rf"(?:(?:white|blue|black|red|green) (?!or\b))?{_WORD}(?:(?:, or |, | or ){_WORD})*"  # "red", "red or artifact", "red instant or sorcery"


_DAMAGE_MODIFIER = re.compile(
    rf"If ((?:a|an|another) (?:{_DESC} )?(?:source|spell)(?: you control)?|a source|a source you control"
    rf"|a creature you control|an? [A-Z][a-z]+(?:, [A-Z][a-z]+)*,? or [A-Z][a-z]+ you control|{_SELF}) would deal (noncombat |combat )?damage"
    r"(?: to (a permanent or player|an opponent or a permanent an opponent controls|an opponent|a player))?, (?:it|that source) deals "
    r"(?:(double|triple) that damage|that much damage plus (\d+))(?: to that [a-z ]+)? instead\.")


_COLOR_WORDS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}


def _parse_source(text: str) -> dict[str, Any]:
    """The DamageModifier fields for who deals the damage: "a source you control", "another red source you control",
    "a Giant source you control", "a red instant or sorcery spell you control", "a Lizard, Mouse, or Otter you control"."""
    simple = {"a source": "any", "a source you control": "you", "a creature you control": "creature"}
    if text in simple:
        return {"source": simple[text]}
    if text.startswith(("a ", "an ", "another ")) and (m := re.fullmatch(rf"(?:a|an) ([A-Z][a-z]+(?:, [A-Z][a-z]+)*,? or [A-Z][a-z]+) you control", text)):
        return {"source": "you", "groups": (tuple(re.split(r", or |, | or ", m[1])), ("creature",))}
    if m := re.fullmatch(rf"(a|an|another) (?:({_DESC}) )?(source|spell)( you control)?", text):
        groups: list[tuple[str, ...]] = []
        if m[2]:
            desc = m[2]
            if peeled := re.match(r"(white|blue|black|red|green) (?!or\b)", desc):  # "red instant or sorcery": red, and an instant or a sorcery
                groups.append((peeled[1],))
                desc = desc[peeled.end():]
            groups.append(tuple(re.split(r", or |, | or ", desc)))
        return {"source": "you" if m[4] else "any", "groups": tuple(groups), "another": m[1] == "another", "spell": m[3] == "spell"}
    return {"source": "self"}


def _damage_modifier(line: str) -> DamageModifier | None:
    if not (m := _DAMAGE_MODIFIER.fullmatch(line)):
        return None
    victim = {"a permanent or player": "any", "an opponent or a permanent an opponent controls": "opponent",
              "an opponent": "opponent_player", "a player": "player"}[m[3]] if m[3] else "any"
    return DamageModifier(victim=victim, kind=(m[2] or "any").strip().replace(" ", "") or "any",
                          factor={"double": 2, "triple": 3}.get(m[4] or "", 1), plus=int(m[5] or 0), **_parse_source(m[1]))  # type: ignore[arg-type]


@lru_cache(maxsize=None)
def damage_modifiers(card: Card) -> tuple[DamageModifier, ...]:
    return tuple(mod for line in rules_lines(card) if (mod := _damage_modifier(line)) is not None)


_DOUBLE_DRAW = "If you would draw a card, draw two cards instead."  # Thought Reflection


_DOUBLE_DRAW_EMPTY = "If you would draw a card while you have no cards in hand, draw two cards instead."  # Phial of Galadriel


_DRAW_PLUS_ONE = re.compile(rf"As long as you have {_N_FIXED} or fewer cards in hand, if you would draw one or more cards, you draw that many "
                            r"cards plus one instead\.")  # Quantum Riddler


_DOUBLE_LIFE_LOW = "If you would gain life while you have 5 or less life, you gain twice that much life instead."  # Phial of Galadriel


_DOUBLE_DRAW_EXTRA = ("If you would draw a card except the first one you draw in each of your draw steps, draw two cards "
                      "instead.")  # Alhammarret's Archive, Teferi's Ageless Insight, Bard, King of Dale


_LIFE_GAIN_PLUS_ONE = "If you would gain life, you gain that much life plus 1 instead."


_DOUBLE_OPPONENT_LOSS = "If an opponent would lose life during your turn, they lose twice that much life instead."


_WIN_ON_EMPTY_DRAW = "If you would draw a card while your library has no cards in it, you win the game instead."


# Veyran, Voice of Duality (the card's own wording has "you casting").
_EXTRA_TRIGGER_SPELL = re.compile(r"If you casting or copying an instant or sorcery spell causes a triggered ability of a "
                                  r"permanent you control to trigger, that ability triggers an additional time\.")


# Harmonic Prodigy.
_EXTRA_TRIGGER_WIZARD = re.compile(r"If a triggered ability of a Shaman or another Wizard you control triggers, that ability triggers "
                                   r"an additional time\.")


# Roaming Throne.
_EXTRA_TRIGGER_CHOSEN = re.compile(r"If a triggered ability of another creature you control of the chosen type triggers, it triggers "
                                   r"an additional time\.")


# Metallic Mimic.
_ENTER_CHOSEN = "Each other creature you control of the chosen type enters with an additional +1/+1 counter on it."
_ENTER_PER_KIND = re.compile(r"Each other ((?-i:[A-Z][a-z]+)) you control enters with an additional \+1/\+1 counter on it for each \1 you "
                             r"already control\.")  # Giada, Font of Hope


# Mox Diamond.
_ENTERS_BY_DISCARD = ("If this artifact would enter, you may discard a land card instead. If you do, put this artifact onto the "
                      "battlefield. If you don't, put it into its owner's graveyard.")


@lru_cache(maxsize=None)
def enters_by_discarding_land(card: Card) -> bool:
    return any(line == _ENTERS_BY_DISCARD for line in rules_lines(card))


_HEALS_FIRST = re.compile(rf"If damage would be dealt to {_SELF}, instead that damage is dealt, but all other damage already dealt to "
                          r"(?:him|her|it) is healed\.", re.I)  # Wolverine, Fierce Fighter


@lru_cache(maxsize=None)
def heals_before_damage(card: Card) -> bool:
    """Wolverine, Fierce Fighter: damage dealt to it first heals the damage already marked on it."""
    return any(_HEALS_FIRST.fullmatch(line) for line in rules_lines(card))


def is_replacement_line(line: str) -> bool:
    return (_HEALS_FIRST.fullmatch(line) is not None or _DRAW_PLUS_ONE.fullmatch(line) is not None or line == _DOUBLE_OPPONENT_LOSS or line == _WIN_ON_EMPTY_DRAW or line == _ENTERS_BY_DISCARD or line == _ENTER_CHOSEN or _ENTER_PER_KIND.fullmatch(line) is not None or _EXTRA_TRIGGER_CHOSEN.fullmatch(line) is not None or _EXTRA_TRIGGER_SPELL.fullmatch(line) is not None or _EXTRA_TRIGGER_WIZARD.fullmatch(line) is not None or line in (_REPLACE_ANY_GRAVEYARD, _REPLACE_OPPONENT_GRAVEYARD, _REPLACE_OPPONENT_GRAVEYARD_VOID, _REPLACE_SELF_GRAVEYARD, _REPLACE_SHUFFLE_GRAVEYARD, _DOUBLE_DRAW, _DOUBLE_DRAW_EXTRA, _DOUBLE_DRAW_EMPTY, _DOUBLE_LIFE_LOW, _DOUBLE_TOKENS, _DOUBLE_COUNTERS,
                     _DOUBLE_COUNTERS_OLD, _PLUS_ONE_COUNTERS, _PLUS_ONE_COUNTERS_THAT, _DOUBLE_PLUS_ONE_IT, _PLUS_ONE_OTHERS, _PLUS_ONE_PERMANENTS, _PLUS_ONE_ARTIFACTS, _ENTER_PER_DEATH, _ENTER_PER_OPPONENT_LOSS, _LIFE_GAIN_PLUS_ONE,
                     _DOUBLE_TOKENS_NOW, _DOUBLE_LIFE, _DOUBLE_PLUS_ONE, _MANUFACTOR, _EXTRA_TREASURE, _SQUIRRELS, _DIE_EXILE_OPPONENT, _DOUBLE_YOU_PUT,
                     _HALVE_OPPONENTS_PUT, _PROLIFERATE_TWICE)
            or _DIE_EXILE_SELF.fullmatch(line) is not None or _EXTRA_TRIGGER.fullmatch(line) is not None or _damage_modifier(line) is not None
            or _PLUS_ONE_ON.fullmatch(line) is not None)


_CLONE = re.compile(rf"You may have {_SELF} enter(?: the battlefield)?( tapped)?(?: the battlefield)? as a copy of (.+?)(?:, except (.+))?\.")


_CLONE_KIND = r"(?:nonland permanent|permanent|Ally creature|[A-Za-z]+(?: or [A-Za-z]+)?)"  # (Jwari Shapeshifter: "any Ally creature")


_CLONE_SOURCE = re.compile(rf"any ({_CLONE_KIND}) on the battlefield(?P<spent> with mana value less than or equal to the amount of mana spent to cast (?:CARDNAME|this creature))?"
                           rf"|any ({_CLONE_KIND}) card in a graveyard|any (permanent) that entered this turn"
                           rf"|(an?|another) ({_CLONE_KIND}) (you control|an opponent controls)(?: with power (\d+) or greater)?")


@dataclass(frozen=True)
class CloneRule:
    """"You may have this creature enter as a copy of any creature on the battlefield, except ...": what it may copy and how the
    copy differs (Clone, Phantasmal Image, Spark Double, Vesuva ...)."""
    kind: str  # the filter of what it may copy: "creature", "nonland permanent", "artifact or enchantment"
    yours: bool = False  # "you control"
    opponents: bool = False  # "an opponent controls"
    min_power: int = 0  # "with power 4 or greater"
    tapped: bool = False  # "enter tapped as a copy of any land": tapped when it is a copy
    changes: CopyChanges = CopyChanges()
    zone: str = "battlefield"  # Body Double, Echoing Deeps: "any creature card in a graveyard"
    entered_this_turn: bool = False  # Sakashima's Protege: "any permanent that entered this turn"
    mana_spent_cap: bool = False  # Mockingbird: "with mana value less than or equal to the amount of mana spent to cast CARDNAME"
    exile_copied: bool = False  # Superior Spider-Man's Mind Swap: "When you do, exile that card." (the card in the graveyard it copied)


_CLONE_EXILES_COPIED = re.compile(r"(.+\.) When you do, exile that card\.")  # Mind Swap


@lru_cache(maxsize=None)
def _clone_rule_of_line(line: str) -> CloneRule | None:
    line = _ABILITY_WORD.sub("", line)  # "Mind Swap — ": the word is only a label
    exile_copied = False
    if e := _CLONE_EXILES_COPIED.fullmatch(line):
        line, exile_copied = e[1], True
    if not (m := _CLONE.fullmatch(line + "." if line.endswith('."') else line)):  # (a quoted ability ends the line: ... sacrifice it.")
        return None
    source = _CLONE_SOURCE.fullmatch(m[2])
    changes = _copy_changes(m[3]) if m[3] else CopyChanges()
    if source is None or changes is None:
        return None
    if source[1]:
        return CloneRule(source[1].lower(), tapped=bool(m[1]), changes=changes, mana_spent_cap=bool(source["spent"]))
    if source[3]:
        return CloneRule(source[3].lower(), tapped=bool(m[1]), changes=changes, zone="graveyard", exile_copied=exile_copied)
    if exile_copied:
        return None  # "that card" is a card in a graveyard; a copy of a permanent has none to exile
    if source[4]:
        return CloneRule(source[4].lower(), tapped=bool(m[1]), changes=changes, entered_this_turn=True)
    return CloneRule(source[6].lower(), yours=source[7] == "you control", opponents=source[7] != "you control",
                     min_power=int(source[8] or 0), tapped=bool(m[1]), changes=changes)


# Cursed Mirror: a copy only until end of turn, with a keyword added.
_TEMP_CLONE = re.compile(rf"As {_SELF} enters, you may have it become a copy of any creature on the battlefield until end of turn, "
                         r"except it has ([a-z]+)\.")


@lru_cache(maxsize=None)
def temporary_clone_keyword(card: Card) -> str | None:
    """Cursed Mirror: the keyword a copy "until end of turn" gets, if the card enters that way."""
    return next((m[1].capitalize() for line in rules_lines(card) if (m := _TEMP_CLONE.fullmatch(line))), None)


@lru_cache(maxsize=None)
def clone_rule(card: Card) -> CloneRule | None:
    """What the card may enter as a copy of, if it has such a line."""
    return next((rule for line in rules_lines(card) if (rule := _clone_rule_of_line(line))), None)


def clone_kind(card: Card) -> tuple[str, bool] | None:
    """For Clone: what the card may enter as a copy of ("creature") and whether it must be one you control."""
    rule = clone_rule(card)
    return (rule.kind, rule.yours) if rule else None


def is_clone_line(line: str) -> bool:
    return _clone_rule_of_line(line) is not None or _TEMP_CLONE.fullmatch(line) is not None


def is_enchant_line(line: str) -> bool:
    return _ENCHANT.fullmatch(line) is not None


# Animate Dead and Dance of the Dead: an Aura cast on a creature card in a graveyard, which comes back with the Aura.
_REANIMATION_AURA = re.compile(
    r"When (?:this Aura|CARDNAME) enters, if it's on the battlefield, it loses \"enchant creature card in a graveyard\" and "
    r"gains \"enchant creature put onto the battlefield with (?:this Aura|CARDNAME)\.\" (?:Return|Put) enchanted creature "
    r"card (?:to|onto) the battlefield( tapped)? under your control and attach (?:this Aura|CARDNAME) to it\. When "
    r"(?:this Aura|CARDNAME) leaves the battlefield, that creature's controller sacrifices it\.")


@lru_cache(maxsize=None)
def reanimation_aura(card: Card) -> tuple[bool] | None:
    """(enters tapped,) for Animate Dead and its kind; None for any other card."""
    for line in rules_lines(card):
        if m := _REANIMATION_AURA.fullmatch(line):
            return (bool(m[1]),)
    return None


def is_reanimation_aura_line(line: str) -> bool:
    return _REANIMATION_AURA.fullmatch(line) is not None


@dataclass(frozen=True)
class AttachedBuff:
    """ "Equipped creature gets +1/+1 and has haste." / "Enchanted creature can't attack or block." """
    modifier: Modifier
    text: str
    per: tuple[str, str] | None = None  # "... for each Aura you control that's attached to a creature"
    goaded: bool = False  # "Enchanted creature gets +1/+1 and is goaded."
    subtype: str | None = None  # "... and is an Angel in addition to its other types."
    host_is: str = ""  # Champion's Helm: "As long as equipped creature is legendary, it has hexproof." ("legendary", "green", ...)
    attack_tax: str = ""  # Brainwash: "Enchanted creature can't attack unless its controller pays {3}." (Combat._attack_tax)


# An Aura or Equipment that grants a triggered ability: 'Enchanted creature has "Whenever this creature attacks, ..."' (Sixth Sense), and
# 'Equipped creature gets +1/+0, has "Whenever you cast a noncreature spell, this creature deals 1 damage to each opponent," and is a
# Wizard in addition to its other types.' (Black Mage's Rod). The creature hears the quoted ability as its own (Game._triggers_of).
_ATTACHED_GRANTED_TRIGGER = re.compile(r'(?:Equipped|Enchanted) creature (?:gets (?P<p>[+\-\u2212]\d+)/(?P<t>[+\-\u2212]\d+)(?:,| and) )?has '
                                       rf'(?:(?P<kw>{_KEYWORDS}) and )?"(?P<text>(?:Whenever|When|At the beginning) [^"]+?)[.,]?"'
                                       r'(?:,? and is an? (?P<kind>[A-Z][a-z]+) in addition to its other types)?\.?')  # The Reaver Cleaver: "gets +1/+1
# and has trample and "..."" 


@lru_cache(maxsize=None)
def granted_triggers(card: Card) -> tuple[TriggeredAbility, ...]:
    """The triggered abilities an Aura or Equipment gives the creature it is attached to (only those the engine reads in full)."""
    found: list[TriggeredAbility] = []
    for line in rules_lines(card):
        if (m := _ATTACHED_GRANTED_TRIGGER.fullmatch(line)) and (ability := _granted_trigger(m["text"])):
            found.append(ability)
    return tuple(found)


@lru_cache(maxsize=None)
def _granted_trigger(text: str) -> TriggeredAbility | None:
    """The quoted ability read as a creature's own: "this creature" is the creature it is granted to."""
    abilities = triggered_abilities(Card(name="Granted", type_line="Creature", oracle_text=text + "."))
    return abilities[0] if len(abilities) == 1 else None


_ATTACHED_LOSES = re.compile(r"(?:Equipped|Enchanted) creature (?:loses all abilities(?: and doesn't untap during its controller's "
                             r"untap step)?|doesn't untap during its controller's untap step)\.")


_ATTACHED_CHOSEN_PROTECTION = re.compile(r"Enchanted creature has protection from the chosen color\. This effect doesn't remove (this Aura"
                                         r"|Auras and Equipment you control that are already attached to it)\.")  # Benevolent Blessing


# Darksteel Mutation. Its card types and creature types are not replaced (only the size, indestructible and the lost abilities are).
_ATTACHED_MUTATION = re.compile(r"Enchanted creature is an Insect artifact creature with base power and toughness 0/1 and has "
                                r"indestructible, and it loses all other abilities, card types, and creature types\.")


# Kenrith's Transformation, Frogify, Reprobation: like Darksteel Mutation, only the lost abilities and the base size are applied (its
# color and creature type are not replaced).
_COLOR_WORD = r"(?:white|blue|black|red|green|colorless)"
_ATTACHED_BECOMES_SMALL = re.compile(rf"Enchanted creature loses all abilities and is an? (?:{_COLOR_WORD}(?: and {_COLOR_WORD})? )?"
                                     r"[A-Z][a-z]+(?: creature)? with base power and toughness (\d+)/(\d+)\.")


# Swift Reconfiguration: the host's card is swapped for a Vehicle artifact with crew N while the Aura is attached (Game._vehicles).
_ATTACHED_VEHICLE = re.compile(r"Enchanted permanent is a Vehicle artifact with crew (\d+) and it loses all other card types\.")


# The Theros gods (Purphoros, Thassa, Heliod, Nylea, Karametra): "As long as your devotion to red is less than five, CARDNAME isn't a
# creature." Game._devotion_gods swaps in the card without its creature type while the devotion is short (CR 700.5, 205.1a).
_DEVOTION_GOD = re.compile(r"As long as your devotion to (white|blue|black|red|green)(?: and (white|blue|black|red|green))? is less than "
                           r"(\w+), CARDNAME isn't a creature\.")
_COLOR_LETTERS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}
_SMALL_NUMBERS = {"three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}


@lru_cache(maxsize=None)
def devotion_god(card: Card) -> tuple[str, int] | None:
    """(the colors, as letters, and the devotion it needs) for a god that isn't a creature while its controller's devotion is lower."""
    for line in rules_lines(card):
        if (m := _DEVOTION_GOD.fullmatch(line)) and m[3] in _SMALL_NUMBERS:
            return _COLOR_LETTERS[m[1]] + (_COLOR_LETTERS[m[2]] if m[2] else ""), _SMALL_NUMBERS[m[3]]
    return None


def is_devotion_god_line(line: str) -> bool:
    return (m := _DEVOTION_GOD.fullmatch(line)) is not None and m[3] in _SMALL_NUMBERS


@lru_cache(maxsize=None)
def vehicle_crew(card: Card) -> int:
    """The N of an Aura's "Enchanted permanent is a Vehicle artifact with crew N and it loses all other card types.", or 0."""
    return next((int(m[1]) for line in rules_lines(card) if (m := _ATTACHED_VEHICLE.fullmatch(line))), 0)


_ATTACHED = re.compile(rf"(?:Equipped|Enchanted) creature (?:gets {_PT}(?: and has {_KEYWORDS})?|has {_KEYWORDS}"
                       r"|can't attack or block|gets ([+\-\u2212]\d+)/([+\-\u2212]\d+) and loses (flying))\.")  # Colossus Hammer


LOSES_ALL, NO_UNTAP = "loses all abilities", "doesn't untap"  # pseudo-keywords of an Aura: Infinite Coursework
NO_ACTIVATING, NO_ACTIVATING_NONMANA = "can't activate", "can't activate nonmana"  # pseudo-keywords of an Aura: Arrest, Faith's Fetters
NO_ACTIVATING_TAP = "can't activate tap"  # Serra Bestiary: "... its activated abilities with {T} in their costs can't be activated."
CANT_CREW = "can't crew"  # Revoke Privileges: "... can't attack, block, or crew Vehicles." (Game._crew_candidates)


# Arrest, Prison Term, Petrify, Faith's Fetters ("... unless they're mana abilities"): Game._ability_barred reads the second keyword.
# Cessation ("can't attack."), Sluggishness ("can't block."), Demotion ("can't block, and its activated abilities ..."), Revoke Privileges
# and Intercessor's Arrest ("can't attack, block, or crew Vehicles. Its activated abilities can't be activated unless ...").
_ATTACHED_ARREST = re.compile(r"Enchanted (?:creature|permanent|artifact) can't (attack or block|attack, block, or crew Vehicles|attack|block)"
                              r"(?:(?:, and its|\. Its) activated abilities( with \{T\} in their costs)? can't be activated"
                              r"( unless they're mana abilities)?)?\.")
_ATTACHED_ATTACK_TAX = re.compile(r"Enchanted creature can't attack unless its controller pays (\{\d+\})\.")  # Brainwash
_ARREST_KEYWORDS = {"attack": {CANT_ATTACK}, "block": {CANT_BLOCK}, "attack or block": {CANT_ATTACK, CANT_BLOCK},
                    "attack, block, or crew Vehicles": {CANT_ATTACK, CANT_BLOCK, CANT_CREW}}


_GRANT = re.compile(rf'(?:Equipped|Enchanted) (?:creature|land|permanent) has (?:{_KEYWORDS_BARE} and )?"(.+)"\.?')


_ATTACHED_AND_GRANT = re.compile(rf'(?:Equipped|Enchanted) creature has ({_KEYWORDS}) and ".+"\.?')  # Fallen Ideal  # the quote's own full stop is inside it


_GROUP_GRANT = re.compile(r'(Treasures|Artifacts|Creatures|Lands|Tokens|Creature tokens|Foods) you control have "(.+)"\.?'
                          r'|(Each creature) you control with a counter on it has "(.+)"\.?')  # Rishkar, Peema Renegade


WITH_COUNTER = "creature with a counter"
_GROUP_KIND = {"Treasures": "Treasure", "Artifacts": "Artifact", "Creatures": "Creature", "Lands": "Land",
               "Tokens": "token", "Creature tokens": "creature token", "Foods": "Food",  # Jaheira, Springleaf Parade; read with has_type
               "Each creature": WITH_COUNTER}  # Rishkar: a creature with a counter on it (Payment._mana_sources reads the counters)


def is_group_mana_grant_line(line: str) -> bool:
    """Goldspan Dragon, Galazeth Prismari: "Treasures you control have "{T}, Sacrifice this artifact: Add ..."."; Enduring Vitality:
    "Creatures you control have "{T}: Add one mana of any color."" """
    return (m := _GROUP_GRANT.fullmatch(line)) is not None and is_mana_ability(m[2] or m[4])


def _group_activated(line: str) -> tuple[str, ActivatedAbility] | None:
    """(type of permanent, the ability) for a line that gives a group of permanents an activated ability we understand."""
    if (m := _GROUP_GRANT.fullmatch(line)) and m[2] and not is_mana_ability(m[2]) and (a := _ACTIVATED.fullmatch(m[2])):
        if ability := _parse_activated(m[2], a[1], a[2], False):
            return _GROUP_KIND[m[1]], ability
    return None


def is_group_activated_grant_line(line: str) -> bool:
    """Bootleggers' Stash: "Lands you control have "{T}: Create a Treasure token."" where the quoted ability is one we understand."""
    return _group_activated(line) is not None


# Hazel's Brewmaster: the abilities are those of the creature cards still exiled with it (Permanent.exiled_with), read in Game.
_EXILED_ABILITIES = re.compile(r"(Foods) you control have all activated abilities of all creature cards exiled with this creature\.")


@lru_cache(maxsize=None)
def exiled_abilities_kind(card: Card) -> str:
    """The kind of permanent ("Food") `card` gives the activated abilities of the creature cards exiled with it, or ""."""
    return next((_GROUP_KIND[m[1]] for line in rules_lines(card) if (m := _EXILED_ABILITIES.fullmatch(line))), "")


def is_exiled_abilities_line(line: str) -> bool:
    return _EXILED_ABILITIES.fullmatch(line) is not None


@lru_cache(maxsize=None)
def group_activated_grants(card: Card) -> tuple[tuple[str, ActivatedAbility], ...]:
    """The activated abilities `card` gives to a group of permanents you control, as (type of permanent, the ability)."""
    return tuple(found for line in rules_lines(card) if (found := _group_activated(line)))


@lru_cache(maxsize=None)
def group_mana_grants(card: Card) -> tuple[tuple[str, str], ...]:
    """The mana abilities `card` gives to a group of permanents you control, as (type of permanent, the ability's line)."""
    return tuple((_GROUP_KIND[m[1] or m[3]], m[2] or m[4]) for line in rules_lines(card)
                 if (m := _GROUP_GRANT.fullmatch(line)) and is_mana_ability(m[2] or m[4]))


@lru_cache(maxsize=None)
def granted_land_mana(lines: tuple[str, ...], commander_identity: frozenset[str]) -> frozenset[str]:
    """The mana types lands make because of what they are given ("Lands you control have "{T}: Add one mana of any color."")."""
    types: set[str] = set()
    for line in lines:
        for unit in _mana_from_line(line, commander_identity) or ():
            types |= unit
    return frozenset(types)


def with_granted_mana(card: Card, lines: tuple[str, ...]) -> Card:
    """`card` as its mana ability reads once it is given `lines`. An unrestricted grant goes first, since it replaces the
    card's own ability (Goldspan Dragon's two mana beat a Treasure's one); one with a spending restriction goes last, so it
    only counts for a card that has no mana ability of its own (Galazeth Prismari)."""
    first = [line for line in lines if "Spend this mana only" not in line]
    last = [line for line in lines if "Spend this mana only" in line]
    return dataclasses.replace(card, oracle_text="\n".join([*first, *rules_lines(card), *last]))


def is_granting_line(line: str) -> bool:
    """ "Enchanted creature has "{T}: Draw a card."" where the quoted ability is one we understand."""
    return (m := _GRANT.fullmatch(line)) is not None and (
        is_mana_ability(m[1]) or (a := _ACTIVATED.fullmatch(m[1])) is not None
        and _parse_activated(m[1], a[1], a[2], False) is not None)


@lru_cache(maxsize=None)
def granted_abilities(card: Card) -> tuple[ActivatedAbility, ...]:
    """The activated abilities an Aura or Equipment gives what it is attached to ("Enchanted creature has "{T}: Draw a
    card."")."""
    found = []
    for line in rules_lines(card):
        if (m := _GRANT.fullmatch(line)) and not is_mana_ability(m[1]) and (a := _ACTIVATED.fullmatch(m[1])):
            if ability := _parse_activated(m[1], a[1], a[2], False):
                found.append(ability)
    return tuple(found)


def granted_mana(card: Card) -> list[frozenset[str]]:
    """The mana an Aura gives a land it enchants ("Enchanted land has "{T}: Add {G}{G}."")."""
    for line in rules_lines(card):
        if (m := _GRANT.fullmatch(line)) and any(p.fullmatch(m[1]) for p in (_ADD_SYMBOLS, _ADD_EITHER, _ADD_ANY)):
            return _mana_from_line(m[1], frozenset()) or []
    return []


_ADDITIONAL_MANA = re.compile(r"Whenever enchanted (?:land|Forest|Island|Plains|Swamp|Mountain) is tapped for mana, its controller adds an additional "
                              r"(?:\{([WUBRG])\}|one mana of (any|the chosen) color)\.")


def additional_land_mana(card: Card, chosen: str | None = None) -> list[frozenset[str]]:
    """Wild Growth and Fertile Ground: the extra mana the enchanted land makes whenever it is tapped for mana.
    `chosen` is the color picked as the Aura entered (Utopia Sprawl)."""
    return [frozenset(m[1] or (chosen if m[2] == "the chosen" and chosen else "WUBRG"))
            for line in rules_lines(card) if (m := _ADDITIONAL_MANA.fullmatch(line))]


def is_additional_mana_line(line: str) -> bool:
    return _ADDITIONAL_MANA.fullmatch(line) is not None


# Tyvar, Jubilant Brawler, Thousand-Year Elixir, Shang-Chi: the creatures' {T} abilities work the turn they come under your control.
_HASTE_ABILITIES = re.compile(r"You may activate abilities of creatures you control as though those creatures had haste\.")


@lru_cache(maxsize=None)
def activates_as_though_haste(card: Card) -> bool:
    """CR 302.6: the card lets its controller use their creatures' {T} abilities as though those creatures had haste (attacking still
    needs haste itself)."""
    return any(_HASTE_ABILITIES.fullmatch(line) for line in rules_lines(card))


def is_haste_abilities_line(line: str) -> bool:
    return _HASTE_ABILITIES.fullmatch(line) is not None


@lru_cache(maxsize=None)
def keeps_its_protection_aura(card: Card) -> bool:
    """Flickering Ward: its protection "doesn't remove this Aura" (CR 704.5m would otherwise)."""
    return any(_ATTACHED_CHOSEN_PROTECTION.fullmatch(line) for line in rules_lines(card))


@lru_cache(maxsize=None)
def spares_your_attachments(card: Card) -> bool:
    """Benevolent Blessing: its protection "doesn't remove Auras and Equipment you control that are already attached to it" (anything
    attached later had to target the creature, which the protection already stops)."""
    return any((m := _ATTACHED_CHOSEN_PROTECTION.fullmatch(line)) is not None and m[1].startswith("Auras") for line in rules_lines(card))


_ATTACHED_PER_OWN_COUNTER = re.compile(r"(?:Enchanted|Equipped) creature gets \+X/\+0, where X is the number of ([a-z]+) counters on this "
                                       r"(?:Equipment|Aura)\.")  # Chainsaw


@lru_cache(maxsize=None)
def attached_abilities(card: Card) -> tuple[AttachedBuff, ...]:
    buffs = []
    for original in rules_lines(card):
        line, host_is, before = original, "", len(buffs)
        if m := _AS_LONG_AS_HOST.fullmatch(original):  # read as the buff it is, then only while the creature is of that kind
            line, host_is = f"{m[1].capitalize()} creature {m[3]}.", m[2].lower()
        if m := _ATTACHED_PER_OWN_COUNTER.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(1, 0), line, per=("source_counters", m[1])))
        elif m := _ATTACHED_ARREST.fullmatch(line):
            locks = set() if "activated" not in line else {NO_ACTIVATING_TAP if m[2] else NO_ACTIVATING_NONMANA if m[3] else NO_ACTIVATING}
            buffs.append(AttachedBuff(Modifier(keywords=frozenset(_ARREST_KEYWORDS[m[1]] | locks)), line))
        elif m := _ATTACHED_ATTACK_TAX.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(), line, attack_tax=m[1]))
        elif m := _ATTACHED.fullmatch(line):
            if "can't attack or block" in line:
                modifier = Modifier(keywords=frozenset({CANT_ATTACK, CANT_BLOCK}))
            elif m[7]:  # "gets +10/+10 and loses flying"
                modifier = Modifier(_signed(m[5]), _signed(m[6]), frozenset({LOSES + m[7]}))
            else:
                modifier = _modifier(m, 1)
            buffs.append(AttachedBuff(modifier, line))
        elif m := _ATTACHED_AND_GRANT.fullmatch(line):  # the keywords; granted_abilities has the quoted ability
            buffs.append(AttachedBuff(Modifier(keywords=_keyword_list(m[1])), line))
        elif m := _ATTACHED_TYPED.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(_signed(m[1]), _signed(m[2]), _keyword_list(m[3])), line, subtype=m[4]))
        elif _ATTACHED_CHOSEN_PROTECTION.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(keywords=frozenset({PROTECTION_CHOSEN})), line))
        elif (m := _ATTACHED_GRANTED_TRIGGER.fullmatch(line)) and _granted_trigger(m["text"]):  # the ability itself: granted_triggers
            keywords = _keyword_list(m["kw"]) if m["kw"] else frozenset()
            buffs.append(AttachedBuff(Modifier(_signed(m["p"]), _signed(m["t"]), keywords) if m["p"] else Modifier(keywords=keywords), line,
                                      subtype=m["kind"]))
        elif _ATTACHED_VEHICLE.fullmatch(line):  # the type change itself is Game._vehicles
            buffs.append(AttachedBuff(Modifier(), line))
        elif _ATTACHED_MUTATION.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(keywords=frozenset({"indestructible", LOSES_ALL}), set_pt=(0, 1)), line))
        elif m := _ATTACHED_BECOMES_SMALL.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(keywords=frozenset({LOSES_ALL}), set_pt=(int(m[1]), int(m[2]))), line))
        elif _ATTACHED_LOSES.fullmatch(line):  # Infinite Coursework
            keywords = {LOSES_ALL} if "loses all abilities" in line else set()
            buffs.append(AttachedBuff(Modifier(keywords=frozenset(keywords | ({NO_UNTAP} if "untap" in line else set()))), line))
        elif m := _ATTACHED_GOADED.fullmatch(line):
            keywords = _keyword_list(m[3]) if m[3] else frozenset()
            buffs.append(AttachedBuff(Modifier(_signed(m[1]), _signed(m[2]), keywords), line, goaded=True))
        elif m := _BOTH_SCALED.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(_signed(m[1]), _signed(m[2])), line, per=_PER["creature you control"]))
            buffs.append(AttachedBuff(Modifier(_signed(m[3]), _signed(m[4])), line, per=_PER["Aura you control"]))
        elif m := _ATTACHED_SCALED.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(_signed(m[1]), _signed(m[2]), _keyword_list(m[4]) if m[4] else frozenset()), line,
                                      per=_PER[m[3]]))
        elif m := _ATTACHED_TYPED_UNBLOCKABLE.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(keywords=_keyword_list(m[1]) | {CANT_BE_BLOCKED}), line, subtype=m[2]))
        elif m := _ATTACHED_PT_UNBLOCKABLE.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(_signed(m[1]), _signed(m[2]), frozenset({CANT_BE_BLOCKED})), line))
        elif m := _ATTACHED_UNBLOCKABLE.fullmatch(line):
            buffs.append(AttachedBuff(Modifier(keywords=frozenset({CANT_BE_BLOCKED}) | (_keyword_list(m[1]) if m[1] else frozenset())), line))
        if host_is:
            buffs[before:] = [dataclasses.replace(b, text=original, host_is=host_is) for b in buffs[before:]]
    return tuple(buffs)


# Champion's Helm, Combat Research, Shield of the Oversoul: a buff that holds only while the creature is legendary (or of a color)
_AS_LONG_AS_HOST = re.compile(r"As long as (Equipped|Enchanted) creature is (legendary|white|blue|black|red|green), it ((?:gets|has) .+)\.",
                              re.I)


def is_class(card: Card) -> bool:
    return "Class" in card.type_line


@lru_cache(maxsize=None)
def class_view(card: Card, level: int) -> Card:
    """A Class card as it reads at `level`: the abilities of the levels up to it, and the "{cost}: Level N" line that gains the next
    level (rules_lines has the reminder text already removed)."""
    kept, at = [], 1
    for line in rules_lines(card):
        if m := _CLASS_LEVEL_LINE.fullmatch(line):
            at = int(m[2])
            if at == level + 1:
                kept.append(line)
        elif at <= level:
            kept.append(line)
    return dataclasses.replace(card, oracle_text="\n".join(kept))


_LEVEL_BAND = re.compile(r"LEVEL (\d+)(?:-(\d+)|\+)")
_BARE_PT = re.compile(r"(\d+)/(\d+)")


def is_leveler(card: Card) -> bool:
    """A leveler (CR 711): "Level up {cost}" and its level bands ("LEVEL 1-4", its power/toughness, its abilities)."""
    return re.search(r"^Level up \{", card.oracle_text, re.M) is not None and re.search(r"^LEVEL \d", card.oracle_text, re.M) is not None


def is_level_band_line(line: str) -> bool:
    """A leveler's band header ("LEVEL 1-4", "LEVEL 5+") or the power/toughness under it ("1/2"): not an ability (CR 711.2)."""
    return _LEVEL_BAND.fullmatch(line) is not None or _BARE_PT.fullmatch(line) is not None


@lru_cache(maxsize=None)
def leveler_view(card: Card, level: int) -> Card:
    """A leveler as it reads with `level` level counters (CR 711.2): its own abilities, and the power/toughness and abilities of the
    band the counters are in; in no band (fewer counters than the first), the card's printed power/toughness and abilities only."""
    kept, power, toughness, inside = [], card.power, card.toughness, None
    for line in card.oracle_text.splitlines():
        if m := _LEVEL_BAND.fullmatch(line.strip()):
            inside = int(m[1]) <= level and (m[2] is None or level <= int(m[2]))
        elif inside is None:
            kept.append(line)
        elif inside:
            if m := _BARE_PT.fullmatch(line.strip()):
                power, toughness = m[1], m[2]
            else:
                kept.append(line)
    return dataclasses.replace(card, oracle_text="\n".join(kept), power=power, toughness=toughness)


def is_room(card: Card) -> bool:
    """A Room: one card with two doors, the second being `alternate`."""
    return "Room" in card.type_line and card.alternate is not None


@lru_cache(maxsize=None)
def room_view(whole: Card, doors: tuple[str, ...]) -> Card:
    """A Room as it reads with the doors named in `doors` unlocked: only an unlocked door's abilities are there."""
    halves = [half for half in (whole, whole.alternate) if half is not None and half.name in doors]
    colors = tuple(color for color in "WUBRG" if any(color in half.colors for half in halves))
    return dataclasses.replace(whole, oracle_text="\n".join(half.oracle_text for half in halves), colors=colors, alternate=None)


_CONTROL_AURA = "You control enchanted creature."


@lru_cache(maxsize=None)
def aura_controls(card: Card) -> bool:
    """Control Magic: an Aura that gives its controller control of the enchanted creature."""
    return "Aura" in card.type_line and _CONTROL_AURA in rules_lines(card)


def is_control_aura_line(line: str) -> bool:
    return line == _CONTROL_AURA


_CDA = re.compile(r"(?:CARDNAME's|This creature's|This token's) (power and toughness are each|power is) equal to (.+)\.")


@lru_cache(maxsize=None)
def power_toughness_amount(card: Card) -> "tuple[Amount, bool] | None":
    """A characteristic-defining ability (CR 604.3): Overbeing of Myth's "power and toughness are each equal to ...", or Suki,
    Kyoshi Warrior's "power is equal to ..." (its toughness stays as printed). The amount, and whether it sets the toughness too."""
    for line in rules_lines(card):
        if (m := _CDA.fullmatch(line)) and (amount := _amount(m[2])):
            return amount, m[1] != "power is"
    return None


def is_cda_line(line: str) -> bool:
    return (m := _CDA.fullmatch(line)) is not None and _amount(m[2]) is not None


_HAND_BY_COUNTERS = re.compile(r"Your maximum hand size is equal to the number of (\w+) counters on (?:CARDNAME|this \w+)\.")


@lru_cache(maxsize=None)
def hand_size_counter(card: Card) -> str | None:
    """Midnight Oil: "Your maximum hand size is equal to the number of hour counters on this enchantment." """
    return next((m[1] for line in rules_lines(card) if (m := _HAND_BY_COUNTERS.fullmatch(line))), None)


def is_hand_by_counters_line(line: str) -> bool:
    return _HAND_BY_COUNTERS.fullmatch(line) is not None


_NO_MAX_HAND = "You have no maximum hand size."


_NO_MAX_HAND_ALL = "Players have no maximum hand size."


@lru_cache(maxsize=None)
def players_have_no_max_hand(card: Card) -> bool:
    """Price of Knowledge: no player has a maximum hand size."""
    return any(line == _NO_MAX_HAND_ALL for line in rules_lines(card))


@lru_cache(maxsize=None)
def no_max_hand_size(card: Card) -> bool:
    """Reliquary Tower, Thought Vessel: their controller discards nothing down to seven at the end of turn."""
    return any(line == _NO_MAX_HAND for line in rules_lines(card))


def is_no_max_hand_line(line: str) -> bool:
    return line in (_NO_MAX_HAND, _NO_MAX_HAND_ALL)


# Opposition Agent (CR 701.19, 722: controlling another player; Game._searcher and Game._found).
_CONTROLS_SEARCHES = "You control your opponents while they're searching their libraries."
_EXILES_FOUND = ("While an opponent is searching their library, they exile each card they find. You may play those cards for as long as "
                 "they remain exiled, and you may spend mana as though it were mana of any color to cast them.")


@lru_cache(maxsize=None)
def opposes_searches(card: Card) -> bool:
    """Opposition Agent: an opponent's library searches are made by this card's controller, and what they find is exiled for them."""
    return _EXILES_FOUND in rules_lines(card)


def is_search_opposition_line(line: str) -> bool:
    return line in (_CONTROLS_SEARCHES, _EXILES_FOUND)


_INSTANT_LOYALTY = "You may activate loyalty abilities of CARDNAME on any player's turn any time you could cast an instant."  # Teferi


@lru_cache(maxsize=None)
def instant_loyalty(card: Card) -> bool:
    """Teferi, Master of Time: its loyalty abilities can be activated at instant speed, on any player's turn (CR 606.3 is lifted)."""
    return _INSTANT_LOYALTY in rules_lines(card)


def is_instant_loyalty_line(line: str) -> bool:
    return line == _INSTANT_LOYALTY


_EXTRA_VOTE = "While voting, you may vote an additional time."


@lru_cache(maxsize=None)
def extra_votes(card: Card) -> int:
    """Tivit, Seller of Secrets: how many additional times its controller may vote (the votes can differ)."""
    return int(any(line == _EXTRA_VOTE for line in rules_lines(card)))


def is_extra_vote_line(line: str) -> bool:
    return line == _EXTRA_VOTE


_ENTERS_PREPARED = re.compile(rf"{_SELF} enters prepared\.", re.I)


@lru_cache(maxsize=None)
def enters_prepared(card: Card) -> bool:
    """Whether a prepare creature "enters prepared"."""
    return card.prepare is not None and any(_ENTERS_PREPARED.fullmatch(line) for line in rules_lines(card))


def is_enters_prepared_line(line: str) -> bool:
    return _ENTERS_PREPARED.fullmatch(line) is not None


_ENTERS_TAPPED = [
    (re.compile(rf"{_SELF} enters tapped\.", re.I), lambda m: EntersTapped("always")),
    (re.compile(rf"{_SELF} enters tapped unless you control an? ({_LAND_TYPE}) or an? ({_LAND_TYPE})\.", re.I),
     lambda m: EntersTapped("unless_land_types", types=(m[1].capitalize(), m[2].capitalize()))),
    (re.compile(rf"{_SELF} enters tapped unless you control {_N_FIXED} or (fewer|more) other lands\.", re.I),
     lambda m: EntersTapped("unless_lands_at_most" if m[2].lower() == "fewer" else "unless_lands_at_least",
                            count=_number(m[1]))),
    (re.compile(rf"{_SELF} enters tapped unless you have {_N_FIXED} or more opponents\.", re.I),
     lambda m: EntersTapped("unless_opponents", count=_number(m[1]))),
    (re.compile(rf"{_SELF} enters tapped unless you control {_N_FIXED} or more basic lands\.", re.I),
     lambda m: EntersTapped("unless_basic_lands", count=_number(m[1]))),
    (re.compile(rf"{_SELF} enters tapped unless you control {_N_FIXED} or more other ({_LAND_TYPE})s?\.", re.I),
     lambda m: EntersTapped("unless_land_type_count", types=(m[2].capitalize(),), count=_number(m[1]))),
    (re.compile(rf"{_SELF} enters tapped unless your opponents control {_N_FIXED} or more lands\.", re.I),
     lambda m: EntersTapped("unless_opponent_lands", count=_number(m[1]))),
    (re.compile(rf"As {_SELF} enters, you may reveal an? ({_LAND_TYPE}) or ({_LAND_TYPE}) card from your hand\. "
                rf"If you don't, {_SELF} enters tapped\.", re.I),
     lambda m: EntersTapped("reveal", types=(m[1].capitalize(), m[2].capitalize()))),
    (re.compile(rf"As {_SELF} enters, you may pay {_N_FIXED} life\. If you don't, it enters tapped\.", re.I),
     lambda m: EntersTapped("shock", life=_number(m[1]))),
    (re.compile(rf"As this land enters, choose a basic land type\. Then you may pay {_N_FIXED} life\. If you don't, it enters tapped\.", re.I),
     lambda m: EntersTapped("shock", life=_number(m[1]))),  # Multiversal Passage: the choice is chooses_basic_land_type's
    (re.compile(rf"{_SELF} enters tapped unless you control an? ({_LAND_TYPE})\.", re.I),
     lambda m: EntersTapped("unless_control", types=(m[1].capitalize(),))),
    (re.compile(rf"{_SELF} enters tapped unless you control a planeswalker\.", re.I),
     lambda m: EntersTapped("unless_control", types=("Planeswalker",))),
    (re.compile(rf"{_SELF} enters tapped unless you control a basic land\.", re.I),
     lambda m: EntersTapped("unless_control", types=("Basic+Land",))),
    (re.compile(rf"{_SELF} enters tapped unless you control a legendary creature\.", re.I),
     lambda m: EntersTapped("unless_control", types=("Legendary+Creature",))),
    (re.compile(rf"{_SELF} enters tapped unless you control a Mount or Vehicle\.", re.I),
     lambda m: EntersTapped("unless_control", types=("Mount", "Vehicle"))),
    (re.compile(rf"{_SELF} enters tapped unless a player has {_N_FIXED} or less life\.", re.I),
     lambda m: EntersTapped("unless_a_player_life", count=_number(m[1]))),
    (re.compile(rf"If you control {_N_FIXED} or more other lands, {_SELF} enters tapped\.", re.I),
     lambda m: EntersTapped("if_lands_at_least", count=_number(m[1]))),
    (re.compile(rf"If you were the starting player, {_SELF} enters tapped\.", re.I),
     lambda m: EntersTapped("if_starting_player")),
    (re.compile(rf"{_SELF} enters tapped if you were the starting player\.", re.I),
     lambda m: EntersTapped("if_starting_player")),
    (re.compile(rf"As {_SELF} enters, you may reveal an? ([A-Z][a-z]+) card from your hand\. "
                rf"If you don't, {_SELF} enters tapped\.", re.I),
     lambda m: EntersTapped("reveal", types=(m[1].capitalize(),))),
    (re.compile(rf"{_SELF} enters tapped with {_N_FIXED} {_COUNTER} on it\.", re.I), lambda m: EntersTapped("always")),
    (re.compile(rf"{_SELF} enters tapped\. As (?:it|{_SELF}) enters, choose a color(?: other than (?:white|blue|black|red|green))?\.", re.I),
     lambda m: EntersTapped("always")),
    # Last, after the wordings with a kind of their own: any condition the intervening-if grammar reads (#569). Starting Town, The Lonely
    # Mountain, Eddymurk Crab; a condition it does not read leaves the line unsupported.
    (re.compile(rf"{_SELF} enters tapped unless (.+)\.", re.I),
     lambda m: EntersTapped("unless_condition", condition=c) if (c := _condition(m[1])) is not None else None),
    (re.compile(rf"{_SELF} enters tapped if (.+)\.", re.I),
     lambda m: EntersTapped("if_condition", condition=c) if (c := _condition(m[1])) is not None else None),
    (re.compile(rf"If (.+), {_SELF} enters tapped\.", re.I),
     lambda m: EntersTapped("if_condition", condition=c) if (c := _condition(m[1])) is not None else None),
]


_CHOOSE_COLOR = re.compile(rf"(?:{_SELF} enters tapped\. )?As (?:it|{_SELF}) enters, choose a color(?: other than (white|blue|black|red|green))?\.", re.I)


_YOUR_TURN_CREATURE = re.compile(rf"During your turn, as long as {_SELF} has one or more loyalty counters on (?:him|her|it), (?:he|she|it)'s a "
                                 r"(\d+)/(\d+) ([A-Z][a-z]+) creature and has ([a-z]+)\.")  # Kaito, Bane of Nightmares


@lru_cache(maxsize=None)
def your_turn_creature(card: Card) -> tuple[int, int, str, str] | None:
    """Kaito, Bane of Nightmares: "During your turn, as long as Kaito has one or more loyalty counters on him, he's a 3/4 Ninja
    creature and has hexproof." gives (3, 4, "Ninja", "hexproof")."""
    return next(((int(m[1]), int(m[2]), m[3], m[4]) for line in rules_lines(card) if (m := _YOUR_TURN_CREATURE.fullmatch(line))), None)


def is_your_turn_creature_line(line: str) -> bool:
    return _YOUR_TURN_CREATURE.fullmatch(line) is not None


_EQUIP_TARGET_DISCOUNT = re.compile(rf"Equip abilities you activate that target {_SELF} cost \{{(\d+)\}} less to activate\.", re.I)  # Dwarven Mauler


_FREE_FIRST_EQUIP = ("As long as you have an enduring story, you may pay {0} rather than pay the equip cost of the first equip ability you "
                     "activate each turn.")  # Kili the Resourceful


@lru_cache(maxsize=None)
def equip_target_discount(card: Card) -> int:
    """Dwarven Mauler: how much less the equip abilities that target it cost."""
    return sum(int(m[1]) for line in rules_lines(card) if (m := _EQUIP_TARGET_DISCOUNT.fullmatch(line)))


@lru_cache(maxsize=None)
def free_first_equip(card: Card) -> bool:
    """Kili the Resourceful: with an enduring story, the first equip ability its controller activates each turn costs {0}."""
    return _FREE_FIRST_EQUIP in rules_lines(card)


@lru_cache(maxsize=None)
def storied(card: Card) -> bool:
    """Storied: "If you control three or more artifacts, legendaries, and/or Sagas, you have an enduring story for the rest of the game."
    (its reminder text)."""
    return "Storied" in rules_lines(card)


_FREE_EQUIP_WHILE = re.compile(r"(?:Metalcraft \u2014 )?Equipment you control have equip \{0\} as long as (.+)\.")  # Puresteel Paladin


@lru_cache(maxsize=None)
def free_equip_while(card: Card) -> Condition | None:
    """Puresteel Paladin: "Equipment you control have equip {0} as long as you control three or more artifacts." Each Equipment then has
    a second equip ability that costs {0} (CR 702.6), so while the condition holds no equip ability need cost anything."""
    return next((c for line in rules_lines(card) if (m := _FREE_EQUIP_WHILE.fullmatch(line)) and (c := _condition(m[1]))), None)


def is_equip_rules_line(line: str) -> bool:
    return _EQUIP_TARGET_DISCOUNT.fullmatch(line) is not None or line in (_FREE_FIRST_EQUIP, "Storied") \
        or ((m := _FREE_EQUIP_WHILE.fullmatch(line)) is not None and _condition(m[1]) is not None)


_CHOOSE_NAME = re.compile(rf"As {_SELF} enters, choose a card name\.", re.I)  # Pithing Needle, Disruptor Flute
_CHOOSE_SIEGE = re.compile(rf"As {_SELF} enters, choose Khans or Dragons\.", re.I)  # Fate Reforged's Sieges


@lru_cache(maxsize=None)
def chooses_siege_mode(card: Card) -> bool:
    """Outpost Siege: "As this enchantment enters, choose Khans or Dragons." (the permanent keeps only the chosen ability)."""
    return any(_CHOOSE_SIEGE.fullmatch(line) for line in rules_lines(card))


def is_choose_siege_line(line: str) -> bool:
    return _CHOOSE_SIEGE.fullmatch(line) is not None


@lru_cache(maxsize=None)
def chooses_card_name(card: Card) -> bool:
    """Pithing Needle: "As this artifact enters, choose a card name." (the name is kept on the permanent)."""
    return any(_CHOOSE_NAME.fullmatch(line) for line in rules_lines(card))


def is_choose_name_line(line: str) -> bool:
    return _CHOOSE_NAME.fullmatch(line) is not None


@lru_cache(maxsize=None)
def chooses_color(card: Card) -> bool:
    """Room of Refuge and the like: "As it enters, choose a color." (the choice is kept on the permanent)."""
    return any(_CHOOSE_COLOR.fullmatch(line) for line in rules_lines(card))


@lru_cache(maxsize=None)
def color_choice_excludes(card: Card) -> str | None:
    """A Thriving land or Gate: "choose a color other than red" leaves out R."""
    return next((_COLOR_LETTER[m[1].lower()] for line in rules_lines(card) if (m := _CHOOSE_COLOR.fullmatch(line)) and m[1]), None)


def is_choose_color_line(line: str) -> bool:
    return _CHOOSE_COLOR.fullmatch(line) is not None


@lru_cache(maxsize=None)
def _enters_tapped_rule_of_line(line: str) -> EntersTapped | None:
    """The rule a line states, if the engine reads it: the first pattern that matches decides, and the generic condition rows at the end
    return None for a condition the grammar does not know."""
    for pattern, build in _ENTERS_TAPPED:
        if m := pattern.fullmatch(line):
            return build(m)
    return None


@lru_cache(maxsize=None)
def enters_tapped_rule(card: Card) -> EntersTapped | None:
    return next((rule for line in rules_lines(card) if (rule := _enters_tapped_rule_of_line(line)) is not None), None)


def is_enters_tapped_line(line: str) -> bool:
    return _enters_tapped_rule_of_line(line) is not None
