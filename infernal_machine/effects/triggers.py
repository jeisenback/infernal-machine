"""Triggered abilities: the events a permanent watches for, conditions, and the sagas' chapters."""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from functools import lru_cache

from ..cards import Card
from ..characteristics import Modifier

from .common import _SELF, _rules_text, _split_sentences, rules_lines
from .events import EVENTS
from .targets import CONTEXT_BINDINGS, DEAD_SUBJECT, PLAYER, PREVIOUS_TARGET, SOURCE, SOURCE_AND_SUBJECT, SUBJECT, binding, target_kind
from .common import FROM_LIBRARY
from .outcomes import (
    DefineX,
    FightSourceFirst,
    FightSubjectFirst,
    Modal,
    MayDiscardThen,
    Conditional,
    Vanish,
    Fade,
    Firebend,
    FlipUntilLose,
    SubjectDamagesEachOpponent,
    Damage,
    DamageFromSubject,
    DrawOrCountersByPower,
    ReturnDeadToBattlefield,
    Amount,
    ExileThisFromGraveyardThen,
    ReturnThisFromGraveyard,
    _condition,
    _CONTRACT_BODY,
    _MODAL_DIFFERENT,
    _MODAL_INLINE,
    _parse,
    _parse_modal,
    _parse_modal_inline,
    _singular,
    _SPELL_COLORS,
    Backup,
    CopySelfToken,
    Condition,
    ContractAttack,
    CreateTokens,
    Drain,
    Draw,
    Exile,
    ExileTopOfThatPlayerMayCast,
    RevealTopToHandDrain,
    MaySuspectSelf,
    ExileUntilLeaves,
    TargetChooseDiscard,
    Exploit,
    Hideaway,
    LivingWeapon,
    MayPay,
    MayPayCountersOnSubject,
    MayPayLoot,
    OnPlayer,
    OnSubject,
    OnSubjectController,
    PayToReturnSelf,
    PlayerLosesLife,
    PumpSource,
    PumpSourceX,
    PutCountersOnSource,
    ReturnAuraToBattlefield,
    ReturnDeadToBattlefield,
    ReturnSelfAsEnchantment,
    ReturnSelfToBattlefield,
    ReturnWithCounter,
    SylvanLibrary,
    TREASURE,
    UnlessPays,
    PayOrCantAttackWalkers,
)


@dataclass(frozen=True)
class TriggeredAbility:
    event: str  # one of events.EVENTS
    effects: tuple
    optional: bool  # "you may ...": the controller chooses when it resolves
    text: str
    watch: "Watch | None" = None  # set when it watches other objects ("Whenever another creature enters")
    once_per_turn: bool = False  # "This ability triggers only once each turn."
    condition: "Condition | None" = None  # "At the beginning of your upkeep, if ..., ..." (CR 603.4)
    once_if_done: bool = False  # Ondu Spiritdancer: "you may ... Do this only once each turn." (it triggers every time; once taken, no more)


@dataclass(frozen=True)
class Watch:
    """What a watching trigger looks for."""
    kind: str  # "creature", "land", "artifact", "enchantment"; for casts "spell", "creature spell", ...
    other: bool = False  # "another": not the source itself
    yours: bool = False  # "you control" / "under your control"
    nontoken: bool = False
    caster: str = "you"  # for casts: "you", "player" (anyone) or "opponent"
    theirs: bool = False  # "an opponent controls"
    nth_each_turn: int = 0  # "your first / second / third ... spell each turn": 1, 2 or 3
    with_copy: bool = False  # "cast or copy" (magecraft)
    mv_at_least: int = 0  # "a spell with mana value 5 or greater"
    from_hand: bool = False  # "... from your hand"
    not_starting_deck: bool = False  # "a spell that isn't from your starting deck": a conjured card
    from_zone: str = ""  # "graveyard" ("from your graveyard", "from their graveyard"), "not_hand" ("from anywhere other than your hand"), "exile"
    # or "not_battlefield" (Syr Konrad: a card put into a graveyard "from anywhere other than the battlefield")
    qualifier: str = ""  # "with power 4 or greater" ("power>=4"), "with flying" ("flying"), "with a +1/+1 counter on it" ("counter:+1/+1"),
    # for casts "mv_is_charge" ("with mana value equal to the number of charge counters on this artifact")
    expend: int = 0  # "Whenever you expend 4": the total mana spent on spells this turn that it waits for
    batch: bool = False  # "Whenever one or more creatures die": once for everything that happens at the same time
    chosen: bool = False  # "of the chosen type": only what is of the creature type the watcher chose as it entered




# One line can name several of a permanent's own events: "When this creature enters or dies, ...".
_SELF_EVENTS = {
    "enters": r"enters(?: the battlefield)?",
    "dies": r"dies",
    "attacks": r"attacks",
    "blocks": r"blocks",
    "becomes_blocked": r"becomes blocked",
    "combat_damage_to_player": r"deals combat damage to a player",
    "targeted": r"becomes the target of an? (?:spell|spell or ability)",
    "targeted_by_opponent": r"becomes the target of a spell an opponent controls",  # Tectonic Giant
    "transformed": r"transforms into CARDNAME",
    "put_into_graveyard": r"is put into a graveyard from the battlefield",  # Ichor Wellspring
}


_ANY_SELF_EVENT = "(?:" + "|".join(_SELF_EVENTS.values()) + ")"


_SEVERAL_EVENTS = re.compile(rf"When(?:ever)? {_SELF} ({_ANY_SELF_EVENT}(?: or {_ANY_SELF_EVENT})+), (.+)", re.I)


_WHO = rf"(?:({_SELF}) or another|(another)|an?)"


_TRIBE = r"(?-i:[A-Z][a-z]+)"  # a creature type: "Pest", "Elf"


_PERMANENT_WATCH = rf"(enchanted creature|legendary creature|nontoken creature|nontoken artifact|nontoken {_TRIBE}|creature token|(?:white|blue|black|red|green|colorless) creature|token|creature or artifact|artifact or creature|creature|land|artifact|enchantment|permanent|{_TRIBE} or {_TRIBE}|{_TRIBE})"  # "Dwarf or Equipment": Kili


_WATCHES = {
    "permanent_enters": re.compile(
        rf"When(?:ever)? {_WHO} {_PERMANENT_WATCH}( you control| an opponent controls)? enters(?: the battlefield)?"  # "When": Breaching Dragonstorm
        rf"( under your control| under an opponent's control)?, (.+)", re.I),
    "creature_dies": re.compile(rf"When(?:ever)? {_WHO} (enchanted creature|legendary creature|nontoken creature|nontoken {_TRIBE}|creature token|token|creature or artifact|creature or planeswalker|creature|{_TRIBE})"
                                r"( you control| an opponent controls)? dies, (.+)", re.I),
    "permanent_leaves": re.compile(rf"Whenever {_WHO} {_PERMANENT_WATCH}( you control| an opponent controls)? leaves the battlefield, (.+)", re.I),
    "permanent_taps": re.compile(rf"Whenever {_WHO} {_PERMANENT_WATCH}( you control)? becomes tapped, (.+)", re.I),
    "permanent_to_graveyard": re.compile(rf"Whenever {_WHO} {_PERMANENT_WATCH}( you control| an opponent controls)? is put into (?:a|(your)) "
                                         r"graveyard(?: from the battlefield)?, (.+)", re.I),  # a permanent only ever goes there from the battlefield (Aetherworks Marvel)
    "cast": re.compile(r"Whenever (you cast or copy|you cast|a player casts|an opponent casts) (?:(an?|another)|(?:your|their) (first|second|third)) "
                       r"((?:white|blue|black|red|green) spell|multicolored spell|colorless spell"
                       r"|spell|creature spell|creature or planeswalker spell|noncreature spell|instant or sorcery spell|artifact, instant, or sorcery spell|artifact spell"
                       r"|enchantment spell|legendary spell"
                       r"|Aura spell|Aura, Equipment, or Vehicle spell|historic spell|spell with \{X\} in its mana cost|prepared spell"
                       r"|permanent spell with a mana cost that contains \{X\}|instant or sorcery spell with \{X\} in its mana cost"
                       r"|(?-i:[A-Z][a-z]+)(?: or (?-i:[A-Z][a-z]+))?(?: permanent)? spell)"  # a creature type: "another Vampire spell", "a Faerie or Wizard permanent spell"
                       r"(?: with mana value (\d+) or greater)?"
                       r"( from your hand| from their hand| from your graveyard| from their graveyard| from anywhere other than your hand| from exile"
                       r"| that isn't from your starting deck)?"
                       r"(?(3) each turn), (.+)", re.I),
    "card_to_graveyard": re.compile(rf"Whenever an? ([a-z ]+?) card is put into your graveyard from anywhere, (.+)", re.I),
    "sacrifice": re.compile(r"When(?:ever)? you sacrifice (?:an?|another) (token|artifact|land|Clue|Food|Treasure|enchantment), (.+)", re.I),
    "creature_attacks": re.compile(r"Whenever a creature you control attacks, (.+)", re.I),
    "expend": re.compile(r"Whenever you expend (\d+), (.+)", re.I),
    "plus_counters_put_on": re.compile(r"Whenever (?:one or more \+1/\+1 counters are put on|you put one or more \+1/\+1 counters on) "
                                       r"(another|an?) (non-(?-i:[A-Z][a-z]+) creature|creature|"
                                       r"permanent) you control, (.+)", re.I),  # Enduring Scalelord, Shalai and Hallar, Wildwood Scourge
    "combat_damage_dealt": re.compile(rf"Whenever (a|one or more) (nontoken creatures?|legendary creatures?|{_TRIBE}(?: or {_TRIBE})*)(?: creatures?)? you control deals? combat damage "
                                      r"to (?:a player|an opponent), (.+)", re.I),  # Ingenious Infiltrator, Prosperous Thief; Parapet Thrasher
}


_TRIBE_ATTACKS = re.compile(rf"Whenever an? ({_TRIBE}) you control attacks, (.+)", re.I)


_WATCH_QUALIFIER = re.compile(r" with ((power|toughness) (\d+) or (greater|less)|flying|a \+1/\+1 counter on it|mana value (\d+) or (greater|less))"
                              r"(?= (?:enters|dies|leaves the battlefield|becomes tapped|attacks))")


# "Whenever one or more other creatures you control with mana value 3 or less enter": read as the singular, once per batch
_ONE_OR_MORE = re.compile(r"Whenever one or more (other )?(nontoken creatures|creature tokens|tokens|creatures|lands|artifacts|"
                          r"enchantments|permanents)( you control| an opponent controls| your opponents control)?"
                          r"( with (?:power \d+ or (?:greater|less)|flying|"
                          r"mana value \d+ or less))? (enter(?: the battlefield)?|die|leave the battlefield)(, .+)")


_SINGULAR = {"nontoken creatures": "nontoken creature", "creature tokens": "creature token", "tokens": "token",
             "creatures": "creature", "lands": "land", "artifacts": "artifact", "enchantments": "enchantment",
             "permanents": "permanent"}


# Watching events whose subject is a permanent, so "it" in the effect can mean that permanent.
_SUBJECT_EVENTS = {"permanent_enters", "creature_dies", "permanent_leaves", "permanent_taps", "permanent_to_graveyard", "creature_attacks"}


_SACRIFICED_POWER = re.compile(r"(you may sacrifice another creature(?: you control)?\. (?:If|When) you do, [^.]*?)that creature's power", re.I)  # Ruthless
# Technomancer: the creature just sacrificed (Game.may_sacrifice records its power)
_THAT_CREATURE = re.compile(r"\bthat (creature|land)\b(?!'s toughness)", re.I)  # "that creature's toughness" is an amount (Pantlaza)


_CONTROLLER = r"(?:its|that (?:creature|permanent|land)'s) controller"


_PLAYER_PRONOUNS = [
    (re.compile(rf"\b{_CONTROLLER} (loses|gains|draws|discards|mills)\b", re.I), r"target player \1"),
    (re.compile(rf"\bto {_CONTROLLER}\b", re.I), "to target player"),
    # (_event_body applies the two above on their own, so they stay first.) Seizan, Ob Nixilis, Unshackled: "that player loses 2 life and
    # draws two cards" is two sentences about the same player
    (re.compile(r"\bthat player (loses|gains|draws|discards|mills|sacrifices) ([^.]+?) and (loses|gains|draws|discards|mills) ([^.]+)\.", re.I),
     r"target player \1 \2. Target player \3 \4."),
    (re.compile(r"\bdeals (\d+) damage to them\.", re.I), r"deals \1 damage to target player."),  # Razorkin Needlehead: the player who drew
    (re.compile(r"\bthey (lose|gain|draw|discard|mill)\b", re.I), r"target player \1s"),
    (re.compile(r"\b(?:that (?:attacking )?|the attacking )player (loses|gains|draws|discards|mills|sacrifices)\b", re.I), r"target player \1"),  # Norn's Decree: "the attacking player"
    (re.compile(r"\bhave that player (lose|gain|draw|discard|mill)\b", re.I), r"target player \1s"),
    (re.compile(r"\bto that player\b", re.I), "to target player"),
    (re.compile(r"\bthat opponent (loses|gains|draws|discards|mills|gets)\b", re.I), r"target player \1"),  # Tomik; Norn's Decree: "gets"
    (re.compile(r"\blook at that player's hand\b", re.I), "look at target player's hand"),  # Walker of Secret Ways
]


_ABILITY_WORD = re.compile(r"^(?!Max speed)[A-Z][\w' -]* \u2014 ")  # "Landfall — ", "Constellation — " (not "Max speed — ": that one gates the ability, see _MAX_SPEED_LINE)


# What an Aura says when its creature dies, in terms of "it" (the creature, already gone) and "this card" (the Aura).
_AURA_RETURNS = [
    (re.compile(r"return it to the battlefield under your control\.", re.I),
     lambda: [ReturnDeadToBattlefield(under_owner=False)]),
    (re.compile(r"return that card to the battlefield under its owner's control\. Return this card to the battlefield "
                r"attached to that creature at the beginning of the next end step\.", re.I),
     lambda: [ReturnDeadToBattlefield(under_owner=True), ReturnAuraToBattlefield("end_step", to_host=True)]),
    (re.compile(r"return this card to the battlefield at the beginning of the next end step\.", re.I),
     lambda: [ReturnAuraToBattlefield("end_step")]),
    (re.compile(r"return this card from your graveyard to the battlefield\.", re.I),
     lambda: [ReturnAuraToBattlefield("now")]),
]


_CHOSEN_OF = " of the chosen type"


_ENTERS_OR_ATTACKS = " enters or attacks"
_KONRAD = ("Whenever another creature dies, or a creature card is put into a graveyard from anywhere other than the battlefield, or a "
           "creature card leaves your graveyard")


def _watch_triggers(line: str) -> list[tuple[str, Watch, str]]:
    """The watching triggers one line is: a line about "... of the chosen type" is read without that phrase and the watch marked
    `chosen`; "a creature you control of the chosen type enters or attacks" is two watches (Kindred Discovery)."""
    bare = _ABILITY_WORD.sub("", line)
    head, sep, tail = bare.partition(", ")
    if head == "Whenever you create or sacrifice a token":  # Mirkwood Bats: a token entering under your control, or one sacrificed
        return [("permanent_enters", Watch("token", yours=True), tail), ("sacrifice", Watch("token", yours=True), tail)]
    if bare.startswith(_KONRAD + ", ") and (dies := _watch_trigger("Whenever another creature dies, " + (rest := bare[len(_KONRAD) + 2:]))):
        return [dies, ("card_to_graveyard", Watch("creature", from_zone="not_battlefield"), rest),  # Syr Konrad, the Grim: three watches
                ("card_left_graveyard", Watch("creature", yours=True), rest)]
    if _CHOSEN_OF not in head:
        found = _watch_trigger(line)
        return [found] if found else []
    head = head.replace(_CHOSEN_OF, "", 1)
    if _ENTERS_OR_ATTACKS in head:
        entering = _watch_trigger(head.replace(_ENTERS_OR_ATTACKS, " enters") + sep + tail)
        if entering is None or not (m := re.fullmatch(r"Whenever a creature you control enters", head.replace(_ENTERS_OR_ATTACKS, " enters"))):
            return []
        return [(entering[0], dataclasses.replace(entering[1], chosen=True), entering[2]),
                ("creature_attacks", Watch("creature", yours=True, chosen=True), tail)]
    found = _watch_trigger(head + sep + tail)
    return [(found[0], dataclasses.replace(found[1], chosen=True), found[2])] if found else []


def _watch_trigger(line: str) -> tuple[str, Watch, str] | None:
    if m := _ONE_OR_MORE.fullmatch(_ABILITY_WORD.sub("", line)):
        verb = {"enter": "enters", "die": "dies"}.get(m[5].split(" ")[0], m[5]) if m[5] not in ("enter the battlefield",) else "enters"
        verb = "leaves the battlefield" if m[5] == "leave the battlefield" else verb
        article = "another" if m[1] else "a"
        whose = (m[3] or "").replace("your opponents control", "an opponent controls")
        single = f"Whenever {article} {_SINGULAR[m[2]]}{whose}{m[4] or ''} {verb}{m[6]}"
        found = _watch_trigger(single)
        return (found[0], dataclasses.replace(found[1], batch=True), found[2]) if found else None
    line = _ABILITY_WORD.sub("", line)
    qualifier = ""
    if q := _WATCH_QUALIFIER.search(line):  # "a creature you control with power 4 or greater enters"
        qualifier = (f"{q[2]}{'>=' if q[4] == 'greater' else '<='}{q[3]}" if q[2] else "flying" if q[1] == "flying"
                     else f"mv{'>=' if q[6] == 'greater' else '<='}{q[5]}" if q[5] else "counter:+1/+1")
        line = line[:q.start()] + line[q.end():]
    if m := re.search(r" without flying(?= (?:enters|dies|attacks))", line):  # Luminous Broodmoth: "a creature you control without flying dies"
        line = line.replace(m[0], "", 1)
        qualifier = "no_flying"
    if m := re.search(r" that targets only (?:this creature|CARDNAME)", line):  # Mirrorwing Dragon, Zada: about the spell's targets
        line = line.replace(m[0], "")
        qualifier = "targets_only_source"
    if " with mana value equal to the number of charge counters on this artifact" in line:  # Chalice of the Void
        line = line.replace(" with mana value equal to the number of charge counters on this artifact", "")
        qualifier = "mv_is_charge"
    if " that targets a modified permanent you control" in line:  # Pearl-Ear: about the spell's targets
        line = line.replace(" that targets a modified permanent you control", "")
        qualifier = "targets_modified"
    if m := _WATCHES["cast"].fullmatch(line):
        caster = {"you cast or copy": "you", "you cast": "you", "a player casts": "player",
                  "an opponent casts": "opponent"}[m[1].lower()]
        nth = {"first": 1, "second": 2, "third": 3}.get((m[3] or "").lower(), 0)
        origin = (m[6] or "").strip()
        watch = Watch(m[4].lower(), other=(m[2] or "").lower() == "another", caster=caster, nth_each_turn=nth,
                      with_copy=m[1].lower() == "you cast or copy", mv_at_least=int(m[5] or 0),
                      from_hand=origin in ("from your hand", "from their hand"), qualifier=qualifier,
                      not_starting_deck=origin == "that isn't from your starting deck",
                      from_zone="graveyard" if "graveyard" in origin else "not_hand" if "other than" in origin
                      else "exile" if origin == "from exile" else "")  # Nalfeshnee
        return "cast", watch, m[7]
    if m := _WATCHES["card_to_graveyard"].fullmatch(line):
        return "card_to_graveyard", Watch(m[1].lower(), yours=True), m[2]
    if m := _WATCHES["sacrifice"].fullmatch(line):  # Tireless Tracker: "Whenever you sacrifice a Clue"
        return "sacrifice", Watch(m[1].lower(), yours=True), m[2]
    if qualifier and (m := _WATCHES["creature_attacks"].fullmatch(line)):  # "a creature you control with power 2 or less attacks"
        return "creature_attacks", Watch("creature", yours=True, qualifier=qualifier), m[1]
    if m := _TRIBE_ATTACKS.fullmatch(line):  # Utvara Hellkite, Atarka: "Whenever a Dragon you control attacks, ..."
        return "creature_attacks", Watch(m[1].lower(), yours=True), m[2]
    if m := _WATCHES["combat_damage_dealt"].fullmatch(line):
        kind = m[2].lower()
        if kind.startswith("nontoken"):  # Impostor Syndrome: "Whenever a nontoken creature you control deals combat damage to a player"
            return "combat_damage_dealt", Watch("creature", yours=True, nontoken=True, batch=m[1].lower() == "one or more"), m[3]
        batch = m[1].lower() == "one or more"
        if kind.startswith("legendary"):  # Vraska Joins Up: "Whenever a legendary creature you control deals combat damage to a player"
            kind = "legendary creature"
        elif batch:  # "one or more Dragons": what each of them is, a Dragon (Alela, Anowon, Parapet Thrasher)
            kind = " or ".join(_singular(part) for part in kind.split(" or "))
        return "combat_damage_dealt", Watch(kind, yours=True, batch=batch), m[3]
    if m := _WATCHES["plus_counters_put_on"].fullmatch(line):  # x is how many were put (Shalai and Hallar: "that much damage")
        return "plus_counters_put_on", Watch(m[2].lower(), other=m[1].lower() == "another", yours=True), m[3]
    if m := _WATCHES["expend"].fullmatch(line):
        return "expend", Watch("expend", yours=True, expend=int(m[1])), m[2]
    for event in ("permanent_enters", "creature_dies", "permanent_leaves", "permanent_taps", "permanent_to_graveyard"):
        if m := _WATCHES[event].fullmatch(line):
            self_or_other, another, kind = m[1], m[2], m[3].lower()
            under = m[5] if event == "permanent_enters" else None
            own_graveyard = event == "permanent_to_graveyard" and m[5] is not None  # Nether Traitor: "into your graveyard"
            yours = m[4] == " you control" or under == " under your control" or own_graveyard
            theirs = m[4] == " an opponent controls" or under == " under an opponent's control"
            if kind == "enchanted creature":  # Hateful Eidolon: a creature, with an Aura on it
                kind, qualifier = "creature", qualifier or "enchanted"
            elif kind == "legendary creature":  # Ratadrabik of Urborg: "Whenever another legendary creature you control dies"
                kind, qualifier = "creature", qualifier or "legendary"
            watch = Watch(kind.removeprefix("nontoken "), other=bool(another) and not self_or_other,
                          yours=yours, nontoken=kind.startswith("nontoken"), theirs=theirs, qualifier=qualifier)
            return event, watch, m[len(m.groups())]
    return None


_RETURN_EXILED = re.compile(rf"When(?:ever)? {_SELF} leaves the battlefield, return the exiled card to (?:the "
                            r"battlefield under its owner's control|(its owner's hand))\.", re.I)  # (Mesmeric Fiend: to the hand)


_OPENING_HAND = "If this card is in your opening hand, you may begin the game with it on the battlefield."
_OPENING_HAND_LUCK = ("If this card is in your opening hand and you're not the starting player, you may begin the game with CARDNAME on the "
                      "battlefield with a luck counter on it. If you do, exile a card from your hand.")  # Gemstone Caverns


def is_opening_hand_line(line: str) -> bool:
    """Leyline of the Void: the card may start the game on the battlefield (the game offers it after the mulligans)."""
    return line in (_OPENING_HAND, _OPENING_HAND_LUCK)


@lru_cache(maxsize=None)
def begins_with_luck(card: Card) -> bool:
    """Gemstone Caverns: only for a player who doesn't start, with a luck counter, and a card of the hand exiled."""
    return _OPENING_HAND_LUCK in rules_lines(card)


@lru_cache(maxsize=None)
def begins_on_battlefield(card: Card) -> bool:
    return any(is_opening_hand_line(line) for line in rules_lines(card))


def is_return_exiled_line(line: str) -> bool:
    """The second half of Oblivion Ring: the engine returns the exiled card when the source leaves."""
    return _RETURN_EXILED.fullmatch(line) is not None


_ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}


_CHAPTER = re.compile(r"((?:I|II|III|IV|V|VI|VII)(?:, (?:I|II|III|IV|V|VI|VII))*) \u2014 (.+)")


@lru_cache(maxsize=None)
def saga_chapters(card: Card) -> dict[int, tuple[tuple, str]]:
    """A Saga's chapters: number -> (its effects, the line it is printed on). All or nothing: if any chapter isn't
    understood the Saga gets none, so it never does half of what it says."""
    found: dict[int, tuple[tuple, str]] = {}
    if "Saga" not in card.type_line:
        return found
    for line in rules_lines(card):
        if m := _CHAPTER.fullmatch(line):
            effects = _parse(_split_sentences(m[2]))
            if not effects:
                return {}
            for numeral in m[1].split(", "):
                found[_ROMAN[numeral]] = (tuple(effects), line)
    return found


@lru_cache(maxsize=None)
def triggered_abilities(card: Card) -> tuple[TriggeredAbility, ...]:
    """The triggered abilities on a permanent whose effects are all understood."""
    abilities = _triggered_abilities(card)
    for number, (effects, line) in saga_chapters(card).items():  # a lore counter makes the chapter trigger
        abilities.append(TriggeredAbility(f"chapter_{number}", effects, False, line))
    lines = rules_lines(card)
    for number, line in enumerate(lines):  # Backup N gives the abilities written below it
        if m := _BACKUP.fullmatch(line):
            abilities.append(TriggeredAbility("enters", (Backup(int(m[1]), "\n".join(lines[number + 1:])),), False, line))
        if _OFFSPRING_LINE.fullmatch(line):  # CR 702.175a: if the extra cost was paid, a 1/1 copy of it enters with it
            abilities.append(TriggeredAbility("enters", (CopySelfToken(one_by_one=True),), False, line, condition=Condition("kicked")))
        if _SQUAD_LINE.fullmatch(line):  # CR 702.157a: a token copy of it for each time its squad cost was paid
            abilities.append(TriggeredAbility("enters", (CopySelfToken(per_kick=True),), False, line, condition=Condition("kicked")))
        if m := _HIDEAWAY.fullmatch(line):
            abilities.append(TriggeredAbility("enters", (Hideaway(int(m[1])),), False, line))
        if VANISHING.fullmatch(line):  # its time counters come with it as it enters (statics.enters_with_counters)
            abilities.append(TriggeredAbility("upkeep", (Vanish(),), False, line))
        if (m := AFTERLIFE.fullmatch(line)) and (n := int(m[1])) in _AFTERLIFE_COUNT:  # CR 702.135a
            tokens = _parse([f"Create {_AFTERLIFE_COUNT[n]} 1/1 white and black Spirit creature token{'s' if n > 1 else ''} with flying."])
            abilities.append(TriggeredAbility("dies", tuple(tokens or ()), False, line))
        if m := _FIREBENDING.fullmatch(line):  # CR 702.189a: the mana stays until end of combat
            abilities.append(TriggeredAbility("attacks", (Firebend(int(m[1])),), False, line))
        if line == "Battle cry":  # CR 702.91a
            abilities.append(TriggeredAbility("attacks", tuple(_parse(["Each other attacking creature gets +1/+0 until end of turn."]) or ()),
                                              False, line))
        if FADING.fullmatch(line):  # its fade counters come with it as it enters (statics.enters_with_counters)
            abilities.append(TriggeredAbility("upkeep", (Fade(),), False, line))
    for line in rules_lines(card):  # persist and undying are keywords that come back from the graveyard
        words = {word.strip().lower() for word in line.split(",")}
        if "exploit" in words:  # CR 702.110: when it enters, you may sacrifice a creature
            abilities.append(TriggeredAbility("enters", (Exploit(),), False, "Exploit"))
        if "prowess" in words:  # whenever you cast a noncreature spell, this gets +1/+1 until end of turn
            abilities.append(TriggeredAbility("cast", (PumpSource(Modifier(1, 1)),), False, "Prowess",
                                              Watch("noncreature spell", caster="you")))
        if "extort" in words:  # whenever you cast a spell, you may pay {W/B}: each opponent loses 1 life and you gain that much
            abilities.append(TriggeredAbility("cast", (MayPay("{W/B}", Drain(1)),), False, "Extort", Watch("spell", caster="you")))
        if "exalted" in words:  # whenever a creature you control attacks alone, that creature gets +1/+1 until end of turn
            abilities.append(TriggeredAbility("attack_alone", (OnSubject(PumpSource(Modifier(1, 1))),), False, "Exalted"))
        for word in words:  # Bushido N, Afflict N, Rampage N: abilities of blocking and being blocked
            if m := _BLOCK_KEYWORD.fullmatch(word):
                n = int(m[2])
                if m[1] == "bushido":
                    abilities += [TriggeredAbility(event, (PumpSource(Modifier(n, n)),), False, word.capitalize())
                                  for event in ("blocks", "becomes_blocked")]
                elif m[1] == "afflict":
                    abilities.append(TriggeredAbility("becomes_blocked", (PlayerLosesLife(n),), False, word.capitalize()))
                else:  # rampage: +N/+N for each creature blocking it beyond the first (the trigger carries that number)
                    abilities.append(TriggeredAbility("becomes_blocked", (PumpSourceX(n, n),), False, word.capitalize()))
        if "living weapon" in words:
            abilities.append(TriggeredAbility("enters", (LivingWeapon(),), False, "Living weapon"))
        if "job select" in words:  # the same, with a 1/1 colorless Hero (Black Mage's Rod)
            abilities.append(TriggeredAbility("enters", (LivingWeapon(hero=True),), False, "Job select"))
        if "for mirrodin!" in words:  # CR 702.163a: the same, with a 2/2 red Rebel (Kemba's Banner)
            abilities.append(TriggeredAbility("enters", (LivingWeapon(rebel=True),), False, "For Mirrodin!"))
        for keyword, counter in (("persist", "-1/-1"), ("undying", "+1/+1")):
            if keyword in words:
                abilities.append(TriggeredAbility("dies", (ReturnWithCounter(counter),), False, line,
                                                  condition=Condition("no_counter", what=counter)))
    if any(is_return_exiled_line(line) for line in rules_lines(card)):
        # Two-trigger wording: the enters-the-battlefield exile lasts until this permanent leaves (a card exiled from a hand goes back
        # to its owner's hand: Mesmeric Fiend).
        abilities = [
            dataclasses.replace(a, effects=tuple(ExileUntilLeaves(e.target, e.another) if isinstance(e, Exile)
                                                 else dataclasses.replace(e, until_leaves=True) if isinstance(e, TargetChooseDiscard) and e.exile
                                                 else e for e in a.effects))
            if a.event == "enters" else a
            for a in abilities]
    return tuple(abilities)


_TRIGGERS_ONCE = " This ability triggers only once each turn."


_BACKUP = re.compile(r"Backup (\d+)")


_BLOCK_KEYWORD = re.compile(r"(bushido|afflict|rampage) (\d+)")


_HIDEAWAY = re.compile(r"Hideaway (\d+)")
_AFTERLIFE_COUNT = {1: "a", 2: "two", 3: "three"}
AFTERLIFE = re.compile(r"Afterlife (\d+)")  # CR 702.135a: when it dies, N 1/1 white and black Spirit tokens with flying
FADING = re.compile(r"Fading (\d+)")  # CR 702.32a: the counters are statics.enters_with_counters', the upkeep trigger here
VANISHING = re.compile(r"Vanishing (\d+)")  # CR 702.63a: the counters are statics.enters_with_counters', the upkeep trigger here

_OFFSPRING_LINE = re.compile(r"Offspring (?:\{[^}]+\})+")
_SQUAD_LINE = re.compile(r"Squad (?:\{[^}]+\})+")
_FIREBENDING = re.compile(r"Firebending (\d+)")


_PAY_TO_RETURN = re.compile(r"you may pay ((?:\{[^}]+\})+)\. If you do, return this card from your graveyard to the "
                            r"battlefield\.", re.I)


_MAY_PAY_THEN = re.compile(r"you may pay ((?:\{[^}]+\})+)\. If you do, (.+)", re.I)


_MAY_PAY_COUNTER = re.compile(r"you may pay ((?:\{[^}]+\})+)\. If you do, put a \+1/\+1 counter on it\. If it's an? ([A-Z][a-z]+), put two \+1/\+1 "
                              r"counters on it instead\.", re.I)  # Emiel the Blessed


_MAY_PAY_LOOT = re.compile(r"you may pay ((?:\{[^}]+\})+) and discard a card\. If you do, draw a card\.", re.I)


_ENDURING = re.compile(r"if it was a creature, return it to the battlefield under its owner's control\. It's an enchantment\.", re.I)


_SYLVAN_BODY = re.compile(r"you may draw two additional cards\. If you do, choose two cards in your hand drawn this turn\. "
                         r"For each of those cards, pay (\d+) life or put the card on top of your library\.", re.I)


_YURIKO_BODY = ("reveal the top card of your library and put that card into your hand. Each opponent loses life equal to that card's mana value.")


_RAGAVAN_BODY = ("create a Treasure token and exile the top card of that player's library. Until end of turn, you may cast that card.")


_MAY_HAVE = re.compile(r"^you may have ((?:this|target) [^,.]+?|CARDNAME|it|that \w+) (deal|lose|become|gain|get|fight) ", re.I)
_THIRD_PERSON = {"deal": "deals", "lose": "loses", "become": "becomes", "gain": "gains", "get": "gets", "fight": "fights"}


def _trigger_body(rest: str) -> tuple[list | None, bool, bool, Condition | None]:
    """The part of a trigger after its event: (effects, or None if not understood; "you may";
    "only once each turn"; an intervening "if" clause)."""
    rest = _SACRIFICED_POWER.sub(r"\1the sacrificed creature's power", rest)
    if _ENDURING.fullmatch(rest):
        return [ReturnSelfAsEnchantment()], False, False, None
    if m := _SYLVAN_BODY.fullmatch(rest):
        return [SylvanLibrary(int(m[1]))], False, False, None
    if rest == "if it's not suspected, you may suspect it.":  # Rubblebelt Braggart: an intervening "if" (CR 603.4), checked as it triggers
        return [MaySuspectSelf()], False, False, Condition("source_not_suspected")
    if rest == _YURIKO_BODY:
        return [RevealTopToHandDrain()], False, False, None
    if rest == _RAGAVAN_BODY:
        return [CreateTokens(1, TREASURE), ExileTopOfThatPlayerMayCast()], False, False, None
    if m := _PAY_TO_RETURN.fullmatch(rest):
        return [PayToReturnSelf(m[1])], False, False, None
    if m := _MAY_PAY_COUNTER.fullmatch(rest):
        return [MayPayCountersOnSubject(m[1], m[2].capitalize())], False, False, None
    if m := _MAY_PAY_LOOT.fullmatch(rest):
        return [MayPayLoot(m[1])], False, False, None
    if m := _MAY_PAY_THEN.fullmatch(rest):
        inner = _parse(_split_sentences(m[2][:1].upper() + m[2][1:]))
        if inner and len(inner) == 1 and binding(inner[0]) != PREVIOUS_TARGET:
            return [MayPay(m[1], inner[0])], False, False, None
        return None, False, False, None
    condition = None
    if m := re.fullmatch(r"(.+?) if (none of those creatures attacked you|you've gained \d+ or more life this turn)\.?", rest):  # Firemane Commando
        rest, condition = m[1] + ".", _condition(m[2])
    elif rest.startswith("if ") and ", " in rest:
        text, rest = rest[3:].split(", ", 1)
        condition = _condition(text)
        if condition is None:
            return None, False, False, None
    if _MODAL_INLINE.fullmatch(rest):
        return _parse_modal_inline(rest), False, False, condition
    if m := _MODAL_DIFFERENT.fullmatch(rest):  # Shadrix Silverquill
        modal = _parse_modal("two", ["\u2022 " + part for part in m[1].removeprefix("\u2022 ").split(" \u2022 ")])
        if modal is None:
            return None, False, False, None
        different = tuple(tuple(dataclasses.replace(e, distinct=True) if hasattr(e, "distinct") else e for e in mode)
                          for mode in modal[0].modes)
        return [dataclasses.replace(modal[0], modes=different, optional=True)], False, False, condition
    once = rest.endswith(_TRIGGERS_ONCE)
    rest = rest.removesuffix(_TRIGGERS_ONCE)
    rest = _MAY_HAVE.sub(lambda m: f"you may {m[1]} {_THIRD_PERSON[m[2].lower()]} ", rest, count=1)  # "you may have this creature deal 1 damage ..."
    optional = rest.lower().startswith("you may ")
    if optional and re.match(r"you may (?:(?:discard|sacrifice|remove) [^.]*|exile an? (?:black )?creature card(?: other than this card)? from your graveyard)\. If you do, "
                             r"|you may discard a card\. When you do, "  # Inti: the discard asks for itself (MayDiscardThen)
                             r"|you may sacrifice another creature\. When you do, "  # Ziatora: the sacrifice asks for itself (MaySacrificeThen)
                             r"|you may mill \w+ cards\. Then if ", rest, re.I):
        optional = False  # "you may discard a card. If you do, draw a card" is one effect that asks for itself (see _merge_loot); Cemetery Tampering
    else:
        rest = rest[len("you may "):] if optional else rest
    return _parse(_split_sentences(rest[:1].upper() + rest[1:])), optional, once, condition


_MANA_SPENT = re.compile(r"the amount of mana spent to cast that spell", re.I)


_SAME_NAME = re.compile(r"with the same name as that spell", re.I)  # Aven Shrine


_SPELL_MV = re.compile(r"that spell's mana value", re.I)


_PAY_OR_WALKERS = re.compile(r"they may pay \{(\d+)\}\. If they don't, creatures they control can't attack ((?-i:[A-Z][a-z]+))s you control this "
                             r"turn\.", re.I)  # Jace, Multiverse Architect
_MAY_PAY_OR = re.compile(r"(?:that player|they) may pay ((?:\{[^}]+\})+)\. If (?:the player doesn't|they don't), (.+)")  # Wandering Archaic: "they"


_UNLESS_PAYS = re.compile(r"(.+?) unless that player pays ((?:\{[^}]+\})+)\.?", re.I)


# Phrases whose "it" is not the permanent that set the trigger off: the card a search finds, the creature just targeted.
_CAST_IT = re.compile(r"\bfor as long as it remains exiled\b|\bas though it were mana\b|\bto cast it\.$"  # Cunning Rhetoric: the card
                      r"|\bIf it's an? \w+ creature card, you may cast that card\b"  # Rundvelt Hordemaster: the exiled card
                      r"|\bYou may cast it without paying its mana cost if it's a spell with lesser mana value\. If you don't cast it, put "
                      r"it into your hand\."  # Rashmi: "it" is the revealed card
                      r"|\bWhen you next cast [^.]+, copy that spell\b"  # Sword of Wealth and Power: the next spell
                      r"|\breturn that spell to its owner's hand\b|\bcopy that spell, and you may choose new targets\b"  # Krark: the spell cast
                      r"|\bIf that spell would be put into your graveyard, exile it instead\.", re.I)  # Sword of Once and Future: the spell cast this way
_PUT_IT = re.compile(r"\bif it has greater power or toughness than (?:this creature|CARDNAME)\b"

                     r"|\bWhen you do, if it has \w+ or more [a-z+/-]+ counters on it\b"  # Earthbender Ascension: "it" is the source, as the sentence before said
                     r"|\bThen if there are \w+ or more [a-z+/-]+ counters on it, you may remove those counters and transform it\b"  # Primal Amulet: the source
                     r"|\btarget [^.]*\. It gains [^.]*\."  # "... on target creature you control. It gains trample until end of turn.": the target
                     r"|\bsearch your library for [^.]*?, (?:reveal (?:it|them), )?put (?:it|that card|them) (?:onto|into)\b"
                     r"|\bfrom among them and put it into your hand\b"  # Adaptive Omnitool: the card revealed
                     r"|\btap up to one target creature and goad it\b|\btap (?:[^.]*? )?target [^.]*? and put \w+ stun counters? on it\b|\bif that enchantment is an Aura, you may attach it to the token\b|\bif you don't, put it into your hand\b|\bthat player copies that spell for each other creature they control that the spell could target\b|\bexcept it has [a-z]+\b|\bexile it\. If you do, create a token that's a copy of it\b"
                     r"|\bexiles the top card of their library\. If it's a nonland card, you may cast it\b"  # Mind's Dilation: the exiled card
                     r"|\bthat player exiles it, then exiles cards from the top of their library until they exile a card that shares a card "
                     r"type with it\b", re.I)  # Possibility Storm: the spell, which the trigger carries


_TOKEN_HAS = re.compile(r'(?:It has|They have|with) "[^"]*"\.?')  # a token's own ability: its "it" is the token (Weapons Manufacturing)


_AURAS_ON_IT = re.compile(r"that was attached to it", re.I)  # Hateful Eidolon: "it" is only the creature that died


_HENGE_BODY = "put a +1/+1 counter on it and draw a card."


_SUBJECT_DAMAGES_EACH = re.compile(r"that creature deals (\d+) damage to each opponent\.", re.I)  # Ingris Stingerquill: the attacker deals it
_SUBJECT_DRAW_OR_COUNTERS = re.compile(r"draw a card if its power is (\d+) or greater\. Otherwise, put (two|three) \+1/\+1 counters on it\.")  # Tribute to the World Tree
_RETURN_DEAD_WITH_COUNTER = re.compile(r"return it to the battlefield under its owner's control with an? (flying|\+1/\+1) counter on it\.")  # Luminous Broodmoth
_SUBJECT_DAMAGES_BY_POWER = "it deals damage equal to its power to any target."  # Warstorm Surge, Be'lakor: the creature that entered deals it


_SELF_THEN_IT = re.compile(r"((?:this (?:creature|artifact|enchantment|permanent|land|planeswalker|equipment|vehicle|aura|saga|battle)|CARDNAME)\b[^.]*\.) (?:If you do, it|It)\b")  # "Put a +1/+1 counter on this creature. It gains flying.": the "It" is that creature, not the permanent that set the trigger off (The Irencrag: "If you do, it gains ...")
_STILL_A_LAND = re.compile(r"It's still an? (?:land|artifact)\.|as though it didn't have defender")  # the "it" of these is the ability's own creature


_NTH_TIME_IT = re.compile(r"\bIf it's the (?:second|third) time\b|resolved this turn, double the number of \+1/\+1 counters on it instead"
                          r"|\bIf it is an? (?:Plains|Island|Swamp|Mountain|Forest),", re.I)  # Emeria Shepherd, Koth: "If that land is a Mountain,"


def _event_body(rest: str, subject_ok: bool, player_ok: bool) -> tuple[list | None, bool, bool, Condition | None]:
    """Like _trigger_body for a trigger about another object or player. "It" means the permanent that set it off
    (only if every effect is about "it"), "that player" / "they" the player who did it (only for effects that
    target a player); where neither can be pointed at, the line isn't understood."""
    about_player = False
    if subject_ok and rest == _CONTRACT_BODY:  # Contract: both sentences are about the enchanted creature
        return [ContractAttack()], False, False, None
    if subject_ok and rest == _HENGE_BODY:  # The Great Henge: a counter on the creature, and a card for you
        return [OnSubject(PutCountersOnSource(1, "+1/+1")), Draw(1)], False, False, None
    if subject_ok and (m := _SUBJECT_DAMAGES_EACH.fullmatch(rest)):
        return [SubjectDamagesEachOpponent(int(m[1]))], False, False, None
    if subject_ok and (m := _RETURN_DEAD_WITH_COUNTER.fullmatch(rest)):
        return [ReturnDeadToBattlefield(True, counter=m[1])], False, False, None
    if subject_ok and (m := _SUBJECT_DRAW_OR_COUNTERS.fullmatch(rest)):
        return [DrawOrCountersByPower(int(m[1]), {"two": 2, "three": 3}[m[2]])], False, False, None
    if subject_ok and rest == _SUBJECT_DAMAGES_BY_POWER:
        return [DefineX(Amount("subject_power")), DamageFromSubject("X", "any")], False, False, None
    if subject_ok and not player_ok and re.search(r"\bits controller (loses|gains|draws|discards|mills)\b", rest, re.I):
        # "Whenever enchanted creature attacks, its controller loses 2 life and you gain 2 life."
        rewritten = re.sub(r"\bits controller (loses|gains|draws|discards|mills)\b", r"target player \1", rest, flags=re.I)
        effects, optional, once, condition = _trigger_body(rewritten)
        if effects is None:
            return None, False, False, None
        return ([OnSubjectController(e) if getattr(e, "target", None) == "player" else e for e in effects],
                optional, once, condition)
    if player_ok and (m := _PAY_OR_WALKERS.fullmatch(rest)):  # (before "they" becomes "that player")
        return [PayOrCantAttackWalkers(f"{{{m[1]}}}", m[2])], False, False, None
    if player_ok and (m := _MAY_PAY_OR.fullmatch(rest)):  # "that player may pay {2}. If the player doesn't, you create ..."
        rest = f"{re.sub('^you (?!may )', '', m[2].rstrip('.'))} unless that player pays {m[1]}."  # ("you may copy": stays optional)
    if player_ok:  # before "that creature" becomes "it": "that creature's controller" names the player who controls it
        before = rest
        for pattern, replacement in _PLAYER_PRONOUNS[:2]:
            rest = pattern.sub(replacement, rest)
        about_player = rest != before
    rest = _SACRIFICED_POWER.sub(r"\1the sacrificed creature's power", rest)  # before "that creature" becomes "it"
    rest = _THAT_CREATURE.sub("it", rest)
    if player_ok and (m := re.fullmatch(r"(.+?) unless that player pays \{X\}, where X is this creature's power\.", rest, re.I)):  # Esper Sentinel
        effects, optional, once, condition = _trigger_body(m[1] + ".")
        if effects is None or any(target_kind(e) or binding(e) in CONTEXT_BINDINGS for e in effects):
            return None, False, False, None
        return [UnlessPays(tuple(effects), "", cost_power=True)], optional, once, condition
    if player_ok and (m := _UNLESS_PAYS.fullmatch(rest)):
        effects, optional, once, condition = _trigger_body(m[1] + ".")
        if effects is None or any(target_kind(e) or binding(e) in CONTEXT_BINDINGS for e in effects):
            return None, False, False, None
        return [UnlessPays(tuple(effects), m[2])], optional, once, condition
    if player_ok:
        replaced = rest
        for pattern, replacement in _PLAYER_PRONOUNS:
            replaced = pattern.sub(replacement, replaced)
        about_player, rest = about_player or replaced != rest, replaced
    # "the amount of mana spent to cast that spell" is an amount the trigger carries, not an effect on the spell.
    # (a created token's own ability, "It has "Sacrifice this token: Add {C}."", is about the token, not the creature that died)
    without_token_ability = _AURAS_ON_IT.sub("", _TOKEN_HAS.sub("", rest) if re.search(r"\btokens?\b", rest, re.I) else rest)
    without_token_ability = _SELF_THEN_IT.sub(r"\1 This", without_token_ability)
    without_token_ability = _STILL_A_LAND.sub("", without_token_ability)  # "It's still a land." closes an Animate; it is not about the subject
    without_token_ability = _UNIQUE_NAME_IF.sub("", _NTH_TIME_IT.sub("", without_token_ability))  # Omnath, Scythecat Cub: "it" is the time, or the creature targeted;
    # Emeria Shepherd, Koth: the land is only looked at, by the condition (subject_land_type)
    about_subject = re.search(r"\bit\b|\bthat spell\b", _CAST_IT.sub("", _PUT_IT.sub("", _MANA_SPENT.sub("", _SPELL_MV.sub("", _SPELL_COLORS.sub("", _SAME_NAME.sub("", without_token_ability)))))), re.I) is not None
    copies_spell = re.match(r"(?:you may )?(?:you may pay (?:\{[^}]+\})+\. If you do, )?copy (it|that spell)(?: for each [^.]*|, except the copy isn't legendary)?\.", rest,
                            re.I) is not None  # Codie: "it" is the spell cast (Mirari: after a payment; Thousand-Year Storm: so many times)
    copies_spell = copies_spell or re.fullmatch(r"that player copies it and may choose new targets for the copy\.", rest, re.I) is not None  # Bonus Round
    copies_spell = copies_spell or re.fullmatch(r"(?:if no (?:colored )?mana was spent to cast it, )?counter that spell\.(?: This ability triggers only once each turn\.)?", rest, re.I) is not None  # Vexing Bauble, Void Mirror, Chalice
    effects, optional, once, condition = _trigger_body(rest)
    if effects is None:
        return None, False, False, None
    if about_subject and any(isinstance(e, CreateTokens) and e.counters for e in effects) \
            and not any(binding(e) in (SOURCE, PREVIOUS_TARGET) for e in effects):
        about_subject = False  # the "it" was the new token of "Create a ... token. Put X counters on it." (Deekah)
    if about_subject and len(effects) == 1 and isinstance(effects[0], (Modal, MayDiscardThen)):
        about_subject = False  # Breeches: "• Exile the top card of your library. You may play it this turn.": the mode's own "it"
        # (Inti: "When you do, put a +1/+1 counter on target attacking creature. It gains trample ...": the creature given counters)
    if about_subject and subject_ok and _SUBJECT_DEALS.match(rest) and not any(  # Dragon Tempest: "it deals X damage to any target": the
            isinstance(e, DefineX) and e.amount.kind == "source_power" for e in effects):  # creature that set it off is the source (not
        effects = [DamageFromSubject(e.amount, e.target) if isinstance(e, Damage) else e for e in effects]  # with "its power", the source's)
    if about_subject and not subject_ok and not copies_spell:
        return None, False, False, None
    if copies_spell and not subject_ok:
        return effects, optional, once, condition
    if about_player:
        aimed = [getattr(e, "target", None) in ("player", "opponent", "any") for e in effects]
        # An effect not about "that player" (Knights of the Black Rose: "... and you gain 2 life") may share the line.
        if not any(aimed) or any(not a and (target_kind(e) or binding(e) in (PLAYER, SUBJECT))
                                 for a, e in zip(aimed, effects)):
            return None, False, False, None
        effects = [OnPlayer(e) if a else e for a, e in zip(aimed, effects)]
    elif about_subject and effects and isinstance(effects[0], FightSourceFirst):  # Frontier Siege: "you may have it fight ...": the creature
        effects = [FightSubjectFirst(), *effects[1:]]  # that set the trigger off fights, not the source
    elif about_subject:  # (a flip and the X it counts touch no permanent: Mirror March)
        if any(isinstance(e, Conditional) and e.condition.kind == "source_counters_at_least" for e in effects):
            return None, False, False, None  # Grasping Shadows: "counters on it" is the source, so "it" is not only the subject
        if not all(binding(e) in (SOURCE, SUBJECT, SOURCE_AND_SUBJECT, DEAD_SUBJECT) or isinstance(e, (FlipUntilLose, DefineX))
                   for e in effects):
            return None, False, False, None
        effects = [OnSubject(e) if binding(e) == SOURCE else e for e in effects]
    return effects, optional, once, condition


_SUBJECT_DEALS = re.compile(r"(?:it|that creature) deals ", re.I)


_UNIQUE_NAME_IF = re.compile(r"^if it doesn't have the same name as another creature you control or a creature card in your graveyard, ",
                             re.I)  # Guardian Project: the creature is only looked at, by the condition (subject_unique_name)


_COMPOUND_TRIGGER = re.compile(r"(When|Whenever) ([^,]+?) and whenever ([^,]+), (.+)")
_ENTERS_OR_LEAVES = re.compile(r"(When|Whenever) (this [a-z]+|CARDNAME) enters or leaves the battlefield, (.+)")  # Cryogen Relic
_COMPOUND_STEP_TRIGGER = re.compile(r"(When|Whenever) ([^,]+?) and at the beginning of ([^,]+), (.+)")  # Obsessive Pursuit


_UNBOUND_COPY = re.compile(r"Whenever you cast an instant or sorcery spell or activate an ability, if that spell's mana cost or that "
                           r"ability's activation cost contains \{X\}, copy that spell or ability\. You may choose new targets for "
                           r"the copy\.")


def _split_compound_trigger(line: str) -> list[tuple[str, str]]:
    """ "When this creature enters and whenever one or more tokens you control enter, <effect>" (or "... and at the beginning of your
    upkeep, <effect>") is two triggers with the same effect; each is read as a line of its own, as (line to read, the card's own line)."""
    if _UNBOUND_COPY.fullmatch(line):  # Unbound Flourishing: one sentence for a spell and for an ability
        return [("Whenever you cast an instant or sorcery spell with {X} in its mana cost, copy that spell. You may choose new targets "
                 "for the copy.", line),
                ("Whenever you activate an ability with {X} in its activation cost, copy that ability. You may choose new targets for "
                 "the copy.", line)]
    if m := _COMPOUND_TRIGGER.fullmatch(line):
        return [(f"{m[1]} {m[2]}, {m[4]}", line), (f"Whenever {m[3]}, {m[4]}", line)]
    if m := _ENTERS_OR_LEAVES.fullmatch(line):
        return [(f"{m[1]} {m[2]} enters, {m[3]}", line), (f"{m[1]} {m[2]} leaves the battlefield, {m[3]}", line)]
    if m := _COMPOUND_STEP_TRIGGER.fullmatch(line):
        return [(f"{m[1]} {m[2]}, {m[4]}", line), (f"At the beginning of {m[3]}, {m[4]}", line)]
    return [(line, line)]


def _triggered_abilities(card: Card) -> list[TriggeredAbility]:
    abilities = []
    for raw in _rules_text(card).splitlines():
        parts = [_trigger_part(line, text) for line, text in _split_compound_trigger(raw.strip())]
        # A line that is several triggers ("When this enters and whenever an opponent draws ...") works only if every one of them
        # is understood: half of what it says is not what the card does (and the audit must not call it playable).
        if len(parts) > 1 and any(not found for found in parts):
            continue
        for found in parts:
            abilities.extend(found or ())
    return abilities


# What a spell's delayed ability can watch the creature it targeted do (Game._remembered): "Whenever that creature deals combat damage to a
# player or planeswalker this turn, draw that many cards." The values are the kinds of hit that set it off.
_REMEMBERED_EVENTS = (
    ("deals combat damage to a player or planeswalker", frozenset({"combat_player", "combat_planeswalker"})),
    ("deals combat damage to a player", frozenset({"combat_player"})),
    ("deals combat damage", frozenset({"combat_player", "combat_planeswalker", "combat_creature"})),
    ("deals damage", frozenset({"damage"})),
    ("attacks one of your opponents", frozenset({"attacks_opponent"})),
    ("attacks the monarch", frozenset({"attacks_monarch"})),
)
_REMEMBERED = re.compile(r"(?:until end of turn, w|w)henever (?:that creature|it) (" + "|".join(re.escape(e) for e, _ in _REMEMBERED_EVENTS)
                         + r")(?: this turn)?, (.+)", re.I)


def remembered_ability(sentence: str) -> tuple[TriggeredAbility, frozenset[str]] | None:
    """The delayed ability of a sentence about the creature the spell or ability before it targeted ("Whenever that creature deals combat
    damage to a player this turn, ..."), and the kinds of hit that set it off; None if it isn't one or the rest isn't understood."""
    match = _REMEMBERED.fullmatch(sentence)
    if not match:
        return None
    effects, optional, once, condition = _event_body(match[2], True, False)
    if effects is None:
        return None
    kinds = next(kinds for event, kinds in _REMEMBERED_EVENTS if event == match[1].lower())
    return TriggeredAbility("remembered", tuple(effects), optional, sentence, once_per_turn=once, condition=condition), kinds


_FROM_LIBRARY = FROM_LIBRARY


def _from_library(bare: str, text: str) -> list[TriggeredAbility] | None:
    """Narcomoeba: "When this card is put into your graveyard from your library, you may put it onto the battlefield." and Creeping
    Chill's "you may exile it. If you do, ...": "it" is the card, in the graveyard."""
    body = _FROM_LIBRARY.fullmatch(bare)[1]  # type: ignore[index]
    if body == "you may put it onto the battlefield.":
        return [TriggeredAbility("library_to_graveyard", (ReturnThisFromGraveyard(),), True, text)]
    if (m := re.fullmatch(r"you may exile (?:it|CARDNAME)\. If you do, (.+)", body)) and (inner := _parse(_split_sentences(m[1][:1].upper() + m[1][1:]))):
        return [TriggeredAbility("library_to_graveyard", (ExileThisFromGraveyardThen(tuple(inner)),), True, text)]
    return None


_DO_THIS_ONCE = " Do this only once each turn."


def _trigger_part(line: str, text: str) -> list[TriggeredAbility] | None:
    """The triggered abilities one line (or one half of a compound line) is: [] if it is not a trigger, None if it is
    one that isn't fully understood."""
    found = _one_trigger_part(line, text)
    if found is None and line.endswith(_DO_THIS_ONCE):  # it triggers each time; once done, not again this turn
        found = _one_trigger_part(line.removesuffix(_DO_THIS_ONCE), text)
        return [dataclasses.replace(a, once_if_done=True) for a in found] if found else None
    return found


def _one_trigger_part(line: str, text: str) -> list[TriggeredAbility] | None:
    bare = _ABILITY_WORD.sub("", line)  # patterns read the line without "Council's dilemma — "; its text stays whole
    if _FROM_LIBRARY.fullmatch(bare):
        return _from_library(bare, text)
    if watched := _watch_triggers(line):
        found = []
        for event, watch, rest in watched:
            effects, optional, once, condition = _event_body(
                rest, event in _SUBJECT_EVENTS or event == "combat_damage_dealt",  # ("it" is the creature that dealt it)
                (event == "cast" and watch.caster != "you") or event in _SUBJECT_EVENTS)
            if effects is None:
                return None
            if watch.batch and re.search(r"\bthat many\b", rest, re.I):  # Woodland Champion: a batch carries no count yet
                return None
            found.append(TriggeredAbility(event, tuple(effects), optional, text, watch, once, condition))
        return found
    if several := _SEVERAL_EVENTS.fullmatch(bare):
        effects, optional, once, condition = _trigger_body(several[2])
        if effects is None:
            return None
        names = several[1].split(" or ")
        return [TriggeredAbility(event, tuple(effects), optional, text, once_per_turn=once, condition=condition)
                for event, pattern in _SELF_EVENTS.items() if any(re.fullmatch(pattern, part, re.I) for part in names)]
    for event in EVENTS.values():
        match = event.text.fullmatch(bare)
        if not match:
            continue
        body = match[1]
        if event.name == "attacks_unblocked":  # the player it attacks is the one the event is about (Game.trigger's player)
            body = body.replace("defending player", "that player")
        aura_return = next((build() for pattern, build in _AURA_RETURNS if event.name == "host_dies"
                            and pattern.fullmatch(body)), None)
        if aura_return is not None:
            effects, optional, once, condition = aura_return, False, False, None
        elif event.about_creature or event.about_player or event.host_gone:
            effects, optional, once, condition = _event_body(body, event.about_creature, event.about_player)
        else:
            effects, optional, once, condition = _trigger_body(body)
            if effects is None and event.maybe_player:  # "that player discards two cards": about the player this dealt damage to
                effects, optional, once, condition = _event_body(body, False, True)
        if effects is not None and event.name != "dies" and any(isinstance(e, (ReturnSelfToBattlefield, ReturnSelfAsEnchantment)) for e in effects):
            effects = None  # "return it to the battlefield": it is only gone when the creature has died
        if effects is None:
            return None
        return [TriggeredAbility(event.name, tuple(effects), optional, text, once_per_turn=once, condition=condition)]
    return []
