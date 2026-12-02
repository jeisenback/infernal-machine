"""What it costs to cast or play: alternative and additional costs, kicker and its kin, cost reductions, cycling, suspend."""

from __future__ import annotations

from functools import lru_cache

import dataclasses
import re
from dataclasses import dataclass

from ..cards import Card

from .common import (
    _CANT_COUNTER,
    _COLOR_LETTER,
    _COLOR_NAMES,
    _MANA_SYMBOLS,
    _N,
    _N_FIXED,
    _number,
    _split_sentences,
    rules_lines,
)
from .outcomes import Condition, Draw, SearchForLands, _condition, _parse


_SUSPEND = re.compile(r"Suspend (\d+)—((?:\{[^}]+\})+)")


@lru_cache(maxsize=None)
def suspend_of(card: Card) -> tuple[int, str] | None:
    """Suspend N—{cost}: (the time counters, the cost to exile it from your hand with them)."""
    return next(((int(m[1]), m[2]) for line in rules_lines(card) if (m := _SUSPEND.fullmatch(line))), None)


_STRIVE = re.compile(r"Strive \u2014 This spell costs ((?:\{[^}]+\})+) more to cast for each target beyond the first\.")


@lru_cache(maxsize=None)
def strive_cost(card: Card) -> str | None:
    """Twinflame's "Strive": the mana added for each target beyond the first, or None."""
    return next((m[1] for line in rules_lines(card) if (m := _STRIVE.fullmatch(line))), None)


_CYCLING = re.compile(r"(Cycling|Basic landcycling|(?:Plains|Island|Swamp|Mountain|Forest)cycling)"
                      r"(?: ((?:\{\d+\}|\{[WUBRGC]\})+)|\u2014Pay (\d+) life\.?)")


_CYCLING_LAND_TYPES = {"plainscycling": "Plains", "islandcycling": "Island", "swampcycling": "Swamp",
                       "mountaincycling": "Mountain", "forestcycling": "Forest"}


@lru_cache(maxsize=None)
def cycling(card: Card) -> tuple[str, str, tuple, int] | None:
    """A card's cycling: (its name, like "Forestcycling", the mana cost, what the ability does when it resolves,
    the life it costs instead of mana). Plain cycling draws a card; basic landcycling and Forestcycling-style abilities fetch a land to your hand."""
    for line in rules_lines(card):
        if m := _CYCLING.fullmatch(line):
            word = m[1]
            if word == "Cycling":
                effects: tuple = (Draw(1),)
            elif word == "Basic landcycling":
                effects = (SearchForLands(1, (), 0, False, True),)
            else:
                effects = (SearchForLands(1, (_CYCLING_LAND_TYPES[word.lower()],), 0, False, True),)
            return word, m[2] or "", effects, int(m[3] or 0)
    return None


def is_cycling_line(line: str) -> bool:
    return _CYCLING.fullmatch(line) is not None


@dataclass(frozen=True)
class AlternativeCost:
    """A way to cast a spell instead of paying its mana cost (CR 118.9)."""
    text: str  # how it's offered to the caster
    commander: bool = False  # "If you control a commander, ..."
    not_your_turn: bool = False  # "If it's not your turn, ..."
    life: int = 0
    exile_color: str | None = None  # exile a card of this color (a letter) from your hand
    mana_cost: str = ""  # an alternative cost that is mana ("Evoke {2}{U}", "Overload {6}{U}"), paid instead of the mana cost
    evoke: bool = False  # the creature is sacrificed when it enters
    overload: bool = False  # every "target" in the spell becomes "each"
    bestow: bool = False  # cast as an Aura spell with enchant creature
    dash: bool = False  # the creature has haste and returns to its owner's hand at the next end step (Ragavan)
    blitz: bool = False  # CR 702.152: haste, "When this creature dies, draw a card.", sacrificed at the next end step
    warp: bool = False  # exiled at the next end step, and castable from exile on a later turn
    requires: str = ""  # Snuff Out: "If you control a Swamp, ...": a kind of permanent its caster must control
    opponent_requires: str = ""  # Submerge: "If an opponent controls a Forest ...": a kind of permanent an opponent must control
    returns: str = ""  # Daze: return a permanent of this kind ("Island") you control to its owner's hand ...
    return_count: int = 0  # ... this many of them (Gush: two)
    sacrificed: bool = False  # Fireblast: those permanents are sacrificed instead of returned
    no_lands_in_hand: bool = False  # Land Grant: "If you have no land cards in hand, you may reveal your hand ..." (free)
    opponent_spells: int = 0  # Mindbreak Trap: "If an opponent cast three or more spells this turn, you may pay {0} ..." (free)
    spectacle: bool = False  # Spectacle {cost} (CR 702.137): only once an opponent lost life this turn
    impending: int = 0  # Impending N: it enters with N time counters and isn't a creature until the last is removed
    once_a_turn: bool = False  # One with the Multiverse: free, once during each of its caster's turns
    sneak: bool = False  # Sneak (CR 702.190a): an unblocked attacker you control is returned to its owner's hand as it is paid
    awaken: int = 0  # Awaken N—{cost} (CR 702.113): cast for that cost, it also awakens a land you control with N +1/+1 counters
    prototype: tuple[str, str] | None = None  # Prototype {cost} — P/T (CR 702.160, 718): cast with that cost, those colors, and that power and toughness


FREE_WAY = "Without paying its mana cost"  # the cost option Omniscience and One with the Multiverse add (casting.py)


@dataclass(frozen=True)
class AdditionalCost:
    """"As an additional cost to cast this spell, ..." (CR 601.2b)."""
    sacrifice: str | None = None  # the kind of permanent: "creature", "artifact or creature", ...
    discard: bool = False
    life: int = 0
    life_x: bool = False  # "pay X life" (Toxic Deluge): X is chosen as the spell is cast
    sacrifice_x: bool = False  # "sacrifice X creatures" (Immoral Bargain): `sacrifice` is the kind, X of them
    mana: str = ""  # "pay {2}": mana added to the cost (only as one of `options`)
    blight: int = 0  # "blight 1": put that many -1/-1 counters on a creature you control
    options: tuple["AdditionalCost", ...] = ()  # "sacrifice an artifact or discard a card": pay one of these


NOTHING_MORE = AdditionalCost()  # the choice not to pay an optional additional cost ("you may blight 1")


_KICKER = re.compile(rf"(?:Multik|K)icker ({_MANA_SYMBOLS})(?: and/or ({_MANA_SYMBOLS}))?")


_OFFSPRING = re.compile(rf"Offspring ({_MANA_SYMBOLS})")
_SQUAD = re.compile(rf"Squad ({_MANA_SYMBOLS})")  # CR 702.157a: paid any number of times as it is cast, like multikicker


_KICKER_OTHER = re.compile(rf"Kicker\u2014(?:Sacrifice an? (creature|artifact|land|artifact or creature|permanent|artifact, enchantment, or token)"
                           rf"|(Discard a card)|Pay (?!X ){_N_FIXED} life)\.")


_BUYBACK = re.compile(rf"Buyback ({_MANA_SYMBOLS})")


_BUYBACK_OTHER = re.compile(rf"Buyback\u2014(?:Sacrifice an? (land)|Pay {_N_FIXED} life)\.")


_FREE_WITH_COMMANDER = re.compile(r"If you control a commander, you may cast this spell without paying its mana cost\.")


# Submerge and the Legates: "If an opponent controls a Forest and you control an Island, you may cast this spell without paying its mana cost."
_FREE_IF_LANDS = re.compile(r"If an opponent controls an? ((?-i:[A-Z][a-z]+)) and you control an? ((?-i:[A-Z][a-z]+)), you may cast this "
                            r"spell without paying its mana cost\.")


_PITCH = re.compile(rf"(If it's not your turn, )?(?i:you) may (?:pay {_N_FIXED} life and )?exile an? ({_COLOR_NAMES}) card "
                    r"from your hand rather than pay this spell's mana cost\.")


_LIFE_INSTEAD = re.compile(rf"If you control an? ((?-i:[A-Z][a-z]+)), you may pay {_N_FIXED} life rather than pay this spell's mana cost\.")  # Snuff Out


_RETURN_INSTEAD = re.compile(rf"You may return {_N_FIXED} ((?-i:[A-Z][a-z]+?))s? you control to (?:its|their) owner's hand rather than pay this "
                             r"spell's mana cost\.")  # Daze, Gush


_SACRIFICE_INSTEAD = re.compile(rf"You may sacrifice {_N_FIXED} ((?-i:[A-Z][a-z]+?))s? rather than pay this spell's mana cost\.")  # Fireblast


_REVEAL_HAND_INSTEAD = re.compile(r"If you have no land cards in hand, you may reveal your hand rather than pay this spell's mana cost\.")  # Land Grant


_TRAP_INSTEAD = re.compile(rf"If an opponent cast {_N_FIXED} or more spells this turn, you may pay \{{0\}} rather than pay this spell's mana "
                           r"cost\.")  # Mindbreak Trap


_ADDITIONAL = re.compile(rf"As an additional cost to cast this spell, (?:sacrifice an? (creature|artifact|land|artifact or "
                         rf"creature|permanent|green creature|(?-i:[A-Z][a-z]+))|(discard a card)|pay {_N} life|sacrifice (X) (creatures|artifacts|lands|permanents))\.")


_ADDITIONAL_PART = (r"(?:sacrifice an? (artifact or creature|creature or planeswalker|creature or enchantment|creature or land|creature|artifact|land"
                    rf"|permanent|green creature)|(discard a card)|pay {_N_FIXED} life|pay ((?:\{{[^}}]+\}})+))")


_ADDITIONAL_EITHER = re.compile(rf"As an additional cost to cast this spell, ({_ADDITIONAL_PART}(?:(?:, or |, | or ){_ADDITIONAL_PART})+)\.")


_ADDITIONAL_BLIGHT = re.compile(r"As an additional cost to cast this spell, (you may )?blight (\d+)\.")  # Requiting Hex


_X_LIMIT = re.compile(r"X can't be greater than the number of players in the game\.")  # Open the Way


_ENTWINE = re.compile(r"Entwine ((?:\{[^}]+\})+)")


_ESCALATE = re.compile(r"Escalate ((?:\{[^}]+\})+)")  # "Escalate\u2014Discard a card." (a cost that isn't mana) isn't supported


_FLASHBACK = re.compile(r"Flashback ((?:\{[^}]+\})+)")


@dataclass(frozen=True)
class MorphCost:
    """What turning a face-down creature face up costs: mana, or (Morph\u2014Sacrifice another creature.) something else."""
    mana: str = ""
    sacrifice: str = ""  # a kind of permanent ("creature", "Mountain"); `another`: not the creature itself
    count: int = 1  # how many of them to sacrifice or return
    discard: str = ""  # "card" or a card type ("Zombie")
    reveal: str = ""  # a color letter: a card of that color in your hand
    bounce: str = ""  # a kind of permanent you control to return to its owner's hand
    life: int = 0


_GIFT = re.compile(r"Gift an? (card|Treasure|Food|tapped Fish|Octopus|extra turn)")


@lru_cache(maxsize=None)
def gift_of(card: Card) -> str | None:
    """What the card's Gift gives an opponent if it is promised: "card", "Treasure", "Food", "tapped Fish", "Octopus" or "extra turn"."""
    return next((m[1] for line in rules_lines(card) if (m := _GIFT.fullmatch(line))), None)


_DISTURB = re.compile(r"Disturb ((?:\{[^}]+\})+)")


@lru_cache(maxsize=None)
def disturb_of(card: Card) -> str | None:
    """The mana cost to cast the back face of a transforming card from the graveyard ("Disturb {1}{U}")."""
    return next((m[1] for line in rules_lines(card) if (m := _DISTURB.fullmatch(line))), None)


_FORETELL = re.compile(r"Foretell ((?:\{[^}]+\})+)")


@lru_cache(maxsize=None)
def foretell_of(card: Card) -> str | None:
    """The mana cost to cast the card from exile once it has been foretold ("Foretell {1}{U}")."""
    return next((m[1] for line in rules_lines(card) if (m := _FORETELL.fullmatch(line))), None)


_PLOT = re.compile(r"Plot ((?:\{[^}]+\})+)")


@lru_cache(maxsize=None)
def plot_of(card: Card) -> str | None:
    """The mana cost to plot the card ("Plot {2}{B}"): pay it at sorcery speed and exile the card, then cast it free on a later turn."""
    return next((m[1] for line in rules_lines(card) if (m := _PLOT.fullmatch(line))), None)


_NINJUTSU = re.compile(r"(Commander ninjutsu|Ninjutsu) ((?:\{[^}]+\})+)")
_SNEAK = re.compile(r"Sneak ((?:\{[^}]+\})+)")  # CR 702.190


@lru_cache(maxsize=None)
def sneak_of(card: Card) -> str | None:
    """The cost of the card's Sneak: cast for it during its controller's declare blockers step, returning an unblocked creature."""
    for line in rules_lines(card):
        if m := _SNEAK.fullmatch(line):
            return m[1]
    return None


@lru_cache(maxsize=None)
def ninjutsu_of(card: Card) -> tuple[str, bool] | None:
    """The mana cost of the card's Ninjutsu, and whether it is "Commander ninjutsu" (usable from the command zone too)."""
    for line in rules_lines(card):
        if m := _NINJUTSU.fullmatch(line):
            return m[2], m[1] == "Commander ninjutsu"
    return None


_MORPH = re.compile(r"(Morph|Megamorph|Disguise) ((?:\{[^}]+\})+)")
_MORPH_OTHER = re.compile(rf"(Morph|Megamorph|Disguise)\u2014(.+?)\.?")
_MORPH_NOUN = r"((?-i:[A-Z][a-z]+?))s?"  # "Mountains", "Bird"
_MORPH_COSTS = [
    (re.compile(r"Sacrifice another creature"), lambda m: MorphCost(sacrifice="another creature")),
    (re.compile(rf"Sacrifice {_N_FIXED} {_MORPH_NOUN}"), lambda m: MorphCost(sacrifice=m[2], count=_number(m[1]))),
    (re.compile(rf"Reveal an? ({_COLOR_NAMES}) card in your hand"), lambda m: MorphCost(reveal=_COLOR_LETTER[m[1].lower()])),
    (re.compile(rf"Return {_N_FIXED} {_MORPH_NOUN} you control to (?:its|their) owner's hand"),
     lambda m: MorphCost(bounce=m[2], count=_number(m[1]))),
    (re.compile(r"Discard a card"), lambda m: MorphCost(discard="card")),
    (re.compile(r"Discard an? ((?-i:[A-Z][a-z]+)) card"), lambda m: MorphCost(discard=m[1])),
    (re.compile(rf"Pay {_N_FIXED} life"), lambda m: MorphCost(life=_number(m[1]))),
]


def _morph_line(line: str) -> tuple[str, MorphCost] | None:
    if m := _MORPH.fullmatch(line):
        return m[1], MorphCost(m[2])
    if m := _MORPH_OTHER.fullmatch(line):
        for pattern, build in _MORPH_COSTS:
            if found := pattern.fullmatch(m[2]):
                return m[1], build(found)
    return None


@lru_cache(maxsize=None)
def morph_of(card: Card) -> tuple[str, MorphCost] | None:
    """(Morph, Megamorph or Disguise; what it costs to turn it face up) of a card that can be cast face down for {3}."""
    for line in rules_lines(card):
        if found := _morph_line(line):
            return found
    return None


_COLLECT_EVIDENCE = re.compile(r"As an additional cost to cast this spell, you may collect evidence (\d+)\.")  # Deadly Cover-Up


@lru_cache(maxsize=None)
def collect_evidence_of(card: Card) -> int:
    """Deadly Cover-Up: N of "you may collect evidence N" (exile cards with total mana value N or more from your graveyard); 0: none."""
    return next((int(m[1]) for line in rules_lines(card) if (m := _COLLECT_EVIDENCE.fullmatch(line))), 0)


_ASSIST = re.compile(r"Assist")  # CR 702.132a: another player may pay any amount of the generic mana (casting.py)
_TEAMWORK = re.compile(r"Teamwork (\d+)")  # an optional additional cost: tap creatures you control with total power N or more


@lru_cache(maxsize=None)
def has_assist(card: Card) -> bool:
    """Assist: "Another player can pay up to {N} of this spell's cost." (CR 702.132a)"""
    return any(_ASSIST.fullmatch(line) for line in rules_lines(card))


def teamwork_of(card: Card) -> int:
    """We Say Thee Nay!: the total power its "Teamwork N" asks for (0: none)."""
    return next((int(m[1]) for line in rules_lines(card) if (m := _TEAMWORK.fullmatch(line))), 0)


_MAYHEM = re.compile(r"Mayhem ((?:\{[^}]+\})+)")  # cast from the graveyard, only the turn it was discarded
_HARMONIZE = re.compile(r"Harmonize ((?:\{[^}]+\})+)")  # cast from the graveyard, then exiled; a tapped creature's power pays for some
_AFTERMATH = re.compile(r"Aftermath")  # the second half of a split card: cast only from the graveyard, then exiled


_FLASHBACK_LIFE = re.compile(r"Flashback\u2014((?:\{[^}]+\})+), Pay (\d+) life\.")  # Deep Analysis
_FLASHBACK_DISCARD = re.compile(r"Flashback\u2014((?:\{[^}]+\})+), Discard a card\.")  # Twinned Vision
_FLASHBACK_SACRIFICE = re.compile(rf"Flashback\u2014Sacrifice {_N_FIXED} ([A-Za-z]+?)s?\.")  # Lava Dart, Cabal Therapy, Dread Return


_FROM_GRAVEYARD_SELF = re.compile(r"You may cast this card from your graveyard(?: as long as you control an? ([A-Za-z]+))?\.")  # Gravecrawler


_FROM_GRAVEYARD_BY_PAYING = re.compile(r"You may cast this card from your graveyard by paying ((?:\{[^}]+\})+) rather than paying "
                                       r"its mana cost\.")  # Raffine's Guidance


_RETRACE = re.compile(r"Retrace")
_JUMP_START = re.compile(r"Jump-start")  # CR 702.133a: cast from the graveyard for its mana cost and a discarded card, then exiled


_BESTOW = re.compile(r"Bestow ((?:\{[^}]+\})+)")


_ENCORE = re.compile(r"Encore ((?:\{[^}]+\})+)")


_ETERNALIZE = re.compile(r"Eternalize(?: ((?:\{[^}]+\})+)|\u2014((?:\{[^}]+\})+), Discard a card\.)")


_UNEARTH = re.compile(r"Unearth ((?:\{[^}]+\})+)")
_EMBALM = re.compile(r"Embalm ((?:\{[^}]+\})+)")


_MADNESS = re.compile(r"Madness ((?:\{[^}]+\})+)")
_MIRACLE = re.compile(r"Miracle ((?:\{[^}]+\})+)")  # CR 702.94


def bestow_aura(card: Card) -> Card:
    """The card as it is while a bestow spell or an Aura permanent: an Aura with enchant creature, not a creature."""
    return dataclasses.replace(card, type_line="Enchantment " + chr(0x2014) + " Aura", oracle_text=card.oracle_text + chr(10) + "Enchant creature")


@lru_cache(maxsize=None)
def madness_cost(card: Card) -> str | None:
    """Madness {cost}: when the card is discarded it goes to exile, and its owner may cast it for this cost."""
    return next((m[1] for line in rules_lines(card) if (m := _MADNESS.fullmatch(line))), None)


@lru_cache(maxsize=None)
def miracle_cost(card: Card) -> str | None:
    """Miracle {cost} (CR 702.94): when it is the first card its owner draws in a turn, they may reveal it and cast it for this cost."""
    return next((m[1] for line in rules_lines(card) if (m := _MIRACLE.fullmatch(line))), None)


@lru_cache(maxsize=None)
def unearth_cost(card: Card) -> str | None:
    """Unearth {cost}: from the graveyard to the battlefield with haste, exiled at the next end step (a mana cost only)."""
    return next((m[1] for line in rules_lines(card) if (m := _UNEARTH.fullmatch(line))), None)


@lru_cache(maxsize=None)
def eternalize_cost(card: Card) -> str | None:
    """Eternalize {cost}: from the graveyard, as a sorcery, exile it to make a 4/4 black Zombie token copy with no mana cost. The mana
    part of "Eternalize\u2014{2}{W}{W}, Discard a card." is the same (see `eternalize_discards`)."""
    return next((m[1] or m[2] for line in rules_lines(card) if (m := _ETERNALIZE.fullmatch(line))), None)


@lru_cache(maxsize=None)
def eternalize_discards(card: Card) -> bool:
    """Whether paying the eternalize cost also discards a card ("Eternalize\u2014{3}{U}{U}, Discard a card.")."""
    return any(m[2] for line in rules_lines(card) if (m := _ETERNALIZE.fullmatch(line)))


@lru_cache(maxsize=None)
def embalm_cost(card: Card) -> str | None:
    """Embalm {cost}: from the graveyard, as a sorcery, exile it to make a token copy that is a white Zombie with no mana cost (CR 702.128a)."""
    return next((m[1] for line in rules_lines(card) if (m := _EMBALM.fullmatch(line))), None)


def encore_cost(card: Card) -> str | None:
    """Encore {cost}: from the graveyard, for each opponent a token copy attacks that opponent this turn."""
    return next((m[1] for line in rules_lines(card) if (m := _ENCORE.fullmatch(line))), None)


_ESCAPE = re.compile(r"Escape\u2014((?:\{[^}]+\})+), Exile (a|one|two|three|four|five|six) other cards? from your graveyard\.")


_TWO_COLOR_REDUCTION = re.compile(rf"(?:Each spell you cast that's ({_COLOR_NAMES}) or ({_COLOR_NAMES}) costs|({_COLOR_NAMES}) spells and "
                                  rf"({_COLOR_NAMES}) spells you cast cost) \{{(\d+)\}} less to cast\.", re.I)  # Thornscape Familiar: the second


_REDUCTION = re.compile(rf"(?:((?:(?:{_COLOR_NAMES}) )?creature|{_COLOR_NAMES}|artifact and enchantment|artifact|enchantment|noncreature|instant and sorcery|Aura and Equipment|Aura"
                        r"|(?-i:[A-Z][a-z]+)) )?spells "
                        r"(?:with flying )?you cast( that target a creature)? cost \{(\d+)\} less to cast\.", re.I)  # Starnheim Courser; Warden of Evos Isle


@lru_cache(maxsize=None)
def kicker_costs(card: Card) -> tuple[str, ...]:
    """The mana kicker costs: one for "Kicker {1}{U}" or "Multikicker {1}{G}", two for "Kicker {R} and/or {W}",
    none if there's no kicker or it isn't mana. Offspring is paid like a kicker: "You may pay an additional {2} as you cast
    this spell" (CR 702.175a), and its trigger asks whether the spell was kicked."""
    for line in rules_lines(card):
        if m := _KICKER.fullmatch(line) or _OFFSPRING.fullmatch(line) or _SQUAD.fullmatch(line):
            return tuple(cost for cost in m.groups() if cost)
    return ()


@lru_cache(maxsize=None)
def kicker_other_cost(card: Card) -> AdditionalCost | None:
    """A kicker cost that isn't mana: "Kicker—Sacrifice a land.", "Kicker—Discard a card.", "Kicker—Pay 3 life." """
    for line in rules_lines(card):
        if m := _KICKER_OTHER.fullmatch(line):
            return AdditionalCost(sacrifice=m[1], discard=bool(m[2]), life=_number(m[3]) if m[3] else 0)
    return None


_SPLICE = re.compile(r"Splice onto Arcane ((?:\{[^}]+\})+)")  # Desperate Ritual (CR 702.47)


@lru_cache(maxsize=None)
def splice_cost(card: Card) -> str | None:
    """The mana cost from "Splice onto Arcane {1}{R}": as you cast an Arcane spell, you may reveal this card from your hand and pay it
    to add this card's effects to that spell (the card stays in your hand)."""
    return next((m[1] for line in rules_lines(card) if (m := _SPLICE.fullmatch(line))), None)


@lru_cache(maxsize=None)
def buyback_cost(card: Card) -> str | None:
    """The mana cost from "Buyback {3}": pay it as an additional cost and the spell returns to your hand as it resolves."""
    return next((m[1] for line in rules_lines(card) if (m := _BUYBACK.fullmatch(line))), None)


@lru_cache(maxsize=None)
def buyback_other_cost(card: Card) -> AdditionalCost | None:
    """A buyback cost that isn't mana: "Buyback\u2014Sacrifice a land." or "Buyback\u2014Pay 4 life." """
    for line in rules_lines(card):
        if m := _BUYBACK_OTHER.fullmatch(line):
            return AdditionalCost(sacrifice=m[1], life=_number(m[2]) if m[2] else 0)
    return None


@lru_cache(maxsize=None)
def entwine_cost(card: Card) -> str | None:
    """The mana cost from "Entwine {2}": pay it to choose all the modes of a modal spell."""
    return next((m[1] for line in rules_lines(card) if (m := _ENTWINE.fullmatch(line))), None)


@lru_cache(maxsize=None)
def escalate_cost(card: Card) -> str | None:
    """The mana cost from "Escalate {1}": pay it for each mode chosen beyond the first."""
    return next((m[1] for line in rules_lines(card) if (m := _ESCALATE.fullmatch(line))), None)


@lru_cache(maxsize=None)
def is_multikicker(card: Card) -> bool:
    """Multikicker: the kicker cost can be paid any number of times (CR 702.33c); so can a squad cost (CR 702.157a)."""
    return any(line.startswith("Multikicker ") and _KICKER.fullmatch(line) or _SQUAD.fullmatch(line) for line in rules_lines(card))


_DEVOUR = re.compile(r"Devour (\d+)")


_REPLICATE = re.compile(r"Replicate ((?:\{[^}]+\})+)")


_AFFINITY = re.compile(r"Affinity for ([A-Za-z]+?)s?")  # "Forests": Sapling Nursery


_STORM_LIKE = re.compile(r"(Storm|Gravestorm)")


@lru_cache(maxsize=None)
def devour(card: Card) -> int:
    """Devour N: as it enters you may sacrifice creatures; it enters with N +1/+1 counters for each. 0 if it has none."""
    for line in rules_lines(card):
        if m := _DEVOUR.fullmatch(line):
            return int(m[1])
    return 0


@lru_cache(maxsize=None)
def replicate_cost(card: Card) -> str | None:
    for line in rules_lines(card):
        if m := _REPLICATE.fullmatch(line):
            return m[1]
    return None


@lru_cache(maxsize=None)
def affinity_for(card: Card) -> str | None:
    """Affinity for planeswalkers: costs {1} less for each planeswalker you control ("planeswalker")."""
    for line in rules_lines(card):
        if m := _AFFINITY.fullmatch(line):
            return m[1]
    return None


@lru_cache(maxsize=None)
def storm_kind(card: Card) -> str | None:
    """"storm" or "gravestorm" for a spell that copies itself when cast."""
    for line in rules_lines(card):
        if m := _STORM_LIKE.fullmatch(line):
            return m[1].lower()
    return None


def is_cast_keyword_line(line: str) -> bool:
    """Replicate, Storm, Gravestorm, Affinity and Devour lines: rules the game applies itself."""
    return any(p.fullmatch(line) for p in (_DEVOUR, _REPLICATE, _AFFINITY, _STORM_LIKE))


_ECHO = re.compile(r"Echo ((?:\{[^}]+\})+)")


@lru_cache(maxsize=None)
def echo_cost(card: Card) -> str | None:
    """Karmic Guide: the mana to pay at your next upkeep after it comes under your control, or sacrifice it."""
    for line in rules_lines(card):
        if m := _ECHO.fullmatch(line):
            return m[1]
    return None


def is_echo_line(line: str) -> bool:
    return _ECHO.fullmatch(line) is not None


_CUMULATIVE_UPKEEP = re.compile(r"Cumulative upkeep ((?:\{[^}]+\})+)")


@lru_cache(maxsize=None)
def cumulative_upkeep(card: Card) -> str | None:
    """Mystic Remora: the mana to pay for each age counter at the beginning of your upkeep, or None."""
    for line in rules_lines(card):
        if m := _CUMULATIVE_UPKEEP.fullmatch(line):
            return m[1]
    return None


def is_cumulative_upkeep_line(line: str) -> bool:
    return _CUMULATIVE_UPKEEP.fullmatch(line) is not None


_EVOKE = re.compile(r"Evoke ((?:\{[^}]+\})+)")
_IMPENDING = re.compile(r"Impending (\d+)\u2014((?:\{[^}]+\})+)")  # Overlord of the Balemurk
_EVOKE_PITCH = re.compile(rf"Evoke\u2014Exile an? ({_COLOR_NAMES}) card from your hand\.")  # Solitude, Grief


_DASH = re.compile(r"Dash ((?:\{[^}]+\})+)")
_PROTOTYPE = re.compile(r"Prototype ((?:\{[^}]+\})+) \u2014 (\d+)/(\d+)")
_SPECTACLE = re.compile(r"Spectacle ((?:\{[^}]+\})+)")
_BLITZ = re.compile(r"Blitz ((?:\{[^}]+\})+)")


_WARP = re.compile(r"Warp ((?:\{[^}]+\})+)")


_OVERLOAD = re.compile(r"Overload ((?:\{[^}]+\})+)")
_AWAKEN = re.compile(r"Awaken (\d+)\u2014((?:\{[^}]+\})+)")


def overloaded_effects(card: Card) -> list | None:
    """What an overloaded spell does: the same text with every "target" read as "each" (Cyclonic Rift), or None if
    the card has no Overload or that text isn't understood."""
    if not any(_OVERLOAD.fullmatch(line) for line in rules_lines(card)):
        return None
    lines = [line for line in rules_lines(card) if not is_casting_cost_line(line)]
    return _parse(_split_sentences(re.sub(r"\b([Tt])arget\b", lambda m: "Each" if m[1] == "T" else "each", "\n".join(lines))))


def is_overload_line(line: str) -> bool:
    return _OVERLOAD.fullmatch(line) is not None


def alternative_costs(card: Card) -> list[AlternativeCost]:
    costs = []
    for line in rules_lines(card):
        if m := _EVOKE.fullmatch(line):
            costs.append(AlternativeCost(f"Evoke {m[1]}", mana_cost=m[1], evoke=True))
            continue
        if m := _EVOKE_PITCH.fullmatch(line):  # no mana: the card exiled from the hand is the whole cost
            costs.append(AlternativeCost(f"Evoke: exile a {m[1]} card", evoke=True, exile_color=_COLOR_LETTER[m[1]]))
            continue
        if m := _IMPENDING.fullmatch(line):
            costs.append(AlternativeCost(f"Impending {m[2]}", mana_cost=m[2], impending=int(m[1])))
            continue
        if m := _SPECTACLE.fullmatch(line):  # Light Up the Stage
            costs.append(AlternativeCost(f"Spectacle {m[1]}", mana_cost=m[1], spectacle=True))
            continue
        if m := _PROTOTYPE.fullmatch(line):
            costs.append(AlternativeCost(f"Prototype {m[1]} \u2014 {m[2]}/{m[3]}", mana_cost=m[1], prototype=(m[2], m[3])))
            continue
        if m := _DASH.fullmatch(line):
            costs.append(AlternativeCost(f"Dash {m[1]}", mana_cost=m[1], dash=True))
            continue
        if m := _BLITZ.fullmatch(line):
            costs.append(AlternativeCost(f"Blitz {m[1]}", mana_cost=m[1], blitz=True))
            continue
        if m := _WARP.fullmatch(line):
            costs.append(AlternativeCost(f"Warp {m[1]}", mana_cost=m[1], warp=True))
            continue
        if m := _OVERLOAD.fullmatch(line):
            if overloaded_effects(card):
                costs.append(AlternativeCost(f"Overload {m[1]}", mana_cost=m[1], overload=True))
            continue
        if m := _AWAKEN.fullmatch(line):
            costs.append(AlternativeCost(f"Awaken {m[1]}\u2014{m[2]}", mana_cost=m[2], awaken=int(m[1])))
            continue
        if m := _BESTOW.fullmatch(line):
            costs.append(AlternativeCost(f"Bestow {m[1]}", mana_cost=m[1], bestow=True))
            continue
        if _FREE_WITH_COMMANDER.fullmatch(line):
            costs.append(AlternativeCost("Cast without paying its mana cost", commander=True))
        elif m := _FREE_IF_LANDS.fullmatch(line):
            costs.append(AlternativeCost("Cast without paying its mana cost", requires=m[2], opponent_requires=m[1]))
        elif m := _PITCH.fullmatch(line):
            life = _number(m[2]) if m[2] else 0
            text = f"Pay {life} life and exile a {m[3]} card" if life else f"Exile a {m[3]} card"
            costs.append(AlternativeCost(text, not_your_turn=bool(m[1]), life=life, exile_color=_COLOR_LETTER[m[3]]))
        elif m := _LIFE_INSTEAD.fullmatch(line):
            costs.append(AlternativeCost(f"Pay {_number(m[2])} life", life=_number(m[2]), requires=m[1]))
        elif m := _RETURN_INSTEAD.fullmatch(line):
            count = _number(m[1])
            costs.append(AlternativeCost(f"Return {m[1]} {m[2]}{'s' if count > 1 else ''}", returns=m[2], return_count=count))
        elif _REVEAL_HAND_INSTEAD.fullmatch(line):
            costs.append(AlternativeCost("Reveal your hand", no_lands_in_hand=True))
        elif m := _TRAP_INSTEAD.fullmatch(line):
            costs.append(AlternativeCost("Pay {0}", opponent_spells=_number(m[1])))
        elif m := _SACRIFICE_INSTEAD.fullmatch(line):
            count = _number(m[1])
            costs.append(AlternativeCost(f"Sacrifice {m[1]} {m[2]}{'s' if count > 1 else ''}", returns=m[2], return_count=count,
                                         sacrificed=True))
    return costs


@dataclass(frozen=True)
class GraveyardCast:
    """A way to cast a card from the graveyard: Flashback (then it is exiled) or Escape (exile other cards too)."""
    word: str  # "Flashback", "Escape", "Retrace" or "Aftermath"
    cost: str  # the mana cost to pay instead of the card's own
    exile: int = 0  # other cards to exile from the graveyard (Escape)
    exile_after: bool = False  # exile it instead of putting it in the graveyard when it leaves the stack (Flashback)
    discard_land: bool = False  # Retrace: discard a land card in addition to the cost
    discard: bool = False  # "Flashback\u2014{1}{U/R}{U/R}, Discard a card." (any card)
    life: int = 0  # "Flashback\u2014{1}{U}, Pay 3 life."
    sacrifice: str = ""  # "Flashback\u2014Sacrifice three creatures.": the kind of permanent to sacrifice ...
    sacrifices: int = 0  # ... and how many
    requires: str = ""  # Gravecrawler: "as long as you control a Zombie": a kind of permanent its caster must control
    mayhem: bool = False  # Mayhem: only if its owner discarded it this turn
    harmonize: bool = False  # Harmonize: its caster may tap a creature they control to pay {X} less, X being its power


def graveyard_casts(card: Card) -> list[GraveyardCast]:
    found = []
    for line in rules_lines(card):
        if m := _FLASHBACK.fullmatch(line):
            found.append(GraveyardCast("Flashback", m[1], exile_after=True))
        elif m := _FLASHBACK_LIFE.fullmatch(line):
            found.append(GraveyardCast("Flashback", m[1], exile_after=True, life=int(m[2])))
        elif m := _FLASHBACK_DISCARD.fullmatch(line):
            found.append(GraveyardCast("Flashback", m[1], exile_after=True, discard=True))
        elif m := _FLASHBACK_SACRIFICE.fullmatch(line):
            found.append(GraveyardCast("Flashback", "{0}", exile_after=True, sacrifice=m[2], sacrifices=_number(m[1])))
        elif m := _FROM_GRAVEYARD_BY_PAYING.fullmatch(line):
            found.append(GraveyardCast("From the graveyard", m[1]))
        elif m := _FROM_GRAVEYARD_SELF.fullmatch(line):
            found.append(GraveyardCast("From the graveyard", card.mana_cost, requires=(m[1] or "").lower()))
        elif m := _ESCAPE.fullmatch(line):
            found.append(GraveyardCast("Escape", m[1], exile=_number(m[2])))
        elif _RETRACE.fullmatch(line):
            found.append(GraveyardCast("Retrace", card.mana_cost, discard_land=True))
        elif _JUMP_START.fullmatch(line):
            found.append(GraveyardCast("Jump-start", card.mana_cost, exile_after=True, discard=True))
        elif m := _MAYHEM.fullmatch(line):
            found.append(GraveyardCast("Mayhem", m[1], mayhem=True))
        elif m := _HARMONIZE.fullmatch(line):
            found.append(GraveyardCast("Harmonize", m[1], exile_after=True, harmonize=True))
        elif _AFTERMATH.fullmatch(line):
            found.append(GraveyardCast("Aftermath", card.mana_cost, exile_after=True))
    return found


# Gisa and Geralf, Rivaz, Lurrus, Danitha: one card of a kind a turn from the graveyard, for its mana cost.
_ONCE_FROM_GRAVEYARD = re.compile(r"Once during each of your turns, you may cast an? (.+?) spell(?: with mana value (\d+) or less)? from your graveyard\.")


@dataclass(frozen=True)
class GraveyardPermit:
    """"Once during each of your turns, you may cast a Zombie creature spell from your graveyard.": `kind` is a filter, `max_mv`
    the most mana value it may have (None: any), `text` the rules line (what a turn's use is recorded under)."""
    kind: str
    max_mv: int | None
    text: str


@lru_cache(maxsize=None)
def graveyard_permits(card: Card) -> tuple[GraveyardPermit, ...]:
    return tuple(GraveyardPermit(m[1].lower(), int(m[2]) if m[2] else None, line) for line in rules_lines(card)
                 if (m := _ONCE_FROM_GRAVEYARD.fullmatch(line)))


def is_graveyard_permit_line(line: str) -> bool:
    return _ONCE_FROM_GRAVEYARD.fullmatch(line) is not None or _GRANTS_ESCAPE.fullmatch(line) is not None


# Underworld Breach: every nonland card in its controller's graveyard may be cast with escape (CR 702.138), for its mana cost.
_GRANTS_ESCAPE = re.compile(r"Each nonland card in your graveyard has escape\. The escape cost is equal to the card's mana cost plus exile "
                            r"(a|one|two|three|four|five|six) other cards? from your graveyard\.")


@lru_cache(maxsize=None)
def grants_escape(card: Card) -> int | None:
    """Underworld Breach: how many other cards the escape it gives exiles, or None if it gives none."""
    return next((_number(m[1]) for line in rules_lines(card) if (m := _GRANTS_ESCAPE.fullmatch(line))), None)


def fused(card: Card) -> Card | None:
    """Fuse (CR 702.102): a split card in hand whose halves both say "Fuse" may be cast as one spell, both halves' costs paid and
    both halves' instructions followed, the left half's first (CR 702.102d). The card that spell is, or None."""
    other = card.alternate
    if other is None or "Fuse" not in rules_lines(card) or "Fuse" not in rules_lines(other):
        return None
    text = "\n".join(line for half in (card, other) for line in rules_lines(half) if line != "Fuse")
    sorcery = "Sorcery" in card.type_line or "Sorcery" in other.type_line
    return dataclasses.replace(card, mana_cost=card.mana_cost + other.mana_cost, cmc=card.cmc + other.cmc, oracle_text=text,
                               type_line="Sorcery" if sorcery else card.type_line, alternate=None)


def is_aftermath(card: Card) -> bool:
    """An Aftermath half can be cast only from the graveyard."""
    return any(cast.word == "Aftermath" for cast in graveyard_casts(card))


# Serra Paragon: one land or cheap permanent spell from the graveyard each turn; the permanent is exiled if it goes back.
_PARAGON = re.compile(r"Once during each of your turns, you may play a land from your graveyard or cast a permanent spell with "
                      r"mana value (\d+) or less from your graveyard\. If you do, it gains \"When this permanent is put into a "
                      r"graveyard from the battlefield, exile it and you gain (\d+) life\.\"")


@lru_cache(maxsize=None)
def graveyard_permission(card: Card) -> tuple[int, int] | None:
    """Serra Paragon: (the most mana value of the permanent spell, the life gained when it goes to the graveyard)."""
    return next(((int(m[1]), int(m[2])) for line in rules_lines(card) if (m := _PARAGON.fullmatch(line))), None)


def is_graveyard_permission_line(line: str) -> bool:
    return _PARAGON.fullmatch(line) is not None


# Future Sight, Courser of Kruphix, Mystic Forge, Realmwalker, The Reality Chip: lands and spells played from the top of the library.
_TOP_PERMIT = re.compile(r"(?:As long as (?:CARDNAME|[^,]+?) is attached to a creature, )?[Yy]ou may (.+?) from the top of your library\."
                         r"( If you cast a spell this way, pay life equal to its mana value rather than pay its mana cost\.)?")  # Bolas's Citadel
_TOP_BODY = re.compile(r"(?:play (snow )?lands)?(?: and )?(?:cast (.+))?")
_TOP_INFO = ("Play with the top card of your library revealed.", "You may look at the top card of your library any time.")


@dataclass(frozen=True)
class TopOfLibrary:
    """What a permanent lets its controller play from the top of their library."""
    lands: str = ""  # "any" (play lands) or "snow", or "" for no lands
    spells: tuple[str, ...] = ()  # the kinds of spell that may be cast (any one of them); ("",) is any spell
    attached: bool = False  # "As long as this Equipment is attached to a creature"
    pay_life: bool = False  # Bolas's Citadel: a spell cast this way costs life equal to its mana value instead of its mana cost


@lru_cache(maxsize=None)
def _top_of_library_of_line(line: str) -> TopOfLibrary | None:
    if not (m := _TOP_PERMIT.fullmatch(line)) or not (body := _TOP_BODY.fullmatch(m[1])):
        return None
    lands = ("snow" if body[1] else "any") if m[1].startswith("play") else ""
    spells: tuple[str, ...] = ()
    if body[2] is not None:
        text = re.sub(r" spells?\b", "", body[2]).strip() if not body[2].startswith("spells with") else body[2].replace("spells ", "", 1)
        text = text.replace("spells", "").strip()
        spells = tuple(t.strip() for t in re.split(r",\s*(?:and\s+)?|\s+and\s+", text)) if text else ("",)
    if not lands and not spells:
        return None
    return TopOfLibrary(lands, spells, "is attached to a creature" in line, bool(m[2]))


@lru_cache(maxsize=None)
def top_of_library(card: Card) -> TopOfLibrary | None:
    """What the card lets its controller play from the top of their library, if anything."""
    return next((rule for line in rules_lines(card) if (rule := _top_of_library_of_line(line))), None)


def is_library_top_line(line: str) -> bool:
    return line in _TOP_INFO or _top_of_library_of_line(line) is not None


def additional_costs(card: Card) -> list[AdditionalCost]:
    costs = []
    for line in rules_lines(card):
        if m := _ADDITIONAL.fullmatch(line):
            life_x = (m[3] or "").upper() == "X"
            costs.append(AdditionalCost(sacrifice=m[1] or (m[5].removesuffix("s") if m[5] else None), discard=bool(m[2]),
                                        life=0 if life_x or not m[3] else _number(m[3]), life_x=life_x, sacrifice_x=bool(m[5])))
        elif m := _ADDITIONAL_EITHER.fullmatch(line):  # Demand Answers, Bitter Triumph, Redirect Lightning, Eaten Alive
            costs.append(AdditionalCost(options=tuple(
                AdditionalCost(sacrifice=part[0] or None, discard=bool(part[1]), life=_number(part[2]) if part[2] else 0, mana=part[3])
                for part in re.findall(_ADDITIONAL_PART, m[1]))))
        elif m := _ADDITIONAL_BLIGHT.fullmatch(line):  # "you may blight 1": a choice between blighting and paying nothing more
            blight = AdditionalCost(blight=int(m[2]))
            costs.append(AdditionalCost(options=(blight, NOTHING_MORE)) if m[1] else blight)
    return costs


@lru_cache(maxsize=None)
def x_limited_by_players(card: Card) -> bool:
    """Open the Way: "X can't be greater than the number of players in the game." """
    return any(_X_LIMIT.fullmatch(line) for line in rules_lines(card))


_CHOSEN_REDUCTION = re.compile(r"(Creature spells|Spells)( you cast)? of the chosen type cost \{(\d+)\} less to cast\.")


def chosen_cost_reductions(card: Card) -> list[tuple[bool, bool, int]]:
    """Herald's Horn, Urza's Incubator, Gathering Stone: spells of the creature type the permanent chose cost less, as
    (only creature spells, only the controller's spells, how much)."""
    return [(m[1] == "Creature spells", m[2] is not None, int(m[3]))
            for line in rules_lines(card) if (m := _CHOSEN_REDUCTION.fullmatch(line))]


_INCREASE = re.compile(r"(Noncreature spells|Creature spells|Spells)( your opponents cast)? cost \{(\d+)\} more to cast\.")  # Sphere of Resistance


_NAME_INCREASE = re.compile(r"Spells with the chosen name cost \{(\d+)\} more to cast\.")  # Disruptor Flute


def cost_increases(card: Card) -> list[tuple[str, bool, int]]:
    """A permanent's "Spells cost {1} more to cast." (Sphere of Resistance; "Noncreature spells ...", "... your opponents cast ..."):
    (the kind of spell, only its controller's opponents' spells, how much). Disruptor Flute's kind is "chosen name": the name its
    permanent chose."""
    return [(m[1].lower().removesuffix(" spells").removesuffix("spells") or "spell", m[2] is not None, int(m[3]))
            for line in rules_lines(card) if (m := _INCREASE.fullmatch(line))] \
        + [("chosen name", False, int(m[1])) for line in rules_lines(card) if (m := _NAME_INCREASE.fullmatch(line))]


_EMINENCE = re.compile(r"Eminence \u2014 As long as CARDNAME is in the command zone or on the battlefield, other ((?-i:[A-Z][a-z]+)) spells you cast "
                       r"cost \{(\d+)\} less to cast\.")  # The Ur-Dragon


def eminence_reductions(card: Card) -> list[tuple[str, int]]:
    """The Ur-Dragon's "Eminence — As long as CARDNAME is in the command zone or on the battlefield, other Dragon spells you cast cost {1}
    less to cast.": (the creature type, how much)."""
    return [(m[1].lower(), int(m[2])) for line in rules_lines(card) if (m := _EMINENCE.fullmatch(line))]


def cost_reductions(card: Card) -> list[tuple[str, int]]:
    """Static "Green spells you cast cost {1} less to cast." abilities (Medallions): (what kind of spell, how much).
    The kind is a color letter, a card type ("creature", "noncreature", "instant and sorcery") or "spell"."""
    found = []
    for line in rules_lines(card):
        if m := _TWO_COLOR_REDUCTION.fullmatch(line):  # Goblin Anarchomancer: red or green spells
            first, second = (m[1], m[2]) if m[1] else (m[3], m[4])
            found.append((f"{_COLOR_LETTER[first.lower()]}|{_COLOR_LETTER[second.lower()]}", int(m[5])))  # one reduction, however many colors
        elif m := _REDUCTION.fullmatch(line):
            kind = (m[1] or "spell").lower()
            kind = f"{kind} with flying" if " spells with flying " in line else _COLOR_LETTER.get(kind, kind)  # Warden of Evos Isle
            found.append(("targets a creature" if m[2] else kind, int(m[3])))  # ("red creature", "goblin": a filter)
    return found


_SPELL_KEYWORDS = re.compile(r"(?:Delve|Cascade|Devoid|Demonstrate|Convoke|Improvise|Split second|Rebound|Paradigm|Cipher)(?:, (?:Delve|Cascade|Devoid|Demonstrate|Convoke|Improvise|Split second|Rebound|Paradigm|Cipher))*")  # rules for casting, not effects


_CONSPIRE = re.compile(r"Conspire")  # CR 702.78a: as you cast it, you may tap two creatures that share a color with it; then a copy (Caster._conspire)
_CASUALTY = re.compile(r"Casualty (\d+)")  # CR 702.153a: as you cast it, you may sacrifice a creature with power N or greater; then a copy
_SACRIFICE_FOR_COPIES = re.compile(r"As an additional cost to cast this spell, you may sacrifice one or more creatures\. When you do, copy "
                                   r"this spell for each creature sacrificed this way\.")


_SACRIFICE_DISCOUNT = re.compile(r"As an additional cost to cast this spell, you may sacrifice any number of (nonland permanents|creatures|artifacts)\. "
                                 r"This spell costs \{1\} less to cast for each (?:permanent|creature|artifact) sacrificed this way\.")


@lru_cache(maxsize=None)
def sacrifice_discount(card: Card) -> str | None:
    """Rottenmouth Viper: the kind of permanent ("nonland permanent") its caster may sacrifice any number of, {1} less for each."""
    return next((m[1].removesuffix("s") for line in rules_lines(card) if (m := _SACRIFICE_DISCOUNT.fullmatch(line))), None)


@lru_cache(maxsize=None)
def casualty_of(card: Card) -> int | None:
    """Casualty N: "As you cast this spell, you may sacrifice a creature with power N or greater. When you do, copy this spell." (the N)"""
    return next((int(m[1]) for line in rules_lines(card) if (m := _CASUALTY.fullmatch(line))), None)


def copies_per_sacrifice(card: Card) -> bool:
    """Plumb the Forbidden: you may sacrifice creatures as you cast it, and it is copied for each."""
    return any(_SACRIFICE_FOR_COPIES.fullmatch(line) for line in rules_lines(card))


def is_casting_cost_line(line: str) -> bool:
    """Kicker, alternative and additional costs: rules for casting the spell rather than what it does."""
    return _morph_line(line) is not None or any(p.fullmatch(line) for p in (_GIFT, _DISTURB, _FORETELL, _PLOT, _NINJUTSU, _SNEAK, _SACRIFICE_FOR_COPIES, _CASUALTY, _CONSPIRE, _SACRIFICE_DISCOUNT, _SQUAD, _KICKER, _KICKER_OTHER, _FREE_WITH_COMMANDER, _FREE_IF_LANDS, _PITCH, _RETURN_INSTEAD, _SACRIFICE_INSTEAD, _REVEAL_HAND_INSTEAD, _TRAP_INSTEAD, _LIFE_INSTEAD, _ADDITIONAL, _ADDITIONAL_EITHER, _ADDITIONAL_BLIGHT, _FLASHBACK, _HARMONIZE, _MAYHEM, _COLLECT_EVIDENCE, _TEAMWORK, _ASSIST, _RETRACE, _JUMP_START, _ENCORE, _ETERNALIZE, _EMBALM, _UNEARTH, _MADNESS, _MIRACLE, _BUYBACK, _BUYBACK_OTHER, _BESTOW, _CANT_COUNTER, _SUSPEND, _ESCAPE, _AFTERMATH, _ENTWINE, _ESCALATE,
                                           _PER_REDUCTION, _CHOSEN_REDUCTION, _X_LIMIT, _EVOKE, _EVOKE_PITCH, _IMPENDING, _DASH, _PROTOTYPE, _SPECTACLE, _BLITZ, _WARP, _OVERLOAD, _AWAKEN, _SPELL_KEYWORDS, _REPLICATE, _STORM_LIKE,
                                           _AFFINITY, _STRIVE, _FLASHBACK_LIFE, _FLASHBACK_DISCARD, _SPLICE, _FLASHBACK_SACRIFICE, _FROM_GRAVEYARD_BY_PAYING, _FROM_GRAVEYARD_SELF, _POWER_REDUCTION, _GREATEST_POWER_REDUCTION, _TAPPED_TARGET_REDUCTION)) \
        or ((m := _IF_REDUCTION.fullmatch(line)) is not None and _condition(m[2]) is not None)


_X_DISCOUNT = re.compile(r"The first spell you cast with \{X\} in its mana cost each turn costs \{1\} less to cast for each "
                         r"\+1/\+1 counter on (?:CARDNAME|this creature)\.")


def is_x_discount_line(line: str) -> bool:
    return _X_DISCOUNT.fullmatch(line) is not None


@lru_cache(maxsize=None)
def x_spell_discount(card: Card) -> bool:
    """Zimone, Infinite Analyst: its first X spell each turn costs {1} less for each +1/+1 counter on it."""
    return any(_X_DISCOUNT.fullmatch(line) for line in rules_lines(card))


_PER_REDUCTION = re.compile(r"(?:Domain \u2014 )?This spell costs \{(\d+)\} less to cast for each "
                            r"(creature on the battlefield|instant and sorcery card in your graveyard|basic land type among lands you control"
                            r"|card you've cycled or discarded this turn|card you've drawn this turn)\.")  # Hollow One; Deem Inferior
_ADVENTURE_REDUCTION = re.compile(r"This spell costs \{X\} less to cast, where X is the number of cards in your graveyard that are instant "
                                  r"cards, sorcery cards, and/or have an Adventure\.")  # Hearth Elemental


@lru_cache(maxsize=None)
def self_cost_reduction(card: Card) -> tuple[int, str] | None:
    """Blasphemous Act: "This spell costs {1} less to cast for each creature on the battlefield." (how much each,
    what is counted: "creature" on the battlefield or "instant or sorcery" card in your graveyard)."""
    for line in rules_lines(card):
        if m := _PER_REDUCTION.fullmatch(line):
            return int(m[1]), ("creature" if m[2].startswith("creature") else "basic land type" if m[2].startswith("basic")
                               else "drawn" if m[2].startswith("card you've drawn")
                               else "cycled or discarded" if m[2].startswith("card you've") else "instant or sorcery")
        if _ADVENTURE_REDUCTION.fullmatch(line):
            return 1, "instant, sorcery or Adventure"
    return None


_IF_REDUCTION = re.compile(r"(?:[A-Z][a-z]+ \u2014 )?This spell costs \{(\d+)\} less to cast (?:if|as long as) (.+)\.")  # Mortality Spear


_TAPPED_TARGET_REDUCTION = re.compile(r"This spell costs \{(\d+)\} less to cast if it targets a tapped creature\.")  # Luminous Rebuke


@lru_cache(maxsize=None)
def tapped_target_reduction(card: Card) -> int:
    """Luminous Rebuke: "This spell costs {3} less to cast if it targets a tapped creature." (how much less; 0 for none)"""
    return next((int(m[1]) for line in rules_lines(card) if (m := _TAPPED_TARGET_REDUCTION.fullmatch(line))), 0)


_POWER_REDUCTION = re.compile(r"This spell costs \{X\} less to cast, where X is the total power of creatures you control\.")


_GREATEST_POWER_REDUCTION = re.compile(r"This spell costs \{X\} less to cast, where X is the greatest (power|mana value) among "
                                       r"(creatures|(?-i:[A-Z][a-z]+)s) you control\.")  # The Great Henge; Sunderflock: "among Elementals"


_GRANTED_AFFINITY = re.compile(r"(Enchantment|Aura) spells you cast have affinity for Auras\.")  # Pearl-Ear, Imperial Advisor


@lru_cache(maxsize=None)
def conditional_cost_reduction(card: Card) -> tuple[int, Condition] | None:
    """Mortality Spear: "This spell costs {2} less to cast if you gained life this turn." (how much, and when)"""
    for line in rules_lines(card):
        if (m := _IF_REDUCTION.fullmatch(line)) and (condition := _condition(m[2])):
            return int(m[1]), condition
    return None


@lru_cache(maxsize=None)
def reduced_by_total_power(card: Card) -> bool:
    """Volcanic Salvo: "This spell costs {X} less to cast, where X is the total power of creatures you control." """
    return any(_POWER_REDUCTION.fullmatch(line) for line in rules_lines(card))


@lru_cache(maxsize=None)
def reduced_by_greatest(card: Card) -> tuple[str, str] | None:
    """The Great Henge: "This spell costs {X} less to cast, where X is the greatest power among creatures you control." Sunderflock:
    "... the greatest mana value among Elementals you control." (the stat, "power" or "mana value", and the kind counted)"""
    return next(((m[1], "creature" if m[2] == "creatures" else m[2].removesuffix("s")) for line in rules_lines(card)
                 if (m := _GREATEST_POWER_REDUCTION.fullmatch(line))), None)


@lru_cache(maxsize=None)
def granted_affinity(card: Card) -> str | None:
    """Pearl-Ear: the kind of spell you cast that has affinity for Auras ("aura")."""
    return next((m[1].lower() for line in rules_lines(card) if (m := _GRANTED_AFFINITY.fullmatch(line))), None)


_NON_HAND_REDUCTION = re.compile(r"Spells you cast from anywhere other than your hand cost \{(\d)\} less to cast\.")


@lru_cache(maxsize=None)
def non_hand_cost_reduction(card: Card) -> int:
    """Advanced Reconstruction's third level: spells you cast from anywhere other than your hand cost {2} less."""
    return sum(int(m[1]) for line in rules_lines(card) if (m := _NON_HAND_REDUCTION.fullmatch(line)))


_FIRST_SPELL_REDUCTION = re.compile(r"The first (.+?) spell( with [a-z ]+?)? you cast (?:during )?each (of your )?turns? costs \{(\d+)\} less to cast\.")
_FIRST_SPELL_UNREAD = ("kicked", "face-down")  # Vine Gecko, Kadena: a kind the filter grammar does not know, so the line stays unread


def first_spell_reductions(card: Card) -> list[tuple[str, int, bool]]:
    """"The first creature spell you cast each turn costs {2} less to cast." (Radagast's family; Momo, Friendly Flier: "The first non-Lemur
    creature spell with flying you cast during each of your turns"): (the kind of spell, how much, whether only on your own turn)."""
    found = []
    for line in rules_lines(card):
        if (m := _FIRST_SPELL_REDUCTION.fullmatch(line)) and not any(word in m[1] for word in _FIRST_SPELL_UNREAD):
            found.append((m[1] + " spell" + (m[2] or ""), int(m[4]), bool(m[3])))
    return found


def is_cost_reduction_line(line: str) -> bool:
    return any(p.fullmatch(line) for p in (_REDUCTION, _EMINENCE, _TWO_COLOR_REDUCTION, _PER_REDUCTION, _ADVENTURE_REDUCTION, _POWER_REDUCTION, _GRANTED_AFFINITY,
                                           _NON_HAND_REDUCTION, _INCREASE, _NAME_INCREASE)) \
        or (m := _IF_REDUCTION.fullmatch(line)) is not None and _condition(m[2]) is not None \
        or (m := _FIRST_SPELL_REDUCTION.fullmatch(line)) is not None and not any(word in m[1] for word in _FIRST_SPELL_UNREAD)
