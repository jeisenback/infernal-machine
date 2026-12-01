"""Paying for things with mana (CR 106, 601.2g-h): which permanents can make which mana, what pays a cost, and tapping them.

`Game` holds a `ManaPayer` (as it holds a `Combat`) and keeps thin methods that call it, so the effects and the tests go through
`game._pay_cost` and the like as before. The payer reads the board through its back-reference to the game.
"""

from __future__ import annotations

import contextlib
import dataclasses
from dataclasses import dataclass
from itertools import combinations, permutations
from typing import TYPE_CHECKING

from .analysis import is_land
from .cards import Card, has_keyword
from .effects import (rules_statics, additional_land_mana, charge_mana, chosen_color_mana, counter_mana, counter_removal_mana, filter_mana_ability,
                      granted_land_mana, granted_mana, group_mana_grants, WITH_COUNTER, has_next_x_rider, is_identity_mana_land, land_mana_units,
                      makes_mana_by_power, one_color_mana_amount, mana_ability, mana_ability_needs_no_tap, mana_ability_sacrifices, mana_among_legendary,
                      mana_bonus, counter_any_color, mana_by_amount, mana_by_count, mana_condition, mana_extra_cost, mana_life_condition, mana_life_cost, mana_life_types, mana_lines,
                      mana_exerts, mana_of_imprinted, mana_pain, mana_per_color, mana_skips_untap, mana_per_count, mana_restriction, mana_threshold, reflected_mana, restricted_mana,
                      tap_mana, with_granted_mana)
from .filters import has_type, matches, parse_filter
from .mana import GENERIC_ONLY, NOT_GENERIC, SNOW, Cost, parse_cost, pay

if TYPE_CHECKING:
    from .game import Game, Permanent, Seat

MAX_LIFE_MANA = 10  # Channel: how many life-paid {C} the payer offers at once


@dataclass(frozen=True)
class ManaSource:
    """One mana a permanent can make when tapped, and whether making it hurts (painlands, Talismans)."""
    permanent: "Permanent | None"  # None: mana already in the pool
    types: frozenset[str]  # one mana of one of these types
    pain: frozenset[str] = frozenset()  # types that deal `damage` to the controller when produced
    damage: int = 0
    life: bool = False  # the `damage` is life paid (Mana Confluence), not damage dealt
    restriction: str | None = None  # what the mana may be spent on (see effects.mana_restriction)
    counter: str | None = None  # the counter removed from the permanent when this mana is used (Vivid and depletion lands)
    counter_free: frozenset[str] = frozenset()  # ... unless it pays for one of these types (the Vivid land's own color)
    counter_each: bool = False  # one counter comes off for each of this permanent's mana that is used (the storage lands)


def _snowy(permanent: "Permanent", types: frozenset[str]) -> frozenset[str]:
    """A snow permanent's mana can also pay for {S}."""
    return types | {SNOW} if "Snow" in permanent.card.type_line else types


def _painful(source: ManaSource, symbol: frozenset[str] | None) -> bool:
    """Whether tapping `source` for mana paying `symbol` (None: generic, so any type will do) makes a painful type."""
    options = source.types if symbol is None else source.types & symbol
    return bool(source.pain) and all(t in source.pain for t in options)


def _pain(source: ManaSource, symbol: frozenset[str] | None) -> int:
    """Damage for tapping `source` for mana paying `symbol`."""
    return source.damage if _painful(source, symbol) else 0


class Payment(list["Permanent"]):
    """The permanents to tap for a cost; `pain` is the damage their mana deals to the payer, `life` the life it costs,
    `pool` the mana types it uses up from the payer's mana pool."""
    pain: int = 0
    life: int = 0
    pool: tuple[frozenset[str], ...] = ()
    filters: tuple["Permanent", ...] = ()  # the permanents whose Signet-style ability ("{1}, {T}: Add ...") was used
    counters: tuple[tuple["Permanent", str, int], ...] = ()  # the lands whose mana cost counters (Vivid, depletion, storage): which, how many
    stays_tapped: tuple["Permanent", ...] = ()  # the lands tapped for mana that keeps them tapped through the next untap step (Cloudcrest Lake)
    phyrexian_life: int = 0  # how many Phyrexian mana symbols were paid with 2 life instead of mana (Compleated reads it)
    surplus: tuple[frozenset[str], ...] = ()  # the mana the tapped permanents made and the cost did not use: it goes to the pool (CR 106.4)
    spent: tuple[frozenset[str], ...] = ()  # the types each mana spent on the cost itself could be ("if {U}{U} was spent to cast it")
    spent_from: tuple["Permanent | None", ...] = ()  # the permanent that made each of those mana (None: from the pool), not a filter's own cost


class ManaPayer:
    """What pays for a cost: the mana each permanent can make now, the cheapest set of them that pays, and tapping them."""

    def __init__(self, game: Game):
        self.game = game
        self._spending_spell: Card | None = None  # the spell mana is being paid for right now (Cavern of Souls, convoke)
        self._spending_x = False  # ... or an ability whose cost has {X}
        self._waterbending = False  # ... or an ability with a waterbend cost (artifacts and creatures can be tapped for {1})
        self._spending_from_hand = False  # ... and whether that spell is being cast from its owner's hand

    @contextlib.contextmanager
    def _paying_for(self, seat: Seat, card: Card):
        """While mana is paid for casting `card`, which is still in the zone it is cast from."""
        self._spending_spell, self._spending_from_hand = card, any(c is card for c in seat.hand)
        try:
            yield
        finally:
            self._spending_spell, self._spending_from_hand = None, False

    @staticmethod
    def _restricted_mana_ok(source: Permanent, limited, spell: Card | None) -> bool:
        """Whether `source`'s restricted mana can pay for `spell`: one of the kind the ability names (filters.py), and of the type the
        permanent chose as it entered when the ability says "of the chosen type"."""
        if spell is None or not parse_filter(limited.spell).matches(spell):
            return False
        return not limited.chosen or source.chosen_type in spell.type_line.partition("\u2014")[2].split()

    def _restricted_units(self, seat: Seat, permanent: Permanent, limited) -> list[frozenset[str]]:
        """The mana a restricted ability makes for what is being paid for now, or nothing."""
        if not self._restricted_mana_ok(permanent, limited, self._spending_spell):
            return []
        if limited.condition is not None and not self.game.condition_holds(limited.condition, seat, permanent):
            return []
        return list(limited.mana)

    def _restriction_ok(self, restriction: str | None) -> bool:
        """Whether mana limited by `restriction` can pay for what is being paid for now."""
        if restriction is None or restriction == "not_generic":  # (Jegantha's mana is marked instead: see NOT_GENERIC)
            return True
        spell = self._spending_spell
        if restriction == "not_from_hand":  # Heartwood Crafter: only spells cast from hand are off limits
            return not self._spending_from_hand
        if restriction == "instant_or_sorcery":  # Galazeth Prismari
            return spell is not None and ("Instant" in spell.type_line or "Sorcery" in spell.type_line)
        if restriction == "x_cost":
            return self._spending_x or (spell is not None and "{X}" in spell.mana_cost)
        return spell is not None and (spell.cmc >= 5 or "{X}" in spell.mana_cost)

    def _mana_sources(self, seat: Seat, exclude: Permanent | None = None) -> list[ManaSource]:
        """One entry per mana each untapped permanent can make: nonland sources first, then lands, and sources that sacrifice
        themselves (Treasure) last. `pay` does not take them in that order; `_pay_mana` leaves the sacrificing ones for last."""
        abilities, lands, sacrifices = [], [], []
        pooled = [ManaSource(None, unit) for unit in seat.mana_pool]
        foods = sum(has_type(p.card, "food") for p in seat.battlefield)  # Gilded Goose: one Food per use
        grants = [g for p in seat.battlefield if not self.game.loses_abilities(p) for g in group_mana_grants(p.card)]
        damped = self.game.has_rule("damp_lands")

        def own(permanent, units: list) -> list:
            """Damping Sphere: a land tapped for two or more mana produces {C} instead (mana an Aura adds besides is not the land's)."""
            return [ManaSource(permanent, frozenset("C"), units[0].pain, units[0].damage)] \
                if damped and len(units) > 1 and is_land(permanent.card) else units

        for permanent in seat.battlefield:
            if permanent.tapped or permanent is exclude or self.game.loses_abilities(permanent):
                continue
            if not is_land(permanent.card) and self.game._ability_barred(permanent, mana=True):
                continue  # Stony Silence, Grand Abolisher: its mana ability can't be activated either
            card = permanent.card
            if grants and not is_land(card) and (given := tuple(line for kind, line in grants if (
                    has_type(card, "Creature") and any(permanent.counters.values()) if kind == WITH_COUNTER else has_type(card, kind)))):
                card = with_granted_mana(card, given)  # Goldspan Dragon, Galazeth Prismari
            pain, damage = mana_pain(card) or (frozenset(), 0)
            if (condition := mana_condition(card)) and not self.game.condition_holds(condition, seat, permanent):
                continue  # "Activate only if you control five or more lands."
            if (by := mana_by_count(card)) is not None:  # Gyre Sage, Marwyn: as much as an amount (Cabal Stronghold costs mana: see below)
                if not by[0] and not self.game.summoning_sick(seat, permanent):
                    lands.extend(own(permanent, [ManaSource(permanent, frozenset(by[1]))
                                                 for _ in range(self.game.evaluate_for(by[2], seat, permanent))]))
                if not by[0] or mana_ability(card, seat.color_identity) is None:
                    continue
            if (per := mana_per_count(card)) is not None:  # Gaea's Cradle: as much as you control
                if not per[0] and not self.game.summoning_sick(seat, permanent):
                    lands.extend(own(permanent, [ManaSource(permanent, frozenset(per[1]))
                                                 for _ in range(self._count_per(seat, per[2]))]))
                if not per[0] or mana_ability(card, seat.color_identity) is None:
                    continue  # (Cabal Coffers has only the ability that costs mana; Evendo's plain {T}: Add {G} is read below)
            if is_land(card):
                if life_cost := mana_life_cost(card):
                    plain = mana_ability(card, seat.color_identity)  # Spire of Industry, a Horizon land: {C} costs nothing
                    free = frozenset().union(*plain) if plain else frozenset()
                    paid = mana_life_types(card)
                    condition = mana_life_condition(card)
                    if seat.life > life_cost and not (condition and not self.game.condition_holds(condition, seat, permanent)):  # never down to 0
                        lands.append(ManaSource(permanent, paid | free, paid, life_cost, life=True))
                    elif free:
                        lands.append(ManaSource(permanent, free))
                    continue
                if (cm := counter_removal_mana(card)) is not None:  # Vivid Crag, Hickory Woodlot: the mana costs a counter
                    plain = mana_ability(card, seat.color_identity)
                    free = frozenset().union(*plain) if plain else frozenset()  # the Vivid land's own color costs nothing
                    if cm.each:  # a storage land: one mana for each counter it could lose
                        lands.extend(ManaSource(permanent, cm.mana[0], counter=cm.counter, counter_each=True)
                                     for _ in range(permanent.counters.get(cm.counter, 0)))
                    elif permanent.counters.get(cm.counter, 0):
                        lands.extend(ManaSource(permanent, mana | free, counter=cm.counter, counter_free=free) for mana in cm.mana)
                    elif free:
                        lands.append(ManaSource(permanent, free))
                    continue
                gifted = [mana for other in self.game.seats for a in other.battlefield if a.attached_to is permanent
                          for mana in granted_mana(a.card)]  # "Enchanted land has "{T}: Add {G}{G}."": the better of the two
                extra = [ManaSource(permanent, mana, pain, damage) for other in self.game.seats for a in other.battlefield
                         if a.attached_to is permanent for mana in additional_land_mana(a.card, a.chosen_color)]  # Wild Growth, Utopia Sprawl
                if seat.extra_mountain_mana_turn == self.game.turn and "Mountain" in card.type_line:  # Molten Tide
                    extra.append(ManaSource(permanent, frozenset("R"), pain, damage))
                if (counter := counter_any_color(card)) is not None and permanent.counters.get(counter):  # Gemstone Caverns with luck
                    lands.extend([ManaSource(permanent, frozenset("WUBRG"), pain, damage)] + extra)
                    continue
                if (bonus := mana_bonus(card)) is not None and all(any(name in p.card.type_line.partition("\u2014")[2] for p in seat.battlefield)
                                                                   for name in bonus[0]):  # an Urza's Mine is a land type, not a name
                    lands.extend(own(permanent, [ManaSource(permanent, frozenset("C"), pain, damage) for _ in range(bonus[1])]) + extra)
                    continue  # the Urza lands: more mana with the other two
                if (lines := mana_lines(card)) is not None:  # a Verge land: each color has its own line and condition
                    types = frozenset().union(*(t for t, condition in lines if condition is None or self.game.condition_holds(condition, seat, permanent)))
                    lands.extend(([ManaSource(permanent, types, pain, damage)] if types else []) + extra)
                    continue
                if units := land_mana_units(card):  # a bounceland or Ancient Tomb makes several mana in one tap
                    lands.extend(own(permanent, [ManaSource(permanent, mana, pain, damage) for mana in units]) + extra)
                    continue
                if len(gifted) > 1:  # more mana than the land's own single one
                    lands.extend(own(permanent, [ManaSource(permanent, mana, pain, damage) for mana in gifted]) + extra)
                    continue
                # Command Tower makes only the colors of your commander, whatever the card data lists.
                types = seat.color_identity if is_identity_mana_land(card) else frozenset(card.produced_mana)
                if self.game.name_gives_colorless(card):  # Petrified Hamlet
                    types |= frozenset("C")
                if mana_of_imprinted(card):  # Pit of Offerings: its plain {C}, or a color of the cards still exiled with it
                    plain = mana_ability(card, seat.color_identity) or []
                    types = frozenset().union(*plain) | frozenset(c for owner, exiled in permanent.exiled_with
                                                                  if any(x is exiled for x in owner.exile) for c in exiled.colors)
                if (chosen := chosen_color_mana(card)) is not None:  # Room of Refuge, a Thriving land: the color chosen as it entered
                    types = frozenset(c for c in (chosen[0], permanent.chosen_color) if c)
                    if not types:
                        continue
                if filter_mana_ability(card) is not None:  # Hall of Oracles: the colors cost {1}; alone it makes {C}
                    plain = mana_ability(card, seat.color_identity)
                    types = frozenset().union(*plain) if plain else frozenset()
                    if not types:
                        continue
                if reflect := reflected_mana(card):
                    types = self._reflected_types(seat, *reflect)
                    if not types:
                        continue
                if (limited := restricted_mana(card)) is not None:  # Cavern of Souls, Eldrazi Temple: the restricted mana only for the right spells
                    plain = mana_ability(card, seat.color_identity) or []  # its other "{T}: Add" line, not the card data (which lists every color)
                    types = frozenset().union(*plain) if plain else frozenset()
                    if units := self._restricted_units(seat, permanent, limited):
                        if len(units) > 1:  # Eldrazi Temple: two mana in one tap, like a bounceland
                            lands.extend([ManaSource(permanent, _snowy(permanent, mana), pain, damage) for mana in units] + extra)
                            continue
                        types = types | units[0]
                if among := mana_among_legendary(card):  # Plaza of Heroes: the colors of its controller's legendary permanents
                    types = types | self._legendary_colors(seat, among)
                if given := tuple(line for kind, line in grants if kind == "Land"):  # Chromatic Lantern
                    types = types | granted_land_mana(given, seat.color_identity)
                types = types | self.game._land_type_mana(permanent)  # Urborg: it is a Swamp too
                lands.extend(([ManaSource(permanent, _snowy(permanent, types), pain, damage)] if types else []) + extra)  # no mana: no source
            elif not (self.game.summoning_sick(seat, permanent) and not mana_ability_needs_no_tap(card)):
                bucket = sacrifices if mana_ability_sacrifices(card) else abilities
                extra = mana_extra_cost(card)
                if extra == "food" and foods <= 0 or extra == "mill" and not seat.library:
                    continue  # nothing to pay the mana ability's extra cost with
                if extra == "food":
                    foods -= 1
                if (charge := charge_mana(card)) is not None:  # Astral Cornucopia: a mana for each charge counter
                    if permanent.counters.get("charge", 0) and self._restriction_ok(charge[1]):
                        bucket.extend(ManaSource(permanent, charge[0], restriction=charge[1])
                                      for _ in range(permanent.counters["charge"]))
                if (once := counter_mana(card)) is not None:  # Mana Bloom, Wall of Roots: a counter for one mana, once each turn
                    if (once.put or permanent.counters.get(once.counter, 0)) and permanent.activated_turn.get("counter mana") != self.game.turn:
                        bucket.append(ManaSource(permanent, once.types))
                    continue
                if reflect := reflected_mana(card):  # Fellwar Stone: what the opponents' lands could produce
                    types = self._reflected_types(seat, *reflect)
                    if types:
                        bucket.append(ManaSource(permanent, types))
                    continue
                by_amount = one_color_mana_amount(card)  # Sanctum Weaver: as many as the enchantments you control
                units = ([frozenset("WUBRG")] * max(0, self.game.power(permanent)) if makes_mana_by_power(card)
                         else [frozenset("WUBRG")] * self.game.evaluate_for(by_amount, seat, permanent) if by_amount is not None
                         else mana_ability(card, seat.color_identity) or [])  # (the power's worth need not be one color here)
                if among := mana_among_legendary(card):  # Mox Amber: the colors of its controller's legendary creatures and planeswalkers
                    colors = self._legendary_colors(seat, among)
                    units = [colors] if colors else []
                elif mana_per_color(card):  # Bloom Tender: one of each color among its controller's permanents
                    units = [frozenset(c) for c in sorted(self.game.colors_among(seat) & frozenset("WUBRG"))]
                elif mana_of_imprinted(card):  # Chrome Mox: the colors of the card exiled with it
                    colors = frozenset(c for _, exiled in permanent.exiled_with for c in exiled.colors)
                    units = [colors] if colors else []
                if (limited := restricted_mana(card)) is not None and (limited_units := self._restricted_units(seat, permanent, limited)):
                    # Delighted Halfling: its colorless mana or the restricted color in one tap; Rivaz of the Claw: two of any colors
                    units = ([units[0] | limited_units[0]] + units[1:] if units else [limited_units[0]]) + limited_units[1:]
                restriction = mana_restriction(card)
                if not self._restriction_ok(restriction):
                    continue
                for mana in units:
                    mana = mana | {NOT_GENERIC} if restriction == "not_generic" else mana
                    bucket.append(ManaSource(permanent, _snowy(permanent, mana), pain, damage, restriction=restriction))
        if effects := self._tap_mana_effects(seat):
            abilities, lands, sacrifices = (self._tapped_for_mana(effects, bucket, seat) for bucket in (abilities, lands, sacrifices))
        return pooled + abilities + lands + sacrifices + self._convoke_sources(seat, exclude, pooled + abilities + lands + sacrifices)

    def _tap_mana_effects(self, seat: Seat) -> list:
        """What changes the mana `seat`'s permanents make when tapped: its own Kinnan or Nyxbloom Ancient, and anyone's Mana Flare."""
        return [effect for owner in self.game.seats for p in owner.battlefield if not self.game.loses_abilities(p)
                for effect in tap_mana(p.card) if owner is seat or effect.anyone]

    @staticmethod
    def _tap_extra(effects: list, permanent: Permanent, units: list[frozenset[str]],
                   also: frozenset[str] = frozenset()) -> tuple[int, list[frozenset[str]]]:
        """For one permanent tapped for `units` of mana: how many times as much it makes (CR 106.12b, Nyxbloom Ancient: two of them
        make it nine times) and the mana the triggers add, once per tap however much it made (CR 106.12a, Kinnan). "Any type that
        permanent produced" is read as any type it can make in this tap, a little generous for a land that makes one of two.
        `also` is the restricted mana it could make that this payment can't spend (Delighted Halfling's blue, for a cost that is not a
        legendary spell): the mana a trigger adds is not restricted, so Kinnan's extra mana can be of those types."""
        if not units or counter_mana(permanent.card) is not None or mana_ability_needs_no_tap(permanent.card):
            return 1, []  # no {T} in the cost: it isn't tapped for mana
        times, extra = 1, []
        produced = (frozenset().union(*units) | also) & frozenset("WUBRGC")
        for effect in effects:
            if matches(effect.kind, permanent.card):
                if effect.times > 1:
                    times *= effect.times
                elif effect.extra or produced:
                    extra.append(effect.extra or produced)
        return times, extra

    def _unusable_restricted_types(self, seat: Seat, permanent: Permanent) -> frozenset[str]:
        """The types of the restricted mana `permanent` could make if this payment could spend it, which it can't."""
        limited = restricted_mana(permanent.card)
        if limited is None or self._restricted_units(seat, permanent, limited):
            return frozenset()
        if limited.condition is not None and not self.game.condition_holds(limited.condition, seat, permanent):
            return frozenset()
        return frozenset().union(*limited.mana)

    def _tapped_for_mana(self, effects: list, sources: list[ManaSource], seat: Seat) -> list[ManaSource]:
        by_permanent: dict[int, list[ManaSource]] = {}
        for source in sources:
            by_permanent.setdefault(id(source.permanent), []).append(source)
        result: list[ManaSource] = []
        for own in by_permanent.values():
            permanent = own[0].permanent
            assert permanent is not None
            times, extra = self._tap_extra(effects, permanent, [s.types for s in own], self._unusable_restricted_types(seat, permanent))
            # A storage land's mana costs a counter each: its multiplied mana is left out rather than charged wrongly.
            result += [s for s in own for _ in range(1 if s.counter_each else times)]
            result += [ManaSource(permanent, mana) for mana in extra]
        return result

    def _convoke_sources(self, seat: Seat, exclude: Permanent | None, taken: list[ManaSource]) -> list[ManaSource]:
        """While a spell with Convoke (or Improvise) is being paid for: each untapped creature (artifact) not already a mana
        source can be tapped for {1}, or for one mana of its color; while a waterbend cost is, each untapped artifact or creature for {1}. Summoning-sick ones can, since it isn't a {T} cost; they go
        first, being the ones that couldn't attack anyway."""
        spell = self._spending_spell
        waterbend = self._waterbending  # an ability's (or ward's) waterbend cost: an artifact or a creature pays {1}, never a color
        if spell is None and not waterbend:
            return []
        convoke = spell is not None and (has_keyword(spell, "convoke") or self._exile_convoke(seat, spell))
        improvise = spell is not None and has_keyword(spell, "improvise")
        busy = {id(s.permanent) for s in taken if s.permanent is not None}
        found = []
        for permanent in sorted(seat.battlefield, key=lambda p: not p.sick):
            if permanent.tapped or permanent is exclude or id(permanent) in busy:
                continue
            if waterbend and ("Artifact" in permanent.card.type_line or "Creature" in permanent.card.type_line):
                found.append(ManaSource(permanent, frozenset({GENERIC_ONLY})))
            elif convoke and "Creature" in permanent.card.type_line:
                found.append(ManaSource(permanent, frozenset(permanent.card.colors) or frozenset({GENERIC_ONLY})))
            elif improvise and "Artifact" in permanent.card.type_line:
                found.append(ManaSource(permanent, frozenset({GENERIC_ONLY})))
        return found

    def _exile_convoke(self, seat: Seat, spell: Card) -> bool:
        """Party Thrasher: "Noncreature spells you cast from exile have convoke." (the card is still in exile while it is paid for)"""
        return "Creature" not in spell.type_line and any(c is spell for s in self.game.seats for c in s.exile) \
            and any("exile_convoke" in rules_statics(p.card) for p in seat.battlefield)

    @staticmethod
    def _legendary_colors(seat: Seat, among: str) -> frozenset[str]:
        """The colors among `seat`'s legendary creatures and planeswalkers (Mox Amber), or all its legendary permanents ("permanents")."""
        return frozenset(c for p in seat.battlefield if "Legendary" in p.card.type_line and (
            among == "permanents" or "Creature" in p.card.type_line or "Planeswalker" in p.card.type_line) for c in p.card.colors)

    def _reflected_types(self, seat: Seat, opponents: bool, colorless: bool) -> frozenset[str]:
        """What Exotic Orchard / Reflecting Pool can make: the mana types the lands of the opponents (or your other
        lands) could produce. Lands that copy this kind of ability add nothing, so there is no loop."""
        owners = [s for s in self.game.live_seats() if (s is not seat) == opponents] if opponents else [seat]
        types: set[str] = set()
        for owner in owners:
            for land in owner.battlefield:
                if is_land(land.card) and not reflected_mana(land.card):
                    types |= set(land.card.produced_mana)
        return frozenset(types if colorless else types - {"C"})

    def _pay_cost(self, seat: Seat, cost: Cost, exclude: Permanent | None = None) -> Payment | None:
        """The permanents to tap for `cost`, or None if it can't be paid. A Phyrexian symbol is paid with mana
        when that works, otherwise with 2 life (never down to 0 life)."""
        for by_life in range(len(cost.phyrexian) + 1):
            rest = dataclasses.replace(cost, phyrexian=cost.phyrexian[by_life:])
            payment = self._pay_mana(seat, rest, exclude)
            if payment is not None and not by_life:
                return payment
            if payment is not None and seat.life > payment.life + 2 * by_life:
                payment.life += 2 * by_life
                payment.phyrexian_life = by_life
                return payment
        return None

    def _pay_mana(self, seat: Seat, cost: Cost, exclude: Permanent | None = None) -> Payment | None:
        """The permanents to tap for a cost of mana only, or None if it can't be paid.

        Signet-style sources ("{1}, {T}: Add {W}{U}.") are tried only when plain
        sources aren't enough, fewest first; their own costs are paid from plain sources.
        """
        sources = self._mana_sources(seat, exclude)
        filters = self._filter_sources(seat, exclude)
        keepers = [s for s in sources if not self._sacrifices_itself(s)]
        for pool in ([keepers] if len(keepers) < len(sources) else []) + [sources]:  # a Treasure or Eldrazi Spawn is spent only if nothing else will pay
            for size in range(len(filters) + 1):
                for combo in combinations(filters, size):
                    chosen = self._pay_with_filters(cost, pool, combo)
                    if chosen is not None:
                        return chosen
        if seat.life_mana_turn == self.game.turn and seat.life > 1:  # Channel: only when nothing that costs nothing will do
            lives = [ManaSource(None, frozenset("C"), frozenset("C"), 1, life=True) for _ in range(min(seat.life - 1, MAX_LIFE_MANA))]
            for size in range(len(filters) + 1):
                for combo in combinations(filters, size):
                    chosen = self._pay_with_filters(cost, sources + lives, combo)
                    if chosen is not None and chosen.life < seat.life:  # never down to 0
                        return chosen
        return None

    @staticmethod
    def _sacrifices_itself(source: ManaSource) -> bool:
        """Whether making this mana sacrifices its permanent (Treasure, Eldrazi Spawn)."""
        permanent = source.permanent
        return permanent is not None and not is_land(permanent.card) and mana_ability_sacrifices(permanent.card)

    def _pay_with_filters(self, cost: Cost, sources: list[ManaSource], combo) -> Payment | None:
        """Pay `cost` using the filters in `combo`, in any order: each filter's own cost is paid from plain sources or
        the mana earlier filters made (so Signets can feed each other, but none feeds itself)."""
        for ordered in permutations(combo):
            if (payment := self._pay_in_order(cost, sources, ordered)) is not None:
                return payment
        return None

    def _pay_in_order(self, cost: Cost, sources: list[ManaSource], ordered) -> Payment | None:
        pool = list(sources)
        used: list[tuple[ManaSource, frozenset[str] | None]] = []
        for permanent, activation, units in ordered:
            # Its own cost is paid by other permanents: a filter can't tap for mana to pay for its own ability.
            available = [i for i, s in enumerate(pool) if s.permanent is not permanent]
            paid_here: dict[int, frozenset[str]] = {}
            # ... with mana of colors the cost doesn't need, if it can (Cabal Stronghold's {3} from Forests, not the Swamps)
            chosen_here = pay(activation, [pool[i].types for i in available], paid_here, cost.colors())
            if chosen_here is None:
                return None
            chosen = [available[j] for j in chosen_here]
            paid = {available[j]: symbol for j, symbol in paid_here.items()}
            used += [(pool[i], paid.get(i)) for i in chosen]
            # Tapped for this ability, it can't also tap for its plain mana (a filter land's "{T}: Add {C}"; CR 107.5).
            pool = [s for i, s in enumerate(pool) if i not in chosen and s.permanent is not permanent] + [ManaSource(permanent, mana) for mana in units]
        paid = {}
        chosen = pay(cost, [s.types for s in pool], paid)
        if chosen is None:
            return None
        on_cost = [(pool[i], paid.get(i)) for i in chosen]  # the mana spent on the cost itself, not on a filter's own cost
        used += on_cost
        # A permanent that makes several mana (Sol Ring) is tapped once. Mana already in the pool has no permanent.
        permanents = [s.permanent for s, _ in used if s.permanent is not None] + [p for p, _, _ in ordered]
        payment = Payment({id(p): p for p in permanents}.values())
        payment.pool = tuple(s.types for s, _ in used if s.permanent is None and not s.life)  # a life-paid {C} (Channel) isn't pooled
        payment.filters = tuple(p for p, _, _ in ordered)
        payment.spent = tuple((s.types & symbol) if symbol else s.types for s, symbol in on_cost)
        payment.spent_from = tuple(s.permanent for s, _ in on_cost)
        # CR 106.4: a Sol Ring tapped for {1} made {C}{C}, and the other {C} stays in the pool until the step ends. Mana with a
        # restriction, a cost in life or damage, or a counter taken off the permanent is left out: whether it pays for the next thing is its own question.
        tapped = {id(p) for p in permanents}
        spent = set(chosen)
        payment.surplus = tuple(s.types for i, s in enumerate(pool) if i not in spent and s.permanent is not None and id(s.permanent) in tapped
                                and not (s.restriction or s.pain or s.counter or s.life))
        # A permanent hurts (or costs life) once per tap, however many of its mana are used.
        hurt: dict[int, int] = {}
        paid_life: dict[int, int] = {}
        for source, symbol in used:
            into = paid_life if source.life else hurt
            key = id(source) if source.permanent is None else id(source.permanent)  # each life-paid {C} costs its own life
            into[key] = max(into.get(key, 0), _pain(source, symbol))
        payment.pain, payment.life = sum(hurt.values()), sum(paid_life.values())
        payment.stays_tapped = tuple({id(s.permanent): s.permanent for s, symbol in used if s.permanent is not None
                                      and mana_skips_untap(s.permanent.card) and _painful(s, symbol)}.values())
        # A land whose mana costs a counter loses one per tap, unless it only made its own color (or generic mana).
        losing: dict[int, list] = {}
        for s, symbol in used:
            if s.counter and not (s.counter_free and (symbol is None or s.counter_free & symbol)):
                entry = losing.setdefault(id(s.permanent), [s.permanent, s.counter, 0])
                entry[2] = entry[2] + 1 if s.counter_each else 1
        payment.counters = tuple(tuple(entry) for entry in losing.values())
        return payment

    def _count_per(self, seat: Seat, what: str) -> int:
        """How many permanents `seat` controls for a "for each X you control" mana ability: "creature", "Elf", or "creature with
        defender" (Overgrown Battlement)."""
        kind, _, keyword = what.partition(" with ")
        return sum(has_type(p.card, kind) and (not keyword or self.game.has_keyword(p, keyword)) for p in seat.battlefield)

    def _filter_sources(self, seat: Seat, exclude: Permanent | None) -> list[tuple[Permanent, Cost, list]]:
        found = []
        for permanent in seat.battlefield:
            if permanent.tapped or permanent is exclude or self.game.summoning_sick(seat, permanent) \
                    or self.game.loses_abilities(permanent):
                continue
            ability = filter_mana_ability(permanent.card)
            if ability:
                times, extra = self._tap_extra(effects, permanent, ability[1]) if (effects := self._tap_mana_effects(seat)) else (1, [])
                found.append((permanent, parse_cost(ability[0]), [mana for mana in ability[1] for _ in range(times)] + extra))
            elif (count := mana_by_count(permanent.card)) is not None and count[0]:  # Cabal Stronghold, Crypt of Agadeem
                units = [frozenset(count[1])] * self.game.evaluate_for(count[2], seat, permanent)
                if units:
                    found.append((permanent, parse_cost(count[0]), units))
            elif (by := mana_by_amount(permanent.card)) is not None:  # Selvala: X of any colors, X worked out now
                units = [frozenset("WUBRG")] * self.game.evaluate(by[1], seat)
                if units:
                    found.append((permanent, parse_cost(by[0]), units))
            elif (per := mana_per_count(permanent.card)) is not None and per[0] \
                    and permanent.counters.get("charge", 0) >= mana_threshold(permanent.card):  # Cabal Coffers, Evendo
                units = [frozenset(per[1])] * self._count_per(seat, per[2])
                if units:
                    found.append((permanent, parse_cost(per[0]), units))
        return found

    def _spend_mana(self, seat: Seat, sources: list[Permanent]) -> None:
        """Tap the chosen mana sources; ones whose mana ability sacrifices them (Treasure) are sacrificed,
        and painlands and Talismans that made painful mana damage the payer."""
        for source in sources:
            if (once := counter_mana(source.card)) is not None:  # no {T} in the cost: it isn't tapped
                if once.put:  # Wall of Roots: CR 118.3, putting a counter on is always payable
                    self.game.put_counters(source, once.counter, 1)
                else:
                    self.game.remove_counters(source, once.counter, 1)
                source.activated_turn["counter mana"] = self.game.turn
                continue
            self.game.tap(source)
            self.game.trigger("tapped_for_mana", source, seat)  # Forbidden Orchard
            if has_next_x_rider(source.card):  # Brass Infiniscope
                seat.x_rider_count = (seat.x_rider_count if seat.x_rider_turn == self.game.turn else 0) + 1
                seat.x_rider_turn = self.game.turn
            if not is_land(source.card) and mana_ability_sacrifices(source.card):
                self.game._leave_battlefield(source, "sacrificed")
            if (extra := mana_extra_cost(source.card)) == "mill":
                self.game.mill(seat, 1)
            elif extra == "food" and (food := next((p for p in seat.battlefield if has_type(p.card, "food")), None)):
                self.game._leave_battlefield(food, "sacrificed")
        for permanent, kind, amount in getattr(sources, "counters", ()):  # Vivid, depletion and storage lands
            self.game.remove_counters(permanent, kind, amount)
            removal = counter_removal_mana(permanent.card)
            if not permanent.counters.get(kind) and removal is not None and removal.sacrifice_at_zero:
                self.game._leave_battlefield(permanent, "sacrificed")
        for permanent in getattr(sources, "stays_tapped", ()):  # Cloudcrest Lake's colored mana
            permanent.skips_next_untap = True
        for permanent in getattr(sources, "filters", ()):  # Arena of Glory: its filter ability exerts it (CR 701.39)
            if mana_exerts(permanent.card):
                permanent.skips_next_untap = True
        if pain := getattr(sources, "pain", 0):
            self.game.damage(seat, pain)
        if life := getattr(sources, "life", 0):
            self.game.change_life(seat, -life)
        for unit in getattr(sources, "pool", ()):
            seat.mana_pool.remove(unit)
        seat.mana_pool.extend(getattr(sources, "surplus", ()))  # (no event: it is the cost's own change, and the snapshot shows the pool)
