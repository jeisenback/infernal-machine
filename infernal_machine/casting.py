"""Casting a spell (CR 601): the ways to cast it, its costs and options, its targets, and putting it on the stack.

`Game` holds a `Caster` (as it holds a `Combat` and a `ManaPayer`) and keeps thin methods that call it, so the effects and the tests
go through `game._cast`, `game._payment` and the like as before. The caster reads and changes the game through its back-reference.
Names defined in `game.py` (the prompts, `StackItem`, the card helpers) are reached as `g.NAME`, since `game.py` imports this module.
"""

from __future__ import annotations

import dataclasses
import itertools
import re
from typing import Callable

from .analysis import is_land
from .cards import Card, has_keyword
from .characteristics import source_qualities
from .effects import (FREE_WAY, AlternativeCost, AttachAura, Awaken, Cascade, CopySpellTimes, CopyTriggeringSpell, Demonstrate, Draw, GainLife, GraveyardCast, Modal, MorphCost,
                      Scry, TriggeredAbility, NOTHING_MORE, additional_costs, additional_paid_effects, affinity_for, alternative_costs, buyback_cost, buyback_other_cost, splice_cost,
                      chosen_cost_reductions, conditional_cost_reduction, tapped_target_reduction, cost_increases, cost_reductions, eminence_reductions, entwine_cost, escalate_cost, first_spell_reductions, gift_of,
                      granted_affinity, is_multikicker, kicked_effects, kicker_costs, kicker_other_cost, mana_ability_sacrifices,
                      mana_spent_trigger, non_hand_cost_reduction, overloaded_effects, reduced_by_greatest, reduced_by_total_power,
                      replicate_cost, restricted_mana, rules_statics, sacrifice_discount, self_cost_reduction, collect_evidence_of, teamwork_of, has_assist, casualty_of, storm_kind, strive_cost, target_kind, triggered_abilities,
                      x_limited_by_players, x_spell_discount)
from .filters import has_type, parse_filter
from .mana import Cost, cost_of, parse_cost
from .payment import Payment

from . import game as g

def any_type_cost(mana_cost: str) -> str:
    """A mana cost that mana of any type can be spent on: each colored, colorless, hybrid or Phyrexian symbol is one generic mana; X and
    the generic part stay as they are."""
    return re.sub(r"\{(?!\d+\}|X\})[^}]+\}", "{1}", mana_cost)


FREE_FROM_HAND = AlternativeCost(FREE_WAY)  # Omniscience
FREE_ONCE = AlternativeCost(FREE_WAY + " (once this turn)", once_a_turn=True)  # One with the Multiverse


def prototyped(card: Card, way: AlternativeCost) -> Card:
    """The spell cast for its prototype (CR 718.3): the prototype's mana cost, mana value, colors, power and toughness."""
    cost = g._checked(parse_cost(way.mana_cost))
    power, toughness = g._checked(way.prototype)
    return dataclasses.replace(card, mana_cost=way.mana_cost, cmc=float(cost.generic + len(cost.colored) + len(cost.twobrid) * 2
                                                                        + len(cost.phyrexian)),
                               colors=tuple(c for c in "WUBRG" if c in cost.colors()), power=power, toughness=toughness)


class Caster:
    """Everything between choosing to cast a spell and the spell being on the stack."""

    def __init__(self, game: g.Game):
        self.game = game
        self.sneaked: tuple | None = None  # whom the creature returned for a sneak cost attacked, for the spell being cast

    def _cast(self, seat: g.Seat, card: Card, zone: list[Card], from_command_zone: bool = False,
              graveyard: GraveyardCast | None = None, prepared: g.Permanent | None = None, free: bool = False,
              copy: bool = False, bottom_after: bool = False, madness: AlternativeCost | None = None,
              whole: Card | None = None, face_down: tuple[str, MorphCost] | None = None, exile_after: bool = False,
              any_mana: bool = False) -> None:
        effects = g._effects(card)
        paying = dataclasses.replace(card, mana_cost=graveyard.cost) if graveyard else card
        if any_mana:  # Court of Locthwain: "mana of any type can be spent to cast it"
            paying = dataclasses.replace(paying, mana_cost=any_type_cost(paying.mana_cost))
        extra = ""
        if effects and isinstance(effects[0], Modal):
            effects, extra = self._choose_modes(seat, card, effects[0], from_command_zone, casting=True)
        # Alternative costs and kicker are announced before targets are chosen (CR 601.2b-c).
        ways = ([AlternativeCost("Cast without paying its mana cost")] if free else [madness] if madness
                else self._cast_ways(seat, paying if any_mana else card, from_command_zone, graveyard, zone is seat.hand))
        alternative = ways[0]
        if len(ways) > 1:
            options = [f"Pay {card.mana_cost}" if way is None else way.text for way in ways]
            alternative = ways[seat.player.choose(g.COST_PROMPT(card.name), options)]
        if alternative and alternative.prototype:  # CR 718.3: the spell has the prototype's mana cost, colors, power and toughness
            whole = whole or card  # (the card itself still moves between zones)
            card = paying = prototyped(card, alternative)
        if alternative and alternative.once_a_turn:
            seat.free_once_turn = self.game.turn  # One with the Multiverse's permission is used up for the turn
        if alternative and alternative.bestow:  # an Aura spell that must target a creature
            effects = [AttachAura("creature")]
        if alternative and alternative.overload:  # every "target" is "each": no targets
            effects = overloaded_effects(card) or effects
        if alternative and alternative.awaken:  # CR 702.113a: it also targets a land you control
            effects = list(effects or []) + [Awaken(alternative.awaken)]
        kicked, kickers = (0, ()) if graveyard else self._choose_kicks(seat, card, effects, from_command_zone, alternative)
        gift = None if graveyard or prepared is not None or copy else self._choose_gift(seat, card, effects)
        kicked = kicked or int(gift is not None)  # a promised gift is a kick that costs nothing
        replicated = 0 if graveyard or prepared is not None else self._choose_replicate(seat, card, from_command_zone, kickers, extra, alternative)
        if replicated:
            extra += g._checked(replicate_cost(card)) * replicated
        bought_back = self._choose_buyback(seat, card, from_command_zone, kickers, extra, alternative)
        if bought_back:
            extra += buyback_cost(card) or ""
        for spliced in self._choose_splices(seat, card, paying, from_command_zone, alternative, kickers, extra):
            extra += g._checked(splice_cost(spliced))  # its effects follow the spell's own, and choose their targets with them
            effects = list(effects or []) + list(g._effects(spliced) or [])
        effects = kicked_effects(effects, kicked, kickers)
        picked = self._pick_options(seat, card, alternative, kicked, bought_back, lambda mana: self._payment(
            seat, paying, from_command_zone, 0, alternative, kickers, extra + mana))
        additional_paid = bool(additional_costs(card)) and NOTHING_MORE not in picked  # "If this spell's additional cost was paid"
        effects = additional_paid_effects(effects, additional_paid)
        if free and not self._can_pay_extras(seat, card, alternative, kicked, bought_back):
            # CR 601.2b, 601.2h: a spell whose additional cost can't be paid can't be cast, even for free (cascade, suspend ...): it stays where it is
            self.game.broadcast({"event": "cant_cast", "seat": seat.index, "card": card.name})
            return
        extra += "".join(o.mana for o in picked)  # "pay {3}{B}" as an additional cost
        x = 0  # announced before the targets (CR 601.2b-c): "up to X target creatures" needs it
        alternative_x = alternative is not None and bool(alternative.mana_cost) and cost_of(alternative.mana_cost).x  # Entreat the Angels' miracle
        if alternative is None and (cost_of(paying.mana_cost).x or any(c.sacrifice_x for c in additional_costs(card))) or alternative_x:
            # casting without paying the mana cost makes X 0; Immoral Bargain has X only in its additional cost
            most = self._max_x(seat, paying, from_command_zone, kickers, extra, alternative)
            for effect in effects or []:  # "Exile X target creatures": there have to be X legal targets
                if getattr(effect, "exact_x", False):
                    most = min(most, len(self.game.target_options(g._checked(target_kind(effect)), seat, source_qualities(card))))
            if x_limited_by_players(card):
                most = min(most, len(self.game.live_seats()))
            for cost in additional_costs(card):  # "sacrifice X creatures": there have to be X of them, after the mana has taken its sources
                if cost.sacrifice_x:
                    kind = g._checked(cost.sacrifice)
                    most = min(most, sum(g._permanent_matches(kind, p.card) for p in seat.battlefield))
                    while most and sum(g._permanent_matches(kind, p.card) for p in seat.battlefield
                                       if id(p) not in self._sacrificed_for_mana(self._payment(
                                           seat, paying, from_command_zone, most, alternative, kickers, extra) or [])) < most:
                        most -= 1
            choices = self._x_values_with_targets(seat, effects, source_qualities(card), most)
            if not choices:  # nothing could be targeted for any X that can be paid
                return
            x = choices[seat.player.choose(g.X_PROMPT(card.name), [str(n) for n in choices])]
        elif any(c.life_x for c in additional_costs(card)):  # "pay X life": any amount that leaves you alive
            x = seat.player.choose(g.LIFE_X_PROMPT(card.name), [str(n) for n in range(max(seat.life, 1))])
        self.game.targeting_x = x
        strive = strive_cost(card)
        if strive:  # as many targets as the mana will pay for: each one beyond the first costs more
            more = 0
            while more < g.MAX_TARGETS and self._payment(seat, paying, from_command_zone, x, alternative, kickers,
                                                       extra + strive * (more + 1)) is not None:
                more += 1
            self.game.targeting_max = more + 1
        choosing = effects
        if (tapped_discount := tapped_target_reduction(card)) and self._payment(seat, paying, from_command_zone, x, alternative, kickers, extra) is None:
            # Luminous Rebuke: payable only with the discount, so its target has to be a tapped creature
            choosing = [dataclasses.replace(e, target="tapped creature") if target_kind(e) else e for e in effects or []]
        chosen_targets = self._choose_targets(seat, choosing, card.name, colors=source_qualities(card))
        self.game.targeting_max = None
        if chosen_targets is None:  # no legal target (a free cast: cascade, suspend ...): it isn't cast, and stays where it is
            self.game.broadcast({"event": "cant_cast", "seat": seat.index, "card": card.name})
            return
        targets, labels = chosen_targets
        tapped_creatures = [o for _, o in self.game.target_options("tapped creature", seat, source_qualities(card))] if tapped_discount else []
        if not any(t is o for slot in targets for t in (slot if isinstance(slot, list) else [slot]) for o in tapped_creatures):
            tapped_discount = 0  # CR 601.2f: the cost is locked in after the targets are chosen
        if strive:
            chosen = sum(len(t) for e, t in zip([e for e in effects or [] if target_kind(e)], targets)
                         if getattr(e, "any_number", False))
            extra += strive * max(0, chosen - 1)
        delve = 0
        if alternative is None and not graveyard and has_keyword(card, "delve"):  # exile as few cards as will do
            delve = next(k for k in range(self.game._delve_max(seat, paying) + 1)
                         if self._payment(seat, paying, from_command_zone, x, alternative, kickers, extra, delve=k) is not None)
        sacrificing = self._choose_sacrifice_discount(seat, card, paying, from_command_zone, x, alternative, kickers, extra, delve)
        if sacrificing is None:  # no number of sacrifices pays for it after all
            self.game.broadcast({"event": "cant_cast", "seat": seat.index, "card": card.name})
            return
        harmonizer, harmonized = None, 0
        if graveyard and graveyard.harmonize:  # tap a creature to pay {X} less, X being its power
            options = self._harmonize_options(seat, paying)
            if len(options) > 1:
                labels = [g.HARMONIZE_NONE if p is None else self.game.label(p) for p in options]
                harmonizer = options[seat.player.choose(g.HARMONIZE_PROMPT(card.name), labels)]
            elif options:
                harmonizer = options[0]
            if harmonizer is not None:
                harmonized = max(0, self.game.power(harmonizer))
                self.game.tap(harmonizer)
        assisted = self._assist(seat, card, g._checked(self._cast_cost(seat, paying, from_command_zone, x, alternative, kickers, extra,
                                                                         delve=delve + sacrificing + harmonized + tapped_discount)).generic)
        cost = g._checked(self._cast_cost(seat, paying, from_command_zone, x, alternative, kickers, extra,
                                          delve=delve + sacrificing + harmonized + tapped_discount + assisted))
        with self.game._paying_for(seat, paying):
            tapped = g._checked(self.game._pay_cost(seat, cost))
        self.game._spend_mana(seat, tapped)
        no_counter = any((limited := restricted_mana(p.card)) is not None and limited.uncounterable
                         and self.game._restricted_mana_ok(p, limited, paying) for p in tapped)
        if seat.next_uncounterable_turn == self.game.turn:  # Mistrise Village: "The next spell you cast this turn can't be countered."
            no_counter, seat.next_uncounterable_turn = True, None
        spent = assisted + cost.generic + len(cost.colored) + len(cost.twobrid) + len(cost.phyrexian)  # "mana spent to cast it"
        delved: list[Card] = []
        for _ in range(delve):
            exiled = seat.graveyard[seat.player.choose(g.DELVE_PROMPT(card.name), [c.name for c in seat.graveyard])]
            seat.graveyard.remove(exiled)
            self.game.broadcast({"event": "left_graveyard", "seat": seat.index, "card": exiled.name, "to": "exile"})
            self.game._move_card(seat, exiled, "exile")
            delved.append(exiled)
        if delve:
            self.game._left_graveyard(seat, delved)
        zone.remove(whole or card)
        if zone is seat.graveyard:  # cast from the graveyard (flashback, escape ...): the card left it
            self.game._left_graveyard(seat, [whole or card])
        if prepared is not None:  # a copy of the spell is cast, and the creature is no longer prepared
            prepared.prepared = False
        self.sneaked = None
        discarded = self._pay_extras(seat, card, alternative, graveyard, x, kicked, bought_back, picked)
        kind = sacrifice_discount(card)
        for _ in range(sacrificing):  # Rottenmouth Viper: the permanents chosen to make it cheaper
            options = [p for p in seat.battlefield if g._permanent_matches(g._checked(kind), p.card)]
            choice = options[seat.player.choose(g.SACRIFICE_COST_PROMPT(card.name), [self.game.label(p) for p in options])]
            self.game._leave_together([(choice, "sacrificed")])
        sacrificed = self.game._sacrifice_for_copies(seat, card)
        casualty = self._casualty(seat, card)
        conspired = self._conspire(seat, card)
        evidence = self._collect_evidence(seat, card)
        teamwork = self._pay_teamwork(seat, card)
        item = g.StackItem(card, seat, effects, targets, x=x, delved=tuple(delved), sacrificed_power=self.game.cost_sacrificed_power,
                         sacrificed_toughness=self.game.cost_sacrificed_toughness, sacrificed_value=self.game.cost_sacrificed_value, kicked=kicked, kickers=kickers, gift=gift, bought_back=bought_back, additional_paid=additional_paid, exile_after=bool(graveyard and graveyard.exile_after) or exile_after, bottom_after=bottom_after,
                         foretold=graveyard is not None and graveyard.word == "Foretell", discarded=discarded, from_graveyard=graveyard is not None and graveyard.word not in ("Foretell", "Plot"),
                         is_copy=prepared is not None or copy, evoked=bool(alternative and alternative.evoke),
                         escaped=bool(graveyard and graveyard.word == "Escape"),
                         bestowed=bool(alternative and alternative.bestow), mana_spent=spent, mana_types_spent=tapped.spent, cant_be_countered=no_counter,
                         dashed=bool(alternative and alternative.dash), blitzed=bool(alternative and alternative.blitz), warped=bool(alternative and alternative.warp),
                         impending=alternative.impending if alternative else 0, whole=whole, face_down=face_down,
                         from_hand=zone is seat.hand, owner=self._cast_owner(seat, card, zone), phyrexian_life=tapped.phyrexian_life,
                         evidence=evidence, teamwork=teamwork, prototyped=bool(alternative and alternative.prototype), sneaked=self.sneaked,
                         treasure_mana=any(p is not None and "Treasure" in p.card.type_line for p in tapped.spent_from))
        self.game.stack.append(item)
        event = {"event": "cast", "seat": seat.index, "card": card.name,
                 "from": "prepared" if prepared else "graveyard" if graveyard else "command_zone" if from_command_zone else "hand",
                 "targets": labels, "x": x, "tapped": [p.card.name for p in tapped]}
        if kicked:
            event["kicked"] = kicked
        if extra:
            event["extra_cost"] = extra
        if alternative:
            event["alternative"] = alternative.text
        self.game.broadcast(event)
        seat.cast_log.append((self.game.turn, card))
        copies = (replicated or 0) + sacrificed
        storm = storm_kind(card)
        if storm is None and g._is_instant_or_sorcery(card) and any(  # Ral, Crackling Wit's emblem
                "grant_storm" in rules_statics(p.card) for p in list(seat.emblems) + list(seat.battlefield)):
            storm = "storm"
        if storm is not None and prepared is None:
            before = [t for s in self.game.seats for t, _ in s.cast_log if t == self.game.turn]  # spells cast before this one
            copies += (len(before) - 1) if storm == "storm" else (self.game.graveyarded_count if self.game.graveyarded_turn == self.game.turn else 0)
        if copies and prepared is None:  # Replicate, Storm, Gravestorm: a trigger above the spell copies it
            ability = TriggeredAbility("cast", (CopySpellTimes(copies),), False, "Copy this spell")
            self.game.stack.append(g.StackItem(card, seat, list(ability.effects), [], ability, carried=item))
        if casualty and prepared is None:  # Casualty's "When you do, copy this spell." is a trigger of its own (CR 702.153a, 603.12)
            ability = TriggeredAbility("cast", (CopySpellTimes(1),), False, "Casualty: copy this spell")
            self.game.stack.append(g.StackItem(card, seat, list(ability.effects), [], ability, carried=item))
        if conspired and prepared is None:  # Conspire's "When you do, copy it" (CR 702.78a), a trigger of its own like casualty's
            ability = TriggeredAbility("cast", (CopySpellTimes(1),), False, "Conspire: copy this spell")
            self.game.stack.append(g.StackItem(card, seat, list(ability.effects), [], ability, carried=item))
        if has_keyword(card, "demonstrate") and prepared is None:
            ability = TriggeredAbility("cast", (Demonstrate(),), False, "Demonstrate")
            self.game.stack.append(g.StackItem(card, seat, list(ability.effects), [], ability, carried=item))
        for ability in triggered_abilities(card):  # "When you cast this spell, ..." (Hydroid Krasis, Artisan of Kozilek)
            if ability.event == "cast_self" and prepared is None:
                cast_effects = list(ability.effects)
                chosen = self._choose_targets(seat, cast_effects, card.name, colors=source_qualities(card))
                if chosen is not None:  # (with no legal target the ability is removed, as any trigger is)
                    self.game.stack.append(g.StackItem(card, seat, cast_effects, chosen[0], ability, x=x, carried=item))  # "copy this spell"
        for source in tapped or ():  # Study Hall, Path of Ancestry: "When that mana is spent to cast ..., scry"
            if self.game._mana_spent_matches(seat, source, card, from_command_zone, tapped):
                trigger = g._checked(mana_spent_trigger(source.card))
                if trigger.counters:  # Opal Palace: it enters with more counters
                    item.rider_counters += 1
                    continue
                if trigger.haste:  # Arena of Glory: the creature gains haste as it enters
                    item.rider_haste = True
                    continue
                if trigger.copy:  # Pyromancer's Goggles: a trigger above the spell copies it, with new targets
                    ability = TriggeredAbility("cast", (CopyTriggeringSpell(new_targets=True),), False, "Copy that spell")
                    self.game.stack.append(g.StackItem(source.card, seat, list(ability.effects), [], ability, source, carried=item))
                    continue
                scry = trigger.scry
                count = seat.commander_casts.get(card.name, 0) + 1 if scry == "commander_casts" else int(scry)
                ability = TriggeredAbility("cast", (Scry("X"),), False, f"Scry {count}")
                self.game.stack.append(g.StackItem(source.card, seat, list(ability.effects), [], ability, source, x=count))
        if seat.x_rider_turn == self.game.turn and seat.x_rider_count and "{X}" in card.mana_cost:  # Brass Infiniscope
            ability = TriggeredAbility("cast", (Draw(1), GainLife("hX")), False, "Draw a card and gain half X life")
            for _ in range(seat.x_rider_count):
                self.game.stack.append(g.StackItem(card, seat, list(ability.effects), [], ability, x=x))
            seat.x_rider_count = 0
        if has_keyword(card, "cascade") and prepared is None:  # the trigger goes on the stack above the spell
            ability = TriggeredAbility("cast", (Cascade(int(card.cmc) + x),), False, "Cascade")
            self.game.stack.append(g.StackItem(card, seat, list(ability.effects), [], ability))
        if seat.copy_next_turn == self.game.turn and ("Instant" in card.type_line or "Sorcery" in card.type_line):
            seat.copy_next_turn = None  # a delayed trigger: it copies the spell, with new targets
            copies = sum(seat.commander_casts.values()) if seat.copy_next_per_commander else 1
            if copies:
                ability = TriggeredAbility("cast", (CopySpellTimes(copies),), False, "Copy that spell")
                self.game.stack.append(g.StackItem(card, seat, list(ability.effects), [], ability, carried=item))
        self.game._observe("cast", card, seat, x=x, from_hand=zone is seat.hand and not prepared,
                      prepared=prepared is not None, spell=item, from_graveyard=graveyard is not None and graveyard.word not in ("Foretell", "Plot"),
                      from_exile=any(zone is s.exile for s in self.game.seats))
        if seat.spent_turn != self.game.turn:
            seat.spent_turn, seat.spent_amount = self.game.turn, 0
        before, seat.spent_amount = seat.spent_amount, seat.spent_amount + spent
        for total in range(before + 1, seat.spent_amount + 1):  # "Whenever you expend N": the Nth mana spent this turn
            self.game._observe("expend", card, seat, x=total)
        for target in (t for chosen in item.targets for t in (chosen if isinstance(chosen, list) else [chosen])):
            if isinstance(target, g.Permanent) and self.game.on_battlefield(target):  # "Whenever this creature becomes the target of a spell"
                self.game.trigger("targeted", target, self.game.controller(target))
                if "Creature" in target.card.type_line and (holder := self.game.controller(target)) is not None:
                    self.game.happened("creature_targeted", holder, subject=target)  # Venerated Rotpriest
                if self.game.controller(target) is not item.controller:  # Tectonic Giant: "a spell an opponent controls"
                    self.game.trigger("targeted_by_opponent", target, self.game.controller(target))
        heroes = {id(t): t for chosen in item.targets for t in (chosen if isinstance(chosen, list) else [chosen])
                  if isinstance(t, g.Permanent) and self.game.on_battlefield(t) and self.game.controller(t) is item.controller}
        for hero in heroes.values():  # Heroic: "Whenever you cast a spell that targets this creature" (once, however often it is targeted)
            self.game.trigger("cast_targeting_self", hero, item.controller)
        self.game._targets_chosen(item)
        self.game._check_ward(item)

    def _cast_ways(self, seat: g.Seat, card: Card, from_command_zone: bool,
                   graveyard: GraveyardCast | None = None, from_hand: bool = True) -> list[AlternativeCost | None]:
        """The ways `seat` can cast `card` now: None for its mana cost, then its alternative costs. Casting from
        the graveyard has one way: its flashback or escape cost (and enough other cards to exile)."""
        if graveyard:
            paying = dataclasses.replace(card, mana_cost=graveyard.cost)
            others = len(seat.graveyard) - (card in seat.graveyard)
            if graveyard.discard_land and not any(is_land(c) for c in seat.hand) or graveyard.discard and not seat.hand:
                return []
            if graveyard.mayhem and seat.discarded_on.get(id(card)) != self.game.turn:
                return []  # Mayhem: "if you discarded it this turn"
            if graveyard.requires and not any(parse_filter(graveyard.requires).matches(p.card) for p in seat.battlefield):
                return []  # Gravecrawler: only while its caster controls a Zombie
            if graveyard.sacrifices and sum(g._permanent_matches(graveyard.sacrifice, p.card) for p in seat.battlefield) < graveyard.sacrifices:
                return []  # "Flashback\u2014Sacrifice a Mountain."
            payable = (self._harmonize_options(seat, paying) if graveyard.harmonize
                       else [None] if self._payment(seat, paying) is not None else [])
            return [None] if others >= graveyard.exile and graveyard.life <= seat.life and payable else []
        hand = from_hand and not from_command_zone
        return [way for way in [None, *alternative_costs(card), *self._free_ways(seat, card, hand), *self._granted_evokes(seat, card, hand)]
                if not (way and way.warp and not from_hand)  # warp is a way to cast from the hand only
                and self._can_pay_extras(seat, card, way, afford=lambda extra, way=way: self._payment(
                    seat, prototyped(card, way) if way and way.prototype else card, from_command_zone, alternative=way, extra=extra,
                    delve=self.game._delve_max(seat, card) + self._sacrifice_discount_max(seat, card) + self._tapped_target_discount(seat, card)
                    if way is None else 0))
                and not (way is None and sacrifice_discount(card)
                         and not self._sacrifice_discounts(seat, card, from_command_zone, delve=self.game._delve_max(seat, card)))
                and not (way and way.bestow and not self.game.target_options("creature", seat, source_qualities(card)))]

    def _tapped_target_discount(self, seat: g.Seat, card: Card) -> int:
        """Luminous Rebuke's discount, if a tapped creature is there for it to target."""
        if not (amount := tapped_target_reduction(card)):
            return 0
        colors = source_qualities(card)
        tapped = [o for _, o in self.game.target_options("tapped creature", seat, colors)]
        return amount if any(o is t for e in g._effects(card) or [] if (kind := target_kind(e))
                             for _, o in self.game.target_options(kind, seat, colors) for t in tapped) else 0

    def _granted_evokes(self, seat: g.Seat, card: Card, from_hand: bool) -> list[AlternativeCost]:
        """Ashling, the Limitless: "Elemental permanent spells you cast from your hand gain evoke {4} as you cast them." (CR 702.74a)"""
        if not from_hand or is_land(card) or "Instant" in card.type_line or "Sorcery" in card.type_line:
            return []
        subtypes = card.type_line.partition("\u2014")[2].split()
        granted = [key.split(":", 2)[1:] for owner, _, key in self.game._static_rules() if owner is seat and key.startswith("grant_evoke:")]
        return [AlternativeCost(f"Evoke {cost}", mana_cost=cost, evoke=True) for kind, cost in granted if kind in subtypes]

    def _free_ways(self, seat: g.Seat, card: Card, from_hand: bool) -> list[AlternativeCost]:
        """Omniscience: a spell from its caster's hand may be cast without paying its mana cost; Dracogenesis: a Dragon spell from
        anywhere; One with the Multiverse: one from the hand or the top of the library, once during each of its caster's turns (CR 118.9)."""
        keys = [key for owner, _, key in self.game._static_rules() if owner is seat and key.startswith("free_")]
        subtypes = card.type_line.partition("\u2014")[2].split()
        ways = [FREE_FROM_HAND] if (from_hand and "free_from_hand" in keys) or any(f"free_type:{t}" in keys for t in subtypes) else []
        if "free_once" in keys and self.game.active == seat.index and seat.free_once_turn != self.game.turn \
                and (from_hand or (seat.library and seat.library[0] is card)):
            ways.append(FREE_ONCE)
        return ways

    def _collect_evidence(self, seat: g.Seat, card: Card) -> bool:
        """"You may collect evidence N": exile cards with total mana value N or more from your graveyard. Whether its caster did."""
        needed = collect_evidence_of(card)
        if not needed or sum(int(c.cmc) for c in seat.graveyard) < needed:
            return False
        chosen: list[Card] = []
        while sum(int(c.cmc) for c in chosen) < needed:
            options = [c for c in seat.graveyard if not any(c is d for d in chosen)]
            pick = seat.player.choose(g.EVIDENCE_PROMPT(card.name), [c.name for c in options] + [g.EVIDENCE_NONE])
            if pick >= len(options):
                return False
            chosen.append(options[pick])
        for exiled in chosen:
            seat.graveyard.remove(exiled)
            self.game._move_card(seat, exiled, "exile")
        self.game.broadcast({"event": "collected_evidence", "seat": seat.index, "cards": [c.name for c in chosen]})
        self.game._left_graveyard(seat, chosen)
        return True

    def _casualty(self, seat: g.Seat, card: Card) -> int:
        """Casualty N (CR 702.153a): as the spell is cast its caster may sacrifice a creature with power N or greater; when they do, the
        spell is copied (one copy, made with the others the cast makes). How many copies: 1 or 0."""
        if (n := casualty_of(card)) is None:
            return 0
        options = [p for p in seat.battlefield if "Creature" in p.card.type_line and self.game.power(p) >= n]
        if not options:
            return 0
        pick = seat.player.choose(g.CASUALTY_PROMPT(card.name), [g.CASUALTY_NONE] + [self.game.label(p) for p in options])
        if not pick:
            return 0
        self.game._leave_together([(options[pick - 1], "sacrificed")])
        return 1

    def _conspire(self, seat: g.Seat, card: Card) -> bool:
        """Conspire (CR 702.78a): as the spell is cast its caster may tap two untapped creatures they control that share a color with it;
        when they do, it is copied. Whether they did."""
        if not has_keyword(card, "conspire"):
            return False
        options = [p for p in seat.battlefield if "Creature" in p.card.type_line and not p.tapped and set(p.card.colors) & set(card.colors)]
        if len(options) < 2:
            return False
        tapped: list[g.Permanent] = []
        for _ in range(2):
            pick = seat.player.choose(g.CONSPIRE_PROMPT(card.name), ([] if tapped else [g.CONSPIRE_NONE])
                                      + [self.game.label(p) for p in options if p not in tapped])
            if not tapped and not pick:
                return False
            tapped.append([p for p in options if p not in tapped][pick - (0 if tapped else 1)])
        for p in tapped:
            self.game.tap(p)
        return True

    def _assist(self, seat: g.Seat, card: Card, generic: int) -> int:
        """Assist (CR 702.132a): as the spell is cast, its caster may choose another player, who pays any amount of its generic mana
        (`generic`, what is left of it) with their own mana; how much they paid, the caster paying the rest. A spell is offered only when
        its caster can pay it all, so the help is never needed to cast it."""
        others = [s for s in self.game.live_seats() if s is not seat]
        if not generic or not others or not has_assist(card):
            return 0
        pick = seat.player.choose(g.ASSIST_PROMPT(card.name), [g.ASSIST_NONE] + [f"Player: {s.name} (seat {s.index})" for s in others])
        if not pick:
            return 0
        helper = others[pick - 1]
        with self.game._paying_for(seat, card):  # (their mana is spent on this spell: Cavern of Souls' mana counts for it)
            most = next(n for n in range(generic, -1, -1) if not n or self.game._pay_cost(helper, cost_of("{%d}" % n)) is not None)
        paid = helper.player.choose(g.ASSIST_PAY_PROMPT(card.name), [str(n) for n in range(most + 1)])
        if paid:
            with self.game._paying_for(seat, card):
                tapped = g._checked(self.game._pay_cost(helper, cost_of("{%d}" % paid)))
            self.game._spend_mana(helper, tapped)
            self.game.broadcast({"event": "assisted", "seat": helper.index, "card": card.name, "mana": paid})
        return paid

    def _pay_teamwork(self, seat: g.Seat, card: Card) -> bool:
        """Teamwork N: its caster may tap any number of untapped creatures they control with total power N or more (after the mana is
        paid, so a creature that tapped for mana can't). Whether they did."""
        needed = teamwork_of(card)
        untapped = [p for p in seat.battlefield if not p.tapped and "Creature" in p.card.type_line]
        if not needed or sum(max(0, self.game.power(p)) for p in untapped) < needed:
            return False
        chosen, total = [], 0
        while total < needed:
            options = [p for p in untapped if p not in chosen]
            pick = seat.player.choose(g.TEAMWORK_PROMPT(card.name), [self.game.label(p) for p in options]
                                      + [g.TEAMWORK_NONE])  # (nothing is tapped until the team is chosen)
            if pick >= len(options):
                return False
            chosen.append(options[pick])
            total += max(0, self.game.power(options[pick]))
        for creature in chosen:
            self.game.tap(creature)
        return True

    def _harmonize_options(self, seat: g.Seat, card: Card) -> list:
        """Harmonize: the untapped creatures `seat` could tap to pay {X} less for `card` (X: its power; summoning sickness doesn't
        matter) that leave the rest payable, after None (tap none) if the full cost can be paid."""
        options: list = [None] if self._payment(seat, card) is not None else []
        base = g._checked(self._cast_cost(seat, card))
        for creature in seat.battlefield:
            if creature.tapped or "Creature" not in creature.card.type_line:
                continue
            with self.game._paying_for(seat, card):
                if self.game._pay_cost(seat, base.reduced(max(0, self.game.power(creature))), exclude=creature) is not None:
                    options.append(creature)
        return options

    @staticmethod
    def _sacrifice_discount_max(seat: g.Seat, card: Card) -> int:
        """Rottenmouth Viper: how many permanents `seat` could sacrifice to cast `card` for {1} less each."""
        kind = sacrifice_discount(card)
        return sum(g._permanent_matches(kind, p.card) for p in seat.battlefield) if kind else 0

    def _sacrifice_discounts(self, seat: g.Seat, card: Card, from_command_zone: bool = False, x: int = 0, kickers: tuple[str, ...] = (),
                             extra: str = "", delve: int = 0) -> list[int]:
        """Rottenmouth Viper: the numbers of permanents `seat` can sacrifice and pay the rest of `card`'s cost with, counting only the
        permanents left once a Treasure that pays for the mana is gone."""
        kind = g._checked(sacrifice_discount(card))
        payable = []
        for n in range(self._sacrifice_discount_max(seat, card) + 1):
            payment = self._payment(seat, card, from_command_zone, x, None, kickers, extra, delve=delve + n)
            if payment is not None and sum(g._permanent_matches(kind, p.card) for p in seat.battlefield
                                           if id(p) not in self._sacrificed_for_mana(payment)) >= n:
                payable.append(n)
        return payable

    def _choose_sacrifice_discount(self, seat: g.Seat, card: Card, paying: Card, from_command_zone: bool, x: int,
                                   alternative: AlternativeCost | None, kickers: tuple[str, ...], extra: str, delve: int) -> int | None:
        """Rottenmouth Viper: "you may sacrifice any number of nonland permanents. This spell costs {1} less to cast for each permanent
        sacrificed this way." The caster picks among the numbers it can pay for, with the permanents left once a Treasure that pays
        for the mana is gone (CR 601.2b, 601.2f). 0 for a spell without it; None if no number will do."""
        if sacrifice_discount(card) is None or alternative is not None:
            return 0
        payable = self._sacrifice_discounts(seat, paying, from_command_zone, x, kickers, extra, delve)
        if len(payable) <= 1:
            return payable[0] if payable else None
        return payable[seat.player.choose(g.SACRIFICE_DISCOUNT_PROMPT(card.name), [str(n) for n in payable])]

    def _cast_cost(self, seat: g.Seat, card: Card, from_command_zone: bool = False, x: int = 0,
                   alternative: AlternativeCost | None = None, kickers: tuple[str, ...] = (), extra: str = "",
                   delve: int = 0) -> Cost | None:
        """The mana to pay for `card` with X = `x`. An alternative cost replaces the mana cost; commander tax and
        kicker are added, then cost reductions apply."""
        if alternative:
            cost = parse_cost(alternative.mana_cost) if alternative.mana_cost else Cost()  # Evoke and Overload cost mana
        else:
            cost = parse_cost(card.mana_cost)
        if cost is None:
            return None
        if from_command_zone:
            cost = cost.plus_generic(self.game.commander_tax(seat, card))
        for kicker in kickers:
            cost = cost + cost_of(kicker)
        if extra:  # entwine, or escalate for each mode beyond the first
            cost = cost + cost_of(extra)
        cost = cost.plus_generic(self.cost_increase(seat, card))  # CR 601.2f: increases are added before reductions apply
        return cost.with_x(x).reduced(self.cost_reduction(seat, card) + delve)

    def cost_increase(self, seat: g.Seat, card: Card) -> int:
        """How much more generic mana `card` costs `seat`: Sphere of Resistance's "Spells cost {1} more to cast.", Thalia's
        "Noncreature spells ...", "Spells your opponents cast ..." on any player's permanents."""
        spells_this_turn = sum(turn == self.game.turn for turn, _ in seat.cast_log)  # (the spell being cast is not in the log yet)
        taxes = sum(spells_this_turn for _, _, key in self.game._static_rules() if key == "spell_count_tax")  # Damping Sphere
        return taxes + sum(amount for owner in self.game.live_seats() for p in owner.battlefield if not self.game.loses_abilities(p)
                           for kind, opponents, amount in cost_increases(p.card)
                           if (not opponents or owner is not seat)
                           and (p.chosen_name == card.name if kind == "chosen name" else g._spell_matches(kind, card)))  # Disruptor Flute

    def cost_reduction(self, seat: g.Seat, card: Card) -> int:
        """How much less generic mana `card` costs `seat` (Medallions and the like)."""
        reduction = sum(amount for p in seat.battlefield for kind, amount in cost_reductions(p.card)
                        if g._spell_matches(kind, card))
        # Eminence (The Ur-Dragon): from the command zone or the battlefield, for other spells of the type
        reduction += sum(amount for source in [*seat.command_zone, *(p.card for p in seat.battlefield)]
                         for kind, amount in eminence_reductions(source) if source.name != card.name and g._spell_matches(kind, card))
        for p in seat.battlefield:  # Radagast, Momo: the first spell of a kind each turn (the spell being cast is not in the log yet)
            for kind, amount, your_turn in first_spell_reductions(p.card):
                if ((not your_turn or self.game.active == seat.index) and g._spell_matches(kind, card)
                        and not any(turn == self.game.turn and g._spell_matches(kind, c) for turn, c in seat.cast_log)):
                    reduction += amount
        kinds = card.type_line.partition("\u2014")[2].split()
        for owner in self.game.live_seats():  # Herald's Horn, Urza's Incubator: spells of the type a permanent chose
            for p in owner.battlefield:
                if p.chosen_type in kinds and not self.game.loses_abilities(p):
                    reduction += sum(amount for creature_only, yours_only, amount in chosen_cost_reductions(p.card)
                                     if (owner is seat or not yours_only) and ("Creature" in card.type_line or not creature_only))
        if (kind := affinity_for(card)) is not None:  # Affinity for planeswalkers
            reduction += sum(has_type(p.card, kind) for p in seat.battlefield)
        if "{X}" in card.mana_cost and not any("{X}" in c.mana_cost for turn, c in seat.cast_log if turn == self.game.turn):
            reduction += sum(p.counters.get("+1/+1", 0) for p in seat.battlefield if x_spell_discount(p.card))  # Zimone
        for p in seat.battlefield:  # Pearl-Ear, Imperial Advisor: affinity for Auras
            if (kind := granted_affinity(p.card)) and g._spell_matches(kind, card):
                reduction += sum(has_type(a.card, "aura") for a in seat.battlefield)
        if not any(c is card for c in seat.hand):  # Advanced Reconstruction: spells cast from anywhere other than your hand
            reduction += sum(non_hand_cost_reduction(p.card) for p in seat.battlefield)
        if (conditional := conditional_cost_reduction(card)) and self.game.condition_holds(conditional[1], seat):
            reduction += conditional[0]
        if reduced_by_total_power(card):
            reduction += sum(self.game.power(p) for p in seat.battlefield if "Creature" in p.card.type_line)
        if greatest := reduced_by_greatest(card):  # The Great Henge, Sunderflock
            stat, kind = greatest
            reduction += max((self.game.power(p) if stat == "power" else int(p.card.cmc) for p in seat.battlefield
                              if has_type(p.card, kind)), default=0)
        if own := self_cost_reduction(card):  # "This spell costs {1} less to cast for each creature on the battlefield."
            amount, what = own
            counted = (sum(has_type(p.card, "creature") for s in self.game.live_seats() for p in s.battlefield) if what == "creature"
                       else self.game.basic_land_types(seat) if what == "basic land type"  # Domain
                       else (seat.discards_turn[1] if seat.discards_turn[0] == self.game.turn else 0) if what == "cycled or discarded"
                       else (seat.draw_count if seat.draw_turn == self.game.turn else 0) if what == "drawn"  # Deem Inferior
                       else sum(any(t in c.type_line for t in ("Instant", "Sorcery")) or (c.alternate is not None and "Adventure" in c.alternate.type_line)
                                for c in seat.graveyard) if what == "instant, sorcery or Adventure"  # Hearth Elemental
                       else sum(g._card_matches(what, c) for c in seat.graveyard))
            reduction += amount * counted
        return reduction

    def _extra_costs(self, card: Card, kicked: int, bought_back: bool = False) -> list:
        """The non-mana costs of casting `card`: its additional costs, plus a non-mana kicker cost if kicked and a non-mana
        buyback cost if bought back."""
        kicker = kicker_other_cost(card) if kicked else None
        buyback = buyback_other_cost(card) if bought_back else None
        return additional_costs(card) + ([kicker] if kicker else []) + ([buyback] if buyback else [])

    def _can_pay_extras(self, seat: g.Seat, card: Card, alternative: AlternativeCost | None, kicked: int = 0,
                        bought_back: bool = False, afford: Callable[[str], Payment | None] | None = None) -> bool:
        """Whether `seat` can pay the parts of casting `card` that aren't mana: additional costs (one of the options in "sacrifice
        an artifact or discard a card or pay {2}"), a non-mana kicker cost, and `alternative`'s condition, life and card to exile.
        `afford` gives the permanents that pay the mana cost with the extra mana an option adds, or None if it can't be paid."""
        return bool(self._payable_options(seat, card, alternative, kicked, bought_back, afford))

    def _payable_options(self, seat: g.Seat, card: Card, alternative: AlternativeCost | None, kicked: int = 0,
                         bought_back: bool = False, afford: Callable[[str], Payment | None] | None = None) -> list[tuple]:
        """The ways to choose one option of each "this or that" additional cost that `seat` can pay (one empty way if the card
        has none)."""
        extras = self._extra_costs(card, kicked, bought_back)
        plain = [c for c in extras if not c.options]
        ways = []
        for picked in itertools.product(*(c.options for c in extras if c.options)):
            if not self._extras_payable(seat, card, alternative, plain + list(picked)):
                continue
            if afford is not None:
                payment = afford("".join(o.mana for o in picked))
                if payment is None or not self._sacrifices_survive(seat, plain + list(picked), payment):
                    continue
            ways.append(picked)
        return ways

    def _pick_options(self, seat: g.Seat, card: Card, alternative: AlternativeCost | None, kicked: int, bought_back: bool,
                      afford: Callable[[str], Payment | None]) -> tuple:
        """The option of each "this or that" additional cost that `seat` pays: asked when more than one way can be paid."""
        ways = self._payable_options(seat, card, alternative, kicked, bought_back, afford)
        if len(ways) > 1:
            return ways[seat.player.choose(g.COST_PROMPT(card.name), [", ".join(g._extra_text(o) for o in way) for way in ways])]
        return ways[0] if ways else ()

    def _extras_payable(self, seat: g.Seat, card: Card, alternative: AlternativeCost | None, extras: list) -> bool:
        others = list(seat.hand)
        if card in others:
            others.remove(card)
        if sum(c.life for c in extras) + (alternative.life if alternative else 0) > seat.life:  # CR 119.4
            return False
        if sum(c.discard for c in extras) > len(others):
            return False
        if any(c.blight for c in extras) and not any(g._permanent_matches("creature", p.card) for p in seat.battlefield):
            return False  # blight needs a creature you control to put the counters on
        for kind in {c.sacrifice for c in extras if c.sacrifice and not c.sacrifice_x}:
            needed = sum(c.sacrifice == kind for c in extras if not c.sacrifice_x)
            if sum(g._permanent_matches(kind, p.card) for p in seat.battlefield) < needed:
                return False
        if alternative is None:
            return True
        if alternative.commander and not any(p.card.name in (p.owner or seat).commander_names for p in seat.battlefield):
            return False
        if alternative.not_your_turn and self.game.active == seat.index:
            return False
        if alternative.requires and not any(g._permanent_matches(alternative.requires, p.card) for p in seat.battlefield):
            return False  # Snuff Out: "If you control a Swamp"
        if alternative.opponent_requires and not any(g._permanent_matches(alternative.opponent_requires, p.card)
                                                     for o in self.game.opponents(seat) for p in o.battlefield):
            return False  # Submerge: "If an opponent controls a Forest"
        if alternative.no_lands_in_hand and any("Land" in c.type_line for c in others):
            return False  # Land Grant: "If you have no land cards in hand"
        if alternative.spectacle and not any(o.life_lost_turn == self.game.turn and o.life_lost_amount > 0 for o in self.game.opponents(seat)):  # CR 702.137
            return False
        if alternative.opponent_spells and not any(sum(turn == self.game.turn for turn, _ in o.cast_log) >= alternative.opponent_spells
                                                    for o in self.game.opponents(seat)):
            return False  # Mindbreak Trap: "If an opponent cast three or more spells this turn"
        if alternative.return_count and sum(g._permanent_matches(alternative.returns, p.card) for p in seat.battlefield) < alternative.return_count:
            return False  # Daze: an Island to return
        return not alternative.exile_color or any(alternative.exile_color in c.colors for c in others)

    def _pay_extras(self, seat: g.Seat, card: Card, alternative: AlternativeCost | None,
                    graveyard: GraveyardCast | None = None, x: int = 0, kicked: int = 0, bought_back: bool = False,
                    picked: tuple = ()) -> tuple[Card, ...]:
        """Pay the non-mana costs of casting `card`, which has already left its zone. Returns the cards its additional costs
        discarded."""
        escaped: list[Card] = []
        for _ in range(graveyard.exile if graveyard else 0):  # Escape: exile other cards from the graveyard
            exiled = seat.graveyard[seat.player.choose(g.ESCAPE_PROMPT, [c.name for c in seat.graveyard])]
            seat.graveyard.remove(exiled)
            self.game.broadcast({"event": "left_graveyard", "seat": seat.index, "card": exiled.name, "to": "exile"})
            self.game._move_card(seat, exiled, "exile")
            escaped.append(exiled)
        if escaped:
            self.game._left_graveyard(seat, escaped)
        if graveyard and graveyard.life:  # "Flashback\u2014{1}{U}, Pay 3 life."
            self.game.change_life(seat, -graveyard.life)
        sacrifice, sacrifices = (graveyard.sacrifice, graveyard.sacrifices) if graveyard else ("", 0)
        for _ in range(sacrifices):  # "Flashback\u2014Sacrifice three creatures."
            options = [p for p in seat.battlefield if g._permanent_matches(sacrifice, p.card)]
            choice = options[seat.player.choose(g.SACRIFICE_COST_PROMPT(card.name), [self.game.label(p) for p in options])]
            self.game._leave_together([(choice, "sacrificed")])
        if graveyard and (graveyard.discard_land or graveyard.discard):  # Retrace: a land card; Twinned Vision's flashback: any card
            options = [c for c in seat.hand if is_land(c) or not graveyard.discard_land]
            discarded = options[seat.player.choose(g.DISCARD_PROMPT, [c.name for c in options])]
            seat.hand.remove(discarded)
            self.game.broadcast({"event": "discard", "seat": seat.index, "card": discarded.name})
            if graveyard.discard:  # a discard like any other (madness, "whenever you discard")
                self.game._discard_into_zone(seat, discarded)
                self.game._discarded(seat, discarded)
            else:
                self.game._move_card(seat, discarded, "graveyard")
        returns, return_count = (alternative.returns, alternative.return_count) if alternative else ("", 0)
        for _ in range(return_count):  # Daze: "return an Island you control to its owner's hand"; Fireblast: "sacrifice two Mountains"
            options = [p for p in seat.battlefield if g._permanent_matches(returns, p.card)]
            if alternative and alternative.sacrificed:
                choice = options[seat.player.choose(g.SACRIFICE_COST_PROMPT(card.name), [self.game.label(p) for p in options])]
                self.game._leave_together([(choice, "sacrificed")])
            else:
                self.game.return_to_hand(options[seat.player.choose(g.RETURN_COST_PROMPT(card.name), [self.game.label(p) for p in options])])
        if alternative and alternative.sneak:  # CR 702.190a, 601.2h: returned as the cost is paid, after the targets were chosen
            attacks = self.game._unblocked_attackers(seat)
            attack = attacks[seat.player.choose(g.SNEAK_PROMPT(card.name), [self.game.label(a.attacker) for a in attacks]) if len(attacks) > 1 else 0]
            self.game.return_to_hand(attack.attacker)
            self.sneaked = (attack.defender, attack.walker)
        if alternative and alternative.no_lands_in_hand:  # Land Grant: the hand is revealed
            self.game.broadcast({"event": "revealed_hand", "seat": seat.index, "cards": [c.name for c in seat.hand]})
        if alternative and alternative.exile_color:
            options = [c for c in seat.hand if alternative.exile_color in c.colors]
            exiled = options[seat.player.choose(g.PITCH_PROMPT, [c.name for c in options])]
            seat.hand.remove(exiled)
            self.game.broadcast({"event": "exiled_from_hand", "seat": seat.index, "card": exiled.name})
            self.game._move_card(seat, exiled, "exile")
        extras = [c for c in self._extra_costs(card, kicked, bought_back) if not c.options] + list(picked)
        paid: list[Card] = []
        sacrificed: list[g.Permanent] = []  # what an additional cost sacrificed: Fling and Reckoner's Bargain read it
        for extra in extras:
            if extra.discard:
                discarded = seat.hand[seat.player.choose(g.DISCARD_PROMPT, [c.name for c in seat.hand])]
                paid.append(discarded)
                seat.hand.remove(discarded)
                self.game.broadcast({"event": "discard", "seat": seat.index, "card": discarded.name})
                self.game._discard_into_zone(seat, discarded)
            if extra.blight:
                self.game.blight(seat, extra.blight, card.name)
            for _ in range(x if extra.sacrifice_x else 1 if extra.sacrifice else 0):
                options = [p for p in seat.battlefield if g._permanent_matches(extra.sacrifice, p.card)]
                choice = options[seat.player.choose(g.SACRIFICE_COST_PROMPT(card.name), [self.game.label(p) for p in options])]
                sacrificed.append(choice)
                self.game.cost_sacrificed_power = sum(self.game.power(p) for p in sacrificed)  # as it last was, before it leaves
                self.game.cost_sacrificed_toughness = sum(self.game.toughness(p) or 0 for p in sacrificed)
                self.game.cost_sacrificed_value = int(sum(p.card.cmc for p in sacrificed))
                self.game._leave_together([(choice, "sacrificed")])
        life = (sum(c.life for c in extras) + (alternative.life if alternative else 0)
                + (x if any(c.life_x for c in additional_costs(card)) else 0))
        if life:
            self.game.change_life(seat, -life)
        return tuple(paid)

    def _max_x(self, seat: g.Seat, card: Card, from_command_zone: bool, kickers: tuple[str, ...], extra: str = "",
               alternative: AlternativeCost | None = None) -> int:
        x = 0
        while x < g.MAX_X and self._payment(seat, card, from_command_zone, x + 1, alternative, kickers=kickers, extra=extra) is not None:
            x += 1
        return x

    def _choose_kicks(self, seat: g.Seat, card: Card, effects: list | None, from_command_zone: bool,
                      alternative: AlternativeCost | None) -> tuple[int, tuple[str, ...]]:
        """Ask which kicker costs to pay: yes or no, any affordable number for multikicker, or each of two kicker
        costs. Returns (times kicked, mana kicker costs paid). A kick is only offered when it can be paid and the
        spell's kicked targets exist."""
        costs = kicker_costs(card)
        if not costs and kicker_other_cost(card) is None:
            return 0, ()

        def possible(kickers: tuple[str, ...], kicked: int) -> bool:
            return (self.game._targets_exist(seat, kicked_effects(effects, kicked, kickers) or [], source_qualities(card))
                    and self._can_pay_extras(seat, card, alternative, kicked)
                    and self._payment(seat, card, from_command_zone, alternative=alternative, kickers=kickers) is not None)

        if is_multikicker(card):
            most = 0
            while most < g.MAX_X and possible(costs * (most + 1), most + 1):
                most += 1
            times = seat.player.choose(g.MULTIKICKER_PROMPT(card.name), [str(n) for n in range(most + 1)]) if most else 0
            return times, costs * times
        if len(costs) == 2:
            chosen: tuple[str, ...] = ()
            for cost in costs:
                if (possible(chosen + (cost,), len(chosen) + 1)
                        and seat.player.choose(g.KICKER_PROMPT(f"{card.name} ({cost})"), g.YES_NO) == 0):
                    chosen += (cost,)
            return len(chosen), chosen
        if possible(costs, 1) and seat.player.choose(g.KICKER_PROMPT(card.name), g.YES_NO) == 0:
            return 1, costs
        return 0, ()

    def _choose_splices(self, seat: g.Seat, card: Card, paying: Card, from_command_zone: bool, alternative: AlternativeCost | None,
                        kickers: tuple[str, ...], extra: str) -> list[Card]:
        """Splice onto Arcane (CR 702.47): as an Arcane spell is cast, each other card in hand with a splice cost may be revealed and its
        cost paid on top of everything else; the spell gets that card's effects, and the card stays in hand."""
        if not has_type(card, "Arcane"):
            return []
        chosen: list[Card] = []
        for other in [c for c in seat.hand if c is not card and splice_cost(c)]:
            more = extra + "".join(g._checked(splice_cost(c)) for c in chosen) + g._checked(splice_cost(other))
            if self._payment(seat, paying, from_command_zone, alternative=alternative, kickers=kickers, extra=more) is not None \
                    and seat.player.choose(g.SPLICE_PROMPT(other.name), g.YES_NO) == 0:
                chosen.append(other)
                self.game.broadcast({"event": "revealed", "seat": seat.index, "card": other.name})
        return chosen

    def _choose_buyback(self, seat: g.Seat, card: Card, from_command_zone: bool, kickers: tuple[str, ...], extra: str,
                        alternative: AlternativeCost | None) -> bool:
        """Buyback: ask whether to pay it, when the spell has one and it can be paid on top of everything else."""
        mana = buyback_cost(card)
        if mana is None and buyback_other_cost(card) is None:
            return False
        return (self._can_pay_extras(seat, card, alternative, bought_back=True)
                and self._payment(seat, card, from_command_zone, alternative=alternative, kickers=kickers,
                                  extra=extra + (mana or "")) is not None
                and seat.player.choose(g.BUYBACK_PROMPT(card.name), g.YES_NO) == 0)

    def _choose_gift(self, seat: g.Seat, card: Card, effects: list | None) -> g.Seat | None:
        """Gift: the caster may promise an opponent the gift as the spell is cast (only if what a promised gift adds can be done).
        Returns that opponent, or None."""
        if gift_of(card) is None:
            return None
        opponents = [o for o in self.game.opponents(seat) if not o.lost]
        if not opponents or not self.game._targets_exist(seat, kicked_effects(effects, 1) or [], source_qualities(card)):
            return None
        pick = seat.player.choose(g.GIFT_PROMPT(card.name), ["Don't promise a gift"] + [f"Give it to {o.name} (seat {o.index})" for o in opponents])
        return opponents[pick - 1] if pick else None

    def _choose_modes(self, seat: g.Seat, card: Card, modal: Modal, from_command_zone: bool = False,
                      casting: bool = False, source: g.Permanent | None = None) -> tuple[list, str]:
        """Ask the controller for the modes of a modal spell or ability (only ones with legal targets are offered):
        the chosen modes' effects in printed order, and any extra mana cost for them. When casting, entwine (all the
        modes) and escalate (each mode beyond the first) are offered if they can be paid for."""
        colors = source_qualities(card)
        available = [i for i, effects in enumerate(modal.modes) if self.game._targets_exist(seat, effects, colors, source)]
        if modal.fresh and source is not None:  # "choose one that hasn't been chosen this turn"
            available = [i for i in available if source.triggered_turn.get("mode: " + modal.texts[i]) != self.game.turn]
        if len(available) < (min(modal.min, 1) if modal.repeat else modal.min):
            return [], ""
        if modal.optional and seat.player.choose(g.OPTIONAL_PROMPT(card.name), g.YES_NO) != 0:
            return [], ""  # "you may choose two": declined
        entwine, escalate = (entwine_cost(card), escalate_cost(card)) if casting else (None, None)
        if modal.commander_both and any(p.card.name in (p.owner or seat).commander_names for p in seat.battlefield):
            modal = dataclasses.replace(modal, max=len(modal.modes))  # "if you control a commander ... you may choose both"
        if modal.more_if_control and any(g._permanent_matches(modal.more_if_control, p.card) for p in seat.battlefield):
            modal = dataclasses.replace(modal, max=modal.more_max)  # Flame of Anor: "If you control a Wizard ..., you may choose two"
        if (entwine and len(available) == len(modal.modes) > 1
                and self._payment(seat, card, from_command_zone, extra=entwine) is not None
                and seat.player.choose(g.ENTWINE_PROMPT(card.name), g.YES_NO) == 0):
            return [effect for modes in modal.modes for effect in modes], entwine
        chosen: list[int] = []
        if modal.mode_costs:  # Spree: one or more modes, each adding its cost, as many as the caster can pay for (CR 702.172)
            paid = ""
            while True:
                affordable = [i for i in available if i not in chosen
                              and self._payment(seat, card, from_command_zone, extra=paid + modal.mode_costs[i]) is not None]
                if not affordable:
                    break
                options = [g._shown(modal.texts[i], card) for i in affordable] + ([g.DONE_MODES] if chosen else [])
                pick = seat.player.choose(g.MODE_PROMPT(card.name), options)
                if pick == len(affordable):
                    break
                chosen.append(affordable[pick])
                paid += modal.mode_costs[affordable[pick]]
            return [effect for i in sorted(chosen) for effect in modal.modes[i]], paid
        if modal.costs:  # a Season: spend up to `max` pawprints, each mode as often as it fits
            left = modal.max
            while usable := [i for i in available if modal.costs[i] <= left]:
                pick = seat.player.choose(g.MODE_PROMPT(card.name), [g._shown(modal.texts[i], card) for i in usable] + [g.DONE_MODES])
                if pick == len(usable):
                    break
                chosen.append(usable[pick])
                left -= modal.costs[usable[pick]]
            return [effect for i in sorted(chosen) for effect in modal.modes[i]], ""
        while len(chosen) < modal.max and (modal.repeat or len(chosen) < len(available)):
            if escalate and chosen and self._payment(seat, card, from_command_zone,
                                                     extra=escalate * len(chosen)) is None:
                break  # another mode would cost more than the caster has
            remaining = [i for i in available if modal.repeat or i not in chosen]
            options = [g._shown(modal.texts[i], card) for i in remaining]
            if len(chosen) >= modal.min:
                options.append(g.DONE_MODES)
            pick = seat.player.choose(g.MODE_PROMPT(card.name), options)
            if pick == len(remaining):
                break
            chosen.append(remaining[pick])
        if modal.fresh and source is not None:
            source.triggered_turn.update({"mode: " + modal.texts[i]: self.game.turn for i in chosen})
        extra = escalate * (len(chosen) - 1) if escalate and len(chosen) > 1 else ""
        return [effect for i in sorted(chosen) for effect in modal.modes[i]], extra

    def _choose_targets(self, seat: g.Seat, effects, source_name: str, source: g.Permanent | None = None,
                        colors: frozenset[str] = frozenset()) -> tuple[list, list[str]] | None:
        self.game.targeting_source = source
        try:
            return self._choose_targets_now(seat, effects, source_name, source, colors)
        finally:
            self.game.targeting_source = None

    def _choose_targets_now(self, seat: g.Seat, effects, source_name: str, source: g.Permanent | None = None,
                            colors: frozenset[str] = frozenset()) -> tuple[list, list[str]] | None:
        """Ask `seat` for a target per targeting effect: (targets, labels), or None if one has no legal target.
        "Another target ..." can't be `source` itself, and
        nothing with protection from `colors` (the colors of the spell or source) can be chosen."""
        targets, labels = [], []
        chosen: dict[str, set[int]] = {}  # kind -> which of its options were already chosen ("up to two target ...")
        for effect in effects or []:
            kind = target_kind(effect)
            if not kind:
                continue
            kind = self.game._fixed_kind(kind, source)
            if getattr(effect, "per_player", False):  # "for each player, ... up to one target creature that player controls"
                picked = []
                for owner in self.game.turn_order_from_active():
                    if owner is seat and effect.per_player == "opponent":
                        continue  # The Theorist, Jace Beleren: "For each opponent, ..."
                    pool = [o for o in self.game.target_options(kind, seat, colors) if self.game.controller_of(o[1]) is owner]
                    if pool:  # "up to one" may be no target; Guff Rewrites History's "choose target" must be one when there is one
                        pick = seat.player.choose(g.TARGET_PROMPT(source_name), [o[0] for o in pool]
                                                  + ([g.NO_TARGET] if getattr(effect, "optional_target", False) else []))
                        if pick < len(pool):
                            picked.append(pool[pick][1])
                targets.append(picked)
                labels.append(", ".join(self.game.label(p) for p in picked) or g.NO_TARGET)
                continue
            if getattr(effect, "up_to_x", False) or getattr(effect, "any_number", False):
                # "up to X target creatures", "X target creatures", "any number of target creatures": one slot holding a list
                picked: list = []
                picked_labels: list[str] = []
                taken_here = set()
                exact = getattr(effect, "exact_x", False)  # "X target creatures": no stopping early
                limit = self.game.targeting_x if getattr(effect, "up_to_x", False) else (
                    getattr(effect, "max_targets", 0) or (self.game.targeting_max if self.game.targeting_max is not None else g.MAX_TARGETS))
                for _ in range(limit):
                    pool = [(i, o) for i, o in enumerate(self.game.target_options(kind, seat, colors)) if i not in taken_here
                            and not (getattr(effect, "another", False) and self.game.option_is_source(o[1], source))]  # "other target creatures"
                    if not pool:
                        break
                    pick = seat.player.choose(g.TARGET_PROMPT(source_name),
                                              [o[1][0] for o in pool] + ([] if exact else [g.NO_TARGET]))
                    if pick == len(pool):
                        break
                    taken_here.add(pool[pick][0])
                    picked.append(pool[pick][1][1])
                    picked_labels.append(pool[pick][1][0])
                targets.append(picked)
                labels.append(", ".join(picked_labels) or g.NO_TARGET)
                continue
            taken = chosen.setdefault(kind, set())
            options = [(i, o) for i, o in enumerate(self.game.target_options(kind, seat, colors))
                       if not (getattr(effect, "another", False) and self.game.option_is_source(o[1], source))
                       and not (getattr(effect, "same_controller", False) and targets
                                and self.game.controller_of(o[1]) is not self.game.controller_of(targets[-1]))
                       and not (getattr(effect, "distinct", False) and i in taken)
                       and not (getattr(effect, "same_graveyard", False) and isinstance(o[1], g.GraveyardTarget)  # "from a single graveyard"
                                and any(isinstance(t, g.GraveyardTarget) and t.seat is not o[1].seat for t in targets))
                       and not (getattr(effect, "not_chosen", False) and any(o[1] is t for t in targets))]
            if getattr(effect, "optional_target", False):  # "up to one target": it can be left out
                options.append((-1, (g.NO_TARGET, None)))
            if not options:
                return None
            index, (label, target) = options[seat.player.choose(g.TARGET_PROMPT(source_name), [o[1][0] for o in options])]
            if index >= 0:
                taken.add(index)
            targets.append(target)
            labels.append(label)
        return targets, labels

    def _payment(self, seat: g.Seat, card: Card, from_command_zone: bool = False, x: int = 0,
                 alternative: AlternativeCost | None = None, kickers: tuple[str, ...] = (), extra: str = "",
                 delve: int = 0) -> Payment | None:
        """The permanents to tap for `card` with X = `x`, or None if it can't be paid for now."""
        cost = self._cast_cost(seat, card, from_command_zone, x, alternative, kickers, extra, delve)
        if cost is None:
            return None
        with self.game._paying_for(seat, card):
            return self.game._pay_cost(seat, cost)

    def _x_values_with_targets(self, seat: g.Seat, effects, colors: frozenset[str], most: int) -> list[int]:
        """The X from 0 to `most` for which every "target creature with mana value X" has a legal target. Any X will do
        for a spell whose targets don't depend on X."""
        kinds = [kind for e in effects or [] if (kind := target_kind(e)) and (" with mana value x" in kind or "|p<=x:" in kind)]  # (in a graveyard
        # kind too; Ruthless Technomancer: "creature card with power X or less")
        if not kinds:
            return list(range(most + 1))
        saved, good = self.game.targeting_x, []
        try:
            for n in range(most + 1):
                self.game.targeting_x = n
                if all(self.game.target_options(self.game._fixed_kind(kind, None), seat, colors) for kind in kinds):
                    good.append(n)
        finally:
            self.game.targeting_x = saved
        return good

    def _cast_owner(self, seat: g.Seat, card: Card, zone: list[Card]) -> g.Seat | None:
        """Whose card `card` is when `seat` casts it from `zone` and it isn't theirs: the seat whose zone it is in, or the one
        Ragavan took it from. None for the caster's own card."""
        for other in self.game.seats:
            if other is not seat and any(zone is z for z in (other.hand, other.graveyard, other.exile, other.library)):
                return other
        if zone is seat.exile:
            entry = next((e for e in seat.borrowed if e[0] is card), None)
            if entry is not None:
                seat.borrowed.remove(entry)
                return entry[1]
        return None

    def _sacrifices_survive(self, seat: g.Seat, extras: list, payment: list[g.Permanent]) -> bool:
        """Whether enough permanents are left for the sacrifice costs once the mana payment has sacrificed the sources that go
        with their mana (a Treasure or an Eldrazi Spawn can pay for the mana or be the sacrifice, not both)."""
        spent = self._sacrificed_for_mana(payment)
        for kind in {c.sacrifice for c in extras if c.sacrifice and not c.sacrifice_x}:
            needed = sum(c.sacrifice == kind for c in extras if not c.sacrifice_x)
            if sum(g._permanent_matches(kind, p.card) for p in seat.battlefield if id(p) not in spent) < needed:
                return False
        return True

    @staticmethod
    def _sacrificed_for_mana(payment: list[g.Permanent]) -> set[int]:
        """The sources in a mana payment that are sacrificed to make their mana (Treasure, Eldrazi Spawn), by id."""
        return {id(p) for p in payment if not is_land(p.card) and mana_ability_sacrifices(p.card)}

    def _choose_replicate(self, seat: g.Seat, card: Card, from_command_zone: bool, kickers: tuple[str, ...], extra: str,
                          alternative: AlternativeCost | None) -> int:
        """Replicate {cost}: how many times to pay it (any affordable number)."""
        cost = replicate_cost(card)
        if cost is None:
            return 0
        most = 0
        while (most < g.MAX_X and self._payment(seat, card, from_command_zone, alternative=alternative, kickers=kickers,
                                              extra=extra + cost * (most + 1)) is not None):
            most += 1
        return seat.player.choose(g.REPLICATE_PROMPT(card.name), [str(n) for n in range(most + 1)]) if most else 0
