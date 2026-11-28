"""Effects of the "spells and misc" family (split from outcomes.py; the sentences that make them are still read there)."""

from __future__ import annotations

import dataclasses

from dataclasses import dataclass
from typing import Any, TYPE_CHECKING

from ...characteristics import Modifier
from ..common import cant_be_countered
from ..targets import DEAD_SOURCE, PLAYER, PREVIOUS_TARGET, SOURCE, SUBJECT
from .base import Amount
from ...prompts import PromptKind

if TYPE_CHECKING:
    from ...game import Game, Seat


@dataclass(frozen=True)
class WardCounter:
    """The ward trigger of a permanent an opponent targeted: their spell or ability is countered
    unless they pay `cost`."""
    cost: str

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.resolve_ward(self.cost)


@dataclass(frozen=True)
class Counter:
    target: str = "spell"
    exile: bool = False  # "exile it instead of putting it into its owner's graveyard"
    delayed_mana: bool = False  # Mana Drain: at your next main phase, add {C} equal to that spell's mana value
    unless: str = ""  # "unless its controller pays {2}": the cost
    unless_teamwork: str = ""  # We Say Thee Nay!: "... pays {4} instead if this spell was cast using teamwork."
    if_color: str = ""  # Pyroblast: "Counter target spell if it's blue." (checked as it resolves)
    if_mv_at_most: int | None = None  # Prohibit: "Counter target spell if its mana value is 2 or less." (checked as it resolves)
    kicked_mv_at_most: int | None = None  # "... If this spell was kicked, ... if its mana value is 4 or less instead."
    firm_if: Any = None  # Stubborn Denial (Ferocious): "If <condition>, counter that spell instead." (no paying the "unless" then)

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if self.if_color and target is not None and self.if_color not in target.card.colors:
            return
        if self.if_mv_at_most is not None and target is not None:
            kicked = self.kicked_mv_at_most is not None and game.resolving_item is not None and game.resolving_item.kicked
            if target.card.cmc > (self.kicked_mv_at_most if kicked else self.if_mv_at_most):
                return
        if target is not None and not cant_be_countered(target.card) and not game.uncounterable(target):
            unless = self.unless_teamwork if self.unless_teamwork and game.resolving_item is not None and game.resolving_item.teamwork \
                else self.unless
            if self.firm_if is not None and game.condition_holds(self.firm_if, controller):
                unless = ""
            if unless and game.pays_unless(target.controller, unless, target.card):
                return
            if self.delayed_mana:
                controller.delayed_mana += int(target.card.cmc) + target.x
            game.counter(target, self.exile)


@dataclass(frozen=True)
class ExileNameIfEvidence:
    """Deadly Cover-Up: "If evidence was collected, exile a card from an opponent's graveyard. Then search its owner's graveyard, hand,
    and library for any number of cards with that name and exile them. That player shuffles, then draws a card for each card exiled
    from their hand this way." (every card with the name is exiled)"""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        item = game.resolving_item
        if item is not None and item.evidence:
            game.exile_name_everywhere(controller, item.card.name)


@dataclass(frozen=True)
class CounterAbility:
    """Tishana's Tidebinder: "Counter up to one target activated or triggered ability. If an ability of an artifact, creature, or
    planeswalker is countered this way, that permanent loses all abilities for as long as this creature remains on the battlefield." """
    strip: bool = False
    target: str = "activated or triggered ability"
    optional_target: bool = False

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is None:
            return
        game.counter(target)
        source = target.source
        if self.strip and source is not None and any(t in source.card.type_line for t in ("Artifact", "Creature", "Planeswalker")):
            game.strip_while(source, game.resolving_source)


@dataclass(frozen=True)
class ExileSpells:
    """Mindbreak Trap: "Exile any number of target spells." (not a counter: a spell that can't be countered is exiled all the same)."""
    target: str = "spell"
    any_number = True
    multi_target = True
    optional_target = True

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        for item in target or []:
            game.exile_spell(item)


@dataclass(frozen=True)
class CounterTriggeringSpell:
    """Vexing Bauble: "Whenever a player casts a spell, if no mana was spent to cast it, counter that spell." The spell that set the
    trigger off is `carried`."""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        spell = game.resolving_item.carried if game.resolving_item is not None else None
        if spell is not None and spell in game.stack and not cant_be_countered(spell.card) and not game.uncounterable(spell):
            game.counter(spell)


@dataclass(frozen=True)
class ChangeTarget:
    """Deflection: "Change the target of target spell with a single target." (Divert: "... unless that spell's controller pays {2}.")
    You choose the new target, which must be another legal one for that spell or ability."""
    target: str = "spell with a single target"
    unless: str = ""
    every: bool = False  # Deflecting Swat: "You may choose new targets for target spell or ability." (each may stay)
    to: str = ""  # "The new target must be a player." / "... a creature."; "to this creature": the source of the ability
    optional: bool = False  # Hydroelectric Specimen: "you may change the target ..."
    lone: bool = True  # False: "Change a target of target spell or ability to this creature." (Spellskite) -- one of several

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is None or (self.unless and game.pays_unless(target.controller, self.unless, target.card)):
            return
        if self.optional and controller.player.choose(CHANGE_TARGET_PROMPT(target.card.name), ["Yes", "No"]) != 0:
            return
        game.change_target(controller, target, self.every, self.to, self.lone)


CHANGE_TARGET_PROMPT = PromptKind("change_target", "Change the target of ")  # followed by the spell's name; Yes or No


@dataclass(frozen=True)
class NewTargetMustBe:
    """ "The new target must be a player." after a change of target: _merge_new_target folds it into that effect."""
    kind: str

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        pass


@dataclass(frozen=True)
class ChaosWarp:
    """ "The owner of target permanent shuffles it into their library, then reveals the top card of their library. If it's
    a permanent card, they put it onto the battlefield." """
    target: str = "permanent"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None:
            game.chaos_warp(target)


@dataclass(frozen=True)
class _ChaosPut:
    """Chaos Warp's second sentence (see _merge_mana_drain)."""


@dataclass(frozen=True)
class _MayRemoveCounter:
    counter: str


@dataclass(frozen=True)
class Modal:
    """ "Choose one — • ... • ..." The caster picks between `min` and `max` of the modes when casting (Game
    flattens the chosen ones into the spell's effects); `texts` are the modes as printed."""
    min: int
    max: int
    modes: tuple[tuple, ...]  # the effects of each mode
    texts: tuple[str, ...]
    commander_both: bool = False  # "If you control a commander as you cast this spell, you may choose both instead."
    more_if_control: str = ""  # Flame of Anor: "If you control a Wizard as you cast this spell, you may choose two instead." ...
    more_max: int = 0  # ... how many may be chosen then
    optional: bool = False  # "you may choose two": the controller may choose none
    repeat: bool = False  # "You may choose the same mode more than once." (a Confluence): `max` picks, each mode any number of times
    costs: tuple[int, ...] = ()  # pawprint modes (a Season): what each mode costs of the `max` pawprints to spend
    mode_costs: tuple[str, ...] = ()  # Spree: the mana each mode adds to the cost of the spell (CR 702.172)
    fresh: bool = False  # "choose one that hasn't been chosen this turn" (Breeches): a mode once per turn for each source


PARITY_PROMPT = PromptKind("parity", "Choose odd or even for ")  # followed by the spell's name; options: "Odd", "Even"


HYPOTHESIS_COUNTER_PROMPT = PromptKind("hypothesis_counter", "Put a +1/+1 counter on a creature for ")  # followed by the spell's name


@dataclass(frozen=True)
class ZimonesHypothesis:
    """Zimone's Hypothesis: "You may put a +1/+1 counter on a creature. Then choose odd or even. Return each creature with
    power of the chosen quality to its owner's hand." (Zero is even.)"""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        name = game.resolving_item.card.name if game.resolving_item is not None else "Zimone's Hypothesis"
        creatures = [p for s in game.live_seats() for p in s.battlefield if "Creature" in p.card.type_line]
        if creatures:
            options = [game.label(p) for p in creatures] + ["No counter"]
            pick = controller.player.choose(HYPOTHESIS_COUNTER_PROMPT(name), options)
            if pick < len(creatures):
                game.put_counters(creatures[pick], "+1/+1", 1)
        parity = controller.player.choose(PARITY_PROMPT(name), ["Odd", "Even"])
        chosen = [p for s in game.live_seats() for p in s.battlefield if "Creature" in p.card.type_line
                  and game.power(p) % 2 == (1 if parity == 0 else 0)]
        game.return_all_to_hand(chosen)


@dataclass(frozen=True)
class TransformIfCastFromGraveyard:
    """Esper Origins: "If this spell was cast from a graveyard, exile it, then put it onto the battlefield transformed under its
    owner's control with a finality counter on it." It happens as the spell leaves the stack (Game._finish_spell)."""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        item = game.resolving_item
        if item is not None and item.from_graveyard:
            item.transform_after = True


@dataclass(frozen=True)
class ModifiedGainHexproof:
    """Silkguard: "Auras, Equipment, and modified creatures you control gain hexproof until end of turn." (Counters,
    Equipment and your Auras on a creature are modifications.)"""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        hexproof = Modifier(keywords=frozenset({"hexproof"}))
        for permanent in list(controller.battlefield):
            attached = any(a.attached_to is permanent for a in controller.battlefield)
            is_attachment = any(t in permanent.card.type_line for t in ("Aura", "Equipment"))
            if is_attachment or ("Creature" in permanent.card.type_line and (any(permanent.counters.values()) or attached)):
                game.modify_until_end_of_turn(permanent, hexproof)


@dataclass(frozen=True)
class OnSubject:
    """A watching trigger's effect on "it": the permanent that set it off, not the ability's source."""
    inner: Any
    binds = SUBJECT

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        self.inner.resolve(game, controller, target)


@dataclass(frozen=True)
class OnSubjectController:
    """A watching trigger's effect on "its controller": the controller of the permanent that set it off (Parasitic Impetus)."""
    inner: Any
    binds = SUBJECT

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        owner = game.controller_of(target) if target is not None else None
        if owner is not None:
            self.inner.resolve(game, controller, owner)


@dataclass(frozen=True)
class OnPlayer:
    """A trigger's effect on "that player" / "they": the player whose action set it off."""
    inner: Any
    binds = PLAYER

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        self.inner.resolve(game, controller, target)


@dataclass(frozen=True)
class CreateDelayedTrigger:
    """ "Until end of turn, whenever you cast a spell, ..." / "Whenever you cast a creature spell this turn, draw a card.": the
    triggered ability it names (read by effects/triggers.py) is set up as this resolves and lasts through the turn, or through
    the controller's next turn (CR 603.7). With `when` it is about the creature targeted just before ("Whenever that creature deals
    combat damage to a player this turn, ..."): it sets off when that creature does one of those things (Game._remembered)."""
    abilities: tuple
    next_turn: bool = False
    when: frozenset = frozenset()

    @property
    def binds(self) -> str | None:
        return PREVIOUS_TARGET if self.when else None

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if game.resolving_item is None or (self.when and target is None):
            return
        for ability in self.abilities:
            game.add_delayed(ability, game.resolving_item, controller, self.next_turn, target if self.when else None, self.when)


@dataclass(frozen=True)
class _TokenAttacksThisCombat:
    """ "That token attacks this combat if able." after a CreateTokens (see _merge_attacking_tokens)."""


@dataclass(frozen=True)
class _TheyGainHaste:
    """ "They gain haste until end of turn.": only ever after AttackingTokens."""


@dataclass(frozen=True)
class _ChooseAnyNumber:
    """ "Choose any number of target creatures you control.": only ever before _CopyEachWithHaste."""
    target: str


@dataclass(frozen=True)
class DefineX:
    """Sets X for the effects after it ("..., where X is the number of Auras you control.")."""
    amount: Amount

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.x_value = game.evaluate(self.amount, controller)


class _GiftMatch:
    """A token specification and whether its quoted ability's closing quote was there (see _create)."""
    def __init__(self, spec: str, quote: str):
        self.spec, self.quote = spec, quote


@dataclass(frozen=True)
class _ItGains:
    """ "It gains trample until end of turn.": the creature that just got counters, or else the source itself."""
    keywords: frozenset[str]


@dataclass(frozen=True)
class _ThatCreatureGains:
    """ "That creature gains shroud until end of turn." after an Equipment attached itself to it (Silver Shroud Costume)."""
    keywords: frozenset[str]


@dataclass(frozen=True)
class _UntapThoseCreatures:
    """ "Untap those creatures." after "Creatures you control get +1/+1 ..." or "Put a +1/+1 counter on each creature you control." """


@dataclass(frozen=True)
class _CounterInsteadIf:
    """ "If <condition>, counter that spell instead." after a "counter ... unless its controller pays" (Stubborn Denial)."""
    condition: Any


@dataclass(frozen=True)
class _ThatGainsIf:
    """ "If <condition>, that creature gains double strike until end of turn." after a Pump (Violent Urge's delirium)."""
    keywords: frozenset[str]
    condition: Any


@dataclass(frozen=True)
class _InsteadPump:
    """ "Morbid — That creature gets -13/-13 until end of turn instead if a creature died this turn." after a Pump (Tragic Slip)."""
    modifier: Any
    condition: Any


@dataclass(frozen=True)
class _ArtifactCreatureGetsCounter:
    """ "If it's an artifact creature, put a +1/+1 counter on it." after an Untap (Tezzeret, Cruel Captain)."""


@dataclass(frozen=True)
class _SubtypeGetsCounter:
    """ "If it's a Spirit, put a +1/+1 counter on it." after a Flicker that returns it right away (Essence Flux)."""
    subtype: str


@dataclass(frozen=True)
class _GainsIfXAtLeast:
    """ "If X is three or more, that creature gains lifelink until end of turn." after PutCounters with X counters (Obsessive Pursuit)."""
    keywords: frozenset[str]
    least: int


@dataclass(frozen=True)
class _BecomesIfNotCreature:
    """ "If it's not a creature, it becomes a 0/0 Robot artifact creature." after a PutCounters (Tezzeret, Cruel Captain's emblem)."""
    power: int
    toughness: int
    subtype: str


@dataclass(frozen=True)
class NextSpellUncounterable:
    """Mistrise Village: "The next spell you cast this turn can't be countered." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        controller.next_uncounterable_turn = game.turn


@dataclass(frozen=True)
class _ThatAlsoGains:
    """ "That creature also gains indestructible until end of turn.": the creature a pump just gave +2/+2 (see _merge_three_way)."""
    keywords: frozenset[str]


@dataclass(frozen=True)
class _TheyGain:
    """ "Those creatures gain flying until end of turn." / "They gain trample ..." after counters on several creatures."""
    keywords: frozenset[str]
    until_next_turn: bool = False  # Elspeth, Storm Slayer: "... gain flying until your next turn."


@dataclass(frozen=True)
class _ItHas:
    """ "It has "Sacrifice this token: Add {C}."" after a token was created (see _merge_conditional)."""
    ability: str


@dataclass(frozen=True)
class NoMaxHandForTheGame:
    """Ancient Silver Dragon: "You have no maximum hand size for the rest of the game." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        controller.no_max_hand = True


@dataclass(frozen=True)
class PutThisFromCommandZone:
    """Derevi, Empyrial Tactician: "{1}{G}{W}{U}: Put Derevi onto the battlefield from the command zone." The ability works only
    while the card is in the command zone (ActivatedAbility.from_command_zone); it isn't a cast, so no commander tax is paid or added."""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        item = game.resolving_item
        card = item.card if item is not None else None
        if card is not None and any(c is card for c in controller.command_zone):
            controller.command_zone.remove(card)
            game.put_onto_battlefield(controller, card)


@dataclass(frozen=True)
class CommanderToHand:
    """Command Beacon: "Put your commander into your hand from the command zone." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        options = list(controller.command_zone)
        if options:
            chosen = options[controller.player.choose(COMMANDER_HAND_PROMPT, [c.name for c in options])] if len(options) > 1 else options[0]
            controller.command_zone.remove(chosen)
            controller.hand.append(chosen)
            game.broadcast({"event": "from_command_zone", "seat": controller.index, "card": chosen.name})


@dataclass(frozen=True)
class DoubleXOfTriggeringSpell:
    """Unbound Flourishing: "Whenever you cast a permanent spell with a mana cost that contains {X}, double the value of X." The
    spell that set the trigger off is `carried`; it is still on the stack, so what it enters with is doubled."""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        spell = game.resolving_item.carried if game.resolving_item is not None else None
        if spell is not None and spell in game.stack:
            spell.x *= 2


@dataclass(frozen=True)
class NewTargets:
    """ "You may choose new targets for the copy." Only meaningful after a copy effect (_merge_copy folds it in)."""
    binds = PREVIOUS_TARGET

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        pass


@dataclass(frozen=True)
class ChooseTarget:
    """Malakir Rebirth: "Choose target creature." The sentences after it say "that creature"."""
    target: str

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        pass


COMMANDER_HAND_PROMPT = PromptKind("commander_hand", "Put which commander into your hand? ")


@dataclass(frozen=True)
class ChooseFromHand:
    """ "You choose a nonland card (with mana value 3 or less) from it." """
    excluded: tuple[str, ...]  # card types it can't be, lowercase
    max_mv: int | None
    only: tuple[str, ...] = ()  # "an artifact or creature card": the types it must have one of, lowercase

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        raise NotImplementedError("a lone choice from a hand is never built")


@dataclass(frozen=True)
class RevealHand:
    """ "Target opponent reveals their hand." (or "That player reveals their hand.", after an effect that targeted them: `target`
    None). Only ever the start of a TargetChooseDiscard (see _merge_hand_discard)."""
    target: str | None

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        raise NotImplementedError("a lone reveal of a hand is never built")


@dataclass(frozen=True)
class DiscardByLifeLoss:
    """Thought-Stalker Warlock: "choose target opponent. If they lost life this turn, they reveal their hand, you choose a nonland card
    from it, and they discard that card. Otherwise, they discard a card." """
    target: str = "opponent"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is None:
            return
        if target.life_lost_turn == game.turn:
            game.reveal_and_discard(controller, target, ("land",), None)
        else:
            game.discard(target, 1)


@dataclass(frozen=True)
class DiscardChosen:
    """ "That player discards that card." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        raise NotImplementedError("a lone discard of the chosen card is never built")


@dataclass(frozen=True)
class ExileChosen:
    """ "... and exile that card." (Thought-Knot Seer), in place of "That player discards that card." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        raise NotImplementedError("a lone exile of the chosen card is never built")


@dataclass(frozen=True)
class TargetChooseDiscard:
    """Thoughtseize, Duress, Inquisition of Kozilek: look at their hand and make them discard a card you choose (Thought-Knot Seer: exile
    it, `exile`)."""
    target: str | None  # "player" or "opponent"; None: the player the effect before it targeted (Stinging Vitriol)
    excluded: tuple[str, ...]
    max_mv: int | None
    exile: bool = False
    only: tuple[str, ...] = ()  # Intimidation Tactics: "an artifact or creature card", lowercase
    until_leaves: bool = False  # Mesmeric Fiend: the exiled card returns to its owner's hand when the source leaves the battlefield

    @property
    def binds(self) -> str | None:
        return PREVIOUS_TARGET if self.target is None else None

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None:
            game.reveal_and_discard(controller, target, self.excluded, self.max_mv, self.exile, self.only,
                                    holder=game.resolving_source if self.until_leaves else None)


@dataclass(frozen=True)
class GetEmblem:
    """Elspeth, Sun's Champion: "You get an emblem with "Creatures you control get +2/+2 and have flying."" The emblem goes to the
    command zone (CR 114.1) and its text works like a permanent's static or triggered abilities; only built when the engine reads
    that text (effects/outcomes.py checks), so a walker whose emblem it cannot play is not called playable."""
    text: str

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.get_emblem(controller, self.text)


@dataclass(frozen=True)
class Harness:
    """The Mind Stone: "Harness The Mind Stone." Once harnessed, its \u221e ability works (Permanent.harnessed); a permanent that
    leaves the battlefield and comes back is a new object, not harnessed."""
    binds = SOURCE

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None:
            target.harnessed = True


@dataclass(frozen=True)
class ChooseCardName:
    """Petrified Hamlet: "When this land enters, choose a land card name." The name is kept on the permanent, like Pithing Needle's
    (Permanent.chosen_name), and its other abilities read it."""
    kind: str  # "land"
    binds = SOURCE

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None and game.on_battlefield(target):
            target.chosen_name = game._choose_card_name(controller, target.card, self.kind)


@dataclass(frozen=True)
class MillUntilLand:
    """Balustrade Spy: "target player reveals cards from the top of their library until they reveal a land card, then puts those cards
    into their graveyard." (the land too)"""
    target: str = "player"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None:
            game.mill_until_land(target)


@dataclass(frozen=True)
class ShuffleFromGraveyard:
    """Stream of Thought: "You shuffle up to four cards from your graveyard into your library." """
    count: int

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.shuffle_from_graveyard(controller, self.count)


@dataclass(frozen=True)
class EachWithNamedDraws:
    """Bonder's Ornament: "Each player who controls a permanent named Bonder's Ornament draws a card." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if game.resolving_item is None:
            return
        name = game.resolving_item.card.name
        for seat in game.turn_order_from_active():
            if any(p.card.name == name for p in seat.battlefield):
                game.draw(seat, 1)


@dataclass(frozen=True)
class Learn:
    """Learn: "You may reveal a Lesson card you own from outside the game and put it into your hand, or discard a card to draw a card."
    (outside the game is the sideboard, as for Karn's wish)"""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.learn(controller)

@dataclass(frozen=True)
class DrawUnlessFromHand:
    """Twinned Vision: "Draw a card. If this spell wasn't cast from your hand, draw two cards instead." """
    count: int
    other: int

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        item = game.resolving_item
        game.draw(controller, self.count if item is not None and item.from_hand else self.other)


ORACLE_TOP_PROMPT = PromptKind("oracle_top", "Keep on top of your library for ")  # followed by the source's name; card names, then KEEP_NONE
CONSULT_NAME_PROMPT = PromptKind("consult_name", "Name a card for ")  # followed by the spell's name; the names in the library first
PACT_TAKE_PROMPT = PromptKind("pact_take", "Put into your hand: ")  # followed by the exiled card's name; Yes or No
KEEP_NONE = "Keep none on top"


def _source_name(game: Game) -> str:
    return game.resolving_item.card.name if game.resolving_item is not None else ""


def _exile_from_library(game: Game, seat: Seat, cards: list) -> None:
    for card in cards:
        game._move_card(seat, card, "exile")
    if cards:
        game.broadcast({"event": "exiled_from_library", "seat": seat.index, "cards": [c.name for c in cards], "may_play": False})
        game._exiled_from_library_or_graveyard(seat)


@dataclass(frozen=True)
class OracleLookAndWin:
    """Thassa's Oracle: "look at the top X cards of your library, where X is your devotion to blue. Put up to one of them on top of your
    library and the rest on the bottom of your library in a random order. If X is greater than or equal to the number of cards in your
    library, you win the game." (CR 104.2a: X is counted as the trigger resolves; an empty library wins with any devotion)"""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        x = game.evaluate(Amount("devotion", "U"), controller)
        seen = controller.library[:x]
        if seen:
            del controller.library[:len(seen)]
            pick = controller.player.choose(ORACLE_TOP_PROMPT(_source_name(game)), [c.name for c in seen] + [KEEP_NONE])
            top = seen.pop(pick) if pick < len(seen) else None
            game.rng.shuffle(seen)
            controller.library.extend(seen)
            if top is not None:
                controller.library.insert(0, top)
        if x >= len(controller.library):
            controller.wins_game = True
            game.broadcast({"event": "wins_game", "seat": controller.index})


@dataclass(frozen=True)
class NameExileUntil:
    """Demonic Consultation: "Choose a card name. Exile the top six cards of your library, then reveal cards from the top of your library
    until you reveal a card with the chosen name. Put that card into your hand and exile all other cards revealed this way." A name
    that is not in the library exiles all of it."""
    first: int  # six

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        inside = list(dict.fromkeys(c.name for c in sorted(controller.library, key=lambda c: -c.cmc)))
        others = [c.name for c in [*controller.hand, *(p.card for p in controller.battlefield)] if c.name not in inside]
        options = inside + list(dict.fromkeys(others))
        if not options:
            return
        name = options[controller.player.choose(CONSULT_NAME_PROMPT(_source_name(game)), options)]
        exiled = [controller.library.pop(0) for _ in range(min(self.first, len(controller.library)))]
        found = None
        while controller.library and found is None:
            card = controller.library.pop(0)
            game.broadcast({"event": "revealed", "seat": controller.index, "card": card.name})
            if card.name == name:
                found = card
            else:
                exiled.append(card)
        _exile_from_library(game, controller, exiled)
        if found is not None:
            game._move_card(controller, found, "hand")


@dataclass(frozen=True)
class ExileUntilTakenOrTwice:
    """Tainted Pact: "Exile the top card of your library. You may put that card into your hand unless it has the same name as another card
    exiled this way. Repeat this process until you put a card into your hand or you exile two cards with the same name, whichever comes
    first." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        names: set[str] = set()
        while controller.library:
            card = controller.library.pop(0)
            if card.name in names:
                _exile_from_library(game, controller, [card])
                return
            names.add(card.name)
            if controller.player.choose(PACT_TAKE_PROMPT(card.name), ["Yes", "No"]) == 0:
                game._move_card(controller, card, "hand")
                return
            _exile_from_library(game, controller, [card])


@dataclass(frozen=True)
class ExileOpponentsGraveyards:
    """ "Exile each opponent's graveyard." (Soul-Guide Lantern): nothing is targeted."""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        for seat in game.opponents(controller):
            game.exile_graveyard(seat)


@dataclass(frozen=True)
class PutSelfOnLibraryBottom:
    """Murderous Rider: "When this creature dies, put it on the bottom of its owner's library." It is in the graveyard by now; if it has
    left it already, nothing happens."""
    binds = DEAD_SOURCE

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None and (holder := game._graveyard_of(target.card)) is not None:
            game.return_from_graveyard(game.graveyard_target(target.card, holder), holder, "library_bottom")


@dataclass(frozen=True)
class ReturnAllFromGraveyard:
    """Eiganjo Dynastorian's spell: "Return all enchantment cards from your graveyard to the battlefield." (or to your hand)"""
    kind: str  # a card kind, "enchantment"
    to: str = "battlefield"
    tapped: bool = False  # Splendid Reclamation: "... to the battlefield tapped."

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.return_all_from_graveyard(controller, self.kind, self.to, self.tapped)


@dataclass(frozen=True)
class ReturnAllFromAllGraveyards:
    """Rise of the Dark Realms: "Put all creature cards from all graveyards onto the battlefield under your control." """
    kind: str = "creature"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.return_all_from_all_graveyards(controller, self.kind)


@dataclass(frozen=True)
class LivingDeath:
    """Living Death: "Each player exiles all creature cards from their graveyard, then sacrifices all creatures they control, then puts
    all cards they exiled this way onto the battlefield." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.living_death()


@dataclass(frozen=True)
class TargetShufflesGraveyard:
    """Blessed Respite: "Target player shuffles their graveyard into their library." """
    target: str = "player"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None:
            game.shuffle_into_library(target, [game.graveyard_target(card, target) for card in target.graveyard])


@dataclass(frozen=True)
class TargetGraveyardToBottom:
    """Endurance: "up to one target player puts all the cards from their graveyard on the bottom of their library in a random order." """
    target: str = "player"
    optional_target: bool = False  # "up to one"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None:
            game.graveyard_to_bottom(target)


TEMPT_PROMPT = PromptKind("tempt", "Accept the tempting offer of ")  # followed by the spell's name; options "Yes", "No"


@dataclass(frozen=True)
class TemptingOffer:
    """Tempting offer (Tempt with Discovery, Vengeance, Bunnies, Glory): "<effects>. Each opponent may <the same>. For each opponent who
    does, <the effects again>." The effects are done for the caster, then each opponent in turn order may do them for themselves, then
    the caster does them once more for each opponent who did. None of them targets."""
    effects: tuple

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        for effect in self.effects:
            effect.resolve(game, controller, None)
        name = game.resolving_item.card.name if game.resolving_item is not None else ""
        accepted = 0
        for opponent in game.opponents(controller):
            if opponent.player.choose(TEMPT_PROMPT(name), ["Yes", "No"]) == 0:
                accepted += 1
                for effect in self.effects:
                    effect.resolve(game, opponent, None)
        for _ in range(accepted):
            for effect in self.effects:
                effect.resolve(game, controller, None)


@dataclass(frozen=True)
class PayAtUpkeepOrLose:
    """The Pacts: "At the beginning of your next upkeep, pay {3}{U}{U}. If you don't, you lose the game." (`Game.pay_at_next_upkeep_or_lose`)"""
    cost: str

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        game.pay_at_next_upkeep_or_lose(controller, self.cost)


@dataclass(frozen=True)
class UncounterableThisTurn:
    """Veil of Summer: "Spells you control can't be countered this turn." """

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        controller.uncounterable_turn = game.turn


@dataclass(frozen=True)
class HexproofThisTurn:
    """Lazotep Plating, Dawn's Truce: the "You" of "You and permanents you control gain hexproof until end of turn." (the permanents are
    a PumpEach beside it); Game._player_untargetable reads it (CR 702.11c: only an opponent's spells and abilities)."""

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        controller.hexproof_turn = game.turn


@dataclass(frozen=True)
class HexproofFromThisTurn:
    """Veil of Summer: "You and permanents you control gain hexproof from blue and from black until end of turn." (color letters)"""
    colors: frozenset[str]

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        controller.hexproof_from = (game.turn, self.colors)


@dataclass(frozen=True)
class BecomeTreasure:
    """Vraska, Betrayal's Sting: "Target creature becomes a Treasure artifact with "{T}, Sacrifice this artifact: Add one mana of any color"
    and loses all other card types and abilities." For good: its name, colors, mana cost and supertypes stay (Game.become_card: it leaves as its real card)."""
    target: str = "creature"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None and game.on_battlefield(target):
            was = target.card  # what it is now (a Clone keeps the name it copied: CR 613.1a before 613.1d)
            supertypes = [w for w in was.type_line.partition("\u2014")[0].split() if w in ("Legendary", "Snow", "World")]
            game.become_card(target, dataclasses.replace(
                was, type_line=" ".join(supertypes + ["Artifact \u2014 Treasure"]), power=None, toughness=None, loyalty=None,
                oracle_text="{T}, Sacrifice this artifact: Add one mana of any color."))


@dataclass(frozen=True)
class BecomeElk:
    """Oko, Thief of Crowns: "Target artifact or creature loses all abilities and becomes a green Elk creature with base power and toughness
    3/3." For good (Game.become_card): its name, mana cost and supertypes stay; its other types, colors and abilities don't."""
    target: str = "artifact or creature"

    def resolve(self, game: Game, controller: Seat, target: Any) -> None:
        if target is not None and game.on_battlefield(target):
            was = target.card
            supertypes = [w for w in was.type_line.partition("\u2014")[0].split() if w in ("Legendary", "Snow", "World")]
            game.become_card(target, dataclasses.replace(was, type_line=" ".join(supertypes + ["Creature \u2014 Elk"]), colors=("G",),
                                                         power="3", toughness="3", loyalty=None, oracle_text=""))
