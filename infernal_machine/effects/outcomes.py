"""What a spell or ability does: the effect classes and the sentence templates that read rules text into them."""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import TYPE_CHECKING, Any, Callable, Literal

from ..cards import Card
from ..characteristics import LOSES, LOSES_HEXPROOF, Modifier

if TYPE_CHECKING:
    from ..game import Game, Seat

from .common import (
    CANT_BE_BLOCKED,
    ONLY_BLOCKED_BY,
    CANT_BLOCK,
    _ANY_N,
    _CHANGE,
    _COLOR_LETTER,
    _COUNTER,
    _KEYWORDS,
    _KEYWORDS_BARE,
    _LAND_TYPE,
    _MANA_SYMBOLS,
    _N,
    _N_FIXED,
    _NUM,
    _PT,
    _PT_X,
    _SELF,
    _VOTE_PREFIX,
    _count,
    _counter_name,
    _keyword_list,
    _modifier,
    _number,
    _signed,
    _split_sentences,
    cant_be_countered,
    Quantity,
)
from .families.base import (  # noqa: F401
    Amount,
    Condition,
)
from .families.combat_and_pump import (  # noqa: F401
    EachAttackerToo,
    _EachAttackerDoesTheSame,
    ChosenColorShield,
    PumpHost,
    PayOrCantAttackWalkers,
    MayRemoveCountersTransform,
    BecomeLandUntilNextTurn,
    VehicleBecomesCreature,
    GainChosenKeyword,
    BecomesTypeUntilEndOfTurn,
    KindsGainUntilEndOfTurn,
    SubjectDamagesTargetByPower,
    AttachChosenEquipment,
    ChooseEquipmentToAttach,
    AnimateByManaValue,
    GrantSorceryFlash,
    Animate,
    Earthbend,
    Awaken,
    Attach,
    AttachAura,
    AttachThisToSubject,
    Backup,
    BecomeCreature,
    BecomePrepared,
    BecomeRenowned,
    DoubleStats,
    EntersTapped,
    Exploit,
    GainsAbility,
    GrantFlash,
    GrantProtection,
    LivingWeapon,
    NinjutsuEnter,
    OthersBecomeAsBigAsSource,
    PlayerProtection,
    PrepareEach,
    Pump,
    PumpEach,
    OpponentsCreaturesAttack,
    RemoveFromCombat,
    RemoveSourceFromCombat,
    PumpEachX,
    AnimateArtifacts,
    PumpNamed,
    PumpOtherAttackers,
    PumpSource,
    MeleePump,
    PumpPerSharedAttacker,
    PumpThatIfType,
    PumpThatIfTreasure,
    Suspect,
    SuspectTarget,
    CounterIfSuspectedElseSuspect,
    ExileIfSuspectedElseSuspect,
    MaySuspectSelf,
    UnsuspectOpponentsCreatures,
    MayUnsuspect,
    DrawIfSacrificedSuspected,
    MayDestroyEquipmentOnThat,
    AttachEquipmentToThatUntilEnd,
    SacrificeThatAtEndIfKicked,
    PumpSourceX,
    PumpX,
    SetBaseEachX,
    StillALand,
    TargetPrepared,
    Transform,
    Explore,
    ExploreSelf,
    RevealTopTransform,
    Unattach,
    _RecallAttachment,
)
from .families.tapping_and_fighting import (  # noqa: F401
    WatchCombatDamage,
    DONE,
    UNTAP_LANDS_PROMPT,
    AttackersDontUntapNext,
    DoesntUntapNext,
    _LockedWhileTapped,
    _LosesAbilitiesWhileSource,
    UntapACreature,
    _InsteadUntapAll,
    Fight,
    FightFirst,
    FightSourceFirst,
    FightSubjectFirst,
    Goad,
    GoadAll,
    LureThisTurn,
    MustBlockThisTurn,
    AttackDespiteDefender,
    Tap,
    TapAll,
    TapAndGoad,
    TapEnchanted,
    TapOrUntap,
    TapThat,
    Untap,
    UntapAll,
    UntapCreatures,
    UntapLands,
    UntapSource,
    UntapThat,
    _UntapThatLand,
    _UntapThoseLands,
)
from .families.copying import (  # noqa: F401
    CopyPreviousTarget,
    CasterCopiesSpell,
    CopyForEachOtherCreature,
    ThatPlayerMayCopyThisSpell,
    ControllerMaySacrificeLandToCopy,
    ExileRandomNonlandCastCopy,
    _IfPermanentCopyGains,
    ReturnTriggeringSpellToHand,
    BecomeCopyUntilEndOfTurn,
    BecomeCard,
    CAST_COPY_PROMPT,
    CHOOSE_COPY_PROMPT,
    COPY_THIS_PROMPT,
    CastExiledCopy,
    ExileEachTypeCastCopies,
    CopiesOfAnotherCreature,
    CopyChanges,
    CopyChosenPermanent,
    CopyEachToken,
    CopyEachOfChosenType,
    CopyEnteredTokensAttacking,
    CopyHostToken,
    CopyNextSpell,
    CopySelfToken,
    CopySpell,
    CopySpellForEachOtherCreature,
    CopySpellTimes,
    CopySubjectToken,
    CopyToken,
    CopyTokenAttacking,
    CopyTokensOfTargets,
    CopyTriggeredAbility,
    CopyTriggeringAbility,
    CopyTriggeringSpell,
    EachOpponentGetsGoadedCopy,
    ExileDeadCopy,
    CopyImprintedCastFree,
    ExileEachThenCastCopies,
    ExileRandomThenCastCopiesOfExiled,
    ExileThenCastCopy,
    MayCopyLeftCard,
    _TwiceFromGraveyard,
    MayCopyThisSpellFromGraveyard,
    TokenOrSelfCopy,
    TokensBecomeCopies,
    _COPY_CARD_TYPES,
    _CopyEachWithHaste,
    CopyEachEnteredToken,
    CopyEachOfTargetPlayer,
    CopySacrificed,
    ImprintDead,
    CopyExiledWith,
    DelinaRoll,
    CopyAnotherAttacker,
    SawInHalf,
    BecomeCopyOfSubject,
    BecomeCopyOfTarget,
    CopyDiscardedCard,
    ExileOthersCopy,
    CopySubjectForItsController,
    _OthersBecomeCopies,
    apply_copy_changes,
    copy_of,
)
from .families.counters import (  # noqa: F401
    DrawOrCountersByPower,
    GetEnergy,
    Amass,
    DISTRIBUTE_PROMPT,
    DistributeCounters,
    DoubleCounters,
    DoubleCountersOnSource,
    DoubleCountersOnTarget,
    CounterOrDoubleOnSecond,
    DoubleAllCountersOnTargets,
    DoubleCountersOnTargets,
    EachExilesGraveyardCardCounters,
    ExileWithTimeCounters,
    Hideaway,
    LevelUp,
    MOVE_COUNTERS_PROMPT,
    MoveCountersFrom,
    MoveCountersOnto,
    MoveAllCountersFromSource,
    PutSubjectCountersOnSource,
    MoveCounterFromSourceOntoSubject,
    MoveCountersToOthers,
    OpponentsLoseCounters,
    PUT_COUNTERS_PROMPT,
    Proliferate,
    PutCounterOnHost,
    PutCounterPerPlayer,
    PutCounters,
    PutCountersOnChosenCreature,
    PutCountersOnEach,
    LoyaltyOnEach,
    PutCountersOnEachUpToX,
    PutCountersOnEntered,
    PutCountersOnSource,
    Adapt,
    Monstrosity,
    _InsteadCountersOnSource,
    PutStunCounters,
    PutStunOnEach,
    PutStunOnSource,
    RemoveAllCountersDraw,
    RemoveCounters,
    RemoveCounterFromSourceThen,
    RemoveCountersFromSource,
    SHIFT_COUNTERS_PROMPT,
    SHIFT_ONTO_PROMPT,
    TargetPutsCountersOnEach,
    VOW_PROMPT,
    VowCounters,
    _PutCountersAndAttach,
)
from .families.destroy_and_sacrifice import (  # noqa: F401
    PutTargetOnLibraryTop,
    ChosenTypeEffect,
    CHOOSE_TYPE_PROMPT,
    CannotRegenerate,
    Destroy,
    _InsteadManaValue,
    DestroyAll,
    DestroyAllOfChosenType,
    DestroyUpToX,
    DestroyX,
    EachSacrifices,
    SacrificeAnother,
    MaySacrificeThen,
    SacrificeOrPay,
    TransmuteArtifact,
    ChooseTypeRevealTop,
    Regenerate,
    RegenerateEach,
    RegenerateSource,
    SacrificeAll,
    SacrificeCreature,
    SacrificeSelf,
    SacrificeSelfWhenYouDo,
    ExileSelf,
    ReturnSelfAtNextEndStep,
    Vanish,
    Fade,
    SacrificeSelfThenCreate,
    SacrificeUnlessPay,
    TargetSacrifices,
    TragicArrogance,
    _MaySacrifice,
    _SacrificeThemLater,
)
from .families.exile_and_return import (  # noqa: F401
    ExileThatIf,
    PhaseOutThat,
    PhaseOutTarget,
    _LeftoversToGraveyard,
    _FreeIfFromGraveyard,
    ExileAttackers,
    WishArtifact,
    ExileUpToXFromGraveyards,
    ExileUpToNFromGraveyards,
    PutSourceThirdFromTop,
    GrantFlashback,
    CastExiledWithFree,
    DECLINE,
    Exile,
    ExileAll,
    PutLinkedExileIntoGraveyards,
    ExileAllGraveyards,
    ExileEnchanted,
    ExileFromGraveyard,
    ExileGraveyard,
    TargetExiles,
    ExileInstead,
    ExileOwnGraveyard,
    ExileTargetIfDies,
    ExileThisSpell,
    ExileTop,
    _ChooseOneOfThem,
    ExileTopCastAura,
    ExileTopOfEachCastFree,
    ExileTopOfThatPlayerMayCast,
    ExileTopOfTargetPlayFree,
    ThatPlayerExilesTopCastFree,
    RevealTopCastKindredFree,
    ExileUntilTotalCastFree,
    ExileUntilLeaves,
    SearchExileCastIfKicked,
    PlayVoidCardFree,
    ExileX,
    FREE_CAST_PROMPT,
    Flicker,
    ExileIfConverge,
    MayExileFromGraveyardThen,
    GiveBack,
    MayCastFromHandFree,
    PhaseOut,
    PhaseOutAll,
    PlayExiled,
    PlayExiledCard,
    PutExiledWithIntoGraveyard,
    ExileThisFromGraveyardThen,
    MayCastFromGraveyard,
    _ExileCastThisWay,
    _ExileThemLater,
    _IfExiledThen,
    _PlayTheExiledCard,
)
from .families.returning import (  # noqa: F401
    GrantReturnWhenDies,
    GrantReturnSuspected,
    _ToBattlefieldInstead,
    _ReanimateRider,
    RETURN_LAND_PROMPT,
    ReturnPerOpponent,
    CraftReturn,
    EachSacrificesThenReturn,
    PayToReturnSelf,
    ReturnAllToHand,
    ReturnAuraToBattlefield,
    ReturnChosen,
    ReturnDeadAtNextUpkeep,
    ReturnDeadToBattlefield,
    ReturnExiledToGraveyard,
    ReturnFromGraveyard,
    ReturnUpToTotalManaValue,
    ReturnLater,
    ReturnOwnLand,
    ReturnSelfAsEnchantment,
    ReturnSelfToBattlefield,
    ReturnSelfToHand,
    ReturnSpellToHand,
    ReturnThisFromGraveyard,
    ReturnToHand,
    ReturnAnyNumber,
    _DrawIfYouControlledIt,
    _CounterIfReturned,
    _DrawPerReturned,
    ReturnTransformed,
    ReturnWhenItDiesThisTurn,
    ReturnWithCounter,
    SacrificeToReturnChosen,
    SacrificeUnlessReturnLand,
)
from .families.library_and_hand import (  # noqa: F401
    GreatestPowerMayDraw,
    DiscardUnlessSourceEntered,
    DelayedDraw,
    Discard,
    DiscardHandsDrawGreatest,
    Draw,
    BottomFromHandThenDraw,
    DrawThenPutBack,
    OpponentsDrawThenYouDraw,
    EXILE_DISCARDED_PROMPT,
    EachDraw,
    EachDrawsThenDiscards,
    EachMayWheel,
    EachSacrificesOrDiscards,
    ExileControllerDraws,
    ExileDiscarded,
    ImprintFromHand,
    LookAtHand,
    MayDiscardThenDraw,
    MayDiscardOrSacrificeLandThenDraw,
    EachPutsFromHand,
    _DrawPerUnable,
    DiscardUnless,
    MayRemoveCounterThenDraw,
    MaySacrificeThenDraw,
    MillThenExileRandomPlay,
    MillThenReturn,
    ExileTopCastOrDamage,
    PutAttackingFromHand,
    PutCreatureFromHand,
    PutFromHand,
    PutSourceOnLibraryTop,
    SurgeToVictory,
    TargetDiscard,
    TargetDraw,
    TargetDrawDiscard,
    TargetDrawLose,
    TargetDrawXPlusCasts,
    TargetMillThenReturn,
    YouAndTargetDraw,
    _IfYouDoDraw,
    _InsteadDraw,
    _InsteadTake,
    _StunPerNonlandDiscard,
    DiscardThenStun,
    _MayDiscard,
)
from .families.library import (  # noqa: F401
    _InsteadSearch,
    Kinship,
    _card_matches_kind,
    BASIC_LAND_TYPES,
    OwnerPutsSecondOrBottom,
    TargetScriesThenDraws,
    Cascade,
    DanceWithCalamity,
    Discover,
    SearchLibraryOrGraveyard,
    FetchBasicLand,
    Impulse,
    LookAtTopOfLibrary,
    LookAtTop,
    LookPutAttachment,
    LookPutPermanents,
    LookPutUpTo,
    LookTopTakeChosen,
    Mill,
    EachExilesAllButBottom,
    PilesOfFour,
    RevealSplit,
    PutBackTop,
    RestOnBottom,
    RevealLands,
    RevealTop,
    RevealTopPutAll,
    RevealTopStep,
    RevealUntilAura,
    RevealUntilPut,
    Scry,
    SacrificeLandsSearch,
    SearchForLands,
    SearchLandWhileBehind,
    SearchLibrary,
    SearchMany,
    ShuffleIntoLibrary,
    ShuffleSourceAndTarget,
    ShuffleRevealCast,
    ShuffleSelfAndGraveyard,
    ShuffleThisSpell,
    Surveil,
    TakeFromTop,
    TargetControllerMayFetchBasicLand,
    TargetMill,
    ThreeWaySplit,
    _MayShuffle,
    _PutFromAmongThem,
    RevealTopToHand,
    _SplitTop,
)
from .families.life_and_damage import (  # noqa: F401
    ShieldFromSource,
    PreventThisTurn,
    PreventTargetThisTurn,
    PreventThatCreatureThisTurn,
    _LifeForEachDestroyed,
    DamageEachOtherOpponent,
    EachPlayerFetchesBasicLand,
    GainLifeEqualToTargetPower,
    EachPlayerGainsLife,
    EachLooksTakesLandAndSpell,
    PayLifeDrawPerOpponentHit,
    PreventAllCreatureDamage,
    SubjectDamagesEachOpponent,
    Annihilate,
    DamageEachPlayerPerNonbasic,
    Damage,
    _InsteadDamage,
    _InsteadTargetLife,
    _NoLifeGainForDamaged,
    DamageFromSubject,
    DamageEach,
    DamageTargetsController,
    DamageToYou,
    DamageWhatItAttacks,
    Drain,
    DrawHalfLibraryLoseHalfLife,
    EachCreatureDamagesItsController,
    EachDamagesItself,
    EachPlayerLosesLife,
    ExileDamagedIfDie,
    GainLife,
    GainLifeItLost,
    GivePoison,
    LifeLocked,
    LoseAllButOneLife,
    LoseLife,
    PunishPerCounter,
    OpponentsLoseLife,
    PlayerLosesLife,
    PlayerGetsPoison, PoisonShrinksOpponentsCreatures, TargetGetsPoison, PoisonUpTo,
    PowerDamageToEachOther,
    NoPreventionThisTurn,
    PreventAllCombatDamage,
    WinGame,
    PreventCombatDamageToYou,
    PreventNext,
    RevealTopToHandDrain,
    RevealTopTradeLife,
    TargetControllerGainsLife,
    ItsControllerDoes,
    TargetControllerGainsLifeEqualToPower,
    TargetGainLife,
    TargetLoseHalfLife,
    TargetLoseLife,
    WhenThatDealsCombatDamage,
    _GainLifeLost,
)
from .families.mana import (  # noqa: F401
    AddDevotionMana,
    AddMana,
    AddManaForEach,
    AddManaPerCardInHand,
    AddManaPerTappedLand,
    ExtraMountainMana,
    Firebend,
    KeepManaThisTurn,
    LoseLifeEqualToManaValue,
    PayLifeForMana,
    PlayersLoseSacrificeAddManaDraw,
    _DelayedMana,
    _InsteadMana,
    _ManaForEachDestroyed,
)
from .families.spells_and_misc import (  # noqa: F401
    PayAtUpkeepOrLose,
    UncounterableThisTurn,
    HexproofFromThisTurn,
    HexproofThisTurn,
    TargetGraveyardToBottom,
    TargetShufflesGraveyard,
    TemptingOffer,
    TEMPT_PROMPT,
    ExileOpponentsGraveyards,
    PutSelfOnLibraryBottom,
    ReturnAllFromGraveyard,
    ReturnAllFromAllGraveyards,
    LivingDeath,
    CONSULT_NAME_PROMPT,
    ORACLE_TOP_PROMPT,
    PACT_TAKE_PROMPT,
    ExileUntilTakenOrTwice,
    NameExileUntil,
    OracleLookAndWin,
    DrawUnlessFromHand,
    Learn,
    MillUntilLand,
    EachWithNamedDraws,
    ShuffleFromGraveyard,
    ChooseCardName,
    Harness,
    DiscardByLifeLoss,
    DiscardChosen,
    ExileChosen,
    RevealHand,
    TargetChooseDiscard,
    GetEmblem,
    ExileSpells,
    CHANGE_TARGET_PROMPT,
    COMMANDER_HAND_PROMPT,
    ChangeTarget,
    ChaosWarp,
    ChooseFromHand,
    ChooseTarget,
    CommanderToHand,
    PutThisFromCommandZone,
    NoMaxHandForTheGame,
    Counter,
    CounterTriggeringSpell,
    CreateDelayedTrigger,
    DefineX,
    DoubleXOfTriggeringSpell,
    HYPOTHESIS_COUNTER_PROMPT,
    Modal,
    ModifiedGainHexproof,
    ExileNameIfEvidence,
    CounterAbility,
    TransformIfCastFromGraveyard,
    NewTargetMustBe,
    NewTargets,
    OnPlayer,
    BecomeTreasure,
    BecomeElk,
    OnSubject,
    OnSubjectController,
    PARITY_PROMPT,
    WardCounter,
    ZimonesHypothesis,
    _ChaosPut,
    _ChooseAnyNumber,
    _GiftMatch,
    _ItGains,
    _ThatCreatureGains,
    _UntapThoseCreatures,
    _ItHas,
    _MayRemoveCounter,
    _ArtifactCreatureGetsCounter,
    _SubtypeGetsCounter,
    _BecomesIfNotCreature,
    NextSpellUncounterable,
    _ThatAlsoGains,
    _ThatGainsIf,
    _CounterInsteadIf,
    _InsteadPump,
    _GainsIfXAtLeast,
    _TheyGain,
    _TheyGainHaste,
    _TokenAttacksThisCombat,
)
from .families.conditions import (  # noqa: F401
    Conditional,
    FlipCoin,
    FlipUntilLose,
    RollDie,
    RollTable,
    _IfFlip,
    IfElse,
    _Otherwise,
    IfAdditionalCostPaid,
    IfKicked,
    ReflexiveTrigger,
    MayDiscardThen,
    IfNotKicked,
    KickedInstead,
    KickedReplaces,
    MayPay,
    MayPayCountersOnSubject,
    MayPayLoot,
    UnlessPays,
    _IfYouDo,
    _KickedInsteadTail,
)
from .families.free_casting import (  # noqa: F401
    SearchCastFree,
    LookTopExileCastFree,
    TibaltsTrickery,
    RevealTopCastIfLesser,
    ExileTopOfTargetMayCast,
    ExileTopOfOpponentChooseOne,
    ExileTopOfEachOpponentMayCast,
    OwnerLosesManaValue,
    LootCastIfCounters,
    SubjectControllerMayPayLifeDraw,
    ExileTopCastOneOfEachType,
    CascadeOfKind,
    ThatPlayerCascades,
    CastCommanderFree,
    MayMillThenPlayHideaway,
    LookTopCastFreeOnce,
    LookTopCastOneFree,
    ShuffleExileTopPlayFree,
    ExileUntilNonlandCast,
    ExileUntilNonlandCastOrTake,
    ExileUntilNonlandCastFree,
    CastTwoFreeFromHandOrGraveyard,
    TargetCascades,
    CastTargetFromGraveyardFree,
    CastFromThatPlayersHandFree,
    CastEncodedCopy,
    ExileRandomFromOpponentsCast,
    PossibilityStorm,
    VillainousChoice,
    ThatPlayerExilesUntilNonlandYouCast,
    ThatPlayerExilesTopDamaged,
    GuffRewritesHistory,
    FlickerSelf,
    NoMaxHandWhileControlled,
    CastAnyFromHandFree,
    CourtExileTopPlay,
)
from .families.tokens import (
    TokenAttackingEachOpponent,  # noqa: F401
    AttackerCreatesAttackingToken,
    AttackingTokens,
    CONTRACT_TEXT,
    Conjure,
    Connive,
    ContractAttack,
    CreateContract,
    CreateOneOfTokens,
    CreateTokenAttachSource,
    CreateTokenAttachSubject,
    CreateTokenWithGraveyardAttachment,
    CreateTokens,
    EachCreatesTokens,
    ExiledOwnerGetsToken,
    ManifestDread,
    POPULATE_PROMPT,
    Populate,
    TOKEN_CHOICE_PROMPT,
    TargetControllerCreatesTokens,
    TargetControllerManifests,
    TargetCreatesTokens,
    TokensJoinAttack,
    _AttachItToToken,
    _ChooseToken,
    _ExileThoseTokens,
    _ExileTokenAtEnd,
    _InsteadTokens,
    _PopulatedTokenRider,
    _TokenGainsHaste,
    _SacrificeTokenUnless,
    _TokenGainsBlitz,
    _TokenHasHaste,
    _TokenPerPrevented,
)
from .families.turns_and_control import (  # noqa: F401
    BecomeMonarch,
    DEMONSTRATE_OPPONENT_PROMPT,
    DEMONSTRATE_PROMPT,
    Demonstrate,
    ExtraCombat,
    ExtraLandDrop,
    ExtraTurn,
    ExchangeFirst,
    ExchangeControl,
    GainControl,
    GoadEachOfTarget,
    OpponentsCantCast,
    TargetCantCast,
    NoAttacksThisTurn,
    SylvanLibrary,
    TakeInitiative,
    TargetExtraTurn,
)
from .families.votes import (  # noqa: F401
    ExileMostVoted,
    PastOrPresentVote,
    ThroneOfTheDeadThree,
    Vote,
    VoteOutcome,
    VoteStart,
    VoteToExile,
)
from .follow import Follow, Follows, set_fields
from .targets import (
    MassFilter,
    _CARDS_PLURAL,
    _CARD_TYPE,
    _LAND_TYPES,
    _LAND_TYPES_PLURAL,
    _SEARCH_TYPE,
    _SEARCH_TYPES,
    _card_kind,
    _graveyard_kind,
    _land_types,
    CONTEXT_BINDINGS,
    DEAD_SOURCE,
    DEAD_SUBJECT,
    PLAYER,
    PREVIOUS_TARGET,
    SOURCE,
    SOURCE_AND_SUBJECT,
    SUBJECT,
    binding,
    target_kind,
)


_MODAL_COUNTS = {"one": (1, 1), "up to one": (0, 1), "two": (2, 2), "three": (3, 3), "one or both": (1, 2), "one or more": (1, 0)}


_MODAL_HEADER = re.compile(r"Choose (one or both|one or more|up to one|one|two|three) \u2014", re.I)


_MODAL_REPEAT = re.compile(r"Choose (three|four|five|up to four)\. You may choose the same mode more than once\.")


_REPEAT_COUNTS = {"three": (3, 3), "four": (4, 4), "five": (5, 5), "up to four": (0, 4)}


_MODAL_PAWPRINTS = re.compile(r"Choose up to (one|two|three|four|five) \{P\} worth of modes\. You may choose the same mode more than once\.")


_PAWPRINT_MODE = re.compile(r"((?:\{P\})+) \u2014 (.+)")


_PAWPRINT_COUNTS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def _parse_pawprint_modal(how: str, lines: list[str]) -> list | None:
    """A Season: "Choose up to five {P} worth of modes. You may choose the same mode more than once." and modes written "{P}{P} \u2014 ..."."""
    modes, texts, costs = [], [], []
    for line in lines:
        if not (m := _PAWPRINT_MODE.fullmatch(line)):
            return None
        whole = _template(m[2])  # a mode of two sentences that only read together ("Choose artifact or enchantment. Destroy ...")
        effects = ([whole] if not isinstance(whole, list) else whole) if whole is not None else _parse(_split_sentences(m[2]))
        if not effects:
            return None
        modes.append(tuple(effects))
        texts.append(line)
        costs.append(len(m[1]) // 3)
    return [Modal(0, _PAWPRINT_COUNTS[how], tuple(modes), tuple(texts), repeat=True, costs=tuple(costs))] if modes else None


_SPREE_MODE = re.compile(r"\+ ((?:\{[^}]+\})+) \u2014 (.+)")


def _parse_spree(lines: list[str]) -> list | None:
    """Spree: "+ {1}{U} \u2014 Counter target spell." Each mode has its own additional cost; the caster chooses one or more of them (CR 702.172)."""
    modes, texts, costs = [], [], []
    for line in lines:
        if not (m := _SPREE_MODE.fullmatch(line)):
            return None
        whole = _template(m[2])  # a mode of two sentences that only read together
        effects = ([whole] if not isinstance(whole, list) else whole) if whole is not None else _parse(_split_sentences(m[2]))
        if not effects:
            return None
        modes.append(tuple(effects))
        texts.append(line)
        costs.append(m[1])
    return [Modal(1, len(modes), tuple(modes), tuple(texts), mode_costs=tuple(costs))] if modes else None


_MODAL_COMMANDER = re.compile(r"Choose one\. If you control a commander as you cast this spell, you may choose both instead\.")


_MODAL_IF_CONTROL = re.compile(rf"Choose one\. If you control an? ((?-i:[A-Z][a-z]+)) as you cast this spell, you may choose {_N_FIXED} "
                               r"instead\.")  # Flame of Anor


def is_modal_header(line: str) -> bool:
    return (line == "Spree" or _MODAL_HEADER.fullmatch(line) is not None or _MODAL_REPEAT.fullmatch(line) is not None
            or _MODAL_PAWPRINTS.fullmatch(line) is not None or _MODAL_COMMANDER.fullmatch(line) is not None
            or _MODAL_IF_CONTROL.fullmatch(line) is not None)


def mode_text(line: str) -> str:
    """A mode of a modal spell without its bullet (or a Spree mode without its cost)."""
    if m := _SPREE_MODE.fullmatch(line):
        return m[2]
    if not line.startswith("\u2022 "):
        return line
    return re.sub(r"^[A-Z][\w'!?]*(?: [\w'!?]+)* \u2014 ", "", line[2:])  # a named mode: "• Pray for Protection — ..." (only a label)


def _parse_modal(how: str, lines: list[str], repeat: bool = False) -> list | None:
    modes, texts = [], []
    for line in lines:
        if not line.startswith("\u2022 "):
            return None  # something other than modes (entwine, escalate, ...)
        effects = _parse(_split_sentences(mode_text(line)))
        if not effects:
            return None
        modes.append(tuple(effects))
        texts.append(mode_text(line))
    if repeat:  # a mode may be chosen again, so two modes can fill "choose three"
        low, high = _REPEAT_COUNTS[how]
        return [Modal(low, high, tuple(modes), tuple(texts), repeat=True)] if modes else None
    low, high = _MODAL_COUNTS[how]
    high = high or len(modes)
    return [Modal(low, high, tuple(modes), tuple(texts))] if len(modes) >= max(low, 1) else None


_MODAL_DIFFERENT = re.compile(r"you may choose two\. Each mode must target a different player\. (\u2022 .+)")


_MODAL_INLINE = re.compile(r"choose (one or both|one or more|up to one|one(?: that hasn't been chosen this turn)?|two|three)(?: \u2014|(?<=turn)\.) (\u2022 .+)",
                           re.I)  # Breeches, Eager Pillager: "one that hasn't been chosen this turn"


def _parse_modal_inline(text: str) -> list | None:
    """The modes of a modal triggered or activated ability, joined onto its line (see _join_modes), or None if
    the text isn't one."""
    if not (m := _MODAL_INLINE.fullmatch(text)):
        return None
    fresh = m[1].lower().startswith("one that")
    modal = _parse_modal("one" if fresh else m[1].lower(), ["\u2022 " + part for part in m[2].removeprefix("\u2022 ").split(" \u2022 ")])
    return [dataclasses.replace(modal[0], fresh=True)] if modal and fresh else modal


_ENCHANT_HEAD = (r"(?:(?:non-?[a-z]+|basic|tapped) )?(?:land|creature|artifact|enchantment|planeswalker|permanent|equipment"
                 r"|wall|vehicle|forest|plains|island|swamp|mountain)")
_ENCHANT = re.compile(rf"Enchant (creature card in a graveyard|player|{_ENCHANT_HEAD}(?:,? (?:or )?{_ENCHANT_HEAD})*"
                      r"(?: an opponent controls| you control| you don't control)?)", re.I)


_COPY_COLORS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}
_COPY_KEYWORDS = {"flying", "haste", "vigilance", "lifelink", "deathtouch", "trample", "menace", "reach", "first strike", "double strike",
                  "indestructible", "hexproof", "myriad", "dethrone"}


def _understood_ability(text: str) -> bool:
    """Whether the engine understands `text` as the rules text of a creature, so a copy given it does what it says."""
    from ..report import unsupported_lines
    return not unsupported_lines(Card(name="Copy", type_line="Creature", oracle_text=text, power="1", toughness="1"))


_COPY_QUOTE = re.compile(r'"([^"]+)"')
_COPY_SPLIT = re.compile(r",\s*(?:and\s+)?|\s+and,?\s+")  # (Moritte: "... types and, if it's a creature, it enters ...")


def _copy_changes(text: str) -> CopyChanges | None:
    """Read the clauses after "except"; None if any is something the engine does not apply (so the line stays unsupported)."""
    fields: dict[str, Any] = {}
    types: list[str] = []
    supertypes: list[str] = []
    colors: list[str] = []
    keywords: list[str] = []
    abilities: list[str] = []
    quoted: list[str] = []
    text = _COPY_QUOTE.sub(lambda m: quoted.append(m[1]) or f"\x00{len(quoted) - 1}\x00", text.strip().rstrip("."))
    text = text.replace("colors and types", "colors_and_types").replace("it enters with X additional", "it enters with X_additional")
    after_keywords = False
    for clause in _COPY_SPLIT.split(text):
        clause = clause.strip()
        was_keywords, after_keywords = after_keywords, False
        if re.fullmatch(r"it has CARDNAME's other abilities", clause):  # Sakashima of a Thousand Faces
            fields["own_abilities"] = True
            continue
        if m := re.fullmatch(r"it's a Vehicle artifact with crew (\d+)", clause, re.I):  # Imposter Mech (with "it loses all other card types")
            fields["vehicle_crew"] = int(m[1])
            continue
        if re.fullmatch(r"it loses all other card types", clause, re.I) and "vehicle_crew" in fields:
            continue
        if m := re.fullmatch(r"it has vanishing (\d+) if that creature doesn't have vanishing", clause, re.I):  # Flesh Duplicate
            fields["vanishing_unless"] = int(m[1])
            continue
        if re.fullmatch(r"(?:it|she|he) has this ability", clause, re.I) or was_keywords and clause.lower() == "this ability":  # Thespian's
            fields["keeps_ability"] = True  # Stage, Irma; Likeness Looter: "it has flying and this ability"
            continue
        if not clause or re.fullmatch(r"if it's a creature", clause, re.I):  # Moritte: "..., if it's a creature, it enters with ..." (counters only go on a creature anyway)
            continue
        if re.fullmatch(r"(?:it|the token)? ?(?:isn't|is not|'s not) legendary|it's not legendary", clause, re.I):
            fields["not_legendary"] = True
        elif re.fullmatch(r"(?:it|the token)? ?(?:isn't|is not|'s not) legendary if (?:that|equipped|enchanted|the) [A-Za-z]+ is legendary", clause, re.I):
            fields["not_legendary"] = True  # Helm of the Host, Miirym, Spark Double, Double Major: a copy that was never legendary is unchanged
        elif m := re.fullmatch(r"(?:it's |the token is |is )?(\d+)/(\d+)", clause, re.I):
            fields["power_toughness"] = (m[1], m[2])
        elif m := re.fullmatch(r"(?:its|his|her) name is (CARDNAME|[A-Z][\w' ,-]+)", clause):  # Sakashima the Impostor, Superior Spider-Man
            fields["name"] = m[1]
        elif m := re.fullmatch(r"(?:it's |he's |she's |is )?an? (\d+)/(\d+) ([A-Za-z ]+?) in addition to (?:its|his|her) other types", clause, re.I):
            fields["power_toughness"] = (m[1], m[2])  # Superior Spider-Man: "he's a 4/4 Spider Human Hero in addition to his other types"
            types.extend(w.capitalize() for w in m[3].split())
        elif m := re.fullmatch(r"(?:it's |is )?an? (\d+)/(\d+) (white|blue|black|red|green) ([A-Za-z ]+) in addition to its other colors_and_types",
                               clause, re.I):
            fields["power_toughness"] = (m[1], m[2])
            colors.append(_COPY_COLORS[m[3].lower()])
            types.extend(w.capitalize() for w in m[4].split())
        elif m := re.fullmatch(r"(?:it's |is )?an? (\d+)/(\d+) (white|blue|black|red|green) ([A-Z][a-z]+)", clause):  # The Scarab God
            fields["power_toughness"] = (m[1], m[2])
            fields["set_colors"] = (_COPY_COLORS[m[3].lower()],)
            fields["set_subtypes"] = (m[4],)
        elif m := re.fullmatch(r"(?:it's |is )?(legendary|snow)(?: and (legendary|snow))?(?: in addition to its other types)?", clause, re.I):
            supertypes.extend(w.capitalize() for w in (m[1], m[2]) if w)
        elif m := re.fullmatch(r"(?:it's |is )?an? (artifact|enchantment)", clause, re.I):  # Machine God's Effigy: "it's an artifact"
            types.append(m[1].capitalize())
        elif m := re.fullmatch(r"(?:it's |is )?an? ([A-Za-z ]+?) in addition to its other (?:creature )?types", clause, re.I):
            types.extend(w.capitalize() for w in m[1].split())
        elif m := re.fullmatch(r"(?:it |the token )?has \x00(\d+)\x00", clause, re.I):
            if not _understood_ability(quoted[int(m[1])]):
                return None
            abilities.append(quoted[int(m[1])])
        elif m := re.fullmatch(r"(?:it |the token )?has ([a-z ]+)", clause, re.I):
            if m[1].lower() not in _COPY_KEYWORDS and not _understood_ability(m[1].capitalize()):
                return None
            keywords.append(m[1].lower())
            after_keywords = True
        elif was_keywords and (m := re.fullmatch(r"\x00(\d+)\x00", clause)):  # Electroduplicate: it has haste and "At the beginning ..."
            if not _understood_ability(quoted[int(m[1])]):
                return None
            abilities.append(quoted[int(m[1])])
        elif was_keywords and (clause.lower() in _COPY_KEYWORDS or _understood_ability(clause.capitalize())):  # "it has flying and haste"
            keywords.append(clause.lower())
            after_keywords = True
        elif re.fullmatch(r"it enters with an additional \+1/\+1 counter on it(?: if it's a creature)?", clause, re.I):  # Littjara Mirrorlake
            fields["extra_counters"] = "1"
        elif m := re.fullmatch(r"it enters with (two|three) additional \+1/\+1 counters on it", clause, re.I):  # Moritte of the Frost
            fields["extra_counters"] = str(_number(m[1]))
        elif re.fullmatch(r"it enters with X_additional \+1/\+1 counters on it", clause, re.I):
            fields["extra_counters"] = "X"
        elif re.fullmatch(r"it enters with an additional loyalty counter on it if it's a planeswalker", clause, re.I):
            fields["extra_loyalty"] = 1
        else:
            return None
    return CopyChanges(
        not_legendary=fields.get("not_legendary", False), power_toughness=fields.get("power_toughness"),
        add_types=tuple(types), keywords=tuple(keywords), add_colors=tuple(colors), abilities=tuple(abilities),
        extra_counters=fields.get("extra_counters", ""), extra_loyalty=fields.get("extra_loyalty", 0), supertypes=tuple(supertypes),
        set_colors=fields.get("set_colors"), set_subtypes=fields.get("set_subtypes"), name=fields.get("name"),
        keeps_ability=fields.get("keeps_ability", False), vanishing_unless=fields.get("vanishing_unless", 0),
        vehicle_crew=fields.get("vehicle_crew", 0), own_abilities=fields.get("own_abilities", False))




def _merge_attacking_tokens(effects: list) -> list | None:
    merged: list = []
    for effect in effects:
        if isinstance(effect, _TheyGainHaste) and merged and isinstance(merged[-1], CreateTokens):  # Sokenzan
            merged[-1] = dataclasses.replace(merged[-1], haste=True)
        elif isinstance(effect, _TokenAttacksThisCombat):
            if not (merged and isinstance(merged[-1], CreateTokens)):
                return None
            merged[-1] = dataclasses.replace(merged[-1], attacks_this_combat=True)
        elif isinstance(effect, _SacrificeThemLater):
            if not (merged and isinstance(merged[-1], TokensJoinAttack)):
                return None
            merged[-1] = dataclasses.replace(merged[-1], sacrifice_at_end=True)
        elif isinstance(effect, (_TheyGainHaste, _ExileThemLater)):
            if not (merged and isinstance(merged[-1], AttackingTokens)):
                return None
            merged[-1] = dataclasses.replace(merged[-1], **({"haste": True} if isinstance(effect, _TheyGainHaste)
                                                             else {"exile_at_end": True}))
        else:
            merged.append(effect)
    return merged


def _attacking_tokens(m: re.Match) -> AttackingTokens | None:
    parsed = _token(m[1] + '."' if m[2] else m[1])
    return AttackingTokens(*parsed) if parsed else None


ALL_DAMAGE = 10 ** 9  # "prevent all damage": a shield too big to use up


def _prevent_next(amount: int, whom: str) -> PreventNext:
    whom = whom.lower()
    if whom == "any target":
        return PreventNext(amount, "any")
    if whom == "target creature":
        return PreventNext(amount, "creature")
    return PreventNext(amount) if whom == "you" else PreventNext(amount, on_source=True)


def _merge_prevention(effects: list) -> list | None:
    merged: list = []
    for effect in effects:
        if isinstance(effect, _TokenPerPrevented):
            if not (merged and isinstance(merged[-1], PreventCombatDamageToYou) and merged[-1].token is None):
                return None
            merged[-1] = PreventCombatDamageToYou(effect.token)
        else:
            merged.append(effect)
    return merged


def _token_per_prevented(m: re.Match) -> _TokenPerPrevented | None:
    parsed = _token(m[1] + '."' if m[2] else m[1])
    return _TokenPerPrevented(parsed[1]) if parsed and parsed[0] == 1 else None


def _merge_token_copies(effects: list) -> list | None:
    merged: list = []
    i = 0
    while i < len(effects):
        if isinstance(effects[i], _ChooseToken):
            if not (i + 1 < len(effects) and isinstance(effects[i + 1], _OthersBecomeCopies)):
                return None
            merged.append(TokensBecomeCopies(effects[i + 1].until_end_of_turn))
            i += 2
            continue
        if isinstance(effects[i], _OthersBecomeCopies):
            return None
        merged.append(effects[i])
        i += 1
    return merged


def _merge_three_way(effects: list) -> list | None:
    merged: list = []
    i = 0
    while i < len(effects):
        effect = effects[i]
        if isinstance(effect, LookAtTop) and i + 1 < len(effects) and isinstance(effects[i + 1], _SplitTop):
            play = i + 2 < len(effects) and isinstance(effects[i + 2], _PlayTheExiledCard)
            merged.append(ThreeWaySplit(effect.count, play))
            i += 3 if play else 2
            continue
        if isinstance(effect, (_SplitTop, _PlayTheExiledCard)):
            return None
        merged.append(effect)
        i += 1
    return merged


_CLASS_LEVEL_LINE = re.compile(r"((?:\{[^}]+\})+): Level (\d)")


TREASURE = Card(name="Treasure", type_line="Token Artifact — Treasure",
                oracle_text="{T}, Sacrifice this artifact: Add one mana of any color.")


CLUE = Card(name="Clue", type_line="Token Artifact — Clue", oracle_text="{2}, Sacrifice this artifact: Draw a card.")


FOOD = Card(name="Food", type_line="Token Artifact — Food",
            oracle_text="{2}, {T}, Sacrifice this artifact: You gain 3 life.")


BLOOD = Card(name="Blood", type_line="Token Artifact — Blood",  # CR 111.10g
             oracle_text="{1}, {T}, Discard a card, Sacrifice this token: Draw a card.")


FISH = Card(name="Fish", type_line="Token Creature \u2014 Fish", colors=("U",), power="1", toughness="1")


SQUIRREL = Card(name="Squirrel", type_line="Token Creature \u2014 Squirrel", colors=("G",), power="1", toughness="1")


OCTOPUS = Card(name="Octopus", type_line="Token Creature \u2014 Octopus", colors=("U",), power="8", toughness="8")


LANDER = Card(name="Lander", type_line="Token Artifact \u2014 Lander",  # Biotech Specialist
              oracle_text="{2}, {T}, Sacrifice this token: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle.")


MAP = Card(name="Map", type_line="Token Artifact \u2014 Map",  # Spyglass Siren
           oracle_text="{1}, {T}, Sacrifice this token: Target creature you control explores. Activate only as a sorcery.")


MUTAGEN = Card(name="Mutagen", type_line="Token Artifact \u2014 Mutagen",  # Mutagen Man, Living Ooze
               oracle_text="{1}, {T}, Sacrifice this token: Put a +1/+1 counter on target creature. Activate only as a sorcery.")


GOLD = Card(name="Gold", type_line="Token Artifact \u2014 Gold",  # CR 111.10: Curse of Opulence
            oracle_text="Sacrifice this token: Add one mana of any color.")


HEARTWOOD = Card(name="Heartwood", type_line="Token Artifact — Heartwood", oracle_text="{T}: Add {R} or {G}.",
                 colors=("R", "G"))


_NAMED_TOKENS = {"treasure": TREASURE, "clue": CLUE, "food": FOOD, "blood": BLOOD, "heartwood": HEARTWOOD, "lander": LANDER, "map": MAP, "mutagen": MUTAGEN,
                 "gold": GOLD}


_COLOR_WORDS = {"white": "W", "blue": "U", "black": "B", "red": "R", "green": "G"}


_COLOR = r"(?:white|blue|black|red|green)"


_TOKEN_COUNT = _N.replace("|X)", "|X|twice X|half X up|half X down)")  # "Create twice X 1/1 ... tokens" (Pest Infestation)


_CREATURE_TOKEN = re.compile(
    rf"{_TOKEN_COUNT} (?:(\d+|X)/(\d+|X) )?(colorless|{_COLOR}(?:(?:,? and |, ){_COLOR})*) ((?:[A-Z][\w'-]* )+)(artifact |enchantment )?"
    r"creature tokens?(?: named ([A-Z][\w'-]*))?"  # "named Cadet"
    r"(?: with (?:([a-z ,]+?)(?:,? and |, |$))?(?:\"(.+)\")?)?"  # keywords and/or a quoted ability
)


_NAMED_TOKEN = re.compile(rf"(?i:{_TOKEN_COUNT}) (Treasure|Clue|Food|Blood|Heartwood|Lander|Map|Mutagen|Gold) tokens?")
_NAMED_ARTIFACT_TOKEN = re.compile(rf"(?i:{_TOKEN_COUNT}) colorless artifact tokens? named ([A-Z][\w'-]*) with \"(.+)\"")  # Weapons Manufacturing's Munitions


def _attacker_token(spec: str) -> "AttackerCreatesAttackingToken | None":
    made = _token(spec)
    return AttackerCreatesAttackingToken(made[1]) if made is not None and made[0] == 1 else None


def _token(spec: str) -> tuple[Quantity, Card] | None:
    """Parse "a 1/1 white Soldier creature token with flying" or "two Treasure tokens"."""
    if ", then " in spec:
        return None  # a second step ("..., then populate") isn't part of the token; _clauses splits it off
    if m := _NAMED_TOKEN.fullmatch(spec):
        return _count(m[1]), _NAMED_TOKENS[m[2].lower()]
    if m := _NAMED_ARTIFACT_TOKEN.fullmatch(spec):
        card = Card(name=m[2], type_line=f"Token Artifact — {m[2]}", oracle_text=m[3])
        return (_count(m[1]), card) if _is_ability(card, m[3]) else None
    m = _CREATURE_TOKEN.fullmatch(spec)
    if not m:
        return None
    count, power, toughness, colors, subtypes, artifact, named, keywords, quoted = m.groups()
    if power is None:  # Seize the Storm: no printed size, only "This token's power and toughness are each equal to ..."
        from .statics import is_cda_line
        if not (quoted and is_cda_line(quoted) and "power and toughness" in quoted):  # (a power-only one leaves no toughness)
            return None
        power = toughness = "0"
    keyword_line = ""
    if keywords:
        words = [w.strip() for w in re.split(r",? and |, ", keywords) if w.strip()]
        keyword_line = ", ".join(words).capitalize()
    card = Card(
        name=named or subtypes.strip(),
        type_line=f"Token {artifact.capitalize() if artifact else ''}Creature — {subtypes.strip()}",
        oracle_text="\n".join(line for line in (keyword_line, quoted) if line),
        colors=tuple(_COLOR_WORDS[c] for c in re.findall(_COLOR, colors)),
        power=power,
        toughness=toughness,
    )
    if quoted and not _is_ability(card, quoted):
        return None  # a token ability we can't play: don't create a half-working token
    return _count(count), card


def _is_ability(card: Card, line: str) -> bool:
    """Whether `line` of `card`'s rules text is an ability we understand."""
    from .activated import activated_abilities  # the readers of abilities read effects with this module
    from .mana import is_mana_ability
    from .statics import is_cda_line, is_combat_restriction_line, static_abilities
    from .triggers import triggered_abilities

    known = {a.text for a in (*triggered_abilities(card), *activated_abilities(card), *static_abilities(card))}
    return line in known or is_mana_ability(line) or is_combat_restriction_line(line) or is_cda_line(line)  # Pinnacle Emissary's Drone: "can block only ..."


_ANIMATED = (r"(\d+)/(\d+)(?: ((?:white|blue|black|red|green)(?:(?:,? and |, )(?:white|blue|black|red|green))*))?"
             r"(?: ((?:[A-Z][\w'-]*)(?: [A-Z][\w'-]*)*))?( artifact)? creature(?: with (all creature types|"
             + _KEYWORDS_BARE + r"(?: and all creature types)?))?"
             r"(?: with \"During your turn, this creature has (" + _KEYWORDS_BARE + r")(?=\.\"))?")


def _animate(m: re.Match, target: str | None, offset: int = 0) -> Animate:
    power, toughness, colors, subtypes, artifact, keywords, on_your_turn = m.group(*range(offset + 1, offset + 8))
    keywords = None if keywords == "all creature types" else keywords and keywords.removesuffix(" and all creature types")
    return Animate(int(power), int(toughness), tuple(_COLOR_WORDS[c] for c in re.findall(_COLOR, colors or "")),
                   subtypes or "", artifact is not None, _keyword_list(keywords) if keywords else frozenset(),
                   target, on_source=target is None,
                   on_your_turn=_keyword_list(on_your_turn) if on_your_turn else frozenset())


def _merge_token_counters(effects: list) -> list | None:
    if any(isinstance(e, _PutCountersAndAttach) for e in effects):  # Fractal Harness
        merged_attach: list = []
        for effect in effects:
            if isinstance(effect, _PutCountersAndAttach):
                if not (merged_attach and isinstance(merged_attach[-1], CreateTokens) and merged_attach[-1].count == 1):
                    return None
                merged_attach[-1] = CreateTokenAttachSource(merged_attach[-1].token, (effect.count, effect.counter))
            else:
                merged_attach.append(effect)
        effects = merged_attach
    """"Create a 0/0 Fractal creature token. Put X +1/+1 counters on it." is one CreateTokens whose tokens come in with
    the counters (the second sentence means the new token, not the ability's source)."""
    merged: list = []
    for effect in effects:
        if isinstance(effect, PutCountersOnSource) and merged and isinstance(merged[-1], CreateTokens) \
                and merged[-1].counters is None:
            merged[-1] = dataclasses.replace(merged[-1], counters=(effect.count, effect.counter))
        elif isinstance(effect, PutCountersOnSource) and len(merged) > 1 and isinstance(merged[-1], DefineX) \
                and isinstance(merged[-2], CreateTokens) and merged[-2].counters is None:
            # "..., where X is ...": X is worked out first, then the tokens come in with X counters (Deekah)
            merged[-2:] = [merged[-1], dataclasses.replace(merged[-2], counters=(effect.count, effect.counter))]
        else:
            merged.append(effect)
    return merged


def _merge_reveal_top(effects: list) -> list | None:
    """The three sentences of Thrasios's ability become one RevealTop; a step without the others isn't understood."""
    merged: list = []
    i = 0
    while i < len(effects):
        effect = effects[i]
        if isinstance(effect, RevealTopStep):
            steps = effects[i:i + 3]
            if [getattr(e, "kind", None) for e in steps] != ["reveal", "land", "otherwise"]:
                return None
            merged.append(RevealTop(steps[0].scry, steps[1].tapped))
            i += 3
            continue
        merged.append(effect)
        i += 1
    return merged


def _merge_wipe_gift(effects: list) -> list | None:
    """"Destroy all creatures. For each creature destroyed this way, its controller creates a token." is one DestroyAll
    with `gives`; the second sentence alone isn't understood."""
    merged: list = []
    for effect in effects:
        if isinstance(effect, GiveBack):
            if not (merged and isinstance(merged[-1], (DestroyAll, ExileAll, ExileX))):
                return None
            merged[-1] = dataclasses.replace(merged[-1], gives=effect)
        else:
            merged.append(effect)
    return merged


def _merge_animate(effects: list) -> list | None:
    """"... becomes a 2/2 creature. It's still a land." is one Animate; the second sentence alone isn't understood."""
    merged: list = []
    for effect in effects:
        if isinstance(effect, StillALand):
            if not (merged and isinstance(merged[-1], Animate)):
                return None
            continue
        merged.append(effect)
    return merged


def _create_for_others(m: re.Match) -> Any:
    parsed = _token(m[2] + '."' if m[3] else m[2])
    if parsed is None:
        return None
    who = m[1].lower()
    return EachCreatesTokens(*parsed, who) if who.startswith("each") else TargetCreatesTokens(*parsed, who)


def _pump_x(sp: str, px: str, st: str, tx: str, target: str, keywords: str | None = None) -> PumpX:
    """+X/+X, -X/-X, +2X/+2X, ... as multiples of X (a plain +0/+0 never gets here: the ordinary pump reads it first)."""
    def multiple(sign: str, part: str) -> int:
        return 0 if part == "0" else (-1 if sign in ("-", "\u2212") else 1) * int(part.removesuffix("X") or 1)
    return PumpX(multiple(sp, px), multiple(st, tx), target, _keyword_list(keywords) if keywords else frozenset())


def _pump_each_x_from(who: str, sp: str, px: str, st: str, tx: str) -> PumpEachX:
    who = who.lower()
    inner = _pump_x(sp, px, st, tx, "creature")
    return PumpEachX(inner.power, inner.toughness, opponents=who.endswith("opponents control"), everyone=who == "all creatures")


def _pump_each_x(m: re.Match) -> PumpEachX:
    return _pump_each_x_from(m[1], m[2], m[3], m[4], m[5])


def _create(m: re.Match, follows: bool) -> Any:
    spec = m[1] + '."' if m[2] else m[1]  # a quoted ability's own full stop comes before its closing quote
    tapped = re.search(r"\btapped (?=[A-Z0-9])", spec) is not None  # "X tapped Treasure tokens", "a tapped 2/2 ... Robot" (Melded Moxite)
    parsed = _token(re.sub(r"\btapped (?=[A-Z0-9])", "", spec, count=1))
    if parsed is None:
        return None
    if follows:
        return TargetControllerCreatesTokens(*parsed)
    return CreateTokens(*parsed, tapped=True) if tapped else CreateTokens(*parsed)


def _merge_target_copies(effects: list) -> list | None:
    merged: list = []
    i = 0
    while i < len(effects):
        effect = effects[i]
        if isinstance(effect, _ChooseAnyNumber):
            if not (i + 1 < len(effects) and isinstance(effects[i + 1], _CopyEachWithHaste)):
                return None
            exile = i + 2 < len(effects) and isinstance(effects[i + 2], _ExileThoseTokens)
            merged.append(CopyTokensOfTargets(effect.target, True, exile))
            i += 3 if exile else 2
            continue
        if isinstance(effect, (_CopyEachWithHaste, _ExileThoseTokens)):
            return None
        merged.append(effect)
        i += 1
    return merged


_AMOUNTS = [
    (re.compile(r"the number of creatures you control of the chosen type", re.I), lambda m: Amount("you_control_chosen_type")),  # Three Tree City
    (re.compile(r"(?:its|this creature's|CARDNAME's) power", re.I), lambda m: Amount("source_power")),
    (re.compile(r"the sacrificed creature's power", re.I), lambda m: Amount("sacrificed_power")),
    (re.compile(r"the sacrificed (?:permanent|creature|artifact)'s mana value", re.I), lambda m: Amount("sacrificed_value")),  # Reckoner's Bargain
    (re.compile(r"your devotion to (white|blue|black|red|green)", re.I), lambda m: Amount("devotion", _COLOR_LETTER[m[1].lower()])),
    (re.compile(r"the tapped creature's power", re.I), lambda m: Amount("tapped_power")),
    (re.compile(r"the number of basic land types among lands you control", re.I), lambda m: Amount("basic_land_types")),  # Domain
    (re.compile(r"(?:the number of )?Auras? you controlled that was attached to it", re.I), lambda m: Amount("auras_on_subject")),
    (re.compile(r"(?:the number of )?Auras? you control that's attached to a creature", re.I),
     lambda m: Amount("auras_on_creatures")),
    (re.compile(r"the number of nontoken creatures you had enter the battlefield under your control this turn", re.I),
     lambda m: Amount("creatures_entered")),
    (re.compile(r"(?:the number of )?([+\-\u2212]1/[+\-\u2212]1|[a-z]+) counters? on (?:it|this creature|this artifact|this enchantment|CARDNAME)",
                re.I), lambda m: Amount("source_counters", _counter_name(m[1].lower()))),
    (re.compile(r"the number of instant and sorcery cards in your graveyard plus the number of cards with flashback you own in exile", re.I),
     lambda m: Amount("spells_and_exiled_flashback")),  # Seize the Storm
    (re.compile(r"(?:the number of )?((?:white|blue|black|red|green) creature) cards? in your graveyard", re.I),
     lambda m: Amount("graveyard", m[1].lower())),  # Crypt of Agadeem
    (re.compile(r"(?:the number of )?(?:(creature|land|artifact|enchantment|instant|sorcery|planeswalker) )?cards? in your graveyard",
                re.I), lambda m: Amount("graveyard", (m[1] or "card").lower())),
    (re.compile(r"(?:the number of )?creatures? on the battlefield", re.I), lambda m: Amount("on_battlefield", "creature")),
    (re.compile(r"(?:the number of )?((?-i:[A-Z][a-z]+)) on the battlefield", re.I), lambda m: Amount("on_battlefield", _singular(m[1]))),  # a creature type
    (re.compile(r"(?:the number of )?creatures? that died under your control this turn", re.I), lambda m: Amount("creatures_died")),
    (re.compile(r"(?:the number of )?creatures? that died this turn", re.I), lambda m: Amount("all_creatures_died")),
    (re.compile(r"the number of permanents you've sacrificed this turn", re.I), lambda m: Amount("sacrificed")),  # Obsessive Pursuit  # Mahadi: whoever controlled them
    (re.compile(r"the amount of life you gained this turn", re.I), lambda m: Amount("life_gained")),
    (re.compile(r"flips? you won", re.I), lambda m: Amount("flips_won")),  # Crazed Firecat, Mirror March
    (re.compile(r"the result", re.I), lambda m: Amount("die_result")),  # the die just rolled
    (re.compile(r"the amount of life you lost this turn", re.I), lambda m: Amount("life_lost")),
    (re.compile(r"half your life total, rounded (down|up)", re.I), lambda m: Amount("half_life", m[1].lower())),
    (re.compile(r"(?:the number of )?spells? you've cast this turn", re.I), lambda m: Amount("spells_cast")),
    (re.compile(r"the greatest power among ((?:other )?(?:non-[A-Za-z]+ )?[A-Za-z]+s) you control", re.I),
     lambda m: Amount("greatest_power", m[1][:-1])),  # "creatures", "other creatures", "non-Human creatures", "Giants"
    (re.compile(r"the greatest mana value among instant and sorcery spells you've cast this turn", re.I),
     lambda m: Amount("greatest_mana_value_cast", "instant or sorcery spell")),
    (re.compile(r"opponent who lost life this turn", re.I), lambda m: Amount("opponents_lost_life")),  # Kaito, Bane of Nightmares
    (re.compile(r"opponents?", re.I), lambda m: Amount("opponents")),
    (re.compile(r"(?:the number of colors|colors?) of mana spent to cast (?:this spell|it|this creature|CARDNAME)", re.I),
     lambda m: Amount("colors_spent")),  # Converge: "where X is the number of colors ...", "a +1/+1 counter on it for each color ..."
    (re.compile(r"the amount of mana spent to cast that spell", re.I), lambda m: Amount("mana_spent")),
    (re.compile(r"that spell's mana value", re.I), lambda m: Amount("spell_mana_value")),
    (re.compile(r"that creature's toughness", re.I), lambda m: Amount("subject_toughness")),  # Pantlaza: the Dinosaur that entered
    (re.compile(r"the number of cards in your hand", re.I), lambda m: Amount("hand_size")),
    (re.compile(r"the number of cards in (?:that player's|their) hand minus (\d+)", re.I),
     lambda m: Amount("player_hand_minus", m[1])),
    (re.compile(r"the number of cards in (?:that player's|their) hand", re.I), lambda m: Amount("player_hand")),
    (re.compile(r"the number of colors that spell is", re.I), lambda m: Amount("spell_colors")),
    (re.compile(r"the number of cards in all graveyards with the same name as that spell", re.I),
     lambda m: Amount("graveyards_same_name")),
    (re.compile(r"(?:the number of )?((?:colorless|white|blue|black|red|green) creature|basic (?-i:[A-Z][a-z]+))s? you control", re.I),
     lambda m: Amount("you_control_matching", m[1].lower())),  # Tomb of the Spirit Dragon, Cabal Stronghold
    (re.compile(r"(?:the number of )?creatures? you control with an? (\+1/\+1|[a-z]+) counters? on (?:it|them)", re.I),
     lambda m: Amount("you_control_counter", m[1].lower())),  # Inspiring Call
    (re.compile(r"your life total", re.I), lambda m: Amount("life_total")),  # Storm Herd
    (re.compile(r"(?:the number of )?creatures? your opponents control", re.I), lambda m: Amount("opponents_control", "creature")),  # Riot Control
    (re.compile(r"the greatest mana value among artifacts you control", re.I), lambda m: Amount("greatest_mana_value", "artifact")),
    (re.compile(r"(?:the number of )?(tapped|attacking) (creature|(?-i:[A-Z][a-z]+))s? you control", re.I),  # Throne of the God-Pharaoh, Dwynen
     lambda m: Amount("you_control_state", f"{m[1].lower()}|{_singular(m[2] + 's')}")),
    (re.compile(r"(?:the number of )?other (creature|(?-i:[A-Z][a-z]+))s? you control", re.I),  # Earthshaker Dreadmaw: not the source itself
     lambda m: Amount("you_control_other", _singular(m[1] + "s"))),
    (re.compile(r"(?:the number of )?((?-i:[A-Z][a-z]+)) cards? in your graveyard", re.I), lambda m: Amount("graveyard", m[1])),  # Diregraf Colossus
    (re.compile(r"(?:the number of )?creatures? you control with power (\d+) or greater", re.I),
     lambda m: Amount("power_at_least", m[1])),  # Shamanic Revelation
    (re.compile(r"(?:the number of )?([A-Za-z]+) you control", re.I), lambda m: Amount("you_control", _singular(m[1]))),
]


def _amount(text: str) -> Amount | None:
    for pattern, build in _AMOUNTS:
        if m := pattern.fullmatch(text):
            return build(m)
    if (m := re.fullmatch(r"(.+) plus (one|two|three|\d+)", text)) and (base := _amount(m[1])) is not None and not base.plus:
        return dataclasses.replace(base, plus=_number(m[2]))  # Sea Gate Restoration: "the number of cards in your hand plus one"
    return None


_CONTRACT_BODY = "it gets +2/+0 until end of turn if it's attacking one of your opponents. Otherwise, its controller loses 2 life."


_MASS_KINDS = {"battles": "battle", "creatures": "creature", "creature tokens": "creature", "artifacts": "artifact", "enchantments": "enchantment",
               "planeswalkers": "planeswalker", "lands": "land", "nonland permanents": "nonland permanent",
               "artifacts and enchantments": "artifact or enchantment", "artifacts, creatures, and enchantments": "artifact, creature, or enchantment",
               "creatures and planeswalkers": "creature or planeswalker", "artifacts and creatures": "artifact or creature"}


_MASS = (r"(battles|artifacts and enchantments|creatures and planeswalkers|nonland permanents|creatures|artifacts"
         r"|enchantments|planeswalkers|lands)( you don't control| you control| an opponent controls| your opponents control)?")


def _mass_kind(m: re.Match) -> str:
    return _MASS_KINDS[m[1].lower()] + (m[2] or "").replace(" your opponents control", " an opponent controls")


_SACRIFICE_KIND = (r"(attacking creature|tapped creature|untapped creature|nontoken creature|creature or planeswalker|creature or artifact|creature|artifact or enchantment|nontoken artifact|food|treasure|clue|artifact"
                   r"|enchantment|land|nonland permanent|permanent)")


_FIGHTER = r"(creature(?: you control| you don't control| an opponent controls)?)"


_MASS_KEYWORDS = (r"(?:flying|reach|trample|haste|vigilance|menace|deathtouch|lifelink|first strike|double strike"
                  r"|defender|indestructible|hexproof)")


_RESTRICTION = rf"(with (?:power|toughness|mana value) \d+ or (?:greater|less)|with {_MASS_KEYWORDS}|without {_MASS_KEYWORDS}|with no counters on them)"


_COLOR_ADJECTIVE = r"(?:(non)?(white|blue|black|red|green|token|legendary|basic|tapped|untapped|attacking|(?<=non)artifact) )?"


_STAT_RESTRICTION = re.compile(r"with (power|toughness|mana value) (\d+) or (greater|less)")


_EXCEPT = (r"(?: except(?: for)? ((?:(?:artifact|enchantment|legendary|white|blue|black|red|green) )?"
           rf"(?:creatures|lands|permanents|tokens)(?: with {_MASS_KEYWORDS})?))?")


_THAT_ARE = r"(?: that (are (?:one or more colors|colorless|multicolored|monocolored)|aren't enchanted|entered this turn))?"


# The same, with an optional color adjective before and "with flying" etc. after (destroy and exile only).
_MASS_NOUN = (r"(battles|artifacts, creatures, and enchantments|artifacts and enchantments|artifacts and creatures|creatures and planeswalkers|nonland permanents|creature tokens|creatures|artifacts"
              r"|enchantments|planeswalkers|lands)")


_MASS_FILTERED = rf"{_COLOR_ADJECTIVE}{_MASS_NOUN}(?: {_RESTRICTION})?( you don't control| you control| an opponent controls| your opponents control)?{_EXCEPT}{_THAT_ARE}"


def _mass_effect(cls: type, m: re.Match) -> Any:
    kind = _MASS_KINDS[m[3].lower()] + (m[5] or "").replace(" your opponents control", " an opponent controls")
    return cls(kind, _mass_filter(m[1], m[2], m[4], tokens=m[3].lower() == "creature tokens", spared=m[6], colors_are=m[7]))


_TRAITS = {"token": "token", "legendary": "legendary", "basic": "basic", "tapped": "tapped", "untapped": "tapped", "attacking": "attacking"}


def _mass_filter(non: str | None, color: str | None, restriction: str | None, tokens: bool = False,
                 spared: str | None = None, colors_are: str | None = None) -> MassFilter | None:
    """The filter for an optional adjective ("nonblack", "nontoken", "legendary", "tapped"), an optional "with ..." /
    "without ..." phrase, "creature tokens", and an optional "except for ..." (what is left alone)."""
    fields: dict[str, Any] = {}
    if color and color.lower() in _COLOR_WORDS:
        fields.update(color=_COLOR_WORDS[color.lower()], other_color=bool(non))
    elif color and color.lower() == "artifact":  # Organic Extinction: "all nonartifact creatures" spares the artifact ones
        fields["exclude"] = MassFilter(has_type="Artifact")
    elif color:
        wanted = not non and color.lower() != "untapped"
        fields[_TRAITS[color.lower()]] = wanted
    if tokens:
        fields["token"] = True
    if restriction:
        if restriction.lower() == "with no counters on them":  # Damning Verdict
            fields["counters"] = False
        elif m := _STAT_RESTRICTION.fullmatch(restriction.lower()):
            fields.update(stat=m[1].replace(" ", "_"), **{"at_least" if m[3] == "greater" else "at_most": int(m[2])})
        else:
            fields.update(keyword=restriction.lower().split(" ", 1)[1], keyword_wanted=restriction.lower().startswith("with "))
    if spared:
        fields["exclude"] = _spared_filter(spared.lower())
    if colors_are == "aren't enchanted":
        fields["enchanted"] = False
    elif colors_are == "entered this turn":  # Force of Despair
        fields["entered_this_turn"] = True
    elif colors_are:
        fields["colors_are"] = colors_are.lower().removeprefix("are ")
    return MassFilter(**fields) if fields else None


def _spared_filter(text: str) -> MassFilter:
    """What an "except for ..." leaves alone: "artifact creatures", "legendary creatures", "white creatures", "tokens",
    "creatures with flying"."""
    fields: dict[str, Any] = {}
    head, _, keyword = text.partition(" with ")
    if keyword:
        fields.update(keyword=keyword, keyword_wanted=True)
    first = head.split(" ")[0]
    if first in _COLOR_WORDS:
        fields.update(color=_COLOR_WORDS[first])
    elif first == "legendary":
        fields["legendary"] = True
    elif first in ("artifact", "enchantment"):
        fields["has_type"] = first.capitalize()
    elif head == "tokens":
        fields["token"] = True
    return MassFilter(**fields)


_SACRIFICE_PLURAL = r"(creatures|artifacts or enchantments|artifacts|enchantments|lands|nonland permanents|permanents)"


_PLURAL_SACRIFICE = {"creatures": "creature", "artifacts or enchantments": "artifact or enchantment",
                     "artifacts": "artifact", "enchantments": "enchantment", "lands": "land",
                     "nonland permanents": "nonland permanent", "permanents": "permanent"}


def _gift(m: _GiftMatch, **fields: Any) -> Any:
    parsed = _token(m.spec + '."' if m.quote else m.spec)
    return GiveBack(*parsed, **fields) if parsed else None


def _damage_each(m: re.Match) -> DamageEach | None:
    creatures = players = None
    if m[3] and not m[2].lower().startswith("creature"):
        return None  # "each opponent with flying" isn't a thing
    for part in (m[2].lower(), (m[4] or "").lower()):
        if part == "creature":
            creatures = "all"
        elif part in ("creature you don't control", "creature your opponents control"):
            creatures = "opponents"
        elif part == "creature and planeswalker your opponents control":
            creatures = "opponents and planeswalkers"
        elif part:
            players = "all" if part == "player" else "opponents"
    return DamageEach(_count(m[1]), creatures, players, _mass_filter(None, None, m[3]))


def _if_flip(m: re.Match) -> Any:
    inner = _parse([m[2][:1].upper() + m[2][1:] + "."])
    if not inner or len(inner) != 1 or target_kind(inner[0]):  # the targets would be chosen before the coin is flipped
        return None
    return _IfFlip(m[1].lower() == "win", inner[0])


def _if_you_do(m: re.Match) -> Any:
    inner = _parse([m[1][:1].upper() + m[1][1:] + "."])
    if inner and len(inner) > 1 and all(isinstance(e, (Draw, CreateTokens, DefineX, GainLife)) for e in inner):  # "draw a card and create a Treasure token"
        # (Ruthless Technomancer: "create a number of Treasure tokens equal to that creature's power": X, then the tokens;
        # Disciple of Freyalise: "you gain X life and draw X cards, where X is that creature's power")
        return _IfYouDo(tuple(inner))
    return _IfYouDo(inner[0]) if inner and len(inner) == 1 and isinstance(inner[0], (BecomePrepared, SearchForLands)) else None


def _may_discard_then(m: re.Match) -> Any:
    """"You may discard a card. If you do, <the rest of the line>." An "if you do" effect may not target or act on the source (the targets
    would be chosen before the discard); "When you do" makes a reflexive trigger, which chooses its own targets."""
    inner = _parse(_split_sentences(m[2][:1].upper() + m[2][1:]))
    if not inner:
        return None
    if m[1].lower() == "when":
        return MayDiscardThen(tuple(inner), True, m[0])
    return None if any(target_kind(e) or binding(e) for e in inner) else MayDiscardThen(tuple(inner))


def _when_you_do_if(m: re.Match) -> Any:
    """"When you do, if <condition>, <effect>.": the effect may target, since the reflexive trigger chooses its targets itself."""
    condition = _condition(m[1])
    inner = _parse([m[2][:1].upper() + m[2][1:] + "."]) if condition else None
    return ReflexiveTrigger(tuple(inner), condition, m[0]) if condition is not None and inner else None


_ROW = re.compile(r"(\d+)(?:\u2014(\d+))? \| (.+?)(?= \d+(?:\u2014\d+)? \| |$)")


def _roll_table(sides: int, text: str) -> RollTable | None:
    """The rows of a die roll's table (CR 706.2), each "low\u2014high | effects"; None if a row is not understood, or targets or acts on the
    source (Component Pouch's "Put a component counter on this artifact.": not read yet)."""
    rows = []
    for m in _ROW.finditer(text):
        effects = _parse(_split_sentences(m[3]))
        if not effects or any(target_kind(e) or binding(e) for e in effects):
            return None
        rows.append((int(m[1]), int(m[2] or m[1]), tuple(effects)))
    return RollTable(sides, tuple(rows))


def _then_if(m: re.Match) -> Any:
    condition = _condition(m[1])
    inner = _parse([m[2][:1].upper() + m[2][1:] + "."]) if condition else None
    if condition is None or not inner or len(inner) != 1 or target_kind(inner[0]):
        return None
    if isinstance(inner[0], MayRemoveCountersTransform):  # "those counters": the ones the condition counts
        if condition.kind != "source_counters_at_least":
            return None
        inner = [MayRemoveCountersTransform(condition.what)]
    return Conditional(condition, inner[0])


def _may_exile_then(m: re.Match) -> Any:
    """ "You may exile a creature card from your graveyard. If you do, <one effect>." (Masked Vandal: a target; Ichorid: "other than this
    card", then "return this card to the battlefield")."""
    inner = _parse([m[3][:1].upper() + m[3][1:]])
    return MayExileFromGraveyardThen(m[1].lower(), inner[0], other=bool(m[2])) if inner and len(inner) == 1 else None


def _untargeted(text: str) -> tuple | None:
    """The effects of one sentence (a capital and a period added), if it reads and has no target."""
    inner = _parse([text[:1].upper() + text[1:] + "."])
    return tuple(inner) if inner and not any(target_kind(e) for e in inner) else None


def _if_else(m: re.Match) -> Any:
    return IfElse(condition, then) if (condition := _condition(m[1])) and (then := _untargeted(m[2])) else None


def _otherwise(m: re.Match) -> Any:
    return _Otherwise(effects) if (effects := _untargeted(m[1])) else None


def _is_known_ability(text: str) -> bool:
    """Whether a quoted ability is one we understand (the same test a token's own quoted ability has to pass)."""
    return _token(f'a 1/1 colorless Test creature token with "{text}"') is not None


def _merge_conditional(effects: list) -> list | None:
    """The sentences that qualify the effect before them: a bigger draw, an untap, a token for an exiled creature card (the table above),
    and the two that are not just a change to the effect before them."""
    merged: list = []
    for effect in effects:
        if (done := _CONDITIONAL.step(merged, effect)) is False:
            return None
        if done:
            continue
        if isinstance(effect, Fight) and effect.follows:  # "It fights ...": the creature just pumped (or given counters), or the source
            if not merged:
                if effect.then:
                    return None
                merged.append(FightSourceFirst())
            elif not isinstance(merged[-1], (Pump, PumpX, DoubleStats, PutCounters)):
                return None
            merged.append(effect)
        elif isinstance(effect, _ItGains):
            if merged and isinstance(merged[-1], PutCounters) and not merged[-1].grant:
                merged[-1] = dataclasses.replace(merged[-1], grant=effect.keywords)
            elif (merged and isinstance(merged[-1], ReflexiveTrigger) and isinstance(merged[-1].effects[-1], PutCounters)
                  and not merged[-1].effects[-1].grant):  # the creature the reflexive trigger put counters on
                inner = merged[-1].effects[:-1] + (dataclasses.replace(merged[-1].effects[-1], grant=effect.keywords),)
                merged[-1] = dataclasses.replace(merged[-1], effects=inner)
            else:
                merged.append(PumpSource(Modifier(keywords=effect.keywords)))
        else:
            merged.append(effect)
    return merged


def _if_exiled(m: re.Match) -> Any:
    rest = _parse([m[2][:1].upper() + m[2][1:] + m[3]])
    return _IfExiledThen(m[1], rest[0]) if rest and len(rest) == 1 and not target_kind(rest[0]) else None


_KICKED_INSTEAD = [
    (re.compile(rf"if this spell was kicked, {_SELF} deals {_N} damage instead\.", re.I), "amount"),
    (re.compile(rf"if this spell was kicked, create {_N} of those tokens instead\.", re.I), "count"),
    (re.compile(rf"if this spell was kicked, draw {_N} cards instead\.", re.I), "count"),
    (re.compile(rf"if this spell was kicked, put {_N} of those cards into your hand instead\.", re.I), "take"),  # Consult the Star Charts
]


def _kicked_replaces(rest: str) -> KickedReplaces | None:
    effects = _parse(_split_sentences(rest[:1].upper() + rest[1:]))
    return KickedReplaces(tuple(effects)) if effects else None


def _not_kicked(rest: str) -> IfNotKicked | None:
    effects = _parse([rest[:1].upper() + rest[1:]])
    return IfNotKicked(effects[0]) if effects and len(effects) == 1 else None


def _kicked(m: re.Match) -> IfKicked | None:
    kicker, rest = m[1] or "", m[2]
    sentence = rest[:1].upper() + rest[1:]
    effects = _parse([sentence])
    if not effects and " also " in sentence:  # Dawn's Truce: "permanents you control also gain indestructible ...": the same effect, besides
        effects = _parse([sentence.replace(" also ", " ", 1)])
    if not effects and isinstance(also := _template(sentence), _ThatAlsoGains):  # joins the pump before it once kicked
        return IfKicked(also, kicker)
    return IfKicked(effects[0], kicker) if effects else None


def _additional_paid(m: re.Match) -> IfAdditionalCostPaid | None:
    sentence = m[1][:1].upper() + m[1][1:]
    effects = _parse([sentence])
    return IfAdditionalCostPaid(effects[0]) if effects is not None and len(effects) == 1 else None


def additional_paid_effects(effects: list | None, paid: bool) -> list | None:
    """A spell's effects once it's known whether its optional additional cost was paid: "If this spell's additional cost was
    paid, ..." effects become plain effects, or are dropped (before targets are chosen, as kicked effects are)."""
    if effects is None:
        return None
    return [e.effect if isinstance(e, IfAdditionalCostPaid) else e for e in effects if paid or not isinstance(e, IfAdditionalCostPaid)]


def kicked_effects(effects: list | None, kicked: int, kickers: tuple[str, ...] = ()) -> list | None:
    """A spell's effects once it's known whether it was kicked: "If this spell was kicked, ..." effects
    become plain effects, or are dropped. This happens before targets are chosen, so kicked effects can target."""
    if effects is None:
        return None
    result = []
    for effect in effects:
        if isinstance(effect, KickedReplaces):
            if kicked:
                result[-1:] = list(effect.effects)
        elif isinstance(effect, IfNotKicked):
            if not kicked:
                result.append(effect.effect)
        elif isinstance(effect, KickedInstead):
            if kicked:
                result[-1] = replace(result[-1], **{effect.field: effect.value})
        elif isinstance(effect, IfKicked):
            if kicked and (not effect.kicker or effect.kicker in kickers):
                if isinstance(effect.effect, _ThatAlsoGains):
                    result[-1] = replace(result[-1], modifier=replace(result[-1].modifier, keywords=result[-1].modifier.keywords | effect.effect.keywords))
                else:
                    result.append(effect.effect)
        else:
            result.append(effect)
    return result


_PERMANENT_KIND = (r"((?:forest|island|swamp|mountain|plains|attacking or blocking creature|artifact, enchantment, or nonbasic land|artifact, creature, enchantment, or planeswalker"
                   r"|creature, enchantment, or planeswalker|non-outlaw creature"  # Get Lost; Shoot the Sheriff
                   r"|artifact, enchantment, or land|legendary permanent|multicolored permanent"  # Acidic Slime; Minamo; Null Elemental Blast
                   r"|monocolored permanent|(?:white|blue|black|red|green) permanent|creature token|nontoken creature|attacking creature|tapped creature|untapped creature|suspected creature"
                   r"|nonartifact, non(?:white|blue|black|red|green) creature"  # Shriekmaw
                   r"|non(?:white|blue|black|red|green|artifact|legendary) creature|noncreature artifact or noncreature enchantment"
                   r"|noncreature, nonland permanent|non-(?-i:[A-Z][a-z]+), nonland permanent|nonland, nontoken permanent|non-(?-i:[A-Z][a-z]+) creature|artifact, enchantment, or planeswalker|artifact, creature, or planeswalker"
                   r"|artifact, creature, or enchantment|creature|artifact"
                   r"|enchantment|planeswalker|nonland permanent|permanent|nonbasic land|land|artifact or enchantment|artifact or creature|artifact or land"
                   r"|noncreature artifact|artifact creature|noncreature permanent"
                   r"|creature or planeswalker|planeswalker or creature|creature or enchantment|creature or Vehicle|legendary creature|(?-i:[A-Z][a-z]+) creature|(?-i:[A-Z][a-z]+)(?:, (?-i:[A-Z][a-z]+))*,? or (?-i:[A-Z][a-z]+)(?= you control)"
                   r"|(?-i:[A-Z][a-z]+)(?= you control))(?: an opponent controls| you don't control| you control| you own| that (?:player|opponent) controls| defending player controls)?"
                   r"(?: with mana value (?:\d+ or (?:less|greater)|X)| with (?:power or toughness|power|toughness) \d+ or (?:less|greater)"
                   r"| with an? (?:\+1/\+1|-1/-1|stun) counter on it"  # Helium Squirter: Game._target_options reads the counter
                   r"| with(?:out)? (?:flying|reach|defender|trample|deathtouch|haste|vigilance))?)")  # Plummet-likes: "creature with flying"


_COPY_TOKEN = re.compile(
    r"create (?:a token that's a copy|(?P<count>two|three|four|five|X) (?P<tapped>tapped )?tokens that are copies) of "
    rf"(?:(?P<another>another )?target (?P<kind>artifact, creature, or land|creature or artifact you control"  # Relm's Sketching; Saheeli, the Sun's Brilliance
    rf"|{_PERMANENT_KIND}|(?:artifact |non-Saga )?token you control"  # Esika's Chariot; Oltec Matterweaver; City of Death
    r"|creature token that entered the battlefield this turn)"  # Octomancer
    r"|target (?P<grave>creature|artifact) card in your graveyard"
    r"|(?P<subject>it|that (?:creature|permanent|artifact|enchantment|card|token))"
    r"|(?P<host>equipped|enchanted) (?:creature|artifact|permanent)"
    r"|(?P<self>CARDNAME|this (?:creature|artifact|enchantment|land|planeswalker|permanent|Aura|Equipment|Class|Vehicle|Saga|Room|token)))"
    r"(?:, except (?P<changes>.+))?\.(?P<quote>\"?)", re.I)  # (a quoted ability's own full stop comes before its closing quote)


_TEMPTING_OFFER = re.compile(r"Tempting offer \u2014 (.+?\.) (?:Then )?each opponent may (.+?\.) For each opponent who (?:does|searches a library "
                             r"this way), (.+?\.)(?: Then each player who searched a library this way shuffles\.)?", re.I)


def _tempting_offer(m: re.Match) -> Any:
    """Tempting offer: the opponents' sentence and the last one must be the first one again (said of "their" and "they", and with
    "you"), or the line isn't read."""
    plain = lambda text: re.sub(r"\byou ", "", text.lower().replace("their", "your").replace("they control", "you control"))  # noqa: E731
    if not plain(m[1]) == plain(m[2]) == plain(m[3]):
        return None
    effects = _parse(_split_sentences(m[1]))
    if not effects or any(target_kind(e) or binding(e) for e in effects):
        return None
    return TemptingOffer(tuple(effects))


def _copy_token(m: re.Match) -> Any:
    """ "Create a token that's a copy of <what>(, except <changes>)." for every <what> the engine can find: its riders ("It gains
    haste.", "Sacrifice it at the beginning of the next end step.") are folded in by the Follow rows of _CONDITIONAL."""
    changes = _copy_changes(m["changes"] + '."' * bool(m["quote"])) if m["changes"] else None
    if m["changes"] and changes is None:
        return None
    count = _count(m["count"]) if m["count"] else 1
    if m["tapped"]:  # Skyclave Relic: only its own copies come tapped here
        return CopySelfToken(changes=changes, count=count, tapped=True) if m["self"] else None
    if m["kind"]:
        return CopyToken(m["kind"].lower(), count, another=bool(m["another"]), changes=changes)
    if m["grave"]:
        return CopyToken(f"graveyard:{m['grave'].lower()}:yours", count, changes=changes)
    if m["subject"]:
        return CopySubjectToken(changes, count)
    if m["host"]:
        return CopyHostToken(changes, count)
    return CopySelfToken(changes=changes, count=count)


# "up to two target creatures": the plural kinds, and the singular they stand for
_PLURAL_KINDS = {"creatures": "creature", "artifacts": "artifact", "enchantments": "enchantment",
                 "planeswalkers": "planeswalker", "permanents": "permanent", "nonland permanents": "nonland permanent",
                 "creature tokens": "creature token", "lands": "land", "artifacts or enchantments": "artifact or enchantment",
                 "artifacts and/or creatures": "artifact or creature",
                 "artifacts and/or enchantments": "artifact or enchantment",
                 "creatures and/or enchantments": "creature or enchantment",
                 "artifacts, creatures, and/or lands": "artifact, creature, or land"}  # Ghostly Flicker


_PLURAL_KIND = (r"(creature tokens|nonland permanents|artifacts, creatures, and/or lands|artifacts or enchantments|artifacts and/or enchantments|artifacts and/or creatures"
                r"|creatures and/or enchantments|creatures|artifacts|enchantments|planeswalkers"
                r"|permanents|lands)( an opponent controls| you don't control| you control| your opponents control| you own)?")


def _suffix(controller: str | None) -> str:
    """The controller phrase after a plural kind, in the singular form targets are written in."""
    return (controller or "").replace("your opponents control", "an opponent controls")


_UP_TO = r"up to (two|three|four)"


def _up_to(cls: type, m: re.Match, **fixed: Any) -> list:
    """"... up to two target creatures ..." is two effects with one optional, distinct target each."""
    kind = _PLURAL_KINDS[m[2].lower()] + _suffix(m[3])
    return [cls(kind, optional_target=True, distinct=n > 0, **fixed) for n in range(_number(m[1]))]


_DAMAGE_KIND = (r"(any target|target attacking or blocking creature|target (?:tapped )?creature an opponent controls|target creature you don't control|target creature or planeswalker an opponent controls|target creature with(?:out)? flying"
                r"|target creature|target player|target opponent|target creature or planeswalker"
                r"|target player or planeswalker|target opponent or planeswalker)")


_RETURN_UP_TO_POWER = re.compile(r"return target nonland permanent card with mana value X or less from your graveyard to the "
                                 r"battlefield, where X is (?:this creature's|CARDNAME's|its) power\.", re.I)


_RETURN_UP_TO_DAMAGE = re.compile(r"return target creature card with mana value X or less from your graveyard to the battlefield, "
                                  r"where X is the amount of damage (?:this creature|CARDNAME) dealt to that player\.", re.I)


def _emblem(text: str) -> GetEmblem | None:
    """An emblem whose every line the engine reads as a static or triggered ability (CR 114: it is never a permanent, so an
    activated ability on it would have no battlefield source here and leaves the line unread)."""
    from ..report import unsupported_lines  # the report reads effects; a local import keeps the module graph one way
    from .activated import activated_abilities

    probe = Card(name="Emblem", type_line="Emblem", oracle_text=text)
    if unsupported_lines(probe) or activated_abilities(probe):
        return None
    return GetEmblem(text)

_DESTINATIONS = {"into your hand": "hand", "onto the battlefield": "battlefield", "into your graveyard": "graveyard"}

_MILL_KIND = r"an? [a-z ]+? card(?: with mana value \d+(?: or less| or greater)?)?"  # "a creature card with mana value 2 or less"


_VILLAINOUS = re.compile(r"(each opponent|target opponent) faces a villainous choice \u2014 (.+)\.", re.I)


def _villainous(m: re.Match) -> VillainousChoice | None:
    """ "Each opponent faces a villainous choice — A, or B.": the two options are split where both read as effects."""
    body = m[2]
    for at in [i for i in range(len(body)) if body.startswith(", or ", i)]:
        first, second = body[:at], body[at + len(", or "):]
        if (a := _villain_option(first)) is not None and (b := _villain_option(second)) is not None:
            return VillainousChoice((first, second), (tuple(a), tuple(b)), "opponent" if m[1].lower().startswith("target") else None)
    return None


def _villain_option(text: str) -> list | None:
    """One option of a villainous choice, as effects: "They exile ..." and "that player ..." are the player facing it."""
    text = re.sub(r"^(?:They|they) (\w+)", lambda m: f"that player {m[1]}s", text)
    effects = _parse(_split_sentences(text[:1].upper() + text[1:] + "."))
    if effects is None or any(target_kind(e) for e in effects):
        return None
    return effects


def _named_token(m: re.Match) -> Any:
    """ "Create Voja, a legendary 2/2 green and white Wolf creature token.": the token as "Create a 2/2 ..." reads it, with that name and
    legendary (CR 111.4: a token's name is the one the effect gives it)."""
    inner = _parse([f"Create a {m[2]}."])
    if not inner or not isinstance(inner[0], CreateTokens):  # ("a ... token" reads as one CreateTokens or not at all)
        return None
    token = inner[0].token
    named = dataclasses.replace(token, name=m[1], type_line=token.type_line.replace("Token ", "Token Legendary ", 1))
    return dataclasses.replace(inner[0], token=named)


_TEMPLATES: list[tuple[re.Pattern, Callable[[re.Match], Any]]] = [
    (re.compile(r'you get an emblem with "(.+)"\.?', re.I), lambda m: _emblem(m[1])),  # Elspeth, Sun's Champion
    (re.compile(r"create ((?-i:[A-Z])[^.]+?), a legendary (\d+/\d+ [a-z ]+? (?-i:[A-Z])[A-Za-z ]+? creature token(?: with [^.\x22]+)?)\.", re.I),
     _named_token),  # Tolsimir Wolfblood's Voja, Kiora's Scion of the Deep, Verix Bladewing's Karox Bladewing
    *[(pattern, lambda m, field=field: KickedInstead(field, _count(m[1]))) for pattern, field in _KICKED_INSTEAD],
    (re.compile(r"if this spell was kicked, instead (.+)", re.I), lambda m: _kicked_replaces(m[1])),
    (re.compile(r"if this spell was kicked, (.+?) instead\.", re.I), lambda m: _KickedInsteadTail(m[1])),
    (re.compile(r"if this spell wasn't kicked, (.+)", re.I), lambda m: _not_kicked(m[1])),
    (re.compile(rf"if this spell was kicked(?: with its ({_MANA_SYMBOLS}) kicker)?, (.+)", re.I), _kicked),
    (re.compile(r"if this spell's additional cost was paid, (.+)", re.I), _additional_paid),  # Requiting Hex
    (re.compile(rf"draw {_N} cards?\.", re.I), lambda m: Draw(_count(m[1]))),
    (re.compile(r"draw an additional card\.", re.I), lambda m: Draw(1)),
    (re.compile(rf"(?:you )?gain {_N} life\.", re.I), lambda m: GainLife(_count(m[1]))),
    (re.compile(r"(?:you )?gain ([2-9]X) life\.", re.I), lambda m: GainLife(m[1])),  # "gain 4 life for each ...", read as 4X
    (re.compile(r"exile a nonartifact, nonland card from your hand\.", re.I), lambda m: ImprintFromHand()),
    (re.compile(r"exile an instant card with mana value (\d+) or less from your hand\.", re.I),
     lambda m: ImprintFromHand(int(m[1]))),  # Isochron Scepter
    (re.compile(r"you may copy the exiled card\. if you do, you may cast the copy without paying its mana cost\.", re.I),
     lambda m: CopyImprintedCastFree()),  # Isochron Scepter
    (re.compile(rf"whenever {_SELF} connives|{_SELF} connives\.", re.I), lambda m: Connive()),
    (re.compile(r"exile the top card of each player's library, then you may cast any number of spells from among those cards without "
                r"paying their mana costs\.", re.I), lambda m: ExileTopOfEachCastFree()),
    (re.compile(r"create a food token or a treasure token\.", re.I), lambda m: CreateOneOfTokens((FOOD, TREASURE))),
    (re.compile(r"create a (\d+)/(\d+) (green|white|blue|black|red) ([A-Z][a-z]+) creature token\. If you control (six|five|seven) or more lands, "
                r"create a token that's a copy of this creature instead\.", re.I),
     lambda m: TokenOrSelfCopy(Card(name=m[4].title(), type_line=f"Token Creature \u2014 {m[4].title()}", power=m[1], toughness=m[2],
                                    colors=(_COLOR_LETTER[m[3].lower()],)), {"five": 5, "six": 6, "seven": 7}[m[5].lower()])),
    (re.compile(r"(?:then )?amass (?:([A-Z][a-z]+) )?(\d+)\.", re.I), lambda m: Amass(int(m[2]), (m[1] or "").rstrip("s"))),
    (re.compile(r"each player sacrifices an? (creature or planeswalker|nontoken creature) of their choice\. Each player who can't discards a "
                r"card\.", re.I), lambda m: EachSacrificesOrDiscards(m[1].lower())),
    (re.compile(r"choose a color\. add an amount of mana of that color equal to your devotion to that color\.", re.I),
     lambda m: AddDevotionMana()),
    (re.compile(r"add one mana of any color\.", re.I), lambda m: AddMana((frozenset("WUBRG"),))),  # Phyrexian Altar, Springleaf Drum
    # the engine keeps one option set per mana, so the three of Lion's Eye Diamond can be spent as different colors
    (re.compile(r"add (two|three|four|five|ten) mana of any one color\.", re.I), lambda m: AddMana((frozenset("WUBRG"),) * _number(m[1]))),  # Apex of Power: ten
    (re.compile(r"add (two|three|four|five) mana in any combination of colors\.", re.I),  # Realm-Scorcher Hellkite: each mana its own color
     lambda m: AddMana((frozenset("WUBRG"),) * _ANY_N[m[1].lower()])),
    (re.compile(rf"each opponent loses {_N} life\.", re.I), lambda m: OpponentsLoseLife(_count(m[1]))),
    (re.compile(r"look at the top X cards of your library, where X is your devotion to blue\. Put up to one of them on top of your library and the rest on the bottom of your library in a random order\. If X is greater than or equal to the number of cards in your library, you win the game\.", re.I), lambda m: OracleLookAndWin()),  # Thassa's Oracle
    (re.compile(r"Choose a card name\. Exile the top (\w+) cards of your library, then reveal cards from the top of your library until you reveal a card with the chosen name\. Put that card into your hand and exile all other cards revealed this way\.", re.I), lambda m: NameExileUntil(_number(m[1]))),  # Demonic Consultation
    (re.compile(r"Exile the top card of your library\. You may put that card into your hand unless it has the same name as another card exiled this way\. Repeat this process until you put a card into your hand or you exile two cards with the same name, whichever comes first\.", re.I), lambda m: ExileUntilTakenOrTwice()),  # Tainted Pact
    (re.compile(r"exile the top card of each opponent's library\. Until end of turn, you may cast spells from among those exiled cards, and you may spend mana as though it were mana of any color to cast those spells\.", re.I), lambda m: ExileTopOfEachOpponentMayCast()),  # Stolen Strategy
    (re.compile(r"exile the top card of each opponent's library\. You may play those cards for as long as they remain exiled\. If you cast a spell this way, you may spend mana as though it were mana of any color to cast it\.", re.I), lambda m: ExileTopOfEachOpponentMayCast(forever=True)),  # Brainstealer Dragon
    (re.compile(r"choose a color\. another target creature you control gains toxic (\d+) and hexproof from that color until end of turn\. "
                r"it can't be blocked by creatures of that color this turn\.", re.I), lambda m: ChosenColorShield(int(m[1]))),  # Skrelv
    (re.compile(r"each opponent who has (three|four|five) or more poison counters exiles the top card of their library face down\. You may "
                r"look at and play those cards for as long as they remain exiled, and you may spend mana as though it were mana of any color "
                r"to cast those spells\.", re.I),
     lambda m: ExileTopOfEachOpponentMayCast(forever=True, min_poison={"three": 3, "four": 4, "five": 5}[m[1].lower()])),  # Ixhel
    (re.compile(r"exile the top card of that player's library\. You may play that card for as long as it remains exiled, and you may spend mana as though it were mana of any color to cast it\.", re.I), lambda m: ExileTopOfThatPlayerMayCast(forever=True, any_mana=True)),  # Cunning Rhetoric
    (re.compile(r"they lose life equal to its mana value\.", re.I), lambda m: OwnerLosesManaValue()),  # Brainstealer Dragon
    (re.compile(r"exile the top card of your library\. If it's an? (\w+ creature) card, you may cast that card until the end of your next turn\.", re.I),
     lambda m: ExileTop(1, "next turn", spells_only=True, only=m[1].lower())),  # Rundvelt Hordemaster
    (re.compile(r"exile the top card of that player's library\. Until end of turn, you may cast that card and you may spend mana as though it were mana of any color to cast that spell\.", re.I), lambda m: ExileTopOfThatPlayerMayCast(any_mana=True)),  # Grenzo, Havoc Raiser
    (re.compile(r"exile the top (\w+) cards of target opponent's library\. Choose one of them\. Until the end of your next turn, you may play that card, and you may spend mana as though it were mana of any color to cast it\.", re.I), lambda m: ExileTopOfOpponentChooseOne(_number(m[1]))),  # You Find Some Prisoners
    (re.compile(r"pay X life, where X is the number of opponents that were dealt combat damage this turn\. If you do, draw X cards\.", re.I),
     lambda m: PayLifeDrawPerOpponentHit()),  # Tymna the Weaver

    (re.compile(r"it deals that much damage to any other target\.", re.I), lambda m: Damage("X", "any", another=True)),  # Screaming Nemesis
    (re.compile(r"(?:CARDNAME|this creature) deals that much damage to (target opponent|target player|any target)\.", re.I),
     lambda m: Damage("X", {"target opponent": "opponent", "target player": "player", "any target": "any"}[m[1].lower()])),  # Shalai and Hallar
    (re.compile(r"CARDNAME deals (\d+) damage to any other target\.", re.I), lambda m: Damage(int(m[1]), "any", not_chosen=True)),  # Bond of Passion
    (re.compile(r"If that creature is an? ((?-i:[A-Z][a-z]+)), it also gets \+(\d+)/\+(\d+) until end of turn\.", re.I),
     lambda m: PumpThatIfType(int(m[2]), int(m[3]), m[1])),  # Goatnap
    (re.compile(r"suspect it\.", re.I), lambda m: Suspect()),  # CR 701.60a: Caught Red-Handed; an enters trigger's "it" is its source (_parse)
    (re.compile(r"suspect enchanted creature\.", re.I), lambda m: Suspect(SOURCE, enchanted=True)),  # Convenient Target
    (re.compile(r"suspect up to one target creature\.", re.I), lambda m: SuspectTarget()),  # Reasonable Doubt
    (re.compile(r"If this creature is suspected, put a \+1/\+1 counter on it\. Otherwise, suspect it\.", re.I),
     lambda m: CounterIfSuspectedElseSuspect()),  # Repeat Offender
    (re.compile(r"choose up to one target creature\. If it's suspected, exile it\. Otherwise, suspect it\.", re.I),
     lambda m: ExileIfSuspectedElseSuspect()),  # Agrus Kos, Spirit of Justice
    (re.compile(r"If any of them are suspected, they're no longer suspected\.", re.I), lambda m: UnsuspectOpponentsCreatures()),  # Eliminate the Impossible
    (re.compile(r"You may have it become no longer suspected\.", re.I), lambda m: MayUnsuspect()),  # Deadly Complication
    (re.compile(r"Draw a card\. If the sacrificed creature was suspected, draw two cards instead\.", re.I),
     lambda m: DrawIfSacrificedSuspected()),  # Agency Coroner
    (re.compile(r'Until end of turn, target creature gets \+(\d+)/\+(\d+) and gains "When this creature dies, return it to the battlefield under '
                r'its owner\'s control and suspect it\."', re.I),
     lambda m: [Pump(Modifier(int(m[1]), int(m[2])), "creature"), GrantReturnSuspected()]),  # Presumed Dead
    (re.compile(r"If mana from a Treasure was spent to cast this spell, that creature gets \+(\d+)/\+(\d+) until end of turn\.", re.I),
     lambda m: PumpThatIfTreasure(int(m[1]), int(m[2]))),  # Price of Loyalty
    (re.compile(r"If it's equipped, you may destroy all Equipment attached to that creature\.", re.I),
     lambda m: MayDestroyEquipmentOnThat()),  # Awaken the Sleeper
    (re.compile(r"You may attach an Equipment you control to that creature\. If you do, unattach it at the beginning of the next end step\.", re.I),
     lambda m: AttachEquipmentToThatUntilEnd()),  # Unexpected Request
    (re.compile(r"If this spell was kicked, sacrifice that creature at the beginning of the next end step\.", re.I),
     lambda m: SacrificeThatAtEndIfKicked()),  # In Thrall to the Pit
    (re.compile(r"if a player is dealt damage this way, they can't gain life for the rest of the game\.", re.I),
     lambda m: _NoLifeGainForDamaged()),
    (re.compile(r"it deals that much damage to any target that isn't an? ([A-Z][a-z]+)\.", re.I),  # Wrathful Raptors
     lambda m: DamageFromSubject("X", f"any non-{m[1].lower()}")),
    (re.compile(rf"{_SELF} deals {_N} damage to you\.", re.I), lambda m: DamageToYou(_count(m[1]))),
    (re.compile(rf"{_SELF} deals {_N} damage to {_DAMAGE_KIND}\.", re.I),
     lambda m: Damage(_count(m[1]), "any" if m[2].lower() == "any target" else m[2].lower().removeprefix("target "))),
    (re.compile(rf"{_SELF} deals {_N} damage to up to one target (creature|creature or planeswalker)\.", re.I),  # Season of the Bold, Impractical Joke
     lambda m: Damage(_count(m[1]), m[2].lower(), optional_target=True)),
    (re.compile(r"damage can't be prevented this turn\.", re.I), lambda m: NoPreventionThisTurn()),  # Impractical Joke
    (re.compile(rf"{_SELF} deals {_N} damage to each of one or two targets\.", re.I),  # Prismari Charm
     lambda m: [Damage(_count(m[1]), "any"), Damage(_count(m[1]), "any", optional_target=True, distinct=True)]),
    (re.compile(rf"{_SELF} deals {_N} damage to each of up to two target creatures and/or planeswalkers\.", re.I),  # Volcanic Salvo
     lambda m: [Damage(_count(m[1]), "creature or planeswalker", optional_target=True),
                Damage(_count(m[1]), "creature or planeswalker", optional_target=True, distinct=True)]),
    (re.compile(rf"{_SELF} deals (\d+) damage to target (creature you don't control) and (\d+) damage to target (creature you control)\.", re.I),
     lambda m: [Damage(int(m[1]), m[2].lower()), Damage(int(m[3]), m[4].lower())]),  # Reckless Rage: two targets, two amounts
    (re.compile(rf"{_SELF} deals (\d+) damage divided as you choose among (one or two|one, two, or three|any number of|up to \w+) "
                r"(targets|target (?:creatures and/or planeswalkers|creatures|attacking or blocking creatures|creatures with flying)"
                r"(?: your opponents control)?)\.", re.I), lambda m: _divided_damage(int(m[1]), m[2].lower(), m[3].lower())),
    (re.compile(rf"tap (two|three) target {_PLURAL_KIND}\.", re.I),
     lambda m: [Tap(_PLURAL_KINDS[m[2].lower()] + _suffix(m[3]), distinct=n > 0) for n in range(_number(m[1]))]),
    (re.compile(rf"destroy (another )?target {_PERMANENT_KIND}\.", re.I), lambda m: Destroy(m[2].lower(), bool(m[1]))),
    (re.compile(rf"destroy each {_PERMANENT_KIND}\.", re.I), lambda m: DestroyAll(m[1].lower())),
    (re.compile(r"destroy each artifact, creature, and enchantment with mana value X or less\.", re.I),
     lambda m: DestroyAll("artifact or creature or enchantment", MassFilter(stat="mana_value", at_most="X"))),
    (re.compile(rf"exile each {_PERMANENT_KIND}\.", re.I), lambda m: ExileAll(m[1].lower())),
    (re.compile(r"target (creature you don't control|creature) phases out\.", re.I), lambda m: PhaseOutTarget(m[1].lower())),  # Teferi
    (re.compile(r"(?:it|that creature) phases out\.", re.I), lambda m: PhaseOutThat()),  # Slip Out the Back: the creature just targeted
    (re.compile(r"return each creature without a \+1/\+1 counter on it to its owner's hand\.", re.I),  # Wave Goodbye
     lambda m: ReturnAllToHand("creature", MassFilter(counters=False, counter="+1/+1"))),
    (re.compile(rf"return each {_PERMANENT_KIND} to its owner's hand\.", re.I), lambda m: ReturnAllToHand(m[1].lower())),
    (re.compile(rf"destroy {_UP_TO} target {_PLURAL_KIND}\.", re.I), lambda m: _up_to(Destroy, m)),
    (re.compile(rf"destroy (two|three) target {_PLURAL_KIND}\.", re.I),
     lambda m: [Destroy(_PLURAL_KINDS[m[2].lower()] + _suffix(m[3]), distinct=n > 0) for n in range(_number(m[1]))]),
    (re.compile(rf"destroy up to one target {_PERMANENT_KIND}\.", re.I),
     lambda m: Destroy(m[1].lower(), optional_target=True)),
    (re.compile(rf"destroy up to one target {_PERMANENT_KIND} and up to one target {_PERMANENT_KIND}\.", re.I),  # Sword of Sinew and Steel
     lambda m: [Destroy(m[1].lower(), optional_target=True), Destroy(m[2].lower(), optional_target=True)]),
    (re.compile(r"counter target spell if it's (white|blue|black|red|green)\.", re.I),
     lambda m: Counter("spell", if_color=_COLOR_LETTER[m[1].lower()])),
    (re.compile(r"destroy target permanent if it's (white|blue|black|red|green)\.", re.I),
     lambda m: Destroy("permanent", if_color=_COLOR_LETTER[m[1].lower()])),
    (re.compile(r"destroy target creature if it has mana value (\d+) or less\.", re.I), lambda m: Destroy("creature", if_mana_value=int(m[1]))),
    (re.compile(r"(?:[A-Z][a-z]+ \u2014 )?CARDNAME deals (\d+) damage instead if (.+)\.", re.I),  # Galvanic Blast (Metalcraft)
     lambda m: _InsteadDamage(int(m[1]), c) if (c := _condition(m[2])) else None),
    (re.compile(r"(?:converge \u2014 )?exile target (nonland permanent) if its mana value is less than or equal to the number of colors "
                r"of mana spent to cast this spell\.", re.I), lambda m: ExileIfConverge(m[1].lower())),  # Prismatic Ending
    (re.compile(r"(?:revolt \u2014 )?destroy that creature if it has mana value (\d+) or less instead if (.+)\.", re.I),  # Fatal Push
     lambda m: _InsteadManaValue(int(m[1]), c) if (c := _condition(m[2])) else None),
    (re.compile(r"counter target ((?:noncreature|creature or enchantment|creature|instant or sorcery|enchantment, instant, or sorcery|artifact or enchantment|artifact|enchantment|instant|sorcery|white|blue|black|red|green|multicolored) )?spell"
                rf"(?: with mana value (\d+(?: or greater)?))?( unless its controller pays ((?:\{{[^}}]+\}})+))?\.", re.I),  # Disdainful Stroke: "4 or greater"
     lambda m: Counter(f"{m[1].lower() if m[1] else ''}spell" + (f" with mana value {m[2]}" if m[2] else ""), unless=m[4] or "")),
    (re.compile(r"counter target spell with mana value X or less, where X is the number of ((?-i:[A-Z][a-z]+))s you control\.", re.I),
     lambda m: Counter(f"spell with mana value at most your {m[1]}s")),  # Spellstutter Sprite: X is checked again as it resolves
    (re.compile(r"counter that spell\.", re.I), lambda m: CounterTriggeringSpell()),  # Vexing Bauble
    (re.compile(r"change the target of target (spell|spell or ability|activated ability) with a single target"
                rf"( unless that spell's controller pays ((?:\{{[^}}]+\}})+))?\.", re.I),
     lambda m: ChangeTarget(f"{m[1].lower()} with a single target", unless=m[3] or "")),
    (re.compile(r"(you may )?change the target of target (instant or sorcery spell) with a single target to (this creature)\.", re.I),
     lambda m: ChangeTarget(f"{m[2].lower()} with a single target", to="this", optional=bool(m[1]))),  # Hydroelectric Specimen
    (re.compile(r"change the target of target (spell or ability|spell) that targets only (a player|a single creature|this creature)( to this creature)?\.", re.I),
     lambda m: ChangeTarget(f"{m[1].lower()} that targets only {m[2].lower()}",
                            to="this" if m[3] else "")),  # Rebound, Muck Drubb, Silver Wyvern, Torchling
    (re.compile(r"the new target must be an? (player|creature)\.", re.I), lambda m: NewTargetMustBe(m[1].lower())),
    (re.compile(r"you may change the targets of target (instant or sorcery spell)\.", re.I),
     lambda m: ChangeTarget(m[1].lower(), every=True)),  # Goblin Flectomancer
    (re.compile(r"change a target of target spell or ability to (this creature)\.", re.I),
     lambda m: ChangeTarget("spell or ability", to="this", lone=False)),  # Spellskite
    (re.compile(r"you may choose new targets for target (spell or ability|instant or sorcery spell)\.", re.I),
     lambda m: ChangeTarget(m[1].lower(), every=True)),  # Deflecting Swat; Wild Ricochet
    (re.compile(r"return target (spell or nonland permanent an opponent controls|spell or permanent) to its owner's hand\.", re.I),
     lambda m: ReturnToHand(m[1].lower())),  # Sink into Stupor, Jeskai Revelation
    (re.compile(r"return target spell( you don't control)? to its owner's hand\.", re.I),
     lambda m: ReturnSpellToHand("spell you don't control" if m[1] else "spell")),
    (re.compile(r"its controller gains (\d+) life\.", re.I), lambda m: TargetControllerGainsLife(int(m[1]))),
    (re.compile(r"its controller (loses|draws|mills|discards) ([^.]+)\.", re.I),  # Dream Fracture, Countersquall, Didn't Say Please
     lambda m: _its_controller(m[1].lower(), m[2])),
    (re.compile(r"you may play an additional land this turn\.", re.I), lambda m: ExtraLandDrop()),
    (re.compile(r"your opponents can't cast (noncreature )?spells this turn\.", re.I), lambda m: OpponentsCantCast("noncreature" if m[1] else "")),
    (re.compile(rf"{_SELF} deals damage equal to (\d+) plus the number of ((?-i:[A-Z][a-z]+)|[a-z]+) cards in your graveyard to target "
                r"(creature)\.", re.I),
     lambda m: [DefineX(Amount("graveyard", m[2], plus=int(m[1]))), Damage("X", m[3].lower())]),  # Combustion Technique
    (re.compile(r"for each opponent who can't, you draw a card\.", re.I), lambda m: _DrawPerUnable()),  # Refurbished Familiar
    (re.compile(r"target player can't cast spells this turn\.", re.I), lambda m: TargetCantCast()),  # Orim's Chant
    (re.compile(r"each player may put an (artifact, creature, enchantment, or land) card from their hand onto the battlefield\.", re.I),
     lambda m: EachPutsFromHand("artifact or creature or enchantment or land")),  # Show and Tell
    (re.compile(r"creatures can't attack this turn\.", re.I), lambda m: NoAttacksThisTurn()),
    (re.compile(r"(?:then )?for each ([a-z]+) counter on (?:it|this creature), each opponent loses (\d+) life unless that player sacrifices an? "
                r"(nonland permanent|creature|permanent) of their choice or discards a card\.", re.I),
     lambda m: PunishPerCounter(m[1].lower(), int(m[2]), m[3].lower())),  # Rottenmouth Viper
    (re.compile(r"return up to (two|three) (creature|permanent) cards with total mana value (\d+) or less from your graveyard to the "
                r"battlefield\.", re.I), lambda m: ReturnUpToTotalManaValue(_number(m[1]), m[2].lower(), int(m[3]))),  # Lively Dirge
    (re.compile(r"if this spell was cast from a graveyard, exile it, then put it onto the battlefield transformed under its owner's "
                r"control with a finality counter on it\.", re.I), lambda m: TransformIfCastFromGraveyard()),  # Esper Origins
    (re.compile(r"if evidence was collected, exile a card from an opponent's graveyard\. Then search its owner's graveyard, hand, and "
                r"library for any number of cards with that name and exile them\. That player shuffles, then draws a card for each card "
                r"exiled from their hand this way\.", re.I), lambda m: ExileNameIfEvidence()),  # Deadly Cover-Up
    (re.compile(r"exile up to one target nonland card of each card type from your graveyard\. Copy those cards\. You may cast any "
                r"number of spells with total mana value (\d+) or less from among the copies without paying their mana costs\.", re.I),
     lambda m: ExileEachTypeCastCopies(int(m[1]))),  # Uldaros Theorix
    (re.compile(rf"exile the top card of your library\. You may cast that card\. If you don't, {_SELF} deals (\d+) damage to each "
                r"opponent\.", re.I), lambda m: ExileTopCastOrDamage(int(m[1]))),  # Chandra, Torch of Defiance
    (re.compile(rf"{_SELF} deals {_N} damage to each creature except for tokens you control\.", re.I),
     lambda m: DamageEach(_count(m[1]), "all", None, spare_own_tokens=True)),  # Ajani Unrelenting
    (re.compile(r"target instant or sorcery card in your graveyard gains flashback until end of turn\. The flashback cost is equal to its "
                r"mana cost\.", re.I), lambda m: GrantFlashback()),  # Snapcaster Mage, Flashback
    (re.compile(r"each player exiles all but the bottom (\w+) cards of their library face down\.", re.I),
     lambda m: EachExilesAllButBottom(_number(m[1]))),  # Doomsday Excruciator
    (re.compile(r"counter (up to one )?target activated or triggered ability\.( If an ability of an artifact, creature, or planeswalker is "
                r"countered this way, that permanent loses all abilities for as long as this creature remains on the battlefield\.)?", re.I),
     lambda m: CounterAbility(strip=bool(m[2]), optional_target=bool(m[1]))),  # Tishana's Tidebinder
    (re.compile(r"counter target spell, activated ability, or triggered ability\.", re.I), lambda m: CounterAbility(target="spell or ability")),  # Disallow
    (re.compile(r"(?:then )?draw half X cards, rounded down\.", re.I), lambda m: Draw("hX")),  # Wan Shi Tong, Librarian
    (re.compile(r"adapt (\d+)\.", re.I), lambda m: Adapt(int(m[1]))),  # CR 701.46a
    (re.compile(r"support (\d+)\.", re.I), lambda m: _support(int(m[1]))),  # CR 701.34
    (re.compile(r"it gets \+1/\+1 until end of turn for each opponent you attacked with a creature this combat\.", re.I),
     lambda m: MeleePump()),  # Melee (CR 702.121a)
    (re.compile(r"monstrosity (\d+|X)\.", re.I), lambda m: Monstrosity(m[1] if m[1] == "X" else int(m[1]))),  # CR 701.37a
    (re.compile(rf"put {_N} {_COUNTER} on (?:him|her)\.", re.I), lambda m: PutCountersOnSource(_count(m[1]), _counter_name(m[2]))),  # Wan Shi Tong
    (re.compile(rf"put {_N} {_COUNTER} on {_SELF} and draw {_N} cards?\.", re.I),
     lambda m: [PutCountersOnSource(_count(m[1]), _counter_name(m[2])), Draw(_count(m[3]))]),  # Wan Shi Tong
    (re.compile(r"counter target spell unless its controller pays ((?:\{[^}]+\})+)\. Counter that spell unless its controller pays "
                r"((?:\{[^}]+\})+) instead if this spell was cast using teamwork\.", re.I),
     lambda m: Counter(unless=m[1], unless_teamwork=m[2])),  # We Say Thee Nay!
    (re.compile(r"copy this spell\.", re.I), lambda m: CopySpellTimes(1)),  # Sage of the Skies: a "When you cast this spell" trigger
    (re.compile(r"reveal the top card of your library\. If it's a creature or planeswalker card, put it into your hand\. Otherwise, you may "
                r"put it on the bottom of your library\.", re.I),
     lambda m: RevealTopToHand(only="creature or planeswalker", may_bottom=True)),  # Ajani, Sleeper Agent
    (re.compile(r"reveal the top card of your library\. If it's an? (permanent|creature|land|nonland) card, put it into your hand\.", re.I),
     lambda m: RevealTopToHand(only=m[1].lower())),  # Summon: Esper Maduin
    (re.compile(r"search your library for a card, put (?:that card|it) into your graveyard, then shuffle\.", re.I),  # "it": Lively Dirge
     lambda m: SearchLibrary("card", "graveyard", False)),
    (re.compile(r"each player draws a card, then discards a card\.", re.I), lambda m: EachDrawsThenDiscards()),
    (re.compile(rf"tap (another )?target {_PERMANENT_KIND}\.", re.I), lambda m: Tap(m[2].lower(), bool(m[1]))),
    (re.compile(rf"tap {_UP_TO} target {_PLURAL_KIND}\.", re.I), lambda m: _up_to(Tap, m)),
    (re.compile(r"its controller may draw a card if its power is greater than each other creature's power\.", re.I),
     lambda m: GreatestPowerMayDraw()),  # Selvala, Heart of the Wilds
    (re.compile(rf"its controller may draw up to {_N_FIXED} cards at the beginning of the next turn's upkeep\.", re.I),
     lambda m: DelayedDraw(_number(m[1]), True)),
    (re.compile(rf"(?:you )?draw {_N_FIXED} cards? at the beginning of the next turn's upkeep\.", re.I),  # Portent: "Draw a card ..."
     lambda m: DelayedDraw(_number(m[1]), False)),
    (re.compile(r"if that (?:creature|permanent|creature or planeswalker) would die this turn, exile it instead\.", re.I),
     lambda m: ExileTargetIfDies()),
    (re.compile(r"if a creature dealt damage this way would die this turn, exile it instead\.", re.I),
     lambda m: ExileDamagedIfDie()),
    (re.compile(r"exile enchanted creature\.", re.I), lambda m: ExileEnchanted()),
    (re.compile(r"(?:that token gains|those tokens gain|the token gains) haste until end of turn\.", re.I), lambda m: _TokenGainsHaste()),
    (re.compile(r"at the beginning of your next end step, sacrifice it unless you pay ((?:\{[^}]+\})+)\.", re.I),
     lambda m: _SacrificeTokenUnless(m[1])),
    (re.compile(r'it gains haste and "When this token dies, draw a card\."', re.I), lambda m: _TokenGainsBlitz()),  # Jaxis  # Devastating Onslaught
    (re.compile(r"(?:it|that token|they|those tokens) gains? haste\.", re.I), lambda m: _TokenHasHaste()),
    (re.compile(r"sacrifice (?:it|CARDNAME|this land)\. When you do, (.+)", re.I),  # Riveteers Overlook: the rest of the line is the reflexive trigger
     lambda m: SacrificeSelfWhenYouDo(tuple(inner), m[0]) if (inner := _parse(_split_sentences(m[1][:1].upper() + m[1][1:]))) else None),
    (re.compile(r"sacrifice (?:it|CARDNAME|this (?:creature|artifact|token|permanent|enchantment|land))\.", re.I), lambda m: SacrificeSelf()),  # Phantasmal Image's "... becomes the target of a spell or ability, sacrifice it."; Electroduplicate's token
    (re.compile(r"exile this token\.", re.I), lambda m: ExileSelf()),  # Heat Shimmer's token: "At the beginning of the end step, exile this token."
    (re.compile(r"return (?:CARDNAME|this creature) to its owner's hand at the beginning of the next end step\.", re.I),  # Sakashima the Impostor
     lambda m: ReturnSelfAtNextEndStep()),
    (re.compile(r"mill a card, then exile a card from your graveyard at random\. you may play the exiled card this turn\.", re.I),
     lambda m: MillThenExileRandomPlay()),
    (re.compile(r"exile (?:that card|one of them) from your graveyard\.(?: if you do, you may (?:play|cast) (?:that card|it) this turn\.)?", re.I),
     lambda m: ExileDiscarded(play="you may" in m[0].lower())),
    (re.compile(r"you may have (?:this creature|CARDNAME) become a copy of an artifact or creature card from among those cards "
                r"until end of turn\.", re.I), lambda m: MayCopyLeftCard()),
    (re.compile(r"create Primo, the Indivisible, a legendary 0/0 green and blue Fractal creature token, then put that many "
                r"\+1/\+1 counters on it\.", re.I),
     lambda m: [DefineX(Amount("you_control", "land")),  # "that many": the lands you control
                CreateTokens(1, Card(name="Primo, the Indivisible", type_line="Legendary Token Creature — Fractal",
                                     colors=("G", "U"), power="0", toughness="0"), counters=("X", "+1/+1"))]),
    (re.compile(rf"(?:you )?put {_N} \+1/\+1 counters? on a creature you control\.", re.I),
     lambda m: PutCountersOnChosenCreature(_count(m[1]), "+1/+1")),
    (re.compile(rf"look at the top {_N_FIXED} cards of your library\. you may put an Aura or Equipment card from among them onto the "
                r"battlefield\. If an Equipment is put onto the battlefield this way, you may attach it to a creature you control\. "
                r"Put the rest of those cards on the bottom of your library in a random order\.", re.I),
     lambda m: LookPutAttachment(_number(m[1]))),
    (re.compile(rf"exile the top {_N_FIXED} cards of your library\. You may cast an Aura spell from among them without paying its mana "
                r"cost\. Then put the rest on the bottom of your library in a random order\.", re.I),
     lambda m: ExileTopCastAura(_number(m[1]))),
    (re.compile(rf"look at the top {_N_FIXED} cards of your library\. (?:You may put|Put) up to {_N_FIXED} (creature|permanent|noncreature, "
                r"nonland permanent) cards with mana value (\d+) or less from among them onto the battlefield\. Put the rest on the bottom "
                r"of your library in (?:any|a random) order\.", re.I),
     lambda m: LookPutUpTo(_number(m[1]), _number(m[2]), m[3].lower(), int(m[4]))),  # Collected Company
    (re.compile(rf"look at the top {_N_FIXED} cards of your library\. Put any number of nonland permanent cards with total mana value "
                r"(\d+) or less from among them onto the battlefield\. Put the rest on the bottom of your library in a random order\.",
                re.I), lambda m: LookPutPermanents(_number(m[1]), int(m[2]))),
    (re.compile(rf"put {_N} ([+\-\u2212]1/[+\-\u2212]1) counters? on each permanent you control that's a creature or Vehicle\.", re.I),
     lambda m: PutCountersOnEach(_count(m[1]), _counter_name(m[2]), or_vehicle=True)),
    (re.compile(rf"each player exiles cards from the top of their library until they exile a nonland card\. An opponent chooses a "
                rf"nonland card exiled this way\. You may cast up to {_N_FIXED} spells from among the other cards exiled this way without "
                r"paying their mana costs\.", re.I), lambda m: ExileUntilNonlandCast(_number(m[1]))),
    (re.compile(r"each player exiles cards from the top of their library until they exile a nonland card\. You may cast any number "
                r"of spells from among the nonland cards exiled this way without paying their mana costs\.", re.I),
     lambda m: ExileUntilNonlandCast(None, set_aside=False)),  # Etali, Primal Conqueror
    (re.compile(r"search your library for a card, exile it face down, then shuffle\. If this spell was kicked, you may cast the exiled "
                r"card without paying its mana cost if that spell's mana value is (\d+) or less\. Put the exiled card into your hand if "
                r"it wasn't cast this way\.", re.I), lambda m: SearchExileCastIfKicked(int(m[1]))),  # Beseech the Mirror (bargained)
    (re.compile(r"reveal the top X cards of your library\. Put all land cards from among them onto the battlefield tapped and the rest "
                r"on the bottom of your library in a random order\.", re.I), lambda m: RevealLands("X")),
    (re.compile(r"reveal cards from the top of your library until you reveal X land cards\. Put those land cards onto the "
                r"battlefield tapped and the rest on the bottom of your library in a random order\.", re.I),
     lambda m: RevealLands("X", until_lands=True)),
    (re.compile(r"if (there are .+), untap those lands\.", re.I), lambda m: _UntapThoseLands(c) if (c := _condition(m[1])) else None),
    (re.compile(r"reveal cards from the top of your library until you reveal an Aura card\. You may put that card onto the "
                r"battlefield\. If you don't, put it into your hand\. Put the rest on the bottom of your library in a random order\.",
                re.I), lambda m: RevealUntilAura()),
    (re.compile(r"tap up to one target creature and goad it\.", re.I), lambda m: TapAndGoad()),
    (re.compile(r"attach any number of target Equipment you control to target creature you control\. When one or more Equipment become "
                r"attached to that creature this way, that creature deals damage equal to its power to up to one target creature\.", re.I),
     lambda m: [ChooseEquipmentToAttach(), AttachChosenEquipment()]),  # Thorin, Mountain-king
    (re.compile(r"if it's an artifact creature, put a \+1/\+1 counter on it\.", re.I), lambda m: _ArtifactCreatureGetsCounter()),  # Tezzeret
    (re.compile(r"[Ii]f it's an? ([A-Z][a-z]+), put a \+1/\+1 counter on it\."), lambda m: _SubtypeGetsCounter(m[1])),  # Essence Flux
    (re.compile(r"if it's not a creature, it becomes an? (\d+)/(\d+) ([A-Z][a-z]+) artifact creature\.", re.I),
     lambda m: _BecomesIfNotCreature(int(m[1]), int(m[2]), m[3])),  # Tezzeret, Cruel Captain's emblem
    (re.compile(r"until your next turn, up to one target noncreature artifact becomes an artifact creature with power and toughness each "
                r"equal to its mana value\.", re.I), lambda m: AnimateByManaValue()),  # Karn, the Great Creator
    (re.compile(r"you may reveal an artifact card you own from outside the game or choose a face-up artifact card you own in exile\. "
                r"put that card into your hand\.", re.I), lambda m: WishArtifact()),  # Karn, the Great Creator
    (re.compile(r"attach (?:this Aura|CARDNAME) to it\.", re.I), lambda m: AttachThisToSubject()),
    (re.compile(r"if that enchantment is an Aura, you may attach it to the token\.", re.I), lambda m: _AttachItToToken()),
    (re.compile(rf"put {_N} ([+\-\u2212]1/[+\-\u2212]1) counters? on it and attach (?:this Equipment|CARDNAME) to it\.", re.I),
     lambda m: _PutCountersAndAttach(_count(m[1]), _counter_name(m[2]))),
    (re.compile(r"when you do, return up to one target Aura or Equipment card from your graveyard to the battlefield attached to "
                r"that token\.", re.I), lambda m: _RecallAttachment()),
    (re.compile(r"the token created this way gains haste\.", re.I), lambda m: _PopulatedTokenRider(haste=True)),
    (re.compile(r"sacrifice (?:it|that token) at the beginning of the next end step\.", re.I), lambda m: _PopulatedTokenRider(sacrifice=True)),
    (re.compile(r'(?:it has|they have) "(.+)"', re.I), lambda m: _ItHas(m[1]) if _is_known_ability(m[1]) else None),
    (re.compile(r"when you (?:next cast an|cast your next) instant or sorcery spell this turn, copy that spell\. You may choose new targets "
                r"for the copy\.", re.I), lambda m: CopyNextSpell()),
    (re.compile(r"when you next cast an instant or sorcery spell this turn, copy it for each time you've cast your commander from "
                r"the command zone this game\. You may choose new targets for the copies\.", re.I),
     lambda m: CopyNextSpell(per_commander_cast=True)),
    (re.compile(rf"(?:then )?put an? {_CARD_TYPE} from among them onto the battlefield\.", re.I),
     lambda m: _PutFromAmongThem(_card_kind(m[1]))),
    (re.compile(r"(?:then )?put an (instant, sorcery, or Faerie) card from among the milled cards into your hand\.", re.I),
     lambda m: _PutFromAmongThem("instant or sorcery or Faerie", "hand")),  # Free the Fae
    (re.compile(rf"(?:those creatures|they(?! gain haste until end of turn\.)) gain {_KEYWORDS} until end of turn\.", re.I), lambda m: _TheyGain(_keyword_list(m[1]))),
    (re.compile(rf"those creatures gain {_KEYWORDS} until your next turn\.", re.I), lambda m: _TheyGain(_keyword_list(m[1]), until_next_turn=True)),  # Elspeth, Storm Slayer
    (re.compile(rf"it gains {_KEYWORDS} until end of turn\.", re.I), lambda m: _ItGains(_keyword_list(m[1]))),
    (re.compile(r"untap (?:those creatures|them)\.", re.I), lambda m: _UntapThoseCreatures()),  # Valley Floodcaller: "Untap them."
    (re.compile(rf"put that many {_COUNTER} on (?:it|{_SELF})\.", re.I),  # Hungering Hydra, Necropolis Regent: the number the event carried
     lambda m: PutCountersOnSource("X", _counter_name(m[1]))),
    (re.compile(rf"that creature also gains {_KEYWORDS} until end of turn\.", re.I), lambda m: _ThatAlsoGains(_keyword_list(m[1]))),
    (re.compile(rf"if X is (two|three|four|five) or more, that creature gains {_KEYWORDS} until end of turn\.", re.I),  # Obsessive Pursuit
     lambda m: _GainsIfXAtLeast(_keyword_list(m[2]), _number(m[1]))),
    (re.compile(rf"if (.+?), that creature gains {_KEYWORDS} until end of turn\.", re.I),  # Violent Urge
     lambda m: _ThatGainsIf(_keyword_list(m[2]), c) if (c := _condition(m[1])) else None),
    (re.compile(rf"(?:[A-Z][a-z]+ \u2014 )?that creature also gains {_KEYWORDS} until end of turn if (.+)\.", re.I),  # Temur Battle Rage
     lambda m: _ThatGainsIf(_keyword_list(m[1]), c) if (c := _condition(m[2])) else None),
    (re.compile(r"(?:[A-Z][a-z]+ \u2014 )?if (.+?), counter that spell instead\.", re.I),  # Stubborn Denial (Ferocious)
     lambda m: _CounterInsteadIf(c) if (c := _condition(m[1])) else None),
    (re.compile(rf"(?:[A-Z][a-z]+ \u2014 )?that creature gets {_PT} until end of turn instead if (.+)\.", re.I),  # Tragic Slip (Morbid)
     lambda m: _InsteadPump(Modifier(_signed(m[1]), _signed(m[2])), c) if (c := _condition(m[3])) else None),
    (re.compile(rf"(?:Landfall \u2014 )?if (.+?), (?:those creatures|that creature) get(?:s)? {_PT} until end of turn instead\.", re.I),  # Guul Draz Overseer
     lambda m: _InsteadPump(Modifier(_signed(m[2]), _signed(m[3])), c) if (c := _condition(m[1])) else None),
    (re.compile(r"if (.+?), (?:CARDNAME|this creature) deals (\d+) damage instead\.", re.I),  # Akoum Hellkite
     lambda m: _InsteadDamage(int(m[2]), c) if (c := _condition(m[1])) else None),
    (re.compile(rf"if (.+?), put {_N_FIXED} \+1/\+1 counters on (?:CARDNAME|this creature) instead\.", re.I),  # Oran-Rief Hydra
     lambda m: _InsteadCountersOnSource(_number(m[2]), "+1/+1", c) if (c := _condition(m[1])) else None),
    (re.compile(r"you may cast spells this turn as though they had flash\.", re.I), lambda m: GrantFlash()),
    (re.compile(r"until your next turn, you may cast sorcery spells as though they had flash\.", re.I), lambda m: GrantSorceryFlash()),
    (re.compile(rf"(?:Landfall \u2014 )?if (.+), draw {_N_FIXED} cards instead\.", re.I),  # (Mysteries of the Deep)
     lambda m: _InsteadDraw(c, _number(m[2])) if (c := _condition(m[1])) else None),
    (re.compile(rf"(?:Landfall \u2014 )?if (.+?), that player gains (\d+) life instead\.", re.I),  # Rest for the Weary
     lambda m: _InsteadTargetLife(int(m[2]), c) if (c := _condition(m[1])) else None),
    (re.compile(r"(?:Threshold \u2014 )?add ((?:\{[WUBRGC]\})+) instead if (there are seven or more cards in your graveyard)\.", re.I),
     lambda m: _InsteadMana(c, tuple(frozenset(s) for s in re.findall(r"[WUBRGC]", m[1].upper()))) if (c := _condition(m[2])) else None),
    (re.compile(r"add ((?:\{[WUBRGC]\})+), then add (\{[WUBRGC]\}) for each card named CARDNAME in each graveyard\.", re.I),
     lambda m: AddMana(tuple(frozenset(s) for s in re.findall(r"[WUBRGC]", m[1].upper())), per_named=frozenset(re.findall(r"[WUBRGC]", m[2].upper())))),
    (re.compile(r"look at target (player|opponent)'s hand\.", re.I), lambda m: LookAtHand(m[1].lower())),
    (re.compile(r"look at the top card of target (player|opponent)'s library\.", re.I), lambda m: LookAtTopOfLibrary(m[1].lower())),
    (re.compile(r"put your commander into your hand from the command zone\.", re.I), lambda m: CommanderToHand()),
    (re.compile(r"put (?:CARDNAME|this card) onto the battlefield from the command zone\.", re.I), lambda m: PutThisFromCommandZone()),
    (re.compile(r"exile (?:it|that token) at the beginning of the next end step\.", re.I), lambda m: _ExileTokenAtEnd()),
    (re.compile(r"each opponent attacking that player does the same\.", re.I), lambda m: _EachAttackerDoesTheSame()),  # Curse of Opulence
    # The riders of a return to the battlefield (issue #932), folded into the ReturnFromGraveyard before them.
    (re.compile(r"that creature gains haste\.", re.I), lambda m: _ReanimateRider("haste", True)),  # Apprentice Necromancer
    (re.compile(r"(?:at the beginning of the next end step, sacrifice (?:it|that creature)|sacrifice that creature at the beginning "
                r"of the next end step)\.", re.I), lambda m: _ReanimateRider("at_end", "sacrifice")),  # Apprentice Necromancer
    (re.compile(r"if it would leave the battlefield, exile it instead of putting it anywhere else\.", re.I),
     lambda m: _ReanimateRider("exile_if_leaves", True)),  # Whip of Erebos
    (re.compile(r"that creature is a black Zombie in addition to its other colors and types\.", re.I),
     lambda m: _ReanimateRider("zombie", True)),  # Liliana, Death's Majesty
    (re.compile(rf"if (.+), create {_N} (?:of those|Food) tokens instead\.", re.I),
     lambda m: _InsteadTokens(c, _count(m[2])) if (c := _condition(m[1])) else None),
    (re.compile(r"then if (.+), sacrifice this saga\. if you do, create (an? .+ token[^.]*)\.", re.I),  # The Misty Mountains Cold
     lambda m: SacrificeSelfThenCreate(c, t[1]) if (c := _condition(m[1])) and (t := _token(m[2])) and t[0] == 1 else None),
    (re.compile(r"then if (.+), untap that land\.", re.I), lambda m: _UntapThatLand(c) if (c := _condition(m[1])) else None),
    (re.compile(r"you may behold an? ((?-i:[A-Z][a-z]+))\. If you do, untap that land\.", re.I),  # Elven Passage: beholding costs nothing
     lambda m: _UntapThatLand(Condition("behold", what=m[1]))),
    (re.compile(r"(?:you may )?behold an? ((?-i:[A-Z][a-z]+))\. If you do, (create an? (?:Treasure|Clue|Food|Blood|Map) token\.)", re.I),
     lambda m: Conditional(Condition("behold", what=m[1]), e) if (e := _template(m[2])) is not None else None),  # Sarkhan, Dragon Ascendant
    (re.compile(r"(?:then )?(discard (?:a card|two cards)) unless (.+)\.", re.I),  # Shoreline Looter: "Then discard a card unless there are ..."
     lambda m: IfElse(c, (), tuple(e)) if (c := _condition(m[2])) is not None and (e := _parse([m[1].capitalize() + "."])) else None),
    (re.compile(r"then if (.+?), ((?!untap that land).+)\.", re.I), _then_if),
    (re.compile(r"when you do, if (.+?), (.+)\.", re.I), _when_you_do_if),  # Earthbender Ascension
    (re.compile(r"if (this spell was foretold), (.+)\.", re.I), _then_if),
    (re.compile(r"if (this spell was cast from your hand), (.+)\.", re.I), _then_if),  # Apex of Power
    (re.compile(r"if (this spell was cast using teamwork), (.+)\.", re.I), _then_if),  # Crossover Collaboration
    (re.compile(r"if (the discarded card wasn't a land card), (.+)\.", re.I), _then_if),  # Grab the Prize
    (re.compile(r"if (X is \d+ or more), (?!double the number)(.+)\.", re.I), _then_if),
    (re.compile(rf"if X is {_N} or more, double the number of ([+\-\u2212]1/[+\-\u2212]1) counters on any number of other target "
                r"creatures\.", re.I), lambda m: DoubleCountersOnTargets(_counter_name(m[2]), "creature", int(m[1]))),
    (re.compile(r"destroy up to one target (artifact or enchantment) with mana value X or less\.", re.I),
     lambda m: Destroy(f"{m[1].lower()} with mana value x or less", optional_target=True)),
    (re.compile(rf"exile {_N_FIXED} cards from your graveyard\.", re.I), lambda m: ExileOwnGraveyard(_number(m[1]))),
    (re.compile(r"if you do, discard a card unless this creature entered this turn\.", re.I), lambda m: DiscardUnlessSourceEntered()),
    (re.compile(r"flip a coin\.", re.I), lambda m: FlipCoin()),
    (re.compile(r"flip a coin until you lose a flip\.", re.I), lambda m: FlipUntilLose()),
    (re.compile(r"choose target creature you control, then roll a d20\. 1\u201414 \| Create a tapped and attacking token that's a copy of "
                r"(?:that creature|it), except it's not legendary and it has \"At end of combat, exile this token\.\" 15\u201420 \| Create one "
                r"of those tokens\. You may roll again\.", re.I), lambda m: DelinaRoll()),  # Delina, Wild Mage
    (re.compile(r"roll a d20\. (\d+(?:\u2014\d+)? \| .+)", re.I), lambda m: _roll_table(20, m[1])),  # CR 706.2: Hoarding Ogre
    (re.compile(r"exile this (?:enchantment|creature|artifact)\. If you do, return it to the battlefield under its owner's control\.", re.I),
     lambda m: FlickerSelf(False)),  # Estrid's Invocation's copy: "At the beginning of your upkeep, you may exile this enchantment. ..."
    (re.compile(rf"{_SELF} becomes? a copy of (?:it|that creature) until end of turn, except (.+)\.", re.I),  # Sarkhan, Soul Aflame
     lambda m: BecomeCopyOfSubject(c) if (c := _copy_changes(m[1])) else None),
    (re.compile(rf"{_SELF} becomes a copy of target creature card in your graveyard with mana value X, except (.+)\.", re.I),  # Likeness Looter
     lambda m: BecomeCopyOfTarget("graveyard:creature with mana value x:yours", c) if (c := _copy_changes(m[1])) else None),
    (re.compile(rf"{_SELF} becomes a copy of target (artifact, creature, enchantment, or land|nontoken artifact you control with mana value X|"
                r"permanent card in your graveyard)( until end of turn)?\.", re.I),  # Mirage Mirror, The Mycosynth Gardens, Shifting Woodland
     lambda m: BecomeCopyOfTarget("graveyard:permanent:yours" if "graveyard" in m[1] else m[1].replace(" X", " x"),
                                  CopyChanges(), until_end_of_turn=bool(m[2]))),
    (re.compile(rf"{_SELF} becomes? a copy of (another |up to one other )?target ((?-i:[A-Z][a-z]+)|land|creature)( you control)?, except (.+)\.",
                re.I), lambda m: BecomeCopyOfTarget(m[2].lower() + (m[3] or ""), c, another=bool(m[1]), optional_target="up to" in (m[1] or ""))
     if (c := _copy_changes(m[4])) else None),  # Thespian's Stage, Sunfrill Imitator, Irma
    (re.compile(r"destroy target creature\. If that creature dies this way, its controller creates two tokens that are copies of that "
                r"creature, except their power is half that creature's power and their toughness is half that creature's toughness\. Round "
                r"up each time\.", re.I), lambda m: SawInHalf()),
    (re.compile(r"create a token that's a copy of another target attacking creature and that's tapped and attacking\. Exile the token at "
                r"end of combat\.", re.I), lambda m: CopyAnotherAttacker()),  # Flamerush Rider
    (re.compile(r"create a tapped token that's a copy of that card(?:, except (.+))?\.", re.I),  # Hashaton: the card discarded
     lambda m: CopyDiscardedCard(c) if (c := _copy_changes(m[1]) if m[1] else CopyChanges()) else None),
    (re.compile(r"roll a d20\.", re.I), lambda m: RollDie(20)),  # CR 706: the Ancient dragons
    (re.compile(r"you have no maximum hand size for the rest of the game\.", re.I), lambda m: NoMaxHandForTheGame()),  # Ancient Silver Dragon
    (re.compile(r"if you (win|lose) the flip, (.+)\.", re.I), _if_flip),  # Mana Crypt
    (re.compile(r"if you do, (.+)\.", re.I), _if_you_do),
    (re.compile(r'if an? (creature) card is exiled this way, (create .+?)(\."?)', re.I), _if_exiled),
    (re.compile(rf"if it was an? (creature) card, put a \+1/\+1 counter on {_SELF} and you gain (\d+) life\.", re.I),  # Scavenging Ooze
     lambda m: _IfExiledThen(m[1], (PutCountersOnSource(1, "+1/+1"), GainLife(int(m[2]))))),
    (re.compile(r'if you exiled an? (land|nonland) card this way, (create .+?)(\."?)', re.I), _if_exiled),  # Bonehoard Dracosaur
    (re.compile(rf"return (?:CARDNAME|this card) from your graveyard to the battlefield( tapped)?\.", re.I),
     lambda m: ReturnThisFromGraveyard(bool(m[1]))),
    (re.compile(rf"return (?:CARDNAME|this card) from your graveyard to your hand\.", re.I),
     lambda m: ReturnThisFromGraveyard(to="hand")),
    (re.compile(rf"exile (another )?target {_PERMANENT_KIND}\.", re.I), lambda m: Exile(m[2].lower(), bool(m[1]))),
    (re.compile(rf"exile {_UP_TO} target {_PLURAL_KIND}\.", re.I), lambda m: _up_to(Exile, m)),
    (re.compile(rf"destroy X target {_PLURAL_KIND}\.", re.I), lambda m: DestroyX(_PLURAL_KINDS[m[1].lower()] + _suffix(m[2]))),
    (re.compile(rf"exile X target {_PLURAL_KIND}\.", re.I), lambda m: ExileX(_PLURAL_KINDS[m[1].lower()] + _suffix(m[2]))),
    (re.compile(r"destroy up to X target artifacts and/or enchantments\.", re.I),
     lambda m: DestroyUpToX("artifact or enchantment")),
    (re.compile(r"choose any number of target creatures you control\.", re.I), lambda m: _ChooseAnyNumber("creature you control")),
    (re.compile(r"exile any number of target spells\.", re.I), lambda m: ExileSpells()),  # Mindbreak Trap
    (re.compile(rf"target player scries {_N}, then draws a card\.", re.I), lambda m: TargetScriesThenDraws(_count(m[1]))),  # Kozilek's Command
    (re.compile(r"exile target creature with mana value X or less\.", re.I), lambda m: Exile("creature|mv<=x")),
    (re.compile(r"exile up to X target cards from graveyards\.", re.I), lambda m: ExileUpToXFromGraveyards()),
    (re.compile(r"exile up to (two|three|four) target cards from graveyards\.", re.I),
     lambda m: ExileUpToNFromGraveyards(_number(m[1]))),  # Pit of Offerings
    (re.compile(rf"(?:it|{_SELF}) deals damage to each player equal to the number of nonbasic lands that player controls\.", re.I),
     lambda m: DamageEachPlayerPerNonbasic()),  # Sunspine Lynx
    (re.compile(r"return any number of target (nonland, nontoken permanent)s you control to their owners' hands\.", re.I),
     lambda m: ReturnAnyNumber(f"{m[1]} you control")),  # Paradoxical Outcome
    (re.compile(r"draw a card for each card returned to your hand this way\.", re.I), lambda m: _DrawPerReturned()),
    (re.compile(r"if you controlled that permanent, draw a card\.", re.I), lambda m: _DrawIfYouControlledIt()),  # Boomerang Basics
    (re.compile(rf"draw a card for each ([a-z]+) you control, then put {_SELF} into its owner's library third from the top\.", re.I),
     lambda m: [DefineX(Amount("you_control", m[1].lower())), Draw("X"), PutSourceThirdFromTop()]),  # Braided Quipu
    (re.compile(r"this Vehicle becomes an artifact creature until end of turn\.", re.I), lambda m: VehicleBecomesCreature()),  # Bladewheel Chariot
    (re.compile(r"its activated abilities can't be activated for as long as it remains tapped\.", re.I),
     lambda m: _LockedWhileTapped()),  # Braided Net
    (re.compile(rf"(?:it|that creature) loses all abilities for as long as {_SELF} remains on the battlefield\.", re.I),
     lambda m: _LosesAbilitiesWhileSource()),  # The Wondrous Wasp
    (re.compile(rf"if a permanent was returned this way, put an? {_COUNTER} on {_SELF}\.", re.I),
     lambda m: _CounterIfReturned(_counter_name(m[1]))),  # Nurturing Pixie
    (re.compile(r"(?:you may )?cast an? ((?:artifact|creature|enchantment|instant|sorcery)(?:,? (?:or )?(?:artifact|creature|enchantment|instant|"
                r"sorcery))*) spell from your graveyard\.", re.I),  # Bilbo, Thief in the Night
     lambda m: MayCastFromGraveyard(tuple(k.capitalize() for k in re.split(r",? (?:or )?", m[1].lower())))),
    (re.compile(r"if (?:an instant or sorcery spell cast this way|that spell) would be put into (?:your|a|their) graveyard, exile it instead\.", re.I),
     lambda m: _ExileCastThisWay()),
    (re.compile(r"(?:then )?you may cast an instant or sorcery spell with mana value (\d+) or less from your graveyard without paying its "
                r"mana cost\.", re.I), lambda m: MayCastFromGraveyard(("Instant", "Sorcery"), free=True, most=int(m[1]))),  # Sword of Once and Future
    (re.compile(r"for each of them, create a token that's a copy of that creature, except it has haste\.", re.I),
     lambda m: _CopyEachWithHaste()),
    (re.compile(r"for each of them, create a tapped token that's a copy of it\.", re.I), lambda m: CopyEachEnteredToken()),  # Kambal
    (re.compile(r"exile those tokens at the beginning of the next end step\.", re.I), lambda m: _ExileThoseTokens()),
    (re.compile(rf"exile up to one target {_PERMANENT_KIND}\.", re.I), lambda m: Exile(m[1].lower(), optional_target=True)),
    (re.compile(rf"exile up to one other target {_PERMANENT_KIND}\.", re.I),  # Solitude
     lambda m: Exile(m[1].lower(), another=True, optional_target=True)),
    (re.compile(r"exile target ((?:noncreature|creature|instant or sorcery|artifact|enchantment) )?spell\.", re.I),
     lambda m: Counter(f"{m[1].lower()}spell" if m[1] else "spell", exile=True)),
    (re.compile(r"if that spell is countered this way, exile it instead of putting it into its owner's graveyard\.", re.I),
     lambda m: ExileInstead()),
    (re.compile(r"at the beginning of your next main phase, add an amount of \{C\} equal to that spell's mana value\.", re.I),
     lambda m: _DelayedMana()),
    (re.compile(rf"exile (another |up to one other |up to one )?target {_PERMANENT_KIND}, then return (?:it|that card) to the battlefield under "
                r"(your|its owner's) control( with a \+1/\+1 counter on it)?\.", re.I),
     lambda m: Flicker(m[2].lower(), under_owner=m[3].lower() != "your", another=(m[1] or "").lower() in ("another ", "up to one other "),
                       counters=1 if m[4] else 0, optional_target=(m[1] or "").lower().startswith("up to one"))),  # Daydream, The Mind Stone, Displacer Kitten
    (re.compile(rf"exile (?:{_UP_TO}|(two)) target {_PLURAL_KIND}, then return those cards to the battlefield under (your|their owner's) "
                r"control\.", re.I),  # Displace; Ghostly Flicker
     lambda m: [Flicker(_PLURAL_KINDS[m[3].lower()] + _suffix(m[4]), under_owner=m[5].lower() != "your", optional_target=bool(m[1]),
                        distinct=n > 0) for n in range(_number(m[1] or m[2]))]),
    (re.compile(r"return (?:it|that card) to the battlefield under (your|its owner's) control at the beginning of the "
                r"next end step\.", re.I), lambda m: ReturnLater("battlefield", m[1].lower() != "your")),
    (re.compile(r"return (?:it|that card) to its owner's hand at the beginning of the next end step\.", re.I),
     lambda m: ReturnLater("hand", True)),
    (re.compile(rf"exile the top (?:card|{_N} cards) of your library\.", re.I), lambda m: ExileTop(_count(m[1] or "one"))),
    (re.compile(r"you may play (?:it|that card|those cards|them) this turn\.", re.I), lambda m: PlayExiled("this turn")),
    (re.compile(r"you may play (?:it|that card) until you exile another card with this (?:artifact|creature|enchantment)\.", re.I),
     lambda m: PlayExiled("until another")),  # Unstable Amulet
    (re.compile(r"exile the top X cards of target opponent's library, where X is (.+?)\. Until end of turn, you may cast spells from among "
                r"those cards, and mana of any type can be spent to cast those spells\.", re.I),
     lambda m: [DefineX(a), ExileTopOfTargetMayCast("X")] if (a := _amount(m[1])) else None),  # Laughing Jasper Flint
    (re.compile(r"until (?:the )?end of turn, you may play (?:it|that card|those cards|them)\.", re.I),
     lambda m: PlayExiled("this turn")),
    (re.compile(r"until (?:the )?end of turn, you may cast spells from among them\.", re.I),  # Apex of Power: no land
     lambda m: PlayExiled("this turn", spells_only=True)),
    (re.compile(r"until (?:the )?end of your next turn, you may play (?:it|that card|those cards|them)\.", re.I),
     lambda m: PlayExiled("next turn")),
    (re.compile(r"you may play (?:it|that card|those cards|them|cards exiled this way) until (?:the )?end of your next turn\.", re.I),  # Escape to the Wilds
     lambda m: PlayExiled("next turn")),  # Clockwork Percussionist
    (re.compile(r"you may play (?:it|that card|those cards|them) until your next end step\.", re.I),
     lambda m: PlayExiled("next end step")),  # Opera Love Song
    (re.compile(r"until your next end step, you may play (?:it|that card|those cards|them)\.", re.I),
     lambda m: PlayExiled("next end step")),
    (re.compile(r"choose one of them\.", re.I), lambda m: _ChooseOneOfThem()),  # Heroes' Hangout
    (re.compile(r"the exiled card's owner creates an X/X (\w+) (\w+) creature token, where X is the mana value of the exiled card\.", re.I),
     lambda m: ExiledOwnerGetsToken(Card(name=m[2], type_line=f"Token Creature — {m[2]}", power="0", toughness="0",
                                         colors=(_COLOR_WORDS[m[1].lower()],)))),
    (re.compile(rf"exile (another )?target {_PERMANENT_KIND} until {_SELF} leaves the battlefield\.", re.I),
     lambda m: ExileUntilLeaves(m[2].lower(), bool(m[1]))),
    (re.compile(rf"target (player|opponent) draws {_N} cards?\.", re.I), lambda m: TargetDraw(_count(m[2]), m[1].lower())),
    (re.compile(rf"target (player|opponent) draws {_N} cards? and loses {_N} life\.", re.I),
     lambda m: TargetDrawLose(_count(m[2]), _count(m[3]), m[1].lower())),
    (re.compile(r"you and target opponent each reveal the top card of your library\. You each lose life equal to the mana value "
                r"of the card revealed by the other player\. You each put the card you revealed into your hand\.", re.I),
     lambda m: RevealTopTradeLife()),
    (re.compile(rf"you and target opponent each draw {_N} cards?\.", re.I), lambda m: YouAndTargetDraw(_count(m[1]))),
    (re.compile(rf"each player loses {_N} life\.", re.I), lambda m: EachPlayerLosesLife(_count(m[1]))),
    (re.compile(rf"each player gains {_N_FIXED} life\.", re.I), lambda m: EachPlayerGainsLife(_number(m[1]))),  # Explore the Vastlands
    (re.compile(rf"each player looks at the top {_N_FIXED} cards of their library and may reveal a land card and/or an instant or sorcery "
                r"card from among them\. Each player puts the cards they revealed this way into their hand and the rest on the bottom of "
                r"their library in a random order\.", re.I), lambda m: EachLooksTakesLandAndSpell(_number(m[1]))),  # Explore the Vastlands
    (re.compile(rf"{_SELF} deals {_N_FIXED} damage to each other opponent\.", re.I), lambda m: DamageEachOtherOpponent(_number(m[1]))),  # Parapet Thrasher
    (re.compile(r"you may discard a card\.", re.I), lambda m: _MayDiscard()),
    (re.compile(r"you may discard a card\. (If|When) you do, (?!draw )(.+)", re.I), _may_discard_then),  # Party Thrasher; Inti
    (re.compile(rf"two target players each draw {_N} cards?\.", re.I),  # Gleaming Splendor: two different players (CR 115.3)
     lambda m: [TargetDraw(_count(m[1]), distinct=True), TargetDraw(_count(m[1]), distinct=True)]),
    (re.compile(r"sacrifice an artifact\. If you do, search your library for an artifact card\. If that card's mana value is less than or "
                r"equal to the sacrificed artifact's mana value, put it onto the battlefield\. If it's greater, you may pay \{X\}, where X is the "
                r"difference\. If you do, put it onto the battlefield\. If you don't, put it into its owner's graveyard\. Then shuffle\.", re.I),
     lambda m: TransmuteArtifact()),  # Transmute Artifact
    (re.compile(r"artifacts you control become artifact creatures with base power and toughness (\d+)/(\d+) until end of turn\.", re.I),
     lambda m: AnimateArtifacts(int(m[1]), int(m[2]))),  # Tezzeret the Seeker
    (re.compile(r"each noncreature artifact you control becomes an? (\d+)/(\d+) artifact creature until end of turn\.", re.I),
     lambda m: AnimateArtifacts(int(m[1]), int(m[2]), noncreature=True)),  # Cyberdrive Awakener
    (re.compile(r"search your library and/or graveyard for a creature card with mana value X or less and put it onto the battlefield\. If "
                r"you search your library this way, shuffle\.", re.I), lambda m: SearchLibraryOrGraveyard("creature|mv<=x")),  # Finale of Devastation
    (re.compile(rf"if X is (\d+) or more, creatures you control get \+X/\+X and gain {_KEYWORDS} until end of turn\.", re.I),
     lambda m: Conditional(Condition("x_at_least", int(m[1])), PumpEachX(1, 1, keywords=_keyword_list(m[2])))),  # Finale of Devastation
    (re.compile(r"draw a card if an opponent has cast an? ((?:white|blue|black|red|green)(?: or (?:white|blue|black|red|green))?) spell this "
                r"turn\.", re.I), lambda m: Conditional(Condition("opponent_cast_this_turn", what=m[1].lower() + " spell"), Draw(1))),  # Veil of Summer
    (re.compile(r"spells you control can't be countered this turn\.", re.I), lambda m: UncounterableThisTurn()),  # Veil of Summer
    (re.compile(r"you and permanents you control gain hexproof until end of turn\.", re.I),  # Lazotep Plating, Dawn's Truce
     lambda m: [HexproofThisTurn(), PumpEach(Modifier(keywords=frozenset({"hexproof"})), permanents=True)]),
    (re.compile(r"you and permanents you control gain hexproof from (white|blue|black|red|green) and from (white|blue|black|red|green) until "
                r"end of turn\.", re.I), lambda m: HexproofFromThisTurn(frozenset({_COLOR_LETTER[m[1].lower()], _COLOR_LETTER[m[2].lower()]}))),
    (re.compile(r"(up to one )?target player puts all the cards from their graveyard on the bottom of their library in a random order\.", re.I),
     lambda m: TargetGraveyardToBottom(optional_target=bool(m[1]))),  # Endurance
    (re.compile(r"at the beginning of your next upkeep, pay ((?:\{[^}]+\})+)\. If you don't, you lose the game\.", re.I),
     lambda m: PayAtUpkeepOrLose(m[1])),  # the Pacts
    (re.compile(r"you may sacrifice an (artifact, creature, enchantment, land, or planeswalker)\. If you do, each opponent may sacrifice a "
                r"permanent of their choice that shares a card type with it\. For each opponent who doesn't, that player loses (\d+) life and "
                r"you draw a card\.", re.I), lambda m: SacrificeOrPay(m[1].lower(), int(m[2]))),  # Braids, Arisen Nightmare
    (re.compile(rf"you may sacrifice (an?|another) {_SACRIFICE_KIND}(?: you control)?\. When you do, (.+)", re.I),  # Ziatora, the Incinerator
     lambda m: MaySacrificeThen(m[2].lower(), inner, m[1].lower() == "another", m[0])
     if (inner := tuple(_parse(_split_sentences(m[3][:1].upper() + m[3][1:])) or ())) else None),
    (re.compile(rf"you may sacrifice (an?|another) {_SACRIFICE_KIND}(?: you control)?\.", re.I),  # Ruthless Technomancer: "you control"
     lambda m: _MaySacrifice(m[2].lower(), m[1].lower() == "another")),
    (re.compile(rf"you may remove an? {_COUNTER} from (?:it|{_SELF})\.", re.I), lambda m: _MayRemoveCounter(_counter_name(m[1]))),
    (re.compile(rf"if you do, draw {_N_FIXED} cards?(?:, then mill {_N_FIXED} cards?)?\.", re.I),
     lambda m: _IfYouDoDraw(_number(m[1]), _number(m[2]) if m[2] else 0)),
    (re.compile(r"you gain life equal to the life lost this way\.", re.I), lambda m: _GainLifeLost()),
    (re.compile(r"each player may discard their hand and draw (seven) cards\.", re.I),
     lambda m: EachMayWheel(_number(m[1]))),
    (re.compile(r"(?:you may )?tap or untap target (creature|permanent)\.", re.I), lambda m: TapOrUntap(m[1].lower())),
    (re.compile(r"tap up to one target creature\.", re.I), lambda m: Tap("creature", optional_target=True)),  # Vibrant Outburst
    (re.compile(r"the next spell you cast this turn can't be countered\.", re.I), lambda m: NextSpellUncounterable()),  # Mistrise Village
    (re.compile(r"exile all attacking creatures target player controls\. That player may search their library for that many basic land "
                r"cards, put those cards onto the battlefield tapped, then shuffle\.", re.I), lambda m: ExileAttackers()),  # Settle the Wreckage  # Derevi: permanent
    (re.compile(rf"target (player|opponent) gains {_N} life\.", re.I), lambda m: TargetGainLife(_count(m[2]), m[1].lower())),
    (re.compile(rf"target (player|opponent) loses {_N} life\.", re.I), lambda m: TargetLoseLife(_count(m[2]), m[1].lower())),
    # Sanguine Bond, Exquisite Blood: "that much" is the life the trigger's event carried, which the game keeps as X
    (re.compile(r"target (player|opponent) loses that much life\.", re.I), lambda m: TargetLoseLife("X", m[1].lower())),
    (re.compile(r"each opponent loses that much life\.", re.I), lambda m: OpponentsLoseLife("X")),
    (re.compile(r"you gain (?:that much life|life equal to that damage)\.", re.I), lambda m: GainLife("X")),
    (re.compile(rf"return (another |up to one |up to one other )?target {_PERMANENT_KIND} to its owner's hand\.", re.I),
     # "Return another target ..." can be neither the source (a trigger's) nor the spell's earlier target (Rushing River).
     lambda m: ReturnToHand(m[2].lower(), "other" in (m[1] or "").lower(), (m[1] or "").lower().startswith("up to one"),
                            distinct="other" in (m[1] or "").lower())),
    (re.compile(rf"return {_UP_TO} target {_PLURAL_KIND} to their owners' hands\.", re.I), lambda m: _up_to(ReturnToHand, m)),
    (re.compile(rf"return {_UP_TO} other target {_PLURAL_KIND} to their owners' hands\.", re.I),  # Marang River Regent
     lambda m: _up_to(ReturnToHand, m, another=True)),
    (re.compile(rf"return one or two target {_PLURAL_KIND} to (?:their owners' hands|your hand)\.", re.I),  # Get Out
     lambda m: [ReturnToHand(_PLURAL_KINDS[m[1].lower()] + _suffix(m[2])),
                ReturnToHand(_PLURAL_KINDS[m[1].lower()] + _suffix(m[2]), optional_target=True, distinct=True)]),
    (re.compile(r"return all non-((?-i:[A-Z][a-z]+)) creatures to their owners' hands\.", re.I),  # Sunderflock
     lambda m: ReturnAllToHand(f"non-{m[1]} creature")),
    (re.compile(rf"return (five|six|seven) target {_PLURAL_KIND} to their owners' hands\.", re.I),  # Aether Gale: exactly that many
     lambda m: [ReturnToHand(_PLURAL_KINDS[m[2].lower()] + _suffix(m[3]), distinct=n > 0) for n in range(_number(m[1]))]),
    (re.compile(r"creatures your opponents control attack this turn if able\.", re.I), lambda m: OpponentsCreaturesAttack()),  # Bident of Thassa
    (re.compile(r"remove target (attacking or blocking creature|attacking creature you control|attacking creature|blocking creature) from "
                r"combat( and untap it)?\.", re.I), lambda m: RemoveFromCombat(m[1].lower(), bool(m[2]))),  # Reconnaissance, Labyrinth of Skophos
    (re.compile(r"(?:you may )?untap (?:this creature|it) and remove it from combat\.", re.I), lambda m: RemoveSourceFromCombat()),  # Gustcloak
    (re.compile(r"put all creature cards from all graveyards onto the battlefield under your control\.", re.I),
     lambda m: ReturnAllFromAllGraveyards()),  # Rise of the Dark Realms
    (re.compile(r"each player exiles all creature cards from their graveyard, then sacrifices all creatures they control, then puts all "
                r"cards they exiled this way onto the battlefield\.", re.I), lambda m: LivingDeath()),  # Living Death
    (re.compile(rf"return all {_CARDS_PLURAL} from your graveyard to (the battlefield|your hand)( tapped)?\.", re.I),  # Splendid Reclamation: tapped
     lambda m: ReturnAllFromGraveyard(_card_kind(re.sub(r"\bcards\b", "card", m[1])), "battlefield" if m[2].lower() == "the battlefield" else "hand",
                                      bool(m[3]))),
    (re.compile(rf"return all {_MASS_FILTERED} to (?:their owners' hands|their owner's hand)\.", re.I), lambda m: _mass_effect(ReturnAllToHand, m)),
    (re.compile(rf"return {_UP_TO} target {_CARDS_PLURAL} from your graveyard to your hand\.", re.I),
     lambda m: [ReturnFromGraveyard(_graveyard_kind(m[2].replace("cards", "card", 1), "yours"), "hand",
                                    optional_target=True, distinct=n > 0) for n in range(_number(m[1]))]),
    (re.compile(rf"return (two|three) target {_CARDS_PLURAL} from your graveyard to your hand\.", re.I),  # exactly that many
     lambda m: [ReturnFromGraveyard(_graveyard_kind(m[2].replace("cards", "card", 1), "yours"), "hand", distinct=n > 0)
                for n in range(_number(m[1]))]),
    (re.compile(rf"return up to one target {_CARD_TYPE} from your graveyard to the battlefield\.", re.I),  # Salvation Engine
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours"), "battlefield", optional_target=True)),
    (re.compile(rf"return another target {_CARD_TYPE} from your graveyard to the battlefield\.", re.I),  # Gixian Puppeteer
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours"), "battlefield", another=True)),
    (re.compile(r"return (up to two|one or two) target (artifact and/or enchantment|creature and/or planeswalker) cards from your graveyard "
                r"to your hand\.", re.I),  # Ishgard's Faith & Grief; Archenemy's Charm (one or two: the first is not optional)
     lambda m: [ReturnFromGraveyard(_graveyard_kind(m[2].replace(" and/or ", " or ") + " card", "yours"), "hand",
                                    optional_target=n > 0 or m[1].lower() == "up to two", distinct=n > 0) for n in range(2)]),
    (re.compile(r"return target card from a graveyard to its owner's hand\.", re.I),  # Naya Charm
     lambda m: ReturnFromGraveyard("graveyard:card:any", "hand")),
    (re.compile(rf"return up to one target {_CARD_TYPE} from your graveyard to your hand\.", re.I),  # Witch of the Moors
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours"), "hand", optional_target=True)),
    (re.compile(rf"return target {_CARD_TYPE} from your graveyard to your hand\.", re.I),
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours"), "hand")),
    (re.compile(rf"return target {_CARD_TYPE} from your graveyard to the battlefield with an? (indestructible|-1/-1|\+1/\+1) counter on it\.", re.I),
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours"), "battlefield", counter=_counter_name(m[2]))),  # Season of the Burrow; Persist
    (re.compile(rf"exile target {_PERMANENT_KIND}\. its controller draws a card\.", re.I), lambda m: ExileControllerDraws(m[1].lower())),
    (re.compile(rf"return another target {_CARD_TYPE} from your graveyard to your hand\.", re.I),
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours"), "hand", another=True)),
    (re.compile(rf"(?:return|put) target {_CARD_TYPE} from (your|a) graveyard (?:to|onto) the battlefield( tapped)?"
                r"(?: under your control)?\.", re.I),
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours" if m[2].lower() == "your" else "any"), "battlefield",
                                   bool(m[3]))),
    (re.compile(rf"put target {_CARD_TYPE} from your graveyard on (the bottom|top) of your library\.", re.I),
     lambda m: ReturnFromGraveyard(_graveyard_kind(m[1], "yours"), "library_bottom" if m[2].lower() == "the bottom" else "library_top")),
    (re.compile(rf"exile target {_CARD_TYPE} from a graveyard\.", re.I),
     lambda m: ExileFromGraveyard(_graveyard_kind(m[1], "any"))),
    (re.compile(rf"exile up to one target {_CARD_TYPE} from a graveyard and (create an? (?:Food|Treasure|Clue) token)\.", re.I),
     lambda m: [ExileFromGraveyard(_graveyard_kind(m[1], "any"), optional_target=True), *rest]  # Hazel's Brewmaster
     if (rest := _untargeted(m[2])) else None),
    (re.compile(rf"exile up to one target {_CARD_TYPE} from a graveyard\.", re.I),  # Restless Cottage
     lambda m: ExileFromGraveyard(_graveyard_kind(m[1], "any"), optional_target=True)),
    (re.compile(r"exile target creature card with mana value X from your graveyard\.", re.I),  # Lazotep Quarry (X is chosen first: CR 602.2b)
     lambda m: ExileFromGraveyard("graveyard:creature with mana value x:yours")),
    (re.compile(rf"exile target {_CARD_TYPE} from your graveyard\.", re.I),
     lambda m: ExileFromGraveyard(_graveyard_kind(m[1], "yours"))),
    (re.compile(rf"search your library for an? {_SEARCH_TYPE}, (?:reveal (?:it|that card), )?(?:put (?:it|that card) into your hand, "
                r"then shuffle|then shuffle and put (?:it|that card|the card) on top(?: of your library)?)\.", re.I),
     lambda m: SearchLibrary(_card_kind(m[1]), "hand" if "into your hand" in m[0] else "top", "reveal" in m[0].lower())),
    (re.compile(r"search your library for an? (basic (?:land|Plains|Island|Swamp|Mountain|Forest)) card or an? ((?-i:[A-Z][a-z]+)|creature) card"
                r"(?: with mana value (\d+) or less)?, reveal it, put it into your hand, then shuffle\.", re.I),  # Starfield Shepherd, Gatecreeper Vine
     lambda m: SearchLibrary(f"{m[1].lower()} or {m[2].lower()}" + (f"|mv<={m[3]}" if m[3] else ""), "hand", True)),  # (a land's mana value is 0)
    (re.compile(r"search your library for a card with the same mana value as (?:this card|CARDNAME), reveal it, put it into your hand, then shuffle\.", re.I),
     lambda m: SearchLibrary("card|mv=self", "hand", True)),  # Transmute
    (re.compile(r"search your library for an? ((?:legendary )?(?:permanent|creature)) card with mana value less than CARDNAME's power, "
                r"put (?:it|that card) (onto the battlefield|into your hand), then shuffle\.", re.I),
     lambda m: SearchLibrary(m[1].lower() + "|mv<power", _DESTINATIONS[m[2]], False)),  # Sisay, Weatherlight Captain
    (re.compile(rf"search your library for an? {_SEARCH_TYPE}, put (?:it|that card) into your graveyard, then shuffle\.", re.I),
     lambda m: SearchLibrary(_card_kind(m[1]), "graveyard", False)),  # Goblin Engineer, Unmarked Grave
    (re.compile(r"sacrifice any number of lands\. Search your library for up to that many land cards, put them onto the battlefield "
                r"tapped, then shuffle\.", re.I), lambda m: SacrificeLandsSearch()),  # Scapeshift
    (re.compile(r"search your library for a land card and put it onto the battlefield\.", re.I),  # Tempt with Discovery (it shuffles after)
     lambda m: SearchForLands(1, ("*",), 1, False, False)),
    (_TEMPTING_OFFER, _tempting_offer),
    (re.compile(r"search your library for a land card, put (?:it|that card) onto the battlefield( tapped)?, then shuffle\.", re.I),
     lambda m: SearchForLands(1, ("*",), 1, bool(m[1]), False)),  # Crop Rotation
    (re.compile(r"search your library for up to (two|three|four) basic land cards, put them onto the battlefield, then shuffle\.", re.I),
     lambda m: SearchForLands(_count(m[1]), (), _count(m[1]), False, False)),  # Harrow
    (re.compile(r"search your library for a nonbasic land card, put it onto the battlefield( tapped)?, then shuffle\.", re.I),
     lambda m: SearchForLands(1, ("nonbasic",), 1, bool(m[1]), False)),
    (re.compile(rf"search your library for up to (two|three|four) {_LAND_TYPES_PLURAL}, put them onto the battlefield"
                r"( tapped)?, then shuffle\.", re.I),
     lambda m: SearchForLands(_count(m[1]), _land_types(m[2]), _count(m[1]), bool(m[3]), False)),
    (re.compile(rf"search your library for up to (two|three|four) basic {_LAND_TYPES_PLURAL}, reveal (?:them|those cards), put them "
                r"into your hand, then shuffle\.", re.I),  # Archaeomancer's Map
     lambda m: SearchForLands(_count(m[1]), _land_types(m[2]), 0, False, True, basic_only=True)),
    (re.compile(r"search your library for up to (two|three|four) basic land cards, reveal (?:them|those cards), put them into "
                r"your hand, then shuffle\.", re.I),  # Land Tax
     lambda m: SearchForLands(_count(m[1]), (), 0, False, True)),
    (re.compile(rf"search your library for a basic {_LAND_TYPES} card, put it onto the battlefield tapped, then shuffle\.", re.I),
     lambda m: SearchForLands(1, _land_types(m[1]), 1, True, False, basic_only=True)),  # the Landscape cycle
    (re.compile(rf"search your library for an? ({_LAND_TYPE}) card and an? ({_LAND_TYPE}) card, put them onto the battlefield( tapped)?, "
                r"then shuffle\.", re.I),
     lambda m: SearchForLands(2, (m[1], m[2]), 2, bool(m[3]), False, each_type=True)),  # Krosan Verge
    (re.compile(r"search your library for up to two basic land cards that share a land type, put them onto the battlefield tapped, "
                r"then shuffle\.", re.I),
     lambda m: SearchForLands(2, (), 2, True, False, share_type=True)),  # Myriad Landscape
    (re.compile(rf"untap up to {_NUM} lands\.", re.I), lambda m: UntapLands(_number(m[1]))),
    (re.compile(r"untap a creature you control\.", re.I), lambda m: UntapACreature()),  # White Plume Adventurer
    (re.compile(r"if (.+), untap all creatures you control instead\.", re.I),
     lambda m: _InsteadUntapAll(c) if (c := _condition(m[1])) else None),
    (re.compile(r"you gain protection from everything until your next turn\.", re.I), lambda m: PlayerProtection()),
    (re.compile(r"(?:this (?:Saga|creature|artifact|enchantment|land)|CARDNAME) gains \"(.+)\"\.?", re.I),  # the ability stays: a Saga's chapter
     lambda m: GainsAbility(line) if _is_known_ability(line := m[1].replace("'", '"')) else None),
    (re.compile(r"search your library for an? ((?-i:[A-Z][a-z]+)) permanent card with mana value (\d+|X) or less, put it onto the battlefield, "
                r"then shuffle\.", re.I),  # Ramosian Sergeant ("Rebel"; Lin Sivvi's X is the X paid)
     lambda m: SearchLibrary(f"{m[1]} permanent|mv<={m[2].lower()}", "battlefield", False)),
    (re.compile(r"search your library for an? ([a-z]+) card with mana cost \{0\} or \{1\}, put it onto the battlefield, then shuffle\.", re.I),
     lambda m: SearchLibrary(f"{m[1].lower()}|mv<=1", "battlefield", False)),  # (mana value 1 or less: the same for every such artifact)
    (re.compile(r"until your next turn, your life total can't change and you gain protection from everything\.", re.I),
     lambda m: [LifeLocked(), PlayerProtection()]),
    (re.compile(r"all permanents you control phase out\.", re.I), lambda m: PhaseOutAll()),
    (re.compile(r"exile CARDNAME\.", re.I), lambda m: ExileThisSpell()),
    (re.compile(r"shuffle CARDNAME into its owner's library\.", re.I), lambda m: ShuffleThisSpell()),
    (re.compile(r"search your library for an? ((?:green |nonland )?(?:creature|artifact|permanent)) card( with mana value X or less)?, put it onto "
                r"the battlefield, then shuffle\.", re.I),
     lambda m: SearchLibrary(m[1].lower() + ("|mv<=x" if m[2] else ""), "battlefield", False)),  # Chord of Calling, Natural Order
    (re.compile(r"search your library for an? (artifact|creature) card with mana value equal to 1 plus the sacrificed \1's mana value, "
                r"put that card onto the battlefield, then shuffle\.", re.I),
     lambda m: SearchLibrary(m[1].lower() + "|mv=sacrificed+1", "battlefield", False)),  # Repurposing Bay
    (re.compile(r"search your library for a creature card with mana value equal to 1 plus the sacrificed creature's mana value, put that "
                r"card onto the battlefield with an additional \+1/\+1 counter on it, then shuffle\.", re.I),
     lambda m: SearchLibrary("creature|mv=sacrificed+1", "battlefield", False, counters=1)),  # Neoform
    (re.compile(r"search your library for a creature card with mana value X or less, where X is (\w+) plus the sacrificed creature's mana "
                r"value\. Put that card onto the battlefield, then shuffle\.", re.I),
     lambda m: SearchLibrary(f"creature|mv<=sacrificed+{_number(m[1])}", "battlefield", False)),  # Eldritch Evolution
    (re.compile(r"search your library for a card, put that card into your hand, discard a card at random, then shuffle\.", re.I),
     lambda m: [SearchLibrary("card", "hand", False), Discard(1, "you", True)]),  # Gamble
    (re.compile(r"reveal the top card of your library and put that card into your hand\.", re.I), lambda m: RevealTopToHand()),  # Dark Confidant
    (re.compile(r"you lose life equal to (?:its|that card's|that permanent's|that spell's) mana value\.", re.I), lambda m: LoseLifeEqualToManaValue()),
    (re.compile(rf"you lose {_N} life\.", re.I), lambda m: LoseLife(_count(m[1]))),
    (re.compile(r"search your library for up to two basic land cards, reveal those cards, put one onto the battlefield "
                r"tapped and the other into your hand, then shuffle\.", re.I),
     lambda m: SearchForLands(2, (), 1, True, True)),
    (re.compile(r"search your library for (?:up to )?(two|three|four) basic land cards, (?:reveal (?:them|those cards), )?"
                r"put (?:them|those cards) onto the battlefield tapped, then shuffle\.", re.I),
     lambda m: SearchForLands(_count(m[1]), (), _count(m[1]), True, False)),
    (re.compile(r"search your library for up to (ten) land cards, put them onto the battlefield tapped, then shuffle\.", re.I),  # Reshape the Earth
     lambda m: SearchForLands(_count(m[1]), ("*",), _count(m[1]), True, False)),
    (re.compile(rf"search your library for an? {_LAND_TYPES} card, put (?:it|that card) onto the battlefield( tapped)?, "
                r"then shuffle\.", re.I),
     lambda m: SearchForLands(1, _land_types(m[1]), 1, bool(m[2]), False)),
    (re.compile(rf"search your library for (?:up to {_N_FIXED}|(any number) of) {_SEARCH_TYPES}( not named CARDNAME)?"
                r"( that each have different names)?, (reveal them, )?(?:put them (into your hand|onto the battlefield|into your graveyard), "
                r"then shuffle|then shuffle and put (?:them|those cards) on top(?: of your library)? in any order)\.", re.I),
     lambda m: SearchMany(_card_kind(m[3]), None if m[2] else _number(m[1]), _DESTINATIONS.get(m[7], "top"), reveal=bool(m[6]),
                          distinct=bool(m[5]), not_self=bool(m[4]))),  # Buried Alive, Goblin Recruiter, Tiamat
    (re.compile(r"the owner of target permanent shuffles it into their library, then reveals the top card of their library\.",
                re.I), lambda m: ChaosWarp()),
    (re.compile(r"if it's a permanent card, they put it onto the battlefield\.", re.I), lambda m: _ChaosPut()),
    (re.compile(rf"draw a card, then put {_SELF} on top of its owner's library\.", re.I),
     lambda m: [Draw(1), PutSourceOnLibraryTop()]),
    (re.compile(rf"scry {_N}\.", re.I), lambda m: Scry(_count(m[1]))),
    (re.compile(rf"scry {_N}, then draw (?:a card|{_N} cards)\.", re.I),
     lambda m: [Scry(_count(m[1])), Draw(_count(m[2] or "a"))]),
    (re.compile(rf"scry {_N_FIXED}, then reveal the top card of your library\.", re.I),
     lambda m: RevealTopStep("reveal", _number(m[1]))),
    (re.compile(r"put a \+1/\+1 counter on target creature you control\. If this is the second time this ability has resolved this turn, "
                r"double the number of \+1/\+1 counters on (?:that creature|it) instead\.", re.I), lambda m: CounterOrDoubleOnSecond()),  # Scythecat Cub
    (re.compile(r"you gain (\d+) life if this is the first time this ability has resolved this turn\. If it's the second time, add "
                r"((?:\{[WUBRGC]\})+)\. If it's the third time, CARDNAME deals (\d+) damage to each opponent and each planeswalker you don't "
                r"control\.", re.I),  # Omnath, Locus of Creation
     lambda m: [IfElse(Condition("nth_resolution", 1), (GainLife(int(m[1])),)),
                IfElse(Condition("nth_resolution", 2), (AddMana(tuple(frozenset(c) for c in re.findall(r"[WUBRGC]", m[2]))),)),
                IfElse(Condition("nth_resolution", 3), (DamageEach(int(m[3]), None, "opponents", walkers=True),))]),
    (re.compile(r"reveal the top card of your library\. If it's a land card, put it onto the battlefield\. Otherwise, put (?:that card|it) "
                r"into your hand\.", re.I), lambda m: RevealTop(0, False, to_hand=True)),  # Coiling Oracle
    (re.compile(r"if it's a land card, put it onto the battlefield( tapped)?\.", re.I),
     lambda m: RevealTopStep("land", tapped=bool(m[1]))),
    (re.compile(r"otherwise, draw a card\.", re.I), lambda m: RevealTopStep("otherwise")),
    (re.compile(rf"surveil {_N}\.", re.I), lambda m: Surveil(_count(m[1]))),
    (re.compile(rf"look at the top {_N} cards of your library, then put them back in any order\.", re.I),
     lambda m: PutBackTop(_count(m[1]))),
    (re.compile(r"you may shuffle\.", re.I), lambda m: _MayShuffle()),
    (re.compile(rf"draw {_N_FIXED} cards, then put {_N_FIXED} cards from your hand on top of your library in any order\.", re.I),
     lambda m: DrawThenPutBack(_number(m[1]), _number(m[2]))),
    (re.compile(r"each opponent draws a card, then you draw a card for each opponent who drew a card this way\.", re.I),
     lambda m: OpponentsDrawThenYouDraw()),  # Cut a Deal
    (re.compile(r"put any number of cards from your hand on the bottom of your library, then draw that many cards plus (one|two|\d+)\.", re.I),
     lambda m: BottomFromHandThenDraw(_number(m[1]))),  # Valakut Awakening
    (re.compile(rf"draw {_N_FIXED} cards, then put a card from your hand on the bottom of your library\.", re.I),  # Jace, Multiverse Architect
     lambda m: DrawThenPutBack(_number(m[1]), 1, bottom=True)),
    (re.compile(r"reveal cards from the top of your library until you reveal an? (creature or planeswalker|creature|artifact|planeswalker) card\. "
                r"Put that card onto the battlefield and the rest on the bottom of your library in a random order\.", re.I),
     lambda m: RevealUntilPut(m[1].lower())),  # Jace, Multiverse Architect's -3
    (re.compile(rf"(?:look at|reveal) the top (?:{_N} cards?|card) of your library\.", re.I),  # Malevolent Rumble reveals them
     lambda m: LookAtTop(_count(m[1] or "one"))),
    (re.compile(rf"put {_N_FIXED} of (?:them|those cards) into your hand(?: and (?:the rest|the other) (on the bottom of your library"
                r"(?: in (?:any|a random) order)?|into your graveyard))?\.", re.I),
     lambda m: TakeFromTop(None, take=_number(m[1]), rest=None if m[2] is None else "graveyard" if m[2].startswith("into") else "bottom")),
    (re.compile(rf"if (.+), instead put {_N_FIXED} of them into your hand and the rest on the bottom of your library in any order\.", re.I),
     lambda m: _InsteadTake(c, _number(m[2])) if (c := _condition(m[1])) else None),
    (re.compile(r"put each of those cards into your hand instead if (.+)\.", re.I),  # Accumulate Wisdom: every card looked at
     lambda m: _InsteadTake(c, 0) if (c := _condition(m[1])) else None),
    (re.compile(rf"you may reveal an? {_SEARCH_TYPE} from among them and put (?:it|that card) into your hand\.", re.I),
     lambda m: TakeFromTop(_card_kind(m[1]))),
    (re.compile(r"you may put an? (permanent|creature or land|creature or enchantment|land) card from among them into your hand\.", re.I),
     lambda m: TakeFromTop(m[1].lower())),  # Malevolent Rumble, Grisly Salvage, Commune with the Gods, Satyr Wayfinder
    (re.compile(r"for each card type, you may put a card of that type from among the revealed cards into your hand\.", re.I),
     lambda m: TakeFromTop("each card type", rest=None)),  # Atraxa, Grand Unifier
    (re.compile(r"you may reveal a (noncreature, nonland|colorless) card from among them and put it into your hand\.", re.I),
     lambda m: TakeFromTop(m[1].lower())),  # Thundertrap Trainer, Ancient Stirrings
    (re.compile(r"you may reveal any number of (creature) cards from among them and put the revealed cards into your hand\.", re.I),
     lambda m: TakeFromTop(m[1].lower(), take="all")),  # Lead the Stampede: as many as were looked at
    (re.compile(rf"you may put an? {_SEARCH_TYPE} from among them onto the battlefield\.", re.I),
     lambda m: TakeFromTop(_card_kind(m[1]), "battlefield")),  # Ureni of the Unwritten
    (re.compile(r"put the rest on the bottom of your library in (?:a random|any) order\.", re.I),
     lambda m: RestOnBottom()),
    (re.compile(r"put the rest into your graveyard\.", re.I), lambda m: RestOnBottom("graveyard")),
    (re.compile(r"return a (land|creature) you control to its owner's hand\.", re.I), lambda m: ReturnOwnLand(m[1].capitalize())),  # Whitemane Lion
    (re.compile(r"add ((?:\{[WUBRGC]\})+)\.", re.I),
     lambda m: AddMana(tuple(frozenset(symbol) for symbol in re.findall(r"[WUBRGC]", m[1].upper())))),
    (re.compile(rf"put target {_PERMANENT_KIND} on top of its owner's library\.", re.I), lambda m: PutTargetOnLibraryTop(m[1].lower())),  # Submerge
    (re.compile(r"put target card from a graveyard on top of its owner's library\.", re.I),
     lambda m: ReturnFromGraveyard("graveyard:card:any", "library_top")),  # Noxious Revival
    (_RETURN_UP_TO_POWER, lambda m: ReturnFromGraveyard("graveyard:nonland permanent|mv<=power:yours", "battlefield")),
    (re.compile(rf"return (up to one )?target (creature|permanent) card with mana value less than or equal to {_SELF}'s power from your "
                r"graveyard to the battlefield\.", re.I),  # Alesha, Who Laughs at Fate; Carmen, Cruel Skymarcher
     lambda m: ReturnFromGraveyard(f"graveyard:{m[2].lower()}|mv<=power:yours", "battlefield", optional_target=bool(m[1]))),
    (_RETURN_UP_TO_DAMAGE, lambda m: ReturnFromGraveyard("graveyard:creature|mv<=x:yours", "battlefield")),  # Venerable Warsinger
    (re.compile(r"exile all (?:cards from all )?graveyards\.", re.I), lambda m: ExileAllGraveyards()),
    (re.compile(r"exile each opponent's graveyard\.", re.I), lambda m: ExileOpponentsGraveyards()),
    (re.compile(r"each opponent loses all counters\.", re.I), lambda m: OpponentsLoseCounters()),
    (re.compile(r"you lose all but 1 life\.", re.I), lambda m: LoseAllButOneLife()),
    (re.compile(r"you gain life equal to the life you lost when it entered\.", re.I), lambda m: GainLifeItLost()),
    (re.compile(r"return it to the battlefield tapped under its owner's control at the beginning of their next upkeep\.", re.I),
     lambda m: ReturnDeadAtNextUpkeep()),
    (re.compile(r"you may put a creature card from your hand onto the battlefield\. If you do, sacrifice it unless you pay its "
                r"mana cost reduced by \{(\d+)\}\.", re.I), lambda m: PutCreatureFromHand(int(m[1]))),
    (re.compile(rf"mill {_N} cards?, then (you may )?return an? ((?:non-(?-i:[A-Z][a-z]+) )?creature) card or an? (planeswalker|land) card "
                r"from your graveyard to your hand\.", re.I),  # Overlord of the Balemurk: one card of either kind
     lambda m: MillThenReturn(_count(m[1]), (f"{m[3]} or {m[4].lower()}",), "hand", optional=bool(m[2]))),
    (re.compile(rf"mill {_N} cards?, then (you may )?return ({_MILL_KIND}(?: and {_MILL_KIND})?) from your graveyard to "
                r"(your hand|the battlefield)( tapped)?\.", re.I),
     lambda m: None if " and " not in m[3] and m[4].lower() == "your hand" else  # one kind to hand: Mill, then ReturnChosen
     MillThenReturn(_count(m[1]), tuple(_card_kind(re.sub(r"^an? ", "", part)) for part in re.split(r" and ", m[3])),
                    "hand" if m[4].lower() == "your hand" else "battlefield", bool(m[5]), bool(m[2]))),
    (re.compile(r"each opponent creates a token that's a copy of it\. The tokens are goaded for the rest of the game\.", re.I),
     lambda m: EachOpponentGetsGoadedCopy()),
    (re.compile(r"create (?:a token that's a copy of|(five) tokens that are copies of) another target creature you control"
                r"(, except it isn't legendary)?\. (?:It gains|They gain) haste\. Sacrifice (?:it|them) at the beginning of the "
                r"next end step\.", re.I),
     lambda m: CopiesOfAnotherCreature(5 if m[1] else 1, bool(m[2]))),
    (re.compile(r"that player copies that spell for each other creature they control that the spell could target\. Each copy "
                r"targets a different one of those creatures\.", re.I), lambda m: CopySpellForEachOtherCreature()),
    (re.compile(r"copy that spell for each other creature you control that the spell could target\. Each copy targets a different one "
                r"of those creatures\.", re.I), lambda m: CopyForEachOtherCreature()),  # Zada, Hedron Grinder
    (re.compile(r"exile (?:it|that creature)\. If you do, create a token that's a copy of (?:it|that creature|that card)(?:, except (.+))?\.(\"?)",
                re.I), lambda m: ExileDeadCopy(c) if (c := _copy_changes(m[1] + '."' * bool(m[2])) if m[1] else CopyChanges()) else None),
    (re.compile(r"return the exiled card to its owner's graveyard\.", re.I), lambda m: ReturnExiledToGraveyard()),
    (re.compile(rf"{_SELF} becomes a copy of up to one target nonlegendary creature you control until end of turn, except it has "
                r"([a-z]+)\.", re.I), lambda m: BecomeCopyUntilEndOfTurn(m[1].capitalize())),
    (re.compile(r"for each creature token you control that entered this turn, create a tapped and attacking token that's a copy of that "
                r"token\. At the beginning of the next end step, sacrifice those tokens\.", re.I),
     lambda m: CopyEnteredTokensAttacking()),
    (re.compile(r"create X tokens that are copies of another target creature you control, where X is one plus the number of instant "
                r"and sorcery spells you've cast this turn\. They gain haste\. Exile them at the beginning of the next end step\.",
                re.I), lambda m: [DefineX(Amount("one_plus_spells", "instant or sorcery spell")),
                                  CopiesOfAnotherCreature("X", exile=True)]),
    (re.compile(r"target player draws cards equal to half the number of cards in their library and loses half their life\. "
                r"Round up each time\.", re.I), lambda m: DrawHalfLibraryLoseHalfLife()),
    (re.compile(rf"reveal the top {_N_FIXED} cards of your library\. An opponent separates those cards into two piles\. Put one pile into "
                r"your hand and the other (into your graveyard|on the bottom of your library in any order)\.", re.I),  # Fact or Fiction
     lambda m: RevealSplit(_number(m[1]), rest="graveyard" if "graveyard" in m[2] else "bottom")),
    (re.compile(rf"reveal the top {_N_FIXED} cards of your library and separate them into two piles\. An opponent chooses one of those "
                r"piles\. Put that pile into your hand and the other into your graveyard\.", re.I),  # Steam Augury
     lambda m: RevealSplit(_number(m[1]), you_separate=True)),
    (re.compile(r"Exile the top four cards of your library in a face-down pile, then exile the top four cards of your library in a face-up pile\. An opponent chooses one of those piles\. Put that pile into your graveyard\. Look at the cards in the other pile\. You may cast a spell from among them without paying its mana cost\. Put the rest into your hand\.", re.I), lambda m: PilesOfFour()),
    (re.compile(r"Council's dilemma — Starting with you, each player votes for past or present\. You mill a card for each "
                r"past vote, then (?:CARDNAME|[A-Z][\w' ]+) deals damage to each opponent equal to the total mana value of cards milled "
                r"this way\. Exile the top card of your library for each present vote\. Until the end of your next turn, you may "
                r"play the exiled cards\."), lambda m: PastOrPresentVote()),
    (re.compile(r"Exile target instant or sorcery card from your graveyard\. Creatures you control get "
                                     r"\+X/\+0 until end of turn, where X is that card's mana value\. Whenever a creature you control "
                                     r"deals combat damage to a player this turn, copy the exiled card\. You may cast the copy "
                                     r"without paying its mana cost\.", re.I), lambda m: SurgeToVictory()),
    (re.compile(rf"remove {_N_FIXED} ([a-z]+) counters? from (?:{_SELF})\.", re.I),
     lambda m: RemoveCountersFromSource(_number(m[1]), m[2].lower())),
    (re.compile(rf"(?:{_SELF}|he|she) deals damage equal to (.+?) to {_DAMAGE_KIND}\.", re.I),  # Smaug the Magnificent, Jet
     lambda m: [DefineX(a), Damage("X", "any" if m[2].lower() == "any target" else m[2].lower().removeprefix("target "))] if (a := _amount(m[1])) else None),
    (re.compile(rf"(?:{_SELF}) deals damage to target (player|opponent) equal to (.+)\.", re.I),
     lambda m: [DefineX(a), Damage("X", m[1].lower())] if (a := _amount(m[2])) else None),
    (re.compile(rf"(?:{_SELF}) deals damage to (any target|target player or planeswalker) equal to (?:the number of |)(.+)\.", re.I),  # Massive Raid, Goblin War Strike
     lambda m: [DefineX(a), Damage("X", "any" if m[1].lower() == "any target" else m[1].lower().removeprefix("target "))]
     if (a := _amount("the number of " + m[2] if not m[2].startswith("the number of") else m[2])) else None),
    (re.compile(rf"(?:{_SELF}) deals (\d+) damage to the player or planeswalker (?:that creature|it) is attacking\.", re.I),
     lambda m: DamageWhatItAttacks(int(m[1]))),
    (re.compile(r"add \{([WUBRGC])\} for each card in target opponent's hand\.", re.I), lambda m: AddManaPerCardInHand(m[1].upper())),
    (re.compile(rf"reveal the top {_N} cards of your library\. Put all ([A-Za-z]+(?: creature)?) cards( with mana value \d+ or less)? "
                r"(?:revealed this way|from among them) (into your hand|onto the battlefield) and the rest on the bottom of your library in "
                r"(?:any|a random) order\.", re.I),
     lambda m: RevealTopPutAll(_number(m[1]), _card_kind(f"{m[2]} card{m[3] or ''}"), _DESTINATIONS[m[4]])),  # Goblin Ringleader, Muxus
    (re.compile(r"add \{([WUBRGC])\} for each (creature you control|(?-i:[A-Z][a-z]+) on the battlefield|(?-i:[A-Z][a-z]+) you control"
                r"|[a-z]+ counter on (?:this (?:enchantment|artifact|creature)|CARDNAME))\.", re.I),  # Black Market: "... charge counter on this enchantment"
     lambda m: AddManaForEach(m[1].upper(), a) if (a := _amount("the number of " + m[2] if " on the battlefield" in m[2] and not m[2].startswith("the") else m[2])) else None),
    (re.compile(r"until end of turn, you don't lose this mana as steps and phases end\.", re.I), lambda m: KeepManaThisTurn()),
    (re.compile(r"exile (?:CARDNAME|this spell) with (a|two|three|four|five|\d+) time counters? on it\.", re.I),
     lambda m: ExileWithTimeCounters(_number(m[1]))),
    (re.compile(rf"target player puts an? {_COUNTER} on each creature they control\.", re.I),
     lambda m: TargetPutsCountersOnEach(_counter_name(m[1]))),
    (re.compile(r"for each opponent, return up to one target artifact or creature that player controls to its owner's hand\.", re.I),
     lambda m: ReturnPerOpponent()),  # The Theorist, Jace Beleren
    (re.compile(rf"for each player, put an? {_COUNTER} on up to one target creature that player controls\.", re.I),
     lambda m: PutCounterPerPlayer(_counter_name(m[1]))),
    (re.compile(r"each player puts a vow counter on a creature they control and sacrifices the rest\. Each of those creatures "
                r"can't attack you or planeswalkers you control for as long as it has a vow counter on it\.", re.I),
     lambda m: VowCounters()),
    (re.compile(rf"put an? {_COUNTER} on each of up to X target creatures( you control)?\.", re.I),
     lambda m: PutCountersOnEachUpToX(_counter_name(m[1]), "creature you control" if m[2] else "creature")),
    (re.compile(rf"((?-i:[A-Z][a-z]+)) and ((?-i:[A-Z][a-z]+)) you control gain {_KEYWORDS} until end of turn\.", re.I),  # Sapling Nursery
     lambda m: KindsGainUntilEndOfTurn(f"{_singular(m[1])} or {_singular(m[2])}", _keyword_list(m[3]))),
    (re.compile(r"Auras, Equipment, and modified creatures you control gain hexproof until end of turn\.", re.I),
     lambda m: ModifiedGainHexproof()),
    (re.compile(rf"put those counters on {_SELF}\.", re.I), lambda m: PutSubjectCountersOnSource()),  # The Ozolith
    (re.compile(rf"move all counters from {_SELF} onto target creature\.", re.I), lambda m: MoveAllCountersFromSource()),  # The Ozolith
    (re.compile(r"move all counters from target (nonland permanent you control) onto another target (nonland permanent you control)\.",
                re.I), lambda m: [MoveCountersFrom(m[1].lower()), MoveCountersOnto(None, None, m[2].lower())]),
    (re.compile(r"remove all counters from target (nonland permanent you control)\. Draw a card for each counter removed this "
                r"way\.", re.I), lambda m: RemoveAllCountersDraw(m[1].lower())),
    (re.compile(r"you may put a \+1/\+1 counter on a creature\. Then choose odd or even\. Return each creature with power of "
                r"the chosen quality to its owner's hand\.", re.I), lambda m: ZimonesHypothesis()),
    (re.compile(r"shuffle your library, then reveal cards from the top of it until you reveal a nonland card\. Exile that "
                r"card and put the rest on the bottom of your library in a random order\. You may cast the exiled card "
                r"without paying its mana cost\.", re.I), lambda m: ShuffleRevealCast()),
    (re.compile(r"copy target (instant or sorcery spell(?: with mana value \d+ or less)?|instant spell|sorcery spell|creature spell|permanent spell"
                r"|activated or triggered ability|instant spell, sorcery spell, activated ability, or triggered ability)( you control)?"
                r"(?:, except (?:that the copy is (white|blue|black|red|green)|(.+)))?\.", re.I),
     lambda m: CopySpell(m[1].lower() + (m[2] or "").lower(), color=_COPY_COLORS[m[3].lower()] if m[3] else None, changes=c)
     if (c := _copy_changes(m[4]) if m[4] else None) or not m[4] else None),
    (re.compile(r"if this spell was cast from a graveyard, copy that spell twice instead\.", re.I), lambda m: _TwiceFromGraveyard()),
    (re.compile(r"copy it for each other instant and sorcery spell you've cast before it this turn\.", re.I),  # Thousand-Year Storm
     lambda m: [DefineX(Amount("spells_before", "instant or sorcery spell")), CopySpellTimes("X")]),
    (re.compile(r"copy target (instant or sorcery spell), then return it to its owner's hand\.", re.I),
     lambda m: CopySpell(m[1].lower(), return_to_hand=True)),
    (re.compile(r"then copy that spell\.", re.I), lambda m: CopyPreviousTarget()),  # Wild Ricochet: the spell it targets
    (re.compile(r"copy that spell, and you may choose new targets for the copy\.", re.I), lambda m: CopyTriggeringSpell(new_targets=True)),  # Krark
    (re.compile(r"return that spell to its owner's hand\.", re.I), lambda m: ReturnTriggeringSpellToHand()),  # Krark
    (re.compile(r"that player may copy this spell and may choose a new target for that copy\.", re.I),
     lambda m: ThatPlayerMayCopyThisSpell()),  # Chain of Smog
    (re.compile(r"then that permanent's controller may sacrifice a land of their choice\. If the player does, they may copy this spell "
                r"and may choose a new target for that copy\.", re.I), lambda m: ControllerMaySacrificeLandToCopy()),  # Chain of Vapor
    (re.compile(r"(?:mill (\w+) cards, then )?exile a nonland card at random from your graveyard\. Copy it\. You may cast the copy without "
                r"paying its mana cost\.", re.I),
     lambda m: ([*mill, ExileRandomNonlandCastCopy()] if (mill := _parse([f"Mill {m[1]} cards."])) else None) if m[1]
     else ExileRandomNonlandCastCopy()),  # Wondrous Crucible
    (re.compile(r"if it's a permanent spell, the copy gains haste and \"(At the beginning of the end step, sacrifice this permanent\.)\"", re.I),
     lambda m: _IfPermanentCopyGains(CopyChanges(keywords=("haste",), abilities=(m[1],)))),  # Nalfeshnee
    (re.compile(r"that player copies (?:it|that spell) and may choose new targets for the copy\.", re.I), lambda m: CasterCopiesSpell()),  # Bonus Round
    (re.compile(r"copy (?:it|that spell)\.", re.I), lambda m: CopyTriggeringSpell()),
    (re.compile(r"copy (?:it|that spell), except the copy isn't legendary\.", re.I),
     lambda m: CopyTriggeringSpell(changes=CopyChanges(not_legendary=True))),  # Storm of Saruman
    (re.compile(r"double the value of X\.", re.I), lambda m: DoubleXOfTriggeringSpell()),
    (re.compile(r"copy that ability\. You may choose new targets for the copy\.", re.I), lambda m: CopyTriggeringAbility(True)),
    (re.compile(r"copy target triggered ability you control( twice)?\.", re.I), lambda m: CopyTriggeredAbility(times=2 if m[1] else 1)),
    (re.compile(r"any number of (other )?target (creature|nonland permanent)s you control phase out\.", re.I),
     lambda m: PhaseOut(m[2].lower() + " you control", another=bool(m[1]))),  # Guardian of Faith; Clever Concealment
    (re.compile(r"create a white Aura enchantment token named Contract attached to target creature an opponent controls\. The token has "
                r"enchant creature and \"Whenever enchanted creature attacks, it gets \+2/\+0 until end of turn if it's attacking one of "
                r"your opponents\. Otherwise, its controller loses 2 life\.\"", re.I), lambda m: CreateContract()),
    (re.compile(r"it gets \+2/\+0 until end of turn if it's attacking one of your opponents\. Otherwise, its controller loses 2 "
                r"life\.", re.I), lambda m: ContractAttack()),
    (re.compile(r"for each player, you choose from among the permanents that player controls an artifact, a creature, an enchantment, "
                r"and a planeswalker\. Then each player sacrifices all other nonland permanents they control\.", re.I),
     lambda m: TragicArrogance()),
    (re.compile(rf"any number of target players each lose {_N_FIXED} life and sacrifice a creature of their choice\. You add ((?:\{{[WUBRGC]\}})+) and "
                r"draw a card\.", re.I),
     lambda m: PlayersLoseSacrificeAddManaDraw(_number(m[1]), tuple(frozenset(x) for x in re.findall(r"[WUBRGC]", m[2])))),
    (re.compile(r"each player sacrifices a (creature or planeswalker) of their choice\. If you sacrificed a permanent this way, you may "
                r"return another permanent card from your graveyard to your hand\.", re.I),
     lambda m: EachSacrificesThenReturn(m[1].lower())),
    (re.compile(r"move an? ([+\-\u2212]1/[+\-\u2212]1) counter from (?:this creature|CARDNAME) onto it\.", re.I),
     lambda m: MoveCounterFromSourceOntoSubject(_counter_name(m[1]))),  # Graft (CR 702.58a)
    (re.compile(r"move any number of ([+\-\u2212]1/[+\-\u2212]1) counters from (?:this creature|CARDNAME) onto other creatures\.", re.I),
     lambda m: MoveCountersToOthers(_counter_name(m[1]))),
    (re.compile(r"shuffle (?:this creature|CARDNAME) and target (creature with a stun counter on it) into their owners' libraries\.", re.I),
     lambda m: ShuffleSourceAndTarget(m[1].lower())),  # Floodpits Drowner
    (re.compile(rf"target player shuffles up to {_N_FIXED} target cards from their graveyard into their library\.", re.I),
     lambda m: ShuffleIntoLibrary(max_targets=_number(m[1]))),
    (re.compile(r"level \d", re.I), lambda m: LevelUp()),
    (re.compile(r"if this spell was cast from a graveyard, you may copy this spell and may choose a new target for the copy\.", re.I),
     lambda m: MayCopyThisSpellFromGraveyard()),
    (re.compile(r"return target permanent card with mana value (\d+) or less from your graveyard to the battlefield\.", re.I),
     lambda m: ReturnFromGraveyard(f"graveyard:permanent|mv<={m[1]}:yours", "battlefield")),
    (re.compile(r"exile up to one target instant or sorcery card from your graveyard and copy it\. You may cast the copy without "
                r"paying its mana cost\.", re.I), lambda m: ExileThenCastCopy()),
    (re.compile(r"exile (up to one )?target (instant or sorcery|nonland|noncreature, nonland) card( with mana value \d+ or less| with mana "
                r"value less than (?:or equal to )?(?:this creature's|CARDNAME's) power)? from (your|a|an opponent's) graveyard(?: and copy it\. You may cast|\. Copy (?:it|"
                r"that card)\. You may cast|\. Copy it, then you may cast) the copy without paying its mana cost\.", re.I),
     lambda m: ExileThenCastCopy(_copy_from_graveyard(m[2], m[3], m[4]), optional_target=bool(m[1]))),  # Shiko, Flawless Forgery
    (re.compile(r"exile an instant or sorcery card at random from your graveyard\. Then copy each card exiled with this enchantment\. You "
                r"may cast any number of the copies without paying their mana costs\.", re.I),
     lambda m: ExileRandomThenCastCopiesOfExiled()),  # Arcane Bombardment
    (re.compile(r"exile (target|each) card that's an instant or sorcery from your graveyard\. For each card exiled this way, copy it, "
                r"and you may cast the copy without paying its mana cost\.", re.I),  # Mizzix's Mastery, overloaded or not
     lambda m: ExileThenCastCopy(optional_target=False) if m[1].lower() == "target" else ExileEachThenCastCopies()),
    (re.compile(r"each player exiles a card from their graveyard\. When one or more nonland cards are exiled this way, put that many "
                r"\+1/\+1 counters on target attacking creature\.", re.I), lambda m: EachExilesGraveyardCardCounters()),
    (re.compile(r"return up to one target artifact, creature, or non-Aura enchantment card with mana value (\d+) or less from your "
                r"graveyard to the battlefield with a finality counter on it\. It's a 1/1 Spirit creature with flying in addition to "
                r"its other types\.", re.I),
     lambda m: ReturnFromGraveyard(f"graveyard:artifact or creature or non-aura enchantment|mv<={m[1]}:yours", "battlefield",
                                   optional_target=True, finality=True)),
    (re.compile(r"choose target card exiled with (?:CARDNAME|this \w+)\. You may cast that card this turn without paying its mana "
                r"cost\. If that spell would be put into a graveyard, put it on the bottom of its owner's library instead\.", re.I),
     lambda m: CastExiledWithFree()),
    (re.compile(r"choose an exiled card an opponent owns with a void counter on it\. You may play it this turn without paying its mana "
                r"cost\.", re.I), lambda m: PlayVoidCardFree()),  # Dauthi Voidwalker
    (re.compile(r"exile the top X cards of target opponent's library\. You may play lands and cast spells from among cards exiled this "
                r"way without paying their mana costs\.", re.I), lambda m: ExileTopOfTargetPlayFree("X")),  # Gix, Yawgmoth Praetor
    (re.compile(rf"its controller may pay {_N_FIXED} life\. If they do, they draw a card\.", re.I),
     lambda m: SubjectControllerMayPayLifeDraw(_number(m[1]))),  # Gix, Yawgmoth Praetor: the creature that dealt the damage
    (re.compile(rf"draw a card, then discard a card\. If there are {_N_FIXED} or more ([a-z]+) counters on {_SELF}, you may cast the "
                r"discarded card without paying its mana cost\.", re.I),
     lambda m: LootCastIfCounters(m[2].lower(), _number(m[1]))),  # Malcolm, Alluring Scoundrel
    (re.compile(rf"exile the top {_N_FIXED} cards of your library\. You may put a land card from among them onto the battlefield\. Until "
                r"end of turn, for each nonland card type, you may cast a spell of that type from among the exiled cards without paying its "
                r"mana cost\.", re.I), lambda m: ExileTopCastOneOfEachType(_number(m[1]))),  # Aminatou's Augury
    (re.compile(r"exile cards from the top of your library until you exile cards with total mana value (\d+) or greater\. You may cast "
                r"any number of spells from among them without paying their mana costs\.", re.I),
     lambda m: ExileUntilTotalCastFree(int(m[1]))),  # Improvisation Capstone
    (re.compile(r"reveal the top card of your library\. If it's a creature card that shares a creature type with a creature you control, "
                r"you may cast it without paying its mana cost\. If you don't cast it, put it on the bottom of your library\.", re.I),
     lambda m: RevealTopCastKindredFree()),  # Descendants' Path
    (re.compile(r"(?:you may )?look at the top card of your library\. If it shares a creature type with (?:this creature|CARDNAME), you may "
                r"reveal it\. If you do, ([^.]+)\.", re.I), lambda m: _kinship(m[1])),  # Kinship (Wolf-Skull Shaman, ...)
    (re.compile(r"if this spell was cast from a graveyard, you may play cards this way without paying their mana costs\.", re.I),
     lambda m: _FreeIfFromGraveyard()),  # Ignite the Future, folded into the ExileTop before it
    (re.compile(r"for each player, choose target nonenchantment, nonland permanent that player controls\. Those permanents' owners shuffle "
                r"them into their libraries\. Each player who controlled one of those permanents exiles cards from the top of their library "
                r"until they exile a nonland card, then puts the rest on the bottom of their library in a random order\. Each player may "
                r"cast the nonland card they exiled without paying its mana cost\.", re.I), lambda m: GuffRewritesHistory()),
    (re.compile(rf"exile {_SELF}, then return it to the battlefield transformed under its owner's control\.", re.I),
     lambda m: FlickerSelf(True)),  # Jin-Gitaxias
    (re.compile(r"exile this Saga, then return it to the battlefield(?: \(front face up\))?\.", re.I),
     lambda m: FlickerSelf(False)),  # The Great Synthesis
    (re.compile(r"you have no maximum hand size for as long as you control this Saga\.", re.I),
     lambda m: NoMaxHandWhileControlled()),  # The Great Synthesis
    (re.compile(r"you may cast any number of spells from your hand without paying their mana costs\.", re.I),
     lambda m: CastAnyFromHandFree()),  # The Great Synthesis
    (_VILLAINOUS, _villainous),  # CR 701.56
    (re.compile(r"that player exiles cards from the top of their library until they exile a nonland card, then you may cast that card "
                r"without paying its mana cost\.", re.I), lambda m: ThatPlayerExilesUntilNonlandYouCast()),  # Ensnared by the Mara
    (re.compile(rf"that player exiles the top {_N_FIXED} cards of their library and {_SELF} deals damage equal to the total mana value of "
                r"those exiled cards to that player\.", re.I), lambda m: ThatPlayerExilesTopDamaged(_number(m[1]))),  # Ensnared by the Mara
    (re.compile(r"exile the top card of target opponent's library\. You may play that card for as long as it remains exiled, and mana of "
                r"any type can be spent to cast it\. If you're the monarch, until end of turn, you may cast a spell from among cards exiled "
                r"with this enchantment without paying its mana cost\.", re.I), lambda m: CourtExileTopPlay()),  # Court of Locthwain
    (re.compile(r"target opponent exiles cards from the top of their library until they exile an instant or sorcery card\. You may cast "
                r"that card without paying its mana cost\. Then put the exiled cards that weren't cast this way on the bottom of that library "
                r"in a random order\.", re.I), lambda m: TargetCascades("instant or sorcery")),  # Chaos Wand
    (re.compile(r"you may cast target instant or sorcery card from an opponent's graveyard without paying its mana cost\.", re.I),
     lambda m: CastTargetFromGraveyardFree()),  # Memory Plunder
    (re.compile(r"(?:you may )?cast target (instant|instant or sorcery) card (?:with mana value (\d+) or less )?from (your|a) graveyard without paying "
                r"its mana cost\.", re.I),  # Torrential Gearhulk, Goblin Dark-Dwellers; Impulsivity: "from a graveyard"
     lambda m: CastTargetFromGraveyardFree(f"graveyard:{m[1].lower()}{f'|mv<={m[2]}' if m[2] else ''}:{'yours' if m[3].lower() == 'your' else 'any'}")),
    (re.compile(r"look at that player's hand\. You may cast a spell from among those cards without paying its mana cost\.", re.I),
     lambda m: CastFromThatPlayersHandFree()),  # Silent-Blade Oni
    (re.compile(r"target opponent exiles the top X cards of their library\. You may cast any number of spells with mana value X or less "
                r"from among them without paying their mana costs\.", re.I),
     lambda m: ExileTopOfTargetPlayFree("X", spells_most="X")),  # Villainous Wealth
    (re.compile(r"exile a card at random from each opponent's graveyard\. You may cast any number of spells from among cards exiled this "
                r"way without paying their mana costs\. Then each player who owns a spell you cast this way loses life equal to its mana "
                r"value\.", re.I), lambda m: ExileRandomFromOpponentsCast()),  # Kefka, Dancing Mad
    (re.compile(r"that player exiles it, then exiles cards from the top of their library until they exile a card that shares a card type "
                r"with it\. That player may cast that card without paying its mana cost\. Then they put all cards exiled with this "
                r"enchantment on the bottom of their library in a random order\.", re.I), lambda m: PossibilityStorm()),  # Possibility Storm
    (re.compile(r"counter target spell\. Choose 1, 2, or 3 at random\. Its controller mills that many cards, then exiles cards from the top "
                r"of their library until they exile a nonland card with a different name than that spell\. They may cast that card without "
                r"paying its mana cost\. Then they put the exiled cards on the bottom of their library in a random order\.", re.I),
     lambda m: [Counter("spell"), TibaltsTrickery()]),  # Tibalt's Trickery
    (re.compile(r"look at that many cards from the top of your library\. You may exile a nonland card from among them\. Put the rest on the "
                r"bottom of your library in a random order\. You may cast the exiled card without paying its mana cost\.", re.I),
     lambda m: LookTopExileCastFree("X")),  # The Key to the Vault: "that many", the damage the trigger saw
    (re.compile(r"search your library for an? (white|blue|black|red|green) or (white|blue|black|red|green) (instant|sorcery) card with mana value "
                r"(\d+) or less and cast that card without paying its mana cost\. Then shuffle\.", re.I),  # Sunforger
     lambda m: SearchCastFree(f"{m[1].lower()} {m[3].lower()} or {m[2].lower()} {m[3].lower()}|mv<={m[4]}")),
    (re.compile(rf"look at the top {_N_FIXED} cards of your library\. You may cast a spell from among them without paying its mana cost\. "
                r"Put the rest on the bottom of your library in a random order\.", re.I),
     lambda m: LookTopCastOneFree(_number(m[1]))),  # Aetherworks Marvel
    (re.compile(r"discover (\d+|X)\.", re.I), lambda m: Discover(m[1] if m[1] == "X" else int(m[1]))),  # CR 701.57
    (re.compile(r"reveal the top X cards of your library, where X is that spell's mana value\. You may cast a spell with mana value X or "
                r"less from among cards revealed this way without paying its mana cost\. Put the rest on the bottom of your library in a "
                r"random order\.", re.I), lambda m: [DefineX(Amount("spell_mana_value")), LookTopCastOneFree("X", "X")]),  # Sunbird's Invocation
    (re.compile(r"draw a card for each creature you control with a \+1/\+1 counter on it\. Those creatures gain (.+) until end of turn\.", re.I),
     lambda m: [DefineX(Amount("you_control_counter", "+1/+1")), Draw("X"),
                PumpEach(Modifier(keywords=_keyword_list(m[1])), with_counter="+1/+1")]),  # Inspiring Call
    (re.compile(rf"look at the top {_N_FIXED} cards of your library\. You may cast a spell from among them with mana value less than or "
                r"equal to the greatest power among attacking creatures you control without paying its mana cost\. Put the rest on the "
                r"bottom of your library in a random order\.", re.I),  # Cosmic Cube
     lambda m: [DefineX(Amount("greatest_attacking_power")), LookTopCastOneFree(_number(m[1]), "X")]),
    (re.compile(r"reveal the top card of your library\. You may cast it without paying its mana cost if it's a spell with lesser mana "
                r"value\. If you don't cast it, put it into your hand\.", re.I),
     lambda m: RevealTopCastIfLesser(Amount("spell_mana_value"))),  # Rashmi, Eternities Crafter: lesser than the spell cast
    (re.compile(r"shuffle your library(?:\. Then|, then) exile the top card(?: of your library)?\. Until end of turn, you may play that card without "
                r"paying its mana cost\.", re.I), lambda m: ShuffleExileTopPlayFree()),  # Mind's Desire
    (re.compile(r"exile cards from the top of your library until you exile a nonland card\. You may cast it without paying its mana cost "
                r"if that spell's mana value is (\d+) or less\. If you don't, put that card into your hand\.", re.I),
     lambda m: ExileUntilNonlandCastOrTake(int(m[1]))),  # Breaching Dragonstorm
    (re.compile(r"exile cards from the top of your library until you exile a nonland card\. You may cast that card without paying its "
                r"mana cost\.", re.I), lambda m: ExileUntilNonlandCastFree()),  # Nico Minoru, Runaway: the rest stay exiled
    (re.compile(r"reveal cards from the top of your library until you reveal a nonland card with mana value (\d+) or less\. You may cast "
                r"that card without paying its mana cost\. Put all revealed cards not cast this way on the bottom of your library in a "
                r"random order\.", re.I), lambda m: Cascade(int(m[1]) + 1, reveal=True)),  # Treasure Keeper: below N + 1, from the library
    (re.compile(r"you may cast up to two instant and/or sorcery spells with total mana value (\d+) or less from your graveyard and/or "
                r"hand without paying their mana costs\. If those spells would be put into your graveyard, exile them instead\.", re.I),
     lambda m: CastTwoFreeFromHandOrGraveyard(int(m[1]))),  # Invoke Calamity
    (re.compile(r"exile target instant or sorcery card from a graveyard\. Copy that card three times\. You may cast the copies without "
                r"paying their mana costs\.", re.I),
     lambda m: ExileThenCastCopy("graveyard:instant or sorcery:any", optional_target=False, copies=3)),  # Mnemonic Deluge
    (re.compile(r"then if (.+), you may play the exiled card without paying its mana cost\.", re.I),
     lambda m: PlayExiledCard(c) if (c := _condition(m[1])) else None),  # Fight Rigging: after the sentence before it
    (re.compile(r"look at the top card of your library\. You may cast that card without paying its mana cost\. Do this only once each "
                r"turn\.", re.I), lambda m: LookTopCastFreeOnce()),  # Planetarium of Wan Shi Tong
    (re.compile(rf"you may mill {_N_FIXED} cards\. Then if there are (\w+) or more cards in your graveyard, you may play the exiled card "
                r"without paying its mana cost\.", re.I),
     lambda m: MayMillThenPlayHideaway(_number(m[1]), {"twenty": 20}.get(m[2].lower()) or int(m[2]))),  # Cemetery Tampering
    (re.compile(r"(?:you may )?cast your commander from the command zone without paying its mana cost\.", re.I),
     lambda m: CastCommanderFree()),  # Geode Golem
    (re.compile(r"exile cards from the top of your library until you exile a legendary nonland card with lesser mana value\. You may cast "
                r"that card without paying its mana cost\. Put the rest on the bottom of your library in a random order\.", re.I),
     lambda m: CascadeOfKind("legendary nonland")),  # Jodah, the Unifier
    (re.compile(r"that player exiles cards from the top of their library until they exile an instant or sorcery card\. You may cast that "
                r"card without paying its mana cost\. Then that player puts the exiled cards that weren't cast this way on the bottom of "
                r"their library in a random order\.", re.I), lambda m: ThatPlayerCascades("instant or sorcery")),  # Gríma
    (re.compile(r"that player exiles the top card of their library\. If it's a nonland card, you may cast it without paying its mana "
                r"cost\.", re.I), lambda m: ThatPlayerExilesTopCastFree()),  # Mind's Dilation
    (re.compile(rf"that player exiles the top {_N_FIXED} cards of their library\. Until end of turn, you may play those cards without "
                r"paying their mana costs\.", re.I), lambda m: ExileTopOfThatPlayerMayCast(_number(m[1]), free=True)),  # Fallen Shinobi
    (re.compile(r"put a card exiled with (?:this artifact|CARDNAME) into its owner's graveyard\. If it's a land card, create a "
                r"Treasure token\. If it's a nonland card, create an? (.+ creature token)\.", re.I),
     lambda m: PutExiledWithIntoGraveyard(TREASURE, made[1]) if (made := _token("a " + m[1])) else None),
    (re.compile(r"put a number of \+1/\+1 counters on it equal to the damage dealt\.", re.I),
     lambda m: PutCountersOnSource("X", "+1/+1")),  # X is the damage the trigger saw
    (re.compile(r"you may choose new targets for the cop(?:y|ies)\.", re.I), lambda m: NewTargets()),
    (re.compile(rf"gain control of target {_PERMANENT_KIND}( until end of turn| for as long as you control (?:this creature|CARDNAME))?\.", re.I),
     lambda m: GainControl(m[1].lower(), until_end_of_turn=m[2] == " until end of turn", while_source=bool(m[2]) and "as long" in m[2])),
    (re.compile(rf"gain control of target {_PERMANENT_KIND} for as long as (?:this creature|CARDNAME) remains on the battlefield\.", re.I),
     lambda m: GainControl(m[1].lower(), while_on_battlefield=True)),  # Sower of Temptation
    (re.compile(r"(?:you may )?gain life equal to the power of target creature you control\.", re.I),
     lambda m: GainLifeEqualToTargetPower()),  # Wall of Reverence (after the trigger's "you may")
    (re.compile(r"each player searches their library for a basic land card, puts it onto the battlefield, then shuffles\.", re.I),
     lambda m: EachPlayerFetchesBasicLand()),  # Field of Ruin
    (re.compile(r"sacrifice a creature or land\.", re.I), lambda m: EachSacrifices("you", "creature or land")),  # Thalia and The Gitrog Monster
    (re.compile(r"goad each creature target player controls\.", re.I), lambda m: GoadEachOfTarget()),  # Geode Rager
    (re.compile(rf"draw {_N_FIXED} cards?\. If you do, discard a card\.", re.I),  # Mask of Memory, Smuggler's Copter: after the trigger's "you may"
     lambda m: [Draw(_number(m[1])), Discard(1, "you")]),
    (re.compile(rf"target player loses {_N_FIXED} life\. If you do, put {_N_FIXED} \+1/\+1 counters on CARDNAME\.", re.I),
     lambda m: [TargetLoseLife(_number(m[1]), "player"), PutCountersOnSource(_number(m[2]), "+1/+1")]),  # Ob Nixilis, the Fallen ("you may have ..." as the trigger rewrote it)
    (re.compile(r"untap that creature\.", re.I), lambda m: UntapThat()),
    (re.compile(r"target (creature you control) explores\.", re.I), lambda m: Explore(m[1].lower())),  # the Map token
    (re.compile(r"(?:it|CARDNAME|this creature) explores\.", re.I), lambda m: ExploreSelf()),  # Cenote Scout: on entering
    (re.compile(rf"choose (creature) or (land)\. reveal the top {_N_FIXED} cards of your library\. put all cards of the chosen type revealed "
                r"this way into your hand and the rest into your graveyard\.", re.I),
     lambda m: ChooseTypeRevealTop((m[1].lower(), m[2].lower()), _number(m[3]))),  # Winding Way
    (re.compile(r"you may exile an? ((?:black )?creature) card( other than this card)? from your graveyard\. If you do, (.+)", re.I),
     _may_exile_then),  # Masked Vandal, Ichorid
    (re.compile(r"return this card to the battlefield\.", re.I), lambda m: ReturnThisFromGraveyard()),  # Ichorid, from the graveyard
    (re.compile(rf"(?:then )?discard {_N_FIXED} cards unless you discard (an? [^.]+?)\.", re.I),  # Thirst for Knowledge, Steamcore Scholar
     lambda m: DiscardUnless(_number(m[1]), tuple(re.sub(r"^an? ", "", part).replace(" card", "") for part in m[2].split(" or a ")))),
    (re.compile(rf"you may discard a card or sacrifice a land\. If you do, draw {_N_FIXED} cards?\.", re.I),
     lambda m: MayDiscardOrSacrificeLandThenDraw(_number(m[1]))),  # Highway Robbery
    (re.compile(rf"untap target {_PERMANENT_KIND} and gain control of it until end of turn\.", re.I),
     lambda m: [GainControl(m[1].lower(), until_end_of_turn=True), UntapThat()]),
    (re.compile(r"that creature gains haste until end of turn\.", re.I),
     lambda m: PumpSource(Modifier(keywords=frozenset({"haste"})))),
    (re.compile(r"tap (?:it|that creature)\.", re.I), lambda m: TapThat()),
    (re.compile(rf"the owner of target {_PERMANENT_KIND} puts it into their library second from the top or on the bottom\.", re.I),
     lambda m: OwnerPutsSecondOrBottom(m[1].lower())),  # Deem Inferior
    (re.compile(r"(?:it|that creature) doesn't untap during its controller's next untap step\.", re.I),
     lambda m: DoesntUntapNext()),  # Sleep of the Dead
    (re.compile(rf"put {_N} stun counters? on (?:it|that creature)\.", re.I), lambda m: PutStunCounters(_count(m[1]))),
    (re.compile(rf"put {_N} stun counters? on (?:this creature|{{self}})\.".replace("{self}", "CARDNAME"), re.I),
     lambda m: PutStunOnSource(_count(m[1]))),
    (re.compile(r"all creatures able to block target (creature) this turn do so\.", re.I), lambda m: LureThisTurn(m[1].lower())),
    (re.compile(rf"{_SELF} can attack this turn as though it didn't have defender\.", re.I), lambda m: AttackDespiteDefender()),
    (re.compile(r"target (creature) blocks this turn if able\.", re.I), lambda m: MustBlockThisTurn(m[1].lower())),
    (re.compile(rf"target (creature) blocks (?:this creature|{{self}}) this turn if able\.".replace("{self}", "CARDNAME"), re.I),
     lambda m: MustBlockThisTurn(m[1].lower(), source_only=True)),
    (re.compile(r"earthbend (\d+)\.", re.I), lambda m: Earthbend(int(m[1]))),  # Ba Sing Se
    (re.compile(rf"tap target {_PERMANENT_KIND} and put {_N} stun counters? on (?:it|that creature)\.", re.I),
     lambda m: [Tap(m[1].lower()), PutStunCounters(_count(m[2]))]),
    (re.compile(rf"put {_N} stun counters? on each of them\.", re.I), lambda m: PutStunOnEach(_count(m[1]))),
    (re.compile(rf"tap {_UP_TO} target {_PLURAL_KIND} and put {_N} stun counters? on each of them\.", re.I),
     lambda m: [*_up_to(Tap, m), PutStunOnEach(_count(m[4]))]),
    (re.compile(rf"tap one or two target {_PLURAL_KIND}\.", re.I),
     lambda m: [Tap(_PLURAL_KINDS[m[1].lower()] + _suffix(m[2])),
                Tap(_PLURAL_KINDS[m[1].lower()] + _suffix(m[2]), optional_target=True, distinct=True)]),
    (re.compile(rf"tap up to one target {_PERMANENT_KIND} and put {_N} stun counters? on it\.", re.I),
     lambda m: [Tap(m[1].lower(), optional_target=True), PutStunCounters(_count(m[2]))]),
    (re.compile(r"attach (?:it|this Equipment) to target ((?:legendary )?creature you control)\.", re.I),
     lambda m: Attach(m[1].lower())),  # Mithril Coat
    (re.compile(r"you may cast a spell with mana value (\d+|X) or less from your hand without paying its mana cost\.", re.I),
     lambda m: MayCastFromHandFree("X" if m[1] == "X" else int(m[1]))),  # Rishkar's Expertise; Electrodominance
    (re.compile(r"you may cast a spell from your hand with mana value less than or equal to that damage without paying its mana cost\.", re.I),
     lambda m: MayCastFromHandFree("X")),  # Buster Sword: X is the damage the trigger saw
    (re.compile(r"(?:you may )?cast an? (?:(instant or sorcery|noncreature) )?spell from your hand without paying its mana cost\.", re.I),
     lambda m: MayCastFromHandFree(None, (m[1] or "").lower())),  # Maelstrom Archangel; Omnispell Adept, Yue
    (re.compile(r"choose two target creature cards in your graveyard\. sacrifice a creature\. if you do, return the chosen cards to the "
                r"battlefield tapped\.", re.I), lambda m: SacrificeToReturnChosen()),  # Victimize
    (re.compile(r"choose target (creature(?: you control)?)\.", re.I), lambda m: ChooseTarget(m[1].lower())),
    (re.compile(r"draw that many cards\.", re.I), lambda m: Draw("X")),
    (re.compile(r"create that many (Treasure|Clue|Food) tokens\.", re.I), lambda m: CreateTokens("X", _NAMED_TOKENS[m[1].lower()])),  # Old Gnawbone
    (re.compile(r"create that many (\d+/\d+ [^.]+? creature tokens(?: with [^.]+)?)\.", re.I),  # Hornet Nest: the damage it was dealt
     lambda m: CreateTokens("X", made[1]) if (made := _token("a " + m[1].replace("tokens", "token", 1))) else None),
    (re.compile(r"until end of turn, target creature gains \"when this creature dies, return it to the battlefield tapped under its owner's "
                r"control with a \+1/\+1 counter on it\.\"", re.I), lambda m: GrantReturnWhenDies()),  # Undying Malice, Feign Death
    (re.compile(r"until end of turn, that creature gains \"when this creature dies, return it to the battlefield tapped under its owner's "
                r"control\.\"", re.I), lambda m: ReturnWhenItDiesThisTurn()),  # Malakir Rebirth
    (re.compile(r"search your library for up to X basic land cards, where X is the greatest power among creatures you control\. put those "
                r"cards onto the battlefield tapped, then shuffle\.", re.I),
     lambda m: [DefineX(Amount("greatest_power", "creature")), SearchForLands("X", (), "X", True, False)]),  # Traverse the Outlands
    (re.compile(r"put a \+1/\+1 counter on target (artifact creature) for each \+1/\+1 counter on (?:this creature|CARDNAME)\.", re.I),
     lambda m: [DefineX(Amount("source_counters", "+1/+1")), PutCounters("X", "+1/+1", m[1].lower())]),  # Modular
    (re.compile(r"proliferate twice\.", re.I), lambda m: Proliferate(2)),
    (re.compile(r"proliferate\.", re.I), lambda m: Proliferate()),
    (re.compile(r"proliferate (X) times\.", re.I), lambda m: Proliferate("X")),
    (re.compile(rf"target {_FIGHTER} fights (another )?target {_FIGHTER}\.", re.I),
     lambda m: [FightFirst(m[1].lower()), Fight(m[3].lower(), another=bool(m[2]))]),
    (re.compile(rf"target {_FIGHTER} fights up to one target {_FIGHTER}\.", re.I),  # Smell Fear
     lambda m: [FightFirst(m[1].lower()), Fight(m[2].lower(), optional_target=True)]),
    (re.compile(rf"target {_FIGHTER} deals damage equal to its power to (?:target {_FIGHTER}|(any target)"
                r"|target (creature or planeswalker (?:you don't control|an opponent controls)))\.", re.I),
     lambda m: [FightFirst(m[1].lower()), Fight("any" if m[3] else (m[2] or m[4]).lower(), one_sided=True)]),
    (re.compile(r"target creature you control deals damage equal to its power to each other creature and each opponent\.", re.I),
     lambda m: [FightFirst("creature you control"), PowerDamageToEachOther()]),
    # "It fights ...": the creature the sentence before it targeted (Primal Might, Epic Confrontation), or, with none, the source (Agatha's Champion)
    (re.compile(rf"(then )?(?:it|he|she|that creature|this creature) fights (up to one )?(other )?target {_FIGHTER}\.", re.I),
     lambda m: Fight(m[4].lower(), optional_target=bool(m[2]), follows=True, then=bool(m[1]), another=bool(m[3]))),  # "he ... other": Wolverine
    (re.compile(r"target player draws X cards plus an additional card for each time they've cast a commander from the command zone "
                r"this game\.", re.I), lambda m: TargetDrawXPlusCasts()),
    (re.compile(r"you gain (\d+) life for each creature destroyed this way\.", re.I), lambda m: _LifeForEachDestroyed(int(m[1]))),  # Fumigate
    (re.compile(r"choose a creature type\. (?:(draw) a card for each permanent you control of that type|(destroy) all creatures that aren't of "
                r"the chosen type|return all creatures that aren't of the chosen type to their owners' hands)\.", re.I),
     lambda m: ChosenTypeEffect("draw" if m[1] else "destroy" if m[2] else "bounce")),  # Distant Melody, Kindred Dominance, Raise the Palisade
    (re.compile(r"choose a creature type\. for each creature you control of the chosen type, create a token that's a copy of that creature\. "
                r"those tokens gain haste\. exile them at the beginning of the next end step\.", re.I), lambda m: CopyEachOfChosenType()),  # Kindred Charge
    (re.compile(r"choose up to two target creatures you don't control\. for each of those creatures, create a token that's a copy of that "
                r"creature\. those tokens gain haste\. exile them at the beginning of the next end step\.", re.I),  # Hate Mirage
     lambda m: [CopyToken("creature you don't control", optional_target=True, distinct=n > 0, haste=True, exile_at_end=True) for n in range(2)]),
    (re.compile(r"add \{([WUBRGC])\} or \{([WUBRGC])\} for each permanent destroyed this way\.", re.I),
     lambda m: _ManaForEachDestroyed(frozenset({m[1].upper(), m[2].upper()}))),
    (re.compile(r"add \{([WUBRGC])\} for each tapped land your opponents control\.", re.I),
     lambda m: AddManaPerTappedLand(m[1].upper())),
    (re.compile(r"creatures you control have base power and toughness X/X until end of turn\.", re.I), lambda m: SetBaseEachX()),
    (re.compile(r"each creature deals damage to itself equal to its power\.", re.I), lambda m: EachDamagesItself()),
    (re.compile(rf"each creature deals {_N_FIXED} damage to its controller\.", re.I), lambda m: EachCreatureDamagesItsController(_number(m[1]))),
    (re.compile(rf"target player draws {_N_FIXED} cards, then discards {_N_FIXED} cards\.", re.I),
     lambda m: TargetDrawDiscard(_number(m[1]), _number(m[2]))),
    (re.compile(rf"target player mills {_N_FIXED} cards, then you return an? {_CARD_TYPE} from your graveyard to your hand\.", re.I),
     lambda m: TargetMillThenReturn(_number(m[1]), _card_kind(m[2]))),
    (re.compile(r"you gain half X life and draw half X cards\. round down each time\.", re.I),
     lambda m: [GainLife("hX"), Draw("hX")]),
    (re.compile(r"populate\.", re.I), lambda m: Populate()),
    (re.compile(r"(?i:put) an? ((?:[A-Z][a-z]+(?:, (?:or )?| or ))*[A-Z][a-z]+) (?i:creature card from your hand onto the "
                r"battlefield tapped and attacking that opponent\.)"),
     lambda m: PutAttackingFromHand(tuple(re.findall(r"[A-Z][a-z]+", m[1])))),
    (re.compile(rf"{_SELF} becomes prepared\.", re.I), lambda m: BecomePrepared()),
    (re.compile(rf"transform {_SELF}\.", re.I), lambda m: Transform()),
    (re.compile(r"you may remove those counters and transform it\.", re.I), lambda m: MayRemoveCountersTransform()),  # Primal Amulet
    (re.compile(r"look at the top card of your library\. you may reveal that card\. if an instant or sorcery card is revealed this way, "
                r"transform this creature\.", re.I), lambda m: RevealTopTransform()),  # Delver of Secrets
    (re.compile(rf"exile {_SELF}, then return it to the battlefield transformed under your control\.", re.I), lambda m: ReturnTransformed()),
    (re.compile(rf"return it to the battlefield( tapped)? and transformed under (?:its owner's|your) control\.", re.I),
     lambda m: ReturnTransformed(dies=True, tapped=m[1] is not None)),
    (re.compile(rf"exile {_SELF}\. return it to the battlefield( tapped)? under its owner's control at the beginning of the next end step\.", re.I),
     lambda m: FlickerSelf(False, end_step=True, tapped=bool(m[1]))),  # Nezahal, Primal Tide
    (re.compile(r"return it to the battlefield transformed under (?:its owner's|your) control at the beginning of the next end step\.", re.I),
     lambda m: ReturnTransformed(dies=True, end_step=True)),
    (re.compile(r"conjure a card named (.+?) onto the battlefield\.", re.I), lambda m: Conjure(m[1])),
    (re.compile(r"tap enchanted creature\.", re.I), lambda m: TapEnchanted()),
    (re.compile(r"untap enchanted creature\.", re.I), lambda m: TapEnchanted(untap=True)),  # Freed from the Real
    (re.compile(r"tap enchanted creature\. It becomes unprepared\.", re.I), lambda m: TapEnchanted(unprepare=True)),
    (re.compile(r"until end of turn, whenever you tap a mountain for mana, add an additional \{R\}\.", re.I),
     lambda m: ExtraMountainMana()),
    (re.compile(r"until end of turn, any time you could activate a mana ability, you may pay 1 life\. If you do, add \{C\}\.",
                re.I), lambda m: PayLifeForMana()),
    (re.compile(rf"whenever that creature deals combat damage to a player this combat, ({_SELF} becomes prepared)\.", re.I),
     lambda m: WhenThatDealsCombatDamage(BecomePrepared())),
    (re.compile(r"each creature you control becomes prepared\.", re.I), lambda m: PrepareEach()),
    (re.compile(r"target (creature(?: that attacked this turn)?) becomes (prepared|unprepared)\.", re.I),
     lambda m: TargetPrepared(m[1].lower(), m[2].lower() == "prepared")),
    (_COPY_TOKEN, _copy_token),
    (re.compile(r"for each (token|artifact|creature|nontoken creature|creature token|enchantment|land|permanent) you control( that entered this turn)?, "
                r"create a token that's a copy of (?:it|that (?:creature|permanent|artifact|token))(?:, except (.+))?\.", re.I),  # Ocelot Pride
     lambda m: CopyEachToken(m[1].lower() + " you control", c, entered_this_turn=bool(m[2]))
     if (c := _copy_changes(m[3]) if m[3] else CopyChanges()) else None),
    (re.compile(r"(?:that creature|it)'s controller creates a token that's a copy of (?:that creature|it)\.", re.I),
     lambda m: CopySubjectForItsController()),  # Bramble Sovereign
    (re.compile(r"exile (?:that card|it)\. If you do, return each other card exiled with this artifact to its owner's graveyard\.", re.I),
     lambda m: ImprintDead()),  # Mimic Vat
    (re.compile(r"create a token that's a copy of a card exiled with this artifact\.", re.I), lambda m: CopyExiledWith()),  # Mimic Vat
    (re.compile(r"exile target nonland permanent\. Each player other than its controller creates a token that's a copy of it\.", re.I),
     lambda m: ExileOthersCopy()),  # Fractured Identity
    (re.compile(r"create (a token that's a copy|two tokens that are copies) of the sacrificed creature\.", re.I),  # Cleaver Skaab
     lambda m: CopySacrificed(1 if m[1].startswith("a ") else 2)),
    (re.compile(r"for each creature target player controls, create a token that's a copy of that creature\.", re.I),
     lambda m: CopyEachOfTargetPlayer()),  # Clone Legion
    (re.compile(rf"create a token that's a copy of {_SELF}, tapped and attacking\.", re.I), lambda m: CopyTokenAttacking()),
    (re.compile(r"that attacking player creates a tapped (.+? creature token(?: with [a-z, ]+)?) that's attacking that opponent\.",
                re.I), lambda m: _attacker_token("a " + m[1])),
    (re.compile(r"put one of them into your hand, put one of them on the bottom of your library, and exile one of them\.",
                re.I), lambda m: _SplitTop()),
    (re.compile(r"you may play the exiled card this turn\.", re.I), lambda m: _PlayTheExiledCard()),
    (re.compile(r"its controller manifests the top card of their library\.", re.I), lambda m: TargetControllerManifests()),
    (re.compile(r"manifest dread(?: (twice))?\.", re.I), lambda m: ManifestDread(2 if m[1] else 1)),
    (re.compile(rf"manifest dread, then attach {_SELF} to that creature\.", re.I), lambda m: ManifestDread(attach=True)),
    (re.compile(rf"manifest dread, then put {_N_FIXED} \+1/\+1 counters? on that creature\.", re.I), lambda m: ManifestDread(counters=_number(m[1]))),
    (re.compile(rf"shuffle your library\. as many times as you choose, you may exile the top card of your library\. if the "
                rf"total mana value of the cards exiled this way is {_N_FIXED} or less, you may cast any number of spells from among "
                r"those cards without paying their mana costs\.", re.I), lambda m: DanceWithCalamity(_number(m[1]))),
    (re.compile(r"target (player|opponent) loses half their life, rounded (up|down)\.", re.I),
     lambda m: TargetLoseHalfLife(m[1].lower(), m[2].lower() == "up")),
    (re.compile(rf"double the number of each kind of counter on any number of target {_PERMANENT_KIND}s\.", re.I),
     lambda m: DoubleAllCountersOnTargets(m[1].lower())),
    (re.compile(rf"double the number of {_COUNTER} on target {_PERMANENT_KIND}\.", re.I),
     lambda m: DoubleCountersOnTarget(_counter_name(m[1]), m[2].lower())),
    (re.compile(r"look at the top card of your library\. if it's an? (creature )?card of the chosen type, you may reveal it and put it "
                r"into your hand\.", re.I), lambda m: LookTopTakeChosen(bool(m[1]))),
    (re.compile(rf"return {_SELF} to the battlefield( tapped)?( under its owner's control)?\.", re.I),
     lambda m: ReturnSelfToBattlefield(tapped=bool(m[1]))),
    (re.compile(r"search your library for a ([A-Z][a-z]+) card and put it onto the battlefield tapped\. Then if an opponent controls "
                r"more lands than you, repeat this process once\. If you search your library this way, shuffle\.", re.I),
     lambda m: SearchLandWhileBehind(m[1].capitalize())),
    (re.compile(rf"(?:you may )?put an? {_CARD_TYPE} from your hand onto the battlefield( tapped)?\.", re.I),
     lambda m: PutFromHand(_card_kind(m[1]), bool(m[2]))),
    (re.compile(rf"return an? {_CARD_TYPE} from your graveyard to your hand\.", re.I),
     lambda m: ReturnChosen(_card_kind(m[1]), "hand")),
    (re.compile(r"take an extra turn after this one\.", re.I), lambda m: ExtraTurn()),
    (re.compile(r"take two extra turns after this one\.", re.I), lambda m: ExtraTurn(2)),  # Teferi, Master of Time
    (re.compile(r"target player takes two extra turns after this one\.", re.I), lambda m: TargetExtraTurn(count=2)),  # Time Stretch
    (re.compile(r"you become the monarch\.", re.I), lambda m: BecomeMonarch()),
    (re.compile(rf"return (?:{_SELF}|this card) to its owner's hand\.", re.I), lambda m: ReturnSelfToHand()),
    (re.compile(rf"put {_SELF} on the bottom of its owner's library\.", re.I), lambda m: PutSelfOnLibraryBottom()),  # Murderous Rider
    (re.compile(r"tap all creatures your opponents control\.", re.I), lambda m: TapAll()),
    (re.compile(r"tap all creatures target player controls\.", re.I), lambda m: TapAll("player")),  # Naya Charm
    (re.compile(r"investigate\.", re.I), lambda m: CreateTokens(1, CLUE)),
    (re.compile(rf"{_VOTE_PREFIX}starting with you, each player votes for (\w+) or (\w+)\.", re.I),
     lambda m: VoteStart((m[1].lower(), m[2].lower()))),
    (re.compile(rf"{_VOTE_PREFIX}starting with you, each player votes for a nonland permanent you don't control\.", re.I),
     lambda m: VoteStart(None)),
    (re.compile(r"exile each permanent with the most votes or tied for most votes\.", re.I),
     lambda m: ExileMostVoted()),
    (re.compile(r"for each (\w+) vote, (.+)\.", re.I), lambda m: _vote_outcome("each", m[1], m[2], False)),
    (re.compile(r"(.+?) for each (\w+) vote and (.+?) for each (\w+) vote\.", re.I),
     lambda m: _two_vote_outcomes(m[1], m[2], m[3], m[4])),
    (re.compile(r"if (\w+) gets more votes( or the vote is tied)?, (.+)\.", re.I),
     lambda m: _vote_outcome("more", m[1], m[3], bool(m[2]))),
    (re.compile(r"you take the initiative\.", re.I), lambda m: TakeInitiative()),
    (re.compile(r"target player takes an extra turn after this one\.", re.I), lambda m: TargetExtraTurn()),
    (re.compile(r"after this (?:main )?phase, there is an additional combat phase( followed by an additional main phase)?\.",
                re.I), lambda m: ExtraCombat(bool(m[1]))),
    (re.compile(r"untap all creatures that attacked this turn\.", re.I), lambda m: UntapCreatures("attacked")),
    (re.compile(r"untap all creatures you control\.", re.I), lambda m: UntapCreatures("yours")),
    (re.compile(r"untap all (artifacts|lands|permanents|enchantments|nonland permanents) you control\.", re.I),
     lambda m: UntapAll(_PLURAL_KINDS[m[1].lower()])),
    (re.compile(rf"untap (another )?target {_PERMANENT_KIND}\.", re.I), lambda m: Untap(m[2].lower(), bool(m[1]))),
    (re.compile(rf"untap up to one target {_PERMANENT_KIND}\.", re.I), lambda m: Untap(m[1].lower(), optional_target=True)),
    (re.compile(rf"untap {_UP_TO} target {_PLURAL_KIND}\.", re.I), lambda m: _up_to(Untap, m)),
    (re.compile(r"untap two other target legendary creatures\.", re.I),  # Ioreth of the Healing House
     lambda m: [Untap("legendary creature", another=True, distinct=n > 0) for n in range(2)]),
    (re.compile(rf"untap (?:it|{_SELF})\.", re.I), lambda m: UntapSource()),
    (re.compile(r"goad target (creature(?: that player controls)?)\.", re.I), lambda m: Goad(m[1].lower())),  # Grenzo: the player dealt damage
    (re.compile(r"goad (?:all creatures you don't control|each creature your opponents control)\.", re.I),
     lambda m: GoadAll()),
    (re.compile(rf"mill {_N} cards?\.", re.I), lambda m: Mill(_count(m[1]), "you")),
    (re.compile(rf"discard {_N} cards?( at random)?\.", re.I), lambda m: Discard(_count(m[1]), "you", bool(m[2]))),
    (re.compile(r"discard your hand\.", re.I), lambda m: Discard(None, "you")),
    (re.compile(rf"each (opponent|player) discards {_N} cards?( at random)?\.", re.I),
     lambda m: Discard(_count(m[2]), "each " + m[1].lower(), bool(m[3]))),
    (re.compile(r"each (opponent|player) discards their hand\.", re.I), lambda m: Discard(None, "each " + m[1].lower())),
    (re.compile(rf"target (player|opponent) discards {_N} cards?( at random)?\.", re.I),
     lambda m: TargetDiscard(_count(m[2]), m[1].lower(), bool(m[3]))),
    (re.compile(rf"each player draws {_N} cards?\.", re.I), lambda m: EachDraw(_count(m[1]))),
    (re.compile(r"each player discards their hand, then draws cards equal to the greatest number of cards a player "
                r"discarded this way\.", re.I), lambda m: DiscardHandsDrawGreatest()),
    (re.compile(rf"each player discards their hand, then draws {_N} cards?\.", re.I),
     lambda m: [Discard(None, "each player"), EachDraw(_count(m[1]))]),
    (re.compile(rf"draw {_N} cards?, then discard {_N} cards?\.", re.I),
     lambda m: [Draw(_count(m[1])), Discard(_count(m[2]), "you")]),
    (re.compile(rf"when you discard one or more nonland cards this way, tap up to that many target {_PLURAL_KIND} and put a stun "
                r"counter on each of them\.", re.I),
     lambda m: _StunPerNonlandDiscard(_PLURAL_KINDS[m[1].lower()] + _suffix(m[2]))),  # Seasoned Cryomancer
    (re.compile(rf"discard {_N} cards?, then draw {_N} cards?\.", re.I),
     lambda m: [Discard(_count(m[1]), "you"), Draw(_count(m[2]))]),
    (re.compile(r"(?:target (player|opponent)|that player) reveals their hand\.", re.I), lambda m: RevealHand(m[1] and m[1].lower())),
    (re.compile(r"target (player|opponent) reveals their hand and you choose a nonland card from it\.", re.I),
     lambda m: [RevealHand(m[1].lower()), ChooseFromHand(("land",), None)]),  # Mesmeric Fiend
    (re.compile(r"target player reveals cards from the top of their library until they reveal a land card, then puts those cards into "
                r"their graveyard\.", re.I), lambda m: MillUntilLand()),  # Balustrade Spy
    (re.compile(r"you choose an? ((?:non[a-z]+(?:, non[a-z]+)*) )?card(?: with mana value (\d+) or less)? from it"
                r"(?: with mana value (\d+) or less)?\.", re.I),
     lambda m: ChooseFromHand(tuple(w.strip(",") for w in m[1].lower().replace("non", "").split()) if m[1] else (),
                              int(m[2] or m[3]) if m[2] or m[3] else None)),
    (re.compile(r"choose target opponent\. If they lost life this turn, they reveal their hand, you choose a nonland card from it, and "
                r"they discard that card\. Otherwise, they discard a card\.", re.I), lambda m: DiscardByLifeLoss()),  # Thought-Stalker Warlock
    (re.compile(r"you choose an artifact or creature card from it\.", re.I),
     lambda m: ChooseFromHand((), None, ("artifact", "creature"))),  # Intimidation Tactics
    (re.compile(r"(?:that player discards|they discard) that card\.", re.I), lambda m: DiscardChosen()),  # "They": Stinging Vitriol
    (re.compile(r"exile that card\.", re.I), lambda m: ExileChosen()),  # Intimidation Tactics (only after a choice from a hand)
    (re.compile(r"you choose a nonland card from it and exile that card\.", re.I), lambda m: [ChooseFromHand(("land",), None), ExileChosen()]),
    (re.compile(rf"each (opponent|player) mills {_N} cards?\.", re.I),
     lambda m: Mill(_count(m[2]), "each " + m[1].lower())),
    (re.compile(rf"target (player|opponent) mills {_N} cards?\.", re.I),
     lambda m: TargetMill(_count(m[2]), m[1].lower())),
    (re.compile(r"target (player|opponent) mills that many cards\.", re.I), lambda m: TargetMill("X", m[1].lower())),  # Mindcrank: the life lost
    (re.compile(r"target (player|opponent) mills half their library, rounded down\.", re.I),  # Traumatize, Jidoor
     lambda m: TargetMill("half", m[1].lower())),
    (re.compile(rf"destroy all {_MASS_FILTERED}\.", re.I), lambda m: _mass_effect(DestroyAll, m)),
    (re.compile(r"destroy all (non-)?((?-i:[A-Z][a-z]+)) creatures\.", re.I),  # Crux of Fate: "all Dragon creatures", "all non-Dragon creatures"
     lambda m: DestroyAll(f"{m[1] or ''}{m[2]} creature")),
    (re.compile(r"destroy all creatures you don't control and all planeswalkers you don't control\.", re.I),  # In Garruk's Wake
     lambda m: [DestroyAll("creature you don't control"), DestroyAll("planeswalker you don't control")]),
    (re.compile(r"(?:they|it|a creature destroyed this way) can't be regenerated\.", re.I), lambda m: CannotRegenerate()),
    (re.compile(rf"regenerate target {_PERMANENT_KIND}\.", re.I), lambda m: Regenerate(m[1].lower())),
    (re.compile(rf"regenerate {_SELF}\.", re.I), lambda m: RegenerateSource()),
    (re.compile(r"regenerate each creature you control\.", re.I), lambda m: RegenerateEach()),
    (re.compile(rf"harness {_SELF}\.", re.I), lambda m: Harness()),  # The Mind Stone
    (re.compile(rf"{_SELF} becomes an? (legendary )?Equipment artifact named ([^.]+)\. If you do, it gains equip "
                r'(\{[^}]+\}) and "(Equipped creature gets [+-]\d+/[+-]\d+)" and loses all other abilities\.', re.I),
     lambda m: BecomeCard(Card(name=m[2], type_line=f"{'Legendary ' if m[1] else ''}Artifact — Equipment",
                              oracle_text=f"Equip {m[3]}\n{m[4]}."))),  # The Irencrag
    (re.compile(rf"exile all {_MASS_FILTERED} until {_SELF} leaves the battlefield\.", re.I),  # Pinnacle Starcage
     lambda m: replace(_mass_effect(ExileAll, m), until_leaves=True)),
    (re.compile(rf"put each card exiled with {_SELF} into its owner's graveyard, then create (an? .+ creature token) for each card put "
                r"into a graveyard this way\.", re.I),
     lambda m: PutLinkedExileIntoGraveyards(made[1]) if (made := _token(m[1])) else None),
    (re.compile(rf"exile all {_MASS_FILTERED}\.", re.I), lambda m: _mass_effect(ExileAll, m)),
    (re.compile(rf"{_SELF} deals {_N} damage to each (creature you don't control|creature your opponents control|creature and planeswalker your opponents control"
                rf"|creature|opponent|player)(?: {_RESTRICTION})?(?: and each (opponent|player))?\.", re.I), _damage_each),
    (re.compile(rf"{_SELF} deals {_N} damage to each opponent and each creature( and planeswalker)? they control\.", re.I),  # Tectonic Hazard
     lambda m: DamageEach(_count(m[1]), "opponents and planeswalkers" if m[2] else "opponents", "opponents")),
    (re.compile(r"(?:each (opponent|player) gets|each (opponent|player) gets) (a|one|two|three) poison counters?\.", re.I),
     lambda m: GivePoison((m[1] or m[2]).lower(), _number(m[3]))),
    (re.compile(r"they get that many poison counters\.", re.I), lambda m: PlayerGetsPoison("X")),  # Etali, Primal Sickness: the damaged player
    (re.compile(r"that player gets a poison counter\.", re.I), lambda m: PlayerGetsPoison(1)),  # Swamp Mosquito: the player attacked
    (re.compile(r"if target (player|opponent) has fewer than (nine|ten) poison counters, they get a number of poison counters equal to "
                r"the difference\.", re.I), lambda m: PoisonUpTo({"nine": 9, "ten": 10}[m[2].lower()], m[1].lower())),  # Vraska, Betrayal's Sting
    (re.compile(r"target artifact or creature loses all abilities and becomes a green Elk creature with base power and toughness 3/3\.",
                re.I), lambda m: BecomeElk()),  # Oko, Thief of Crowns
    (re.compile(r"exchange control of target artifact or creature you control and target creature an opponent controls with power 3 or "
                r"less\.", re.I), lambda m: [ExchangeFirst(), ExchangeControl()]),  # Oko, Thief of Crowns
    (re.compile(r"choose up to two target creatures\. Until your next turn, whenever either of those creatures deals combat damage, you "
                r"draw a card\.", re.I), lambda m: [WatchCombatDamage(), WatchCombatDamage(distinct=True)]),  # Tamiyo, Field Researcher
    # Tamiyo, Field Researcher; Frost Breath: "They"/"Those creatures" are the targets just tapped (CR 502.3: the next untap step only)
    (re.compile(r"tap up to two target (nonland permanent|creature)s( you don't control)?\. (They|Those creatures) don't untap during their "
                r"controller's next untap step\.", re.I),
     lambda m: None if (m[3].lower() == "they") != (m[1] == "nonland permanent") else
     [Tap(m[1] + (m[2] or ""), optional_target=True, skip_untap=True),
      Tap(m[1] + (m[2] or ""), distinct=True, optional_target=True, skip_untap=True)]),
    (re.compile(r'target creature becomes a Treasure artifact with "\{T\}, Sacrifice this artifact: Add one mana of any color" and loses all '
                r"other card types and abilities\.", re.I), lambda m: BecomeTreasure()),  # Vraska, Betrayal's Sting
    (re.compile(r"target (player|opponent) gets (a|one|two|three) poison counters?\.", re.I),  # Venerated Rotpriest
     lambda m: TargetGetsPoison(_count(m[2]), m[1].lower())),
    (re.compile(r"then each creature your opponents control gets -1/-1 until end of turn for each poison counter its controller has\.", re.I),
     lambda m: PoisonShrinksOpponentsCreatures()),
    (re.compile(rf"each (opponent|player) sacrifices (a|an) {_SACRIFICE_KIND} of their choice and gets a poison counter\.", re.I),  # Vraska's Fall
     lambda m: [EachSacrifices(m[1].lower(), m[3].lower(), 1), GivePoison(m[1].lower())]),
    (re.compile(r"each opponent sacrifices a creature of their choice\. If evidence was collected, instead each opponent sacrifices a "
                r"creature with the greatest power among creatures they control\.", re.I),
     lambda m: EachSacrifices("opponent", "creature", 1, greatest_if_evidence=True)),  # Extract a Confession
    (re.compile(rf"each (opponent|player) sacrifices (a|an|one|two|three) {_SACRIFICE_KIND}"
                r"( with the greatest power among creatures they control)?\.", re.I),
     lambda m: EachSacrifices(m[1].lower(), m[3].lower(), _count(m[2]), bool(m[4])) if m[4] is None or m[3].lower() == "creature" else None),
    (re.compile(rf"each (opponent|player) sacrifices (two|three|four|five) {_SACRIFICE_PLURAL}\.", re.I),
     lambda m: EachSacrifices(m[1].lower(), _PLURAL_SACRIFICE[m[3].lower()], _count(m[2]))),
    (re.compile(rf"each (opponent|player) sacrifices all {_SACRIFICE_PLURAL} they control\.", re.I),
     lambda m: EachSacrifices(m[1].lower(), _PLURAL_SACRIFICE[m[2].lower()], None)),
    (re.compile(rf"sacrifice all {_SACRIFICE_PLURAL} you control\.", re.I),
     lambda m: SacrificeAll(_PLURAL_SACRIFICE[m[1].lower()])),
    (re.compile(r"for each (creature|permanent) (?:destroyed|exiled) this way, its controller creates (.+)\.(\"?)", re.I),
     lambda m: _gift(_GiftMatch(m[2], m[3]))),
    (re.compile(r"(?:then )?create (.+) for each nontoken creature you controlled that was destroyed this way\.(\"?)", re.I),
     lambda m: _gift(_GiftMatch(m[1], m[2]), who="you", nontoken=True)),
    (re.compile(r"each player creates (.+) and puts a number of \+1/\+1 counters on it equal to the total power of (?:the )?"
                r"creatures they controlled that were exiled this way\.(\"?)", re.I),
     lambda m: _gift(_GiftMatch(m[1], m[2]), who="each player", power_counters=True)),
    (re.compile(r"sacrifice a creature\.", re.I), lambda m: SacrificeCreature()),
    (re.compile(r"sacrifice another (permanent|creature|artifact|land|nonland permanent)\.", re.I), lambda m: SacrificeAnother(m[1].lower())),  # Korvold
    (re.compile(rf"(?:you )?sacrifice (a|an|one|two|three) {_SACRIFICE_KIND}\.", re.I),
     lambda m: EachSacrifices("you", m[2].lower(), _count(m[1]))),
    (re.compile(r"(?:you )?sacrifice (a|an) (food|treasure|clue) token\.", re.I),  # The Cabbage Merchant: these are always tokens
     lambda m: EachSacrifices("you", m[2].lower(), 1)),
    (re.compile(rf"(?:you )?sacrifice (two|three|four|five) {_SACRIFICE_PLURAL}\.", re.I),
     lambda m: EachSacrifices("you", _PLURAL_SACRIFICE[m[2].lower()], _count(m[1]))),
    (re.compile(rf"sacrifice {_SELF} unless you return an untapped ({_LAND_TYPE}) you control to its owner's hand\.", re.I),
     lambda m: SacrificeUnlessReturnLand(m[1].capitalize())),
    (re.compile(rf"sacrifice {_SELF} unless you pay ((?:\{{[0-9WUBRGC]+\}})+)\.", re.I), lambda m: SacrificeUnlessPay(m[1])),
    (re.compile(r"you may play the exiled card without paying its mana cost if (.+)\.", re.I),
     lambda m: PlayExiledCard(c) if (c := _condition(m[1])) else None),
    (re.compile(r"Let X be (.+)\."), lambda m: DefineX(a) if (a := _amount(m[1])) else None),
    (re.compile(rf"target (player|opponent) sacrifices an? {_SACRIFICE_KIND}\.", re.I),
     lambda m: TargetSacrifices(m[1].lower(), m[2].lower())),
    (re.compile(rf"{_SELF} also deals {_N_FIXED} damage to that creature's controller\.", re.I), lambda m: DamageTargetsController(_number(m[1]))),
    (re.compile(r"target (player|opponent) sacrifices a creature with the greatest power among creatures they control\.", re.I),
     lambda m: TargetSacrifices(m[1].lower(), greatest=True)),
    (re.compile(r"exile target player's graveyard\.", re.I), lambda m: ExileGraveyard()),
    (re.compile(rf"target (player|opponent) exiles an? {_SACRIFICE_KIND} they control( and their graveyard)?\.", re.I),  # Strategic Betrayal
     lambda m: TargetExiles(m[1].lower(), m[2].lower(), graveyard=bool(m[3]))),
    (re.compile(rf"put a ({_COUNTER}) on each of up to (two|three) target creatures\.", re.I),  # Elegant Rotunda
     lambda m: [PutCounters(1, _counter_name(m[2]), "creature", optional_target=True, distinct=n > 0) for n in range(_number(m[3]))]),
    (re.compile(rf"put {_N} {_COUNTER} on up to one target ((?:tapped )?creature)\.", re.I),  # Gideon, Ally of Zendikar's kin; "tapped": Cryogen Relic
     lambda m: PutCounters(_count(m[1]), _counter_name(m[2]), m[3].lower(), optional_target=True)),
    (re.compile(rf"put {_N} {_COUNTER} on target {_PERMANENT_KIND}\.", re.I),
     lambda m: PutCounters(_count(m[1]), _counter_name(m[2]), m[3].lower())),
    (re.compile(rf"put {_N} {_COUNTER} on target (attacking creature with lesser power)\.", re.I),  # Mentor
     lambda m: PutCounters(_count(m[1]), _counter_name(m[2]), m[3].lower())),
    (re.compile(rf"distribute {_N} {_COUNTER} among (?:one or two|one, two, or three|up to {_N}|any number of) (other )?(?:target )?"
                r"creatures( you control)?\.", re.I),
     lambda m: DistributeCounters(_count(m[1]), _counter_name(m[2]), "creature" + (" you control" if m[5] else ""), another=m[4] is not None)),
    (re.compile(rf"put {_N} {_COUNTER} on another target {_PERMANENT_KIND}\.", re.I),
     lambda m: PutCounters(_count(m[1]), _counter_name(m[2]), m[3].lower(), another=True)),
    (re.compile(rf"(?:you may )?remove an? {_COUNTER} from {_SELF}\. If you do, (put .+ on each other creature you control\.)", re.I),
     lambda m: RemoveCounterFromSourceThen(_counter_name(m[1]), e) if (e := _template(m[2])) is not None else None),  # Guiding Hydra
    (re.compile(rf"put {_N} {_COUNTER} on each creature you control and a loyalty counter on each planeswalker you control\.", re.I),
     lambda m: [PutCountersOnEach(_count(m[1]), _counter_name(m[2])), LoyaltyOnEach()]),  # Brokers Ascendancy
    (re.compile(rf"put {_N} {_COUNTER} on each other creature you control\.", re.I),  # Guiding Hydra
     lambda m: PutCountersOnEach(_count(m[1]), _counter_name(m[2]), other=True)),
    (re.compile(rf"put {_N} {_COUNTER} on each creature target player controls\.", re.I),  # Practiced Offense
     lambda m: PutCountersOnEach(_count(m[1]), _counter_name(m[2]), target="player")),
    (re.compile(rf"target (creature(?: you control)?) gains your choice of ([a-z ]+?) or ([a-z ]+?) until end of turn\.", re.I),
     lambda m: GainChosenKeyword((m[2].lower(), m[3].lower()), m[1].lower())),  # Practiced Offense
    (re.compile(rf"put {_N} {_COUNTER} on each creature\.", re.I), lambda m: PutCountersOnEach(_count(m[1]), _counter_name(m[2]), everyone=True)),  # Soul Snuffers
    (re.compile(rf"put {_N} {_COUNTER} on each attacking creature you control\.", re.I),  # Drana, Liberator of Malakir
     lambda m: PutCountersOnEach(_count(m[1]), _counter_name(m[2]), attacking=True)),
    (re.compile(rf"put {_N} {_COUNTER} on each creature your opponents control\.", re.I),  # Archfiend of Ifnir
     lambda m: PutCountersOnEach(_count(m[1]), _counter_name(m[2]), opponents=True)),
    (re.compile(rf"put {_N} {_COUNTER} on each (creature|(?-i:[A-Z][a-z]+)(?: creature)?|artifact creature) you control\.", re.I),
     lambda m: PutCountersOnEach(_count(m[1]), _counter_name(m[2]), "" if m[3].lower() == "creature" else m[3].removesuffix(" creature").capitalize())),
    (re.compile(rf"put a {_COUNTER} on each (?:(white|blue|black|red|green) )?creature that entered this turn\.", re.I),
     lambda m: PutCountersOnEntered(_counter_name(m[1]), _COLOR_WORDS[m[2].lower()] if m[2] else "")),
    (re.compile(rf"put {_N} {_COUNTER} on {_SELF}\.", re.I),
     lambda m: PutCountersOnSource(_count(m[1]), _counter_name(m[2]))),
    (re.compile(rf"put {_N} \+1/\+1 counters? on it and it gains {_KEYWORDS} until end of turn\.", re.I),  # First Day of Class
     lambda m: [PutCountersOnSource(_count(m[1]), "+1/+1"), PumpSource(Modifier(keywords=_keyword_list(m[2])))]),
    (re.compile(rf"put {_N} {_COUNTER} and {_N} {_COUNTER} on {_SELF}\.", re.I),  # Captain Marvel, Quicksilver
     lambda m: [PutCountersOnSource(_count(m[1]), _counter_name(m[2])), PutCountersOnSource(_count(m[3]), _counter_name(m[4]))]),
    (re.compile(r"choose a land card name\.", re.I), lambda m: ChooseCardName("land")),  # Petrified Hamlet
    (re.compile(r"learn\.", re.I), lambda m: Learn()),  # First Day of Class
    (re.compile(r'at the beginning of the next end step, if any of those cards remain exiled, put them into your graveyard, then create '
                r'(an? [^.]+? creature token) for each card put into your graveyard this way\. Those tokens have ("[^"]+")\.?', re.I),
     lambda m: _LeftoversToGraveyard(made[1]) if (made := _token(f"{m[1]} with {m[2]}")) else None),  # Glimpse the Impossible
    (re.compile(r"draw a card\. If this spell wasn't cast from your hand, draw two cards instead\.", re.I),
     lambda m: DrawUnlessFromHand(1, 2)),  # Twinned Vision
    (re.compile(r"counter target spell if its mana value is (\d+) or less\. If this spell was kicked, counter that spell if its mana "
                r"value is (\d+) or less instead\.", re.I),
     lambda m: Counter(if_mv_at_most=int(m[1]), kicked_mv_at_most=int(m[2]))),  # Prohibit
    (re.compile(r"each attacking creature doesn't untap during its controller's next untap step\.", re.I),
     lambda m: AttackersDontUntapNext()),  # Tangle
    (re.compile(r"prevent all damage that would be dealt by creatures this turn\.", re.I), lambda m: PreventAllCreatureDamage()),  # Ethereal Haze
    (re.compile(r"search your library for an instant card or a card with flash, reveal it, put it into your hand, then shuffle\.", re.I),
     lambda m: SearchLibrary("instant or flash", "hand", True)),  # Mystical Teachings
    (re.compile(r"target player shuffles their graveyard into their library\.", re.I), lambda m: TargetShufflesGraveyard()),  # Blessed Respite
    (re.compile(r"shuffle (?:this artifact|CARDNAME) and your graveyard into their owner's library\.", re.I),
     lambda m: ShuffleSelfAndGraveyard()),  # Elixir of Immortality
    (re.compile(r"you shuffle up to (\w+) cards from your graveyard into your library\.", re.I),
     lambda m: ShuffleFromGraveyard(_number(m[1]))),  # Stream of Thought
    (re.compile(r"each player who controls a permanent named CARDNAME draws a card\.", re.I), lambda m: EachWithNamedDraws()),  # Bonder's Ornament
    (re.compile(r"you get ((?:\{E\})+)\.", re.I), lambda m: GetEnergy(m[1].count("{E}"))),  # Inventor's Axe
    (re.compile(rf"put {_N} {_COUNTER} on {_SELF} and it becomes renowned\.", re.I),  # Renown
     lambda m: [PutCountersOnSource(_count(m[1]), _counter_name(m[2])), BecomeRenowned()]),
    (re.compile(rf"(?i:target) {_PERMANENT_KIND} gains protection from the color of your choice until end of turn\."),
     lambda m: GrantProtection(m[1].lower())),
    (re.compile(rf"(?i:{_SELF}) gains protection from the color of your choice until end of turn\."),
     lambda m: GrantProtection(on_source=True)),
    (re.compile(rf"(?i:(?:another )?target) {_PERMANENT_KIND} {_CHANGE}"),
     lambda m: Pump(_modifier(m, 2), m[1].lower(), distinct=(another := m[0].lower().startswith("another")), another=another)),  # Heliod,
    # Sun-Crowned: "Another target ..." (not the source; in a spell, not the creature an earlier sentence targeted: Consume Strength)
    (re.compile(r"choose artifact or enchantment\. destroy all permanents of the chosen type\.", re.I),
     lambda m: DestroyAllOfChosenType(("artifact", "enchantment"))),
    (re.compile(r"choose an artifact or creature you control\. create a token that's a copy of it\.", re.I),
     lambda m: CopyChosenPermanent("artifact or creature you control")),
    (re.compile(r"create a token that's a copy of a nonlegendary enchantment you control\.", re.I),  # Calix, Guided by Fate
     lambda m: CopyChosenPermanent("nonlegendary enchantment you control")),
    (re.compile(r"double the (power|power and toughness) of each creature you control until end of turn\.", re.I),
     lambda m: DoubleStats("power" in m[1].lower(), "toughness" in m[1].lower(), each=True)),
    (re.compile(r"double the (power|power and toughness) of each ([A-Z][a-z]+) you control until end of turn\.", re.I),
     lambda m: DoubleStats("power" in m[1].lower(), "toughness" in m[1].lower(), each=True, subtype=m[2])),
    (re.compile(rf"until end of turn, double target {_PERMANENT_KIND}'s power X times\.", re.I),
     lambda m: DoubleStats(True, False, target=m[1].lower(), times="X")),
    (re.compile(rf"double the (power|power and toughness) of target {_PERMANENT_KIND} until end of turn\.", re.I),
     lambda m: DoubleStats("power" in m[1].lower(), "toughness" in m[1].lower(), target=m[2].lower())),
    (re.compile(rf"double target {_PERMANENT_KIND}'s (power|power and toughness) until end of turn\.", re.I),
     lambda m: DoubleStats("power" in m[2].lower(), "toughness" in m[2].lower(), target=m[1].lower())),
    (re.compile(rf"double (?:{_SELF}'s|its) (power|power and toughness) until end of turn\.", re.I),
     lambda m: DoubleStats("power" in m[1].lower(), "toughness" in m[1].lower(), on_source=True)),
    (re.compile(rf"creatures named {_SELF} can't be blocked this turn\.", re.I),
     lambda m: PumpNamed(Modifier(keywords=frozenset({CANT_BE_BLOCKED})))),
    (re.compile(r"shuffle any number of target cards from your graveyard into your library\.", re.I),
     lambda m: ShuffleIntoLibrary()),
    (re.compile(rf"target {_PERMANENT_KIND} can't be blocked this turn\.", re.I),
     lambda m: Pump(Modifier(keywords=frozenset({CANT_BE_BLOCKED})), m[1].lower())),
    (re.compile(rf"target {_PERMANENT_KIND} can't block this turn\.", re.I),
     lambda m: Pump(Modifier(keywords=frozenset({CANT_BLOCK})), m[1].lower())),
    (re.compile(rf"one or two target {_PLURAL_KIND} can't block this turn\.", re.I),
     lambda m: [Pump(Modifier(keywords=frozenset({CANT_BLOCK})), _PLURAL_KINDS[m[1].lower()] + _suffix(m[2])),
                Pump(Modifier(keywords=frozenset({CANT_BLOCK})), _PLURAL_KINDS[m[1].lower()] + _suffix(m[2]),
                     optional_target=True, distinct=True)]),
    (re.compile(rf"{_SELF} can't be blocked this turn except by (?:creatures with (haste|defender|flying)|(Walls))\.", re.I),
     lambda m: PumpSource(Modifier(keywords=frozenset({ONLY_BLOCKED_BY + ("keyword:" + m[1].lower() if m[1] else "type:Wall")})))),
    (re.compile(rf"{_SELF} can't be blocked this turn\.", re.I),
     lambda m: PumpSource(Modifier(keywords=frozenset({CANT_BE_BLOCKED})))),
    (re.compile(rf"(?i:each other creature that's attacking one of your opponents) {_CHANGE}"),
     lambda m: PumpOtherAttackers(_modifier(m, 1))),
    (re.compile(rf"(?i:one or two target creatures each) {_CHANGE}"),
     lambda m: [Pump(_modifier(m, 1), "creature"), Pump(_modifier(m, 1), "creature", optional_target=True, distinct=True)]),
    (re.compile(rf"(?i:target) {_PERMANENT_KIND} gets? {_PT_X}(?: and gains? {_KEYWORDS})? until end of turn\."),
     lambda m: _pump_x(m[2], m[3], m[4], m[5], m[1].lower(), m[6])),
    (re.compile(rf"(?i:target) {_PERMANENT_KIND} gains? {_KEYWORDS} and gets? {_PT_X} until end of turn\."),  # Eldrazi Linebreaker
     lambda m: _pump_x(m[3], m[4], m[5], m[6], m[1].lower(), m[2])),
    (re.compile(rf"(?i:target) (creature(?: an opponent controls| you control)?) (?i:becomes) an? (\d+)/(\d+)"
                rf"(?: (?:white|blue|black|red|green|colorless))?(?: [A-Z][\w'-]*)*(?: creature)?(?: with {_KEYWORDS})?"
                r" until end of turn\."),
     lambda m: Pump(Modifier(0, 0, _keyword_list(m[4]) if m[4] else frozenset(), (int(m[2]), int(m[3]))), m[1].lower())),
    (re.compile(rf"(?:until end of turn, )?target (creature(?: an opponent controls| you control)?) becomes an? (?-i:[A-Z][\w'-]*) with base "
                rf"power and toughness (\d+)/(\d+) and gains {_KEYWORDS}(?: until end of turn)?\.", re.I),  # Secret Identity (its new type is not kept)
     lambda m: Pump(Modifier(0, 0, _keyword_list(m[4]), (int(m[2]), int(m[3]))), m[1].lower())),
    (re.compile(rf"target (creature(?: an opponent controls| you control)?) has base power and toughness (\d+)/(\d+)"
                r" until end of turn\.", re.I),
     lambda m: Pump(Modifier(0, 0, frozenset(), (int(m[2]), int(m[3]))), m[1].lower())),
    (re.compile(rf"(?i:(all creatures|creatures you control|creatures your opponents control)) get {_PT_X} until end of turn\."),
     lambda m: _pump_each_x(m)),
    (re.compile(rf"(?:(?i:until end of turn, ))?(?i:(creatures you control)) gain {_KEYWORDS} and get {_PT_X}(?: until end of turn)?\."),
     lambda m: dataclasses.replace(_pump_each_x_from(m[1], m[3], m[4], m[5], m[6]), keywords=_keyword_list(m[2]))),
    (re.compile(r"(?:Until end of turn, )?creatures your opponents control lose hexproof and shroud and can't have hexproof or shroud\."),
     lambda m: PumpEach(Modifier(keywords=frozenset({LOSES_HEXPROOF})), opponents=True)),
    (re.compile(r"Permanents your opponents control lose hexproof and indestructible until end of turn\."),  # Shadowspear
     lambda m: PumpEach(Modifier(keywords=frozenset({LOSES + "hexproof", LOSES + "indestructible"})), opponents=True, permanents=True)),
    (re.compile(rf"(?i:creatures your opponents control) {_CHANGE}"), lambda m: PumpEach(_modifier(m, 1), opponents=True)),
    (re.compile(rf"(?i:all creatures) {_CHANGE}"), lambda m: PumpEach(_modifier(m, 1), everyone=True)),
    (re.compile(rf"(?i:all (non-[A-Z][a-z]+) creatures) {_CHANGE}"),  # Noxious Ghoul: "all non-Zombie creatures get -1/-1 ..."
     lambda m: PumpEach(_modifier(m, 2), everyone=True, subtype=m[1])),
    (re.compile(rf"(?i:all) ((?-i:[A-Z][a-z]+))s {_CHANGE}"),  # Lord of the Accursed: "All Zombies gain menace until end of turn.", every player's
     lambda m: PumpEach(_modifier(m, 2), everyone=True, subtype=_singular(m[1] + "s"))),
    (re.compile(rf"move (?:{_N_FIXED}|all|any number of) {_COUNTER} from target (creature) onto another target (creature)"
                r"( with the same controller)?\.", re.I),
     lambda m: [MoveCountersFrom(m[3].lower()),
                MoveCountersOnto("any" if m[0].lower().startswith("move any number") else _number(m[1]) if m[1] else None,
                                 _counter_name(m[2]), m[4].lower(), same_controller=bool(m[5]))]),
    (re.compile(rf"(?:Until end of turn, )(?:CARDNAME|this land) becomes an? {_ANIMATED}\.\"?"), lambda m: _animate(m, None)),
    (re.compile(rf"(?i:CARDNAME|this land) becomes an? {_ANIMATED} (?i:until end of turn)\.\"?"), lambda m: _animate(m, None)),
    (re.compile(rf"(?i:CARDNAME|this land) becomes an? {_ANIMATED}\."), lambda m: dataclasses.replace(_animate(m, None), for_good=True)),  # Soulstone Sanctuary
    (re.compile(r"If (?:CARDNAME|this land) isn't a creature, it becomes a (\d+)/(\d+) ([A-Z][a-z]+) creature with \"([^\"]+\.)\""),
     lambda m: Animate(int(m[1]), int(m[2]), (), m[3], False, frozenset(), on_source=True, for_good=True, grant=m[4],
                       unless_creature=True)),  # Great Hall of the Biblioplex
    (re.compile(rf"(?i:target) (land you control) becomes an? {_ANIMATED} (?i:until end of turn)\.\"?"),
     lambda m: _animate(m, m[1].lower(), 1)),
    (re.compile(r"it's still an? (land|artifact)\.", re.I), lambda m: StillALand()),
    (re.compile(rf"remove {_N} {_COUNTER} from target {_PERMANENT_KIND}\.", re.I),
     lambda m: RemoveCounters(_count(m[1]), _counter_name(m[2]), m[3].lower())),
    (re.compile(rf"remove all {_COUNTER} from target {_PERMANENT_KIND}\.", re.I),
     lambda m: RemoveCounters(None, _counter_name(m[1]), m[2].lower())),
    (re.compile(rf"remove all counters from target {_PERMANENT_KIND}\.", re.I),
     lambda m: RemoveCounters(None, None, m[1].lower())),
    (re.compile(rf"put an? {_COUNTER} on (?:enchanted|equipped) creature\.", re.I), lambda m: PutCounterOnHost(1, _counter_name(m[1]))),  # (Tarrian's Soulcleaver)
    (re.compile(r"have the base power and toughness of other creatures you control become equal to (?:CARDNAME's|its) "
                r"power and toughness until end of turn\.", re.I), lambda m: OthersBecomeAsBigAsSource()),
    (re.compile(rf"double the number of {_COUNTER} on (?:{_SELF})\.", re.I),
     lambda m: DoubleCountersOnSource(_counter_name(m[1]))),
    (re.compile(rf"double the number of {_COUNTER} on each creature you control\.", re.I),
     lambda m: DoubleCounters(_counter_name(m[1]))),
    (re.compile(r'(each opponent|each player) creates (.+)\.("?)', re.I), lambda m: _create_for_others(m)),
    (re.compile(r'target (player|opponent) creates (.+)\.("?)', re.I), lambda m: _create_for_others(m)),
    (re.compile(rf"(?i:until end of turn, )(?i:{_SELF}) becomes an? ((?-i:[A-Z][a-z]+)) in addition to (?:its|his|her) other types"
                rf"(?: and gains {_KEYWORDS})?\.", re.I),
     lambda m: BecomesTypeUntilEndOfTurn(m[1], _keyword_list(m[2]) if m[2] else frozenset())),  # Sarkhan, Dragon Ascendant
    (re.compile(rf"(?i:{_SELF}|he|she) {_CHANGE}"), lambda m: PumpSource(_modifier(m, 1))),  # Hydro-Man: "he gets +1/+1 ..."
    (re.compile(r'until your next turn, (?:he|she|it|CARDNAME) becomes a land and gains "\{T\}: Add \{([WUBRGC])\}\."', re.I),
     lambda m: BecomeLandUntilNextTurn(m[1])),  # Hydro-Man
    (re.compile(rf"(?i:{_SELF}) gets \+(\d+)/\+(\d+) until end of turn for each other attacking creature that shares a creature type "
                r"with it\."), lambda m: PumpPerSharedAttacker(int(m[1]), int(m[2]))),  # Shared Animosity
    (re.compile(rf"(?i:{_SELF}) gets {_PT} until end of turn and can't be blocked this turn\."),  # Nimrodel Watcher
     lambda m: PumpSource(Modifier(_signed(m[1]), _signed(m[2]), frozenset({CANT_BE_BLOCKED})))),
    (re.compile(rf"(?i:{_SELF}) gets? {_PT_X} until end of turn\."),
     lambda m: (lambda x: PumpSourceX(x.power, x.toughness))(_pump_x(m[1], m[2], m[3], m[4], "creature"))),
    (re.compile(rf"(?i:creatures you control) {_CHANGE}"), lambda m: PumpEach(_modifier(m, 1))),
    (re.compile(rf"(?i:attacking creatures you control) {_CHANGE}"), lambda m: PumpEach(_modifier(m, 1), attacking=True)),  # Warren Warleader
    # Battle cry (CR 702.91a): "each other attacking creature gets +1/+0": only its controller's creatures attack in a combat (CR 506.2)
    (re.compile(rf"(?i:each other attacking creature|other attacking creatures(?: you control)?) {_CHANGE}"),
     lambda m: PumpEach(_modifier(m, 1), attacking=True, other=True)),
    (re.compile(rf"(?i:other creatures you control) {_CHANGE}"), lambda m: PumpEach(_modifier(m, 1), other=True)),  # Summon: Esper Maduin
    (re.compile(rf"(?i:tokens you control gain) {_KEYWORDS} (?i:until (end of turn|your next turn))\."),  # For the Common Good: every token
     lambda m: KindsGainUntilEndOfTurn("token", _keyword_list(m[1]), until_next_turn=m[2].lower() == "your next turn")),
    (re.compile(rf"((?-i:[A-Z][a-z]+s)(?:, (?-i:[A-Z][a-z]+s))+,? and (?-i:[A-Z][a-z]+s)) you control {_CHANGE}"),  # Valley Floodcaller (a list
    # of three or more: "Creatures and Vehicles" or "Soldiers and Heroes" would read badly as subtypes)
     lambda m: PumpEach(_modifier(m, 2), subtype="|".join(t[:-1] for t in re.findall(r"[A-Z][a-z]+s\b", m[1])))),
    (re.compile(rf"((?-i:[A-Z][a-z]+))s you control {_CHANGE}"),  # "Spirits you control ..."; Heroic Intervention: "Permanents ..." is
     lambda m: PumpEach(_modifier(m, 2), permanents=True) if m[1] == "Permanent" else PumpEach(_modifier(m, 2), subtype=m[1])),  # every one
    (re.compile(rf"(?i:non)-((?-i:[A-Z][a-z]+)) creatures you control {_CHANGE}"),
     lambda m: PumpEach(_modifier(m, 2), subtype="non-" + m[1])),  # Return of the Wildspeaker
    (re.compile(r'for each opponent, create (.+) that attack that opponent this turn if able\.("?)', re.I), _attacking_tokens),
    (re.compile(r"for each opponent, create (an? \d+/\d+ [^.]*? creature token) that's tapped and attacking that player"
                r"(?: or a planeswalker they control)?\.", re.I),  # Adeline, Resplendent Cathar
     lambda m: TokenAttackingEachOpponent(t[1]) if (t := _token(m[1])) and t[0] == 1 else None),
    (re.compile(r"they gain haste until end of turn\.", re.I), lambda m: _TheyGainHaste()),
    (re.compile(r"that token attacks this combat if able\.", re.I), lambda m: _TokenAttacksThisCombat()),  # Howlsquad Heavy
    (re.compile(r"exile them at the beginning of the next end step\.", re.I), lambda m: _ExileThemLater()),
    (re.compile(r"sacrifice them at the beginning of the next end step\.", re.I), lambda m: _SacrificeThemLater()),
    (re.compile(r"create (an?|one|two) (\d+/\d+ [^.]*? creature tokens?) that(?:'s| are) tapped and attacking\.", re.I),  # Skyknight Vanguard
     lambda m: (lambda parsed: TokensJoinAttack(parsed[0], parsed[1]) if parsed else None)(_token(f"{m[1]} {m[2]}"))),
    (re.compile(r"create (.+?) tapped and attacking (\d+/\d+ [^.]*? creature tokens?)\.", re.I),  # Mobilize
     lambda m: (lambda parsed: TokensJoinAttack(parsed[0], parsed[1]) if parsed else None)(_token(f"{m[1]} {m[2]}"))),
    (re.compile(r"prevent all combat damage that would be dealt this turn\.", re.I), lambda m: PreventAllCombatDamage()),
    (re.compile(r"you win the game\.", re.I), lambda m: WinGame()),  # Revel in Riches
    (re.compile(rf"prevent the next {_NUM} damage that would be dealt to (any target|target creature|you|{_SELF}) this turn\.", re.I),
     lambda m: _prevent_next(_number(m[1]), m[2])),
    (re.compile(r"prevent all damage that would be dealt to target creature this turn\.", re.I),
     lambda m: PreventNext(ALL_DAMAGE, "creature")),
    (re.compile(r"prevent all combat damage that would be dealt to you this turn\.", re.I),
     lambda m: PreventCombatDamageToYou()),
    (re.compile(r"prevent all damage that would be dealt to you this turn\.", re.I), lambda m: PreventThisTurn("to_you")),  # Riot Control
    (re.compile(r"the next time an? (white|blue|black|red|green|artifact) source of your choice would deal damage to you this turn, prevent "
                r"that damage\.", re.I),  # Circle of Protection: Red; "artifact": Circle of Protection: Artifacts
     lambda m: ShieldFromSource(_COLOR_LETTER.get(m[1].lower()) or m[1].lower())),
    (re.compile(r"the next time a source of your choice of the chosen color would deal damage to you this turn, prevent that damage\.", re.I),
     lambda m: ShieldFromSource("chosen")),  # Story Circle
    (re.compile(r"prevent all combat damage that would be dealt to players this turn\.", re.I),  # Commencement of Festivities
     lambda m: PreventThisTurn("to_players", combat=True)),
    (re.compile(r"prevent all damage that would be dealt this turn to creatures you control\.", re.I),
     lambda m: PreventThisTurn("to_your_creatures")),  # Divine Light, Sivvi's Ruse
    (re.compile(r"prevent all damage that would be dealt this turn by creatures your opponents control\.", re.I),
     lambda m: PreventThisTurn("by_opponents_creatures")),  # Obscuring Haze
    (re.compile(r"prevent all combat damage that would be dealt by target (attacking creature) this turn\.", re.I),
     lambda m: PreventTargetThisTurn(m[1].lower())),  # Restrain, Kor Haven
    (re.compile(r"prevent all combat damage that would be dealt to and dealt by that creature this turn\.", re.I),
     lambda m: PreventThatCreatureThisTurn()),  # Maze of Ith, after "Untap target attacking creature."
    (re.compile(r'for each 1 damage prevented this way, create (.+)\.("?)', re.I), _token_per_prevented),
    (re.compile(r"(?:then )?you may choose a token you control\.", re.I), lambda m: _ChooseToken()),
    (re.compile(r"if you do, each other token you control becomes a copy of that token( until end of turn)?\.", re.I),
     lambda m: _OthersBecomeCopies(bool(m[1]))),
    (re.compile(r'(?i:create) (.+)\.("?)'), lambda m: _create(m, follows=False)),
    (re.compile(r'(?i:(?:its|that creature\'s) controller creates) (.+)\.("?)'), lambda m: _create(m, follows=True)),
    (re.compile(r"(?:its|that creature's) controller gains life equal to its power\.", re.I), lambda m: TargetControllerGainsLifeEqualToPower()),
    (re.compile(r"that player may search their library for a land card with a basic land type, put it onto the battlefield, "
                r"then shuffle\.", re.I), lambda m: TargetControllerMayFetchBasicLand(tapped=False, typed=True)),  # Boseiju
    (re.compile(r"(?:(?:its|that land's) controller|that player) may search their library for a basic land card, put (?:it|that card) onto the "
                r"battlefield( tapped)?, then shuffle\.", re.I), lambda m: TargetControllerMayFetchBasicLand(tapped=bool(m[1]))),
    (re.compile(r"its controller searches their library for a basic land card, puts it onto the battlefield tapped with a stun counter "
                r"on it, then shuffles\.", re.I), lambda m: TargetControllerMayFetchBasicLand(optional=False, stun=True)),  # Magmatic Hellkite
    (re.compile(r"search your library for a basic land card, put (?:it|that card) onto the battlefield tapped, "
                r"then shuffle\.", re.I),
     lambda m: FetchBasicLand()),
    (re.compile(r"(?:you may )?search your library for a basic land card, put it onto the battlefield, then shuffle\.", re.I),  # "you may": Demolition Field
     lambda m: FetchBasicLand(tapped=False)),
    (re.compile(rf"(?:equipped|enchanted) creature gets {_PT}(?: and gains {_KEYWORDS})? until end of turn\.", re.I),  # Adventuring Gear
     lambda m: PumpHost(Modifier(_signed(m[1]), _signed(m[2]), _keyword_list(m[3]) if m[3] else frozenset()))),
    (re.compile(r"(?:Delirium \u2014 )?if (.+?), instead (search your library for .+)", re.I),  # Demonic Counsel, Traverse the Ulvenwald
     lambda m: _InsteadSearch(c, inner[0]) if (c := _condition(m[1])) and (inner := _parse(["S" + m[2][1:].replace(" for any card,", " for a card,")]))
     and len(inner) == 1 and isinstance(inner[0], (SearchLibrary, SearchForLands)) else None),  # (Entish Restoration: lands)
    (re.compile(r"if ((?:that land|it) is an? \w+), you may return that nonland permanent card to the battlefield instead\.", re.I),  # Emeria Shepherd
     lambda m: _ToBattlefieldInstead(c) if (c := _condition(m[1])) else None),
    (re.compile(r"(?:Threshold \u2014 )?return that card from your graveyard to the battlefield instead if (.+)\.", re.I),  # Stitch Together
     lambda m: _ToBattlefieldInstead(c) if (c := _condition(m[1])) else None),
    (re.compile(rf"(?:Addendum \u2014 )?if (.+?), put a \+1/\+1 counter on each of those creatures and they gain {_KEYWORDS} until end of turn\.", re.I),
     lambda m: IfElse(c, (PutCountersOnEach(1, "+1/+1", grant=_keyword_list(m[2])),)) if (c := _condition(m[1])) else None),  # Unbreakable Formation
    (re.compile(r"(?:Metalcraft \u2014 )?if (.+?), exile that creature\.", re.I),  # Dispatch: the creature the sentence before tapped
     lambda m: ExileThatIf(c) if (c := _condition(m[1])) else None),
    (re.compile(r"if (you control an? (?-i:[A-Z])\w+), (?!.*\binstead\.$)(.+)\.", re.I), _if_else),  # Unholy Annex
    (re.compile(r"(?:Addendum \u2014 )?if (.+?), (?!.*\binstead\.$)(?!.*\b(?:it|its|that|those|them|they|their)\b)(.+)\.", re.I),  # Omnath, Locus of the Roil:
     _if_else),  # any condition read, checked as it resolves; not an effect on what an earlier sentence chose (Rapier Wit's "on it")
    (re.compile(r"otherwise, (.+)\.", re.I), _otherwise),
    # Silver Shroud Costume: after an Equipment attached itself; last, so the older readings of "That creature gains haste" (Threaten) win
    (re.compile(rf"that creature gains {_KEYWORDS} until end of turn\.", re.I), lambda m: _ThatCreatureGains(_keyword_list(m[1]))),
    # Issue #933, last so a reading of the whole sentence wins: "Up to two target creatures each get +1/+1 until end of turn." is the
    # one-target sentence ("Target creature gets ...") once for each target, every one after the first a different creature.
    (re.compile(r"exile (up to )?(two|three|four|five) target cards from a single graveyard\.", re.I),  # Shred Memory
     lambda m: [dataclasses.replace(e, same_graveyard=n > 0) for n, e in enumerate(
         _each_target_of("Exile target card from a graveyard.", _number(m[2]), "all" if m[1] else "none") or [])] or None),
    (re.compile(rf"(destroy|exile|tap|untap|return) (up to )?(two|three|four|five) target {_PLURAL_KIND}( to their owners' hands)?\.", re.I),
     lambda m: _each_target_of(f"{m[1].capitalize()} target {_PLURAL_KINDS[m[4].lower()]}{_suffix(m[5])}"  # Undo, Ley Weaver
                               f"{' to its owner' + chr(39) + 's hand' if m[6] else ''}.", _number(m[3]), "all" if m[2] else "none")),
    (re.compile(rf"{_SELF} deals (\d+) damage to each of (up to )?(two|three|four|five) (targets|target creatures(?: and/or planeswalkers)?)\.", re.I),
     lambda m: _each_target_of(f"CARDNAME deals {m[1]} damage to "  # Jagged Lightning, Dual Shot
                               f"{_EACH_DAMAGE_KIND[m[4].lower()]}.", _number(m[3]), "all" if m[2] else "none")),
    (re.compile(r"(up to |one or )?(two|three|four|five) target creatures( you control| you don't control| your opponents control)? "
                r"(?:each )?(get|gain|can't) (.+)\.", re.I), lambda m: _each_target(m)),
]


_DIVIDED_KINDS = {"targets": "any", "target creatures": "creature", "target creatures and/or planeswalkers": "creature or planeswalker",
                  "target attacking or blocking creatures": "attacking or blocking creature", "target creatures with flying": "creature with flying",
                  "target creatures your opponents control": "creature an opponent controls",
                  "target creatures and/or planeswalkers your opponents control": "creature or planeswalker an opponent controls"}


def _divided_damage(amount: int, among: str, kind: str) -> list | None:
    """ "Magic Missile deals 3 damage divided as you choose among one, two, or three targets.": a point at a time, each to a target
    (the first required unless it is "up to", the others optional, the same target allowed again), so each target chosen is dealt at least 1 (CR 601.2d).
    Read only when the points can't come to more targets than allowed (Electrolyze's 2 among one or two, not 4 among two)."""
    most = {"one or two": 2, "one, two, or three": 3, "any number of": amount}.get(among) or _number(among.removeprefix("up to "))
    if not most or amount > most or kind not in _DIVIDED_KINDS:
        return None
    return [Damage(1, _DIVIDED_KINDS[kind], optional_target=n > 0 or among.startswith("up to")) for n in range(amount)]


_EACH_DAMAGE_KIND = {"targets": "any target", "target creatures": "target creature",
                     "target creatures and/or planeswalkers": "target creature or planeswalker"}
_SINGULAR = {"get": "gets", "gain": "gains", "can't": "can't"}


def _each_target(m: re.Match) -> list | None:
    """ "Up to two target creatures each get ..." / "One or two target creatures each gain ..." / "Two target creatures can't block
    this turn.": the sentence with one target, once for each."""
    rest = re.sub(r"\band gain\b", "and gains", m[5])
    optional = {"up to ": "all", "one or ": "after_first"}.get((m[1] or "").lower(), "none")
    return _each_target_of(f"Target creature{m[3] or ''} {_SINGULAR[m[4].lower()]} {rest}.", _number(m[2]), optional)


def _each_target_of(sentence: str, count: int, optional: str) -> list | None:
    """`sentence` read with one target, `count` times: each an optional target ("all": up to N; "after_first": one or N) and each
    after the first a different one (CR 115.3: the same object can't be chosen twice for one instance of the word "target")."""
    single = _parse([sentence])
    if not single or len(single) != 1 or not target_kind(single[0]) or not all(
            hasattr(single[0], f) for f in ("optional_target", "distinct")):
        return None
    return [dataclasses.replace(single[0], optional_target=optional == "all" or (optional == "after_first" and n > 0), distinct=n > 0)
            for n in range(count)]


_YOUR_ACTION = (rf"(?:draw (?:a card|{_N} cards)|gain {_N} life|lose {_N} life"
                r"|return (?:up to one )?target (?:[a-z]+ )?card from your graveyard to your hand"
                rf"|put {_N} \+1/\+1 counters? on a creature you control"
                rf"|create an? (?:Treasure|Food|Clue) token|create {_N} (?:Treasure|Food|Clue) tokens|untap all lands you control)")  # (Ziatora: three)  # Witch of the Moors; Breena; Lotho; Sword of Feast and Famine


def _you_do(phrase: str) -> str:
    """A sentence for something you do: "draw a card" -> "Draw a card.", "lose 1 life" -> "You lose 1 life." """
    return phrase[:1].upper() + phrase[1:] + "." if phrase.lower().startswith(("draw", "return", "create", "untap")) else f"You {phrase}."


_TIMES_X = [
    (r"\b(draws?) (?:a card|cards)\b", r"\1 X cards"),
    (r"\b(mills?) (?:a card|cards)\b", r"\1 X cards"),
    (r"\b(gains?|loses?) (?:1 )?life\b", r"\1 X life"),
    (r"\b(gains?) ([2-9]) life\b", r"\1 \2X life"),  # Shamanic Revelation: "You gain 4 life for each ..."
    (r"\b(deals?) 1 damage\b", r"\1 X damage"),  # Lotleth Giant: "deals 1 damage to target opponent for each creature card in your graveyard"
    (r"\b(creates?) a token that's a copy\b", r"\1 X tokens that are copies"),  # Mirror March
    (r"\b(creates?) (?:a|an|one) (.+?) token\b", r"\1 X \2 tokens"),
    (r"\b(creates?) a number of (.+?) tokens\b", r"\1 X \2 tokens"),
    (r"\b(put) (?:a|one) (\+1/\+1) counter\b", r"\1 X \2 counters"),
    (r"\b(put) a number of (\+1/\+1) counters\b", r"\1 X \2 counters"),
    (r"\b(gets?) ([+\-\u2212])(\d+)/([+\-\u2212])(\d+)\b",  # "+2/+2" for each: +2X/+2X
     lambda m: f"{m[1]} {m[2]}{_times(m[3])}/{m[4]}{_times(m[5])}" if (m[3], m[5]) != ("0", "0") else m[0]),
]


def _times(number: str) -> str:
    """A number as a multiple of X: 0 -> "0", 1 -> "X", 2 -> "2X"."""
    return "0" if number == "0" else "X" if number == "1" else f"{number}X"


def _times_x(text: str) -> tuple[str, int]:
    """"draw a card" -> "draw X cards", "create a 1/1 ... token" -> "create X 1/1 ... tokens", ...;
    and how many replacements were made (0: the amount has nothing to apply to)."""
    total = 0
    parts = re.split(r'("[^"]*")', text)  # what a token says in quotes ("you gain 1 life") is not multiplied
    for pattern, replacement in _TIMES_X:
        for i in range(0, len(parts), 2):
            parts[i], n = re.subn(pattern, replacement, parts[i], flags=re.I)
            total += n
    return "".join(parts), total


def _clauses(sentence: str) -> list[str]:
    """Rewrite wording the templates don't cover into sentences they do: "X and you gain 1 life." is two
    sentences, as is "You draw two cards and lose 2 life."; "of their choice" and a leading "You draw" /
    "You create" add nothing."""
    sentence = sentence.replace(" of their choice.", ".").replace("each other player", "each opponent").replace("Each other player", "Each opponent")
    if m := re.fullmatch(r"(Draw a card for each [^.,]+), then (discard [^.]+)\.", sentence):  # Flow of Knowledge
        return _clauses(m[1] + ".") + [m[2][:1].upper() + m[2][1:] + "."]
    if m := re.fullmatch(r"(Draw cards equal to [^,]+), then (discard .+\.)", sentence):  # Greater Good
        return _clauses(m[1] + ".") + [m[2][:1].upper() + m[2][1:]]
    if m := re.fullmatch(r"(You (?:lose|gain) \d+ life) and (create .+)", sentence):  # Bitterblossom
        return [m[1] + ".", m[2][:1].upper() + m[2][1:]]
    if m := re.match(r"Then (?!if\b)(\w)", sentence):  # "Then creatures you control gain trample ..." (Blossoming Bogbeast): the order is the list's
        sentence = m[1].upper() + sentence[m.end():]
    sentence = re.sub(r"\b(draws?) (an|a|one|two|three) additional cards?\b",  # Well of Ideas, Midnight Oil
                      lambda m: f"{m[1]} {'a card' if m[2] in ('an', 'a', 'one') else m[2] + ' cards'}", sentence, flags=re.I)
    if m := re.fullmatch(r"(.*)\bhalf X (.+?), rounded (up|down)\.", sentence):  # The Goose Mother: "create half X Food tokens, rounded up."
        return _clauses(f"{m[1]}half X {m[3]} {m[2]}.")
    if _RETURN_UP_TO_POWER.fullmatch(sentence) or _RETURN_UP_TO_DAMAGE.fullmatch(sentence):  # one effect: X is looked at when the target is chosen
        return [sentence]
    if m := re.fullmatch(r"Create a number of (.+?) tokens? equal to (.+)\.", sentence, re.I):  # Gyome's Food
        return [f"Let X be {m[2]}.", f"Create X {m[1]} tokens."] if _amount(m[2]) else [sentence]
    if m := re.fullmatch(r"For each ([a-z][^,]*? you control), (create .+?)\.", sentence):  # Brass's Bounty: "For each land you control, create ..."
        return _clauses(f"{m[2][:1].upper()}{m[2][1:]} for each {m[1]}.")
    if m := re.fullmatch(r"For each (flip you won), (.+)\.", sentence):  # Mirror March: the amount comes first
        return _clauses(f"{m[2][:1].upper()}{m[2][1:]} for each {m[1]}.")
    if m := re.fullmatch(r"(.+), where X is (.+)\.", sentence):
        return [f"Let X be {m[2]}."] + _clauses(m[1] + ".") if _amount(m[2]) else [sentence]
    if (m := re.fullmatch(rf"(.+ equal to .+) and you ({_YOUR_ACTION})\.", sentence, re.I)) and _amount(re.sub(r".* equal to (.+?) to .*", r"\1", m[1])):
        return _clauses(m[1] + ".") + [_you_do(m[2])]  # Ziatora: "deals damage equal to <amount> to any target and you create three Treasure tokens"
    if m := re.fullmatch(r"(.+) (?<!or )(?:equal to|for each) (.+)\.", sentence):  # "less than or equal to" is a cap, not an amount
        body, count = _times_x(m[1])
        if not (count and _amount(m[2])):
            return [sentence]
        clauses = _clauses(body + ".")
        # X is worked out when the clause that uses it is done, not before the ones ahead of it ("put a counter on it, then draw a card
        # for each counter on it" draws for the counter just put there).
        at = next((i for i, clause in enumerate(clauses) if re.search(r"\bX\b", clause)), 0)
        return clauses[:at] + [f"Let X be {m[2]}."] + clauses[at:]
    if m := re.fullmatch(r"For each opponent, you (create .+?)(\.\"?)", sentence):  # Eccentric Pestfinder's spell
        return _clauses(f"Create {m[1][len('create '):]}{m[2]} for each opponent.")
    if m := re.fullmatch(r"(Create .+ tokens?), then (put .+ counters? on it\.)", sentence):
        return [m[1] + ".", m[2].capitalize()]
    if m := re.fullmatch(r"(Create .+? tokens?(?: with [a-z, ]+)?), then populate\.", sentence, re.I):  # Horncaller's Chant
        return [m[1] + ".", "Populate."]
    sentence = re.sub(r"^You (draw|create) ", lambda m: m[1].capitalize() + " ", sentence)
    if m := re.fullmatch(rf"(Draw {_N} cards?|Scry {_N}) and ((?:create|remove) .+)\.", sentence):  # Big Score, Midnight Oil; Greedy Freebooter scries
        return [m[1] + ".", m[4][:1].upper() + m[4][1:] + "."]
    if m := re.fullmatch(r"(.+) and (target player (?:loses|gains|draws|discards|mills) [^.]+)\.", sentence, re.I):  # Sword of Body and Mind
        return _clauses(m[1] + ".") + [m[2][:1].upper() + m[2][1:] + "."]
    if m := re.fullmatch(r"Each creature gets (.+)\.", sentence):  # The Meathook Massacre: every creature, every player's
        return [f"All creatures get {m[1]}."]
    if m := re.fullmatch(r"(Create .+? tokens?) and ((?:X|a|an|one|two|three|\d+) [^.]*?tokens?)\.", sentence):  # Farmer Cotton
        return [m[1] + ".", f"Create {m[2]}."]
    if m := re.fullmatch(r"(.+) and (add (?:\{[WUBRGC]\})+)\.", sentence):  # Crime Novelist: "... and add {R}."
        return _clauses(m[1] + ".") + [m[2][:1].upper() + m[2][1:] + "."]
    if m := re.fullmatch(r"Each player (draws [^.]+?) and (loses \d+ life)\.", sentence):  # Stormfist Crusader
        return [f"Each player {m[1]}.", f"Each player {m[2]}."]
    if m := re.fullmatch(r"Each player (draws [^.]+?), then (discards [^.]+)\.", sentence):  # Burning Inquiry
        return [f"Each player {m[1]}.", f"Each player {m[2]}."]
    if m := re.fullmatch(rf"(.+) and you ({_YOUR_ACTION})\.", sentence, re.I):
        return _clauses(m[1] + ".") + [_you_do(m[2])]
    if m := re.fullmatch(rf"(?:You )?(gain {_N} life) and (put .+ counters? on .+)\.", sentence):  # Dina, Essence Brewer
        return [_you_do(m[1]), m[3][:1].upper() + m[3][1:] + "."]
    if m := re.fullmatch(rf"(?:you )?(?P<first>{_YOUR_ACTION}) and (?P<second>{_YOUR_ACTION})\.", sentence, re.I):
        return [_you_do(m["first"]), _you_do(m["second"])]
    if m := re.fullmatch(r"(Create an? [A-Z][a-z]+ token) and (exile .+)\.", sentence):  # Restless Cottage: "create a Food token and exile ..."
        first, second = m[1] + ".", m[2][:1].upper() + m[2][1:] + "."
        if _template(first) is not None and _template(second) is not None:
            return [first, second]
    if m := re.fullmatch(r"(.+?), then (.+)\.", sentence):  # "Mill three cards, then return a creature card ..."
        first, second = m[1] + ".", m[2][:1].upper() + m[2][1:] + "."
        if _template(first) is not None and _template(second) is not None:
            return [first, second]
    return [sentence]


_DELAYED_TRIGGER = re.compile(r"(?:until (?:the )?end of (?:the turn|your next turn|turn), (whenever .+)|(whenever [^,]+?) this turn, (.+))", re.I)


def _delayed_trigger(sentence: str) -> CreateDelayedTrigger | None:
    """ "Until end of turn, whenever ..., ..." and "Whenever ... this turn, ...": the triggered ability the rest of the sentence
    is, set up as the spell or ability resolves. The wording of the trigger itself is the permanents' (effects/triggers.py)."""
    from .triggers import _trigger_part, remembered_ability

    if remembered := remembered_ability(sentence):
        return CreateDelayedTrigger((remembered[0],), when=remembered[1])
    match = _DELAYED_TRIGGER.fullmatch(sentence)
    if not match:
        return None
    body = match[1] or f"{match[2]}, {match[3]}"
    found = _trigger_part(body, body)
    return CreateDelayedTrigger(tuple(found), next_turn="your next turn" in sentence.lower()) if found else None


@lru_cache(maxsize=None)  # a sentence reads the same wherever it is: "Draw a card." is on thousands of cards (issue #441)
def _template(sentence: str) -> Any:
    """The effect of one sentence a template understands as written, or None. Effects are frozen, so the one read is shared."""
    for pattern, build in _TEMPLATES:
        match = pattern.fullmatch(sentence)
        effect = build(match) if match else None
        if effect is not None:
            return effect
    if m := _UNTIL_EOT_FIRST.fullmatch(sentence):  # Triumph of the Hordes: "Until end of turn, creatures you control get ... and gain ..."
        return _template(f"{m[1][0].upper()}{m[1][1:]} until end of turn.")
    if m := _EACH_YOURS_UNTIL_EOT.fullmatch(sentence):
        return _template(f"Creatures you control {'gain' if m[1].lower() == 'gains' else 'get'} {m[2]} until end of turn.")
    return _delayed_trigger(sentence)


def _kinship(reward: str) -> Kinship | None:
    """The kinship reward after "If you do,": the card itself played for free, or a sentence the templates read whose effects have no
    target and act on nothing or on this creature; else None."""
    if re.fullmatch(r"you may play that card without paying its mana cost", reward, re.I):
        return Kinship((), play_free=True)  # Leaf-Crowned Elder
    effects = _parse([reward[0].upper() + reward[1:] + "."])
    if not effects or any(target_kind(e) or binding(e) not in (None, SOURCE) for e in effects):
        return None
    return Kinship(tuple(effects))


# "Each creature you control gains flying until end of turn." says what "Creatures you control gain flying until end of turn." says
# (Waterspout Weavers); only a sentence with one verb is rewritten.
_EACH_YOURS_UNTIL_EOT = re.compile(r"each creature you control (gains|gets) ((?!.*\b(?:gains?|gets?)\b)[^.]*) until end of turn\.", re.I)


# "Until end of turn, <a pump>." says what "<a pump> until end of turn." says; only a sentence that gets or gains is moved, and never
# one that sets up a trigger or a permission for the turn ("Until end of turn, whenever ...", "Until end of turn, you may ...").
_UNTIL_EOT_FIRST = re.compile(r"until end of turn, ((?!.*\b(?:whenever|you may|until)\b)[^.]* (?:gets?|gains?) [^.]*)\.", re.I)


def _merge_hand_discard(effects: list) -> list | None:
    """"Target opponent reveals their hand. You choose a nonland card from it. That player discards that card." becomes
    one TargetChooseDiscard; any one of the three sentences alone isn't understood."""
    merged: list = []
    i = 0
    while i < len(effects):
        effect = effects[i]
        if isinstance(effect, RevealHand):
            if not (i + 2 < len(effects) and isinstance(effects[i + 1], ChooseFromHand)
                    and isinstance(effects[i + 2], (DiscardChosen, ExileChosen))):
                return None
            if effect.target is None and not (merged and target_kind(merged[-1]) in ("player", "opponent")):
                return None  # "That player reveals their hand." needs the player the effect before it targeted
            choose = effects[i + 1]
            merged.append(TargetChooseDiscard(effect.target, choose.excluded, choose.max_mv, isinstance(effects[i + 2], ExileChosen),
                                              choose.only))
            i += 3
            continue
        if isinstance(effect, (ChooseFromHand, DiscardChosen, ExileChosen)):
            return None
        merged.append(effect)
        i += 1
    return merged


def _merge_loot(effects: list) -> list | None:
    """"You may discard a card. If you do, draw a card." is one effect; either sentence alone isn't understood."""
    merged: list = []
    i = 0
    while i < len(effects):
        if isinstance(effects[i], _MayDiscard):
            if not (i + 1 < len(effects) and isinstance(effects[i + 1], _IfYouDoDraw)):
                return None
            merged.append(MayDiscardThenDraw(effects[i + 1].draw, effects[i + 1].mill))
            i += 2
            continue
        if isinstance(effects[i], _MayRemoveCounter):
            if not (i + 1 < len(effects) and isinstance(effects[i + 1], _IfYouDoDraw)):
                return None
            merged.append(MayRemoveCounterThenDraw(effects[i].counter, effects[i + 1].draw))
            i += 2
            continue
        if isinstance(effects[i], _MaySacrifice):
            if i + 1 < len(effects) and isinstance(effects[i + 1], _IfYouDo):  # Springbloom Druid
                merged.append(MaySacrificeThen(effects[i].kind, effects[i + 1].effect, effects[i].another))
                i += 2
                continue
            if not (i + 1 < len(effects) and isinstance(effects[i + 1], _IfYouDoDraw)) or effects[i].another:
                return None
            merged.append(MaySacrificeThenDraw(effects[i].kind, effects[i + 1].draw))
            i += 2
            continue
        if isinstance(effects[i], _IfYouDoDraw):
            return None
        merged.append(effects[i])
        i += 1
    return merged


def _vote_outcome(kind: str, option: str, text: str, tie: bool) -> VoteOutcome | None:
    """What a vote does, read from the sentence's own clause; only for effects that need no target."""
    effects = _parse(_split_sentences(text[:1].upper() + text[1:] + "."))
    if not effects or any(target_kind(e) or binding(e) in CONTEXT_BINDINGS
                          for e in effects):
        return None
    return VoteOutcome(kind, option.lower(), tuple(effects), tie)


def _two_vote_outcomes(first: str, first_option: str, second: str, second_option: str) -> list | None:
    """"Each opponent sacrifices a creature for each death vote and discards a card for each taxes vote." The second
    part has no subject of its own: it shares the first's ("each opponent")."""
    subject = re.match(r"(each opponent|each player|you) ", first, re.I)
    if subject and not re.match(r"(each opponent|each player|you) ", second, re.I):
        second = f"{subject[1]} {second}"
    outcomes = [_vote_outcome("each", first_option, first, False), _vote_outcome("each", second_option, second, False)]
    return None if None in outcomes else outcomes


def _merge_votes(effects: list) -> list | None:
    """"Starting with you, each player votes for X or Y. For each X vote, ..." becomes one Vote, and the permanent vote
    one VoteToExile; a vote with no outcome, or outcomes about other words, isn't understood."""
    merged: list = []
    i = 0
    while i < len(effects):
        effect = effects[i]
        if isinstance(effect, VoteStart) and effect.options is None:
            if not (i + 1 < len(effects) and isinstance(effects[i + 1], ExileMostVoted)):
                return None
            merged.append(VoteToExile())
            i += 2
            continue
        if isinstance(effect, VoteStart) and effect.options is not None:
            outcomes = []
            i += 1
            while i < len(effects) and isinstance(effects[i], VoteOutcome):
                outcomes.append(effects[i])
                i += 1
            if not outcomes or any(o.option not in effect.options or o.kind != outcomes[0].kind for o in outcomes):
                return None
            merged.append(Vote(effect.options, tuple(outcomes)))
            continue
        if isinstance(effect, (VoteOutcome, ExileMostVoted)):
            return None
        merged.append(effect)
        i += 1
    return merged


_YOU_VERB = {"loses": "lose", "draws": "draw", "mills": "mill", "discards": "discard"}


def _its_controller(verb: str, rest: str) -> "ItsControllerDoes | None":
    """ "Its controller loses 2 life." read as "You lose 2 life.", done by the previous target's controller; only an effect without a
    target of its own (CR 115.1: the sentence names no new target)."""
    if re.search(r"\byou\b", rest, re.I):  # "Its controller loses 2 life and you gain 2 life.": "you" is the caster, not them
        return None
    inner = _parse([f"You {_YOU_VERB[verb]} {rest}."]) or _parse([f"{_YOU_VERB[verb].capitalize()} {rest}."])  # "Mill three cards."
    return ItsControllerDoes(tuple(inner)) if inner and not any(target_kind(e) or binding(e) for e in inner) else None


def _parse(sentences: list[str]) -> list | None:
    effects = []
    for sentence in sentences:
        # A sentence a template already reads is taken as written; only the others are rewritten (_clauses).
        found = [effect] if (effect := _template(sentence)) is not None else [_template(c) for c in _clauses(sentence)]
        if None in found:
            return None
        for effect in found:  # one sentence can make several effects (a fight has two targets)
            effects += effect if isinstance(effect, list) else [effect]
    for i, effect in enumerate(effects):
        if isinstance(effect, _KickedInsteadTail):  # "that creature" is what the effect before it targets
            kind = target_kind(effects[i - 1]) if i else None
            about = re.sub(r"\bthat (?:creature|permanent)\b", f"target {kind}", effect.text) if kind else ""
            replaced = _parse(_split_sentences(about[:1].upper() + about[1:] + ".")) if about else None
            if not replaced:
                return None
            effects[i] = KickedReplaces(tuple(replaced))
        if isinstance(effect, ItsControllerDoes) and not (i and target_kind(effects[i - 1])):
            return None  # "its controller" is the controller of the target just before (Fate Foretold's dying creature isn't one)
        if isinstance(effect, KickedInstead) and not (i and hasattr(effects[i - 1], effect.field)):
            return None  # "instead" has to change the effect just before it
        if isinstance(effect, KickedReplaces) and not i:
            return None
    if effects and isinstance(effects[0], Suspect) and effects[0].binds == PREVIOUS_TARGET:
        effects[0] = replace(effects[0], binds=SOURCE)  # "When this creature enters, suspect it.": no target before it, so "it" is the source
    merged: list | None = _merge_no_regen(effects)
    for merge in (_merge_three_way, _merge_copy, _merge_control, _merge_impulse, _merge_votes, _merge_hand_discard, _merge_animate, _merge_mana_drain, _merge_exile, _merge_put_back, _merge_loot, _merge_conditional, _merge_drain, _merge_wipe_gift, _merge_reveal_top, _merge_token_counters, _merge_new_target, _merge_stun_self, _merge_stun, _merge_attacking_tokens, _merge_prevention, _merge_token_copies, _merge_target_copies):  # each returns None for a line it rejects
        if merged is None:
            return None
        merged = merge(merged)
    return merged


def _merge_impulse(effects: list) -> list | None:
    """"Look at the top five cards of your library. You may reveal a creature card from among them and put it into your
    hand. Put the rest on the bottom ..." becomes one Impulse; a look or take that isn't completed isn't understood."""
    merged: list = []
    i = 0
    while i < len(effects):
        effect = effects[i]
        if isinstance(effect, LookAtTop) and i + 1 < len(effects) and isinstance(effects[i + 1], TakeFromTop):
            take = effects[i + 1]
            i += 2
            if take.card_type is not None or take.rest is None:  # the optional reveal, and "Put one of those cards into your hand.",
                kicked = i < len(effects) and isinstance(effects[i], KickedInstead)  # need the rest-on-the-bottom sentence (Consult the
                if not (i + kicked < len(effects) and isinstance(effects[i + kicked], RestOnBottom)):  # Star Charts: after its kicked clause)
                    return None
                take = dataclasses.replace(take, rest=effects[i + kicked].to)
                del effects[i + kicked]
            merged.append(Impulse(effect.count, take.card_type, take.to, effect.count if take.take == "all" else take.take, take.rest or "bottom"))
            continue
        if isinstance(effect, (LookAtTop, TakeFromTop, RestOnBottom)):
            return None
        merged.append(effect)
        i += 1
    return merged


def _merge_stun_self(effects: list) -> list:
    """"Whenever this creature attacks, put a stun counter on it.": with no earlier effect to follow, "it" is the creature itself."""
    merged: list = []
    for effect in effects:
        aimed = any(target_kind(e) or binding(e) in (SUBJECT, PLAYER) for e in merged)
        merged.append(PutStunOnSource(effect.count) if isinstance(effect, PutStunCounters) and not aimed else effect)
    return merged


def _merge_stun(effects: list) -> list | None:
    """"Tap up to two target creatures. Put a stun counter on each of them." is a stun counter after each tap; a lone "each of
    them" has nothing to refer to, so the line isn't understood."""
    merged: list = []
    for effect in effects:
        if not isinstance(effect, PutStunOnEach):
            merged.append(effect)
            continue
        taps: list = []
        while merged and isinstance(merged[-1], Tap):
            taps.insert(0, merged.pop())
        if not taps:
            return None
        for tap in taps:
            merged += [tap, PutStunCounters(effect.count)]
    return merged


def _support(count: int) -> list:
    """Support N (CR 701.34a): "Put a +1/+1 counter on each of up to N other target creatures." ("other": not the permanent supporting;
    an instant or sorcery has no such permanent, so "other" leaves nothing out)."""
    return [PutCounters(1, "+1/+1", "creature", another=True, optional_target=True, distinct=n > 0) for n in range(count)]


def _copy_from_graveyard(kind: str, mana_value: str | None, whose: str) -> str:
    """The graveyard target of "exile target <kind> card [with mana value ...] from <whose> graveyard. Copy it. You may cast the copy ..."."""
    limit = ("" if not mana_value else ("|mv<=power" if "or equal" in mana_value else "|mv<power") if "power" in mana_value
             else f"|mv<={''.join(ch for ch in mana_value if ch.isdigit())}")
    owner = {"your": "yours", "a": "any", "an opponent's": "opponents"}[whose.lower()]
    return f"graveyard:{kind.lower()}{limit}:{owner}"


def _singular(word: str) -> str:
    if word.endswith("ves") and word.lower().removesuffix("ves") in ("el", "wol", "dwar", "werewol"):  # Elves, Wolves, Dwarves, Werewolves
        return word.removesuffix("ves") + "f"
    if word.lower() == "heroes":  # Hawkeye, Trick Shot: "the number of Heroes you control"
        return word[:-2]
    return word if word.endswith("ss") or word.lower() == "plains" else word.removesuffix("s")


_CONDITIONS = [
    (re.compile(r"each player has no cards in hand"), lambda m: Condition("all_hands_empty")),
    (re.compile(r"creatures you control have total power (\d+) or greater"), lambda m: Condition("creature_power_at_least", int(m[1]))),
    (re.compile(r"you control a creature with power (\d+) or greater"), lambda m: Condition("creature_with_power", int(m[1]))),
    (re.compile(r"(?:this creature's|CARDNAME's) power is (\d+) or greater"), lambda m: Condition("source_power_at_least", int(m[1]))),  # Kitsa
    (re.compile(r"(?:that land|it) is an? (Plains|Island|Swamp|Mountain|Forest)"), lambda m: Condition("subject_land_type", what=m[1])),  # Emeria Shepherd
    (re.compile(r"(?:this creature|CARDNAME) isn't a token"), lambda m: Condition("source_not_token")),  # Progenitor Mimic
    (re.compile(r"(?:this creature|CARDNAME) is monstrous"), lambda m: Condition("source_monstrous")),  # CR 701.37b
    (re.compile(r"you control (three) or more creatures with different powers"), lambda m: Condition("different_powers", _number(m[1]))),  # Coven
    (re.compile(r"this is the (first|second|third) time this ability has resolved this turn"),  # Tannuk, Memorial Ensign
     lambda m: Condition("nth_resolution", ("first", "second", "third").index(m[1]) + 1)),
    (re.compile(r"you created a token this turn"), lambda m: Condition("created_token")),
    (re.compile(r"you control the artifact with the greatest mana value or tied for the greatest mana value"),  # Padeem
     lambda m: Condition("greatest_artifact")),
    (re.compile(r"you control (seven) or more lands with different names"),  # Field of the Dead
     lambda m: Condition("lands_different_names", _number(m[1]))),
    (re.compile(r"you control (eight) or more artifacts with the same name as one another"),  # Mechanized Production
     lambda m: Condition("same_name_artifacts", _number(m[1]))),
    (re.compile(r"you attacked this turn"), lambda m: Condition("attacked_this_turn")),  # Raid
    (re.compile(r"you control your commander"), lambda m: Condition("control_commander")),  # Lieutenant
    (re.compile(r"a library has (twenty|\d+) or fewer cards in it"),
     lambda m: Condition("any_library_at_most", 20 if m[1] == "twenty" else int(m[1]))),
    (re.compile(r"an opponent was dealt (\d+) or more damage this turn"), lambda m: Condition("opponent_damage_at_least", int(m[1]))),
    (re.compile(r"an opponent has (one|two|three|four|five|six|seven|eight|nine|\d+) or more poison counters?"),  # Corrupted
     lambda m: Condition("opponent_poison_at_least", _number(m[1]))),
    (re.compile(rf"you attacked with {_N_FIXED} or more creatures this turn"), lambda m: Condition("attacked_with_at_least", _number(m[1]))),
    (re.compile(r"a card left your graveyard this turn"), lambda m: Condition("graveyard_left")),
    (re.compile(r"a land entered the battlefield under your control this turn|you had a land enter the battlefield under your control this turn"),
     lambda m: Condition("land_entered")),  # (Groundswell)
    (re.compile(r"you control a prime number of lands"), lambda m: Condition("lands_prime")),
    (re.compile(r"you gained life this turn"), lambda m: Condition("gained_life")),
    (re.compile(r"you cast this spell during your main phase"), lambda m: Condition("your_main_phase")),  # Addendum
    (re.compile(rf"you(?:'ve)? gained {_N_FIXED} or more life this turn"), lambda m: Condition("gained_life_at_least", _number(m[1]))),
    (re.compile(rf"{_N_FIXED} or more creatures died this turn"), lambda m: Condition("creatures_died", _number(m[1]))),
    (re.compile(r"a creature died this turn"), lambda m: Condition("creatures_died", 1)),  # Morbid
    (re.compile(r"an opponent controls more lands than you"), lambda m: Condition("opponent_more_lands")),
    (re.compile(rf"X is {_N_FIXED} or more"), lambda m: Condition("x_at_least", _number(m[1]))),
    (re.compile(r"this card is in your graveyard"), lambda m: Condition("in_graveyard")),
    (re.compile(r"you control another creature named CARDNAME"), lambda m: Condition("another_named")),  # Faerie Miscreant
    (re.compile(r"you control another ((?-i:[A-Z][a-z]+))"), lambda m: Condition("control_another", 1, m[1])),  # Dain's Company: a Dwarf
    (re.compile(r"there is an instant card and a sorcery card in your graveyard"), lambda m: Condition("instant_and_sorcery_in_graveyard")),  # Flow State
    (re.compile(r"that player controls more lands than you"), lambda m: Condition("player_more_lands")),
    (re.compile(r"an opponent controls more creatures than you"), lambda m: Condition("opponent_more_creatures")),
    (re.compile(rf"that spell's mana value is {_N_FIXED} or greater"), lambda m: Condition("spell_mv_at_least", _number(m[1]))),
    (re.compile(rf"that creature has power {_N_FIXED} or greater"), lambda m: Condition("target_power_at_least", _number(m[1]))),
    (re.compile(r"you've cast an? (instant or sorcery spell|creature spell|noncreature spell|spell) this turn"),
     lambda m: Condition("cast_this_turn", what=m[1])),
    (re.compile(r"you've cast another spell this turn"), lambda m: Condition("cast_this_turn", 2, "spell")),  # Sage of the Skies: it and one more
    (re.compile(rf"you've cast {_N_FIXED} or more (instant and sorcery spells|spells) this turn"),  # Arclight Phoenix
     lambda m: Condition("cast_this_turn", _number(m[1]), m[2].replace(" spells", " spell").replace("spells", "spell"))),
    (re.compile(rf"you control {_N_FIXED} or more (white|blue|black|red|green) permanents"),
     lambda m: Condition("control_color_at_least", _number(m[1]), m[2])),
    (re.compile(rf"you control {_N_FIXED} or more legendary creatures"),
     lambda m: Condition("control_at_least", _number(m[1]), "legendary creature")),  # Clive's Hideaway
    (re.compile(rf"you control {_N_FIXED} or more ([A-Za-z]+)"),
     lambda m: Condition("control_at_least", _number(m[1]), _singular(m[2]))),
    (re.compile(r"your speed is 4"), lambda m: Condition("max_speed")),  # Max speed
    (re.compile(r"CARDNAME is harnessed"), lambda m: Condition("harnessed")),
    (re.compile(r"CARDNAME is a creature"), lambda m: Condition("source_is_creature")),
    (re.compile(r"this spell was cast using teamwork"), lambda m: Condition("teamwork")),  # Crossover Collaboration  # Hydro-Man: not while he is a land  # an Infinity Stone's \u221e ability
    (re.compile(r"you control no creatures with ([a-z]+)"), lambda m: Condition("control_none_keyword", what=m[1])),
    (re.compile(r"you control no ([A-Za-z]+)"), lambda m: Condition("control_none", what=_singular(m[1]))),
    (re.compile(r"you don't control an? ([A-Za-z]+) creature token"), lambda m: Condition("control_none_token", what=m[1])),
    (re.compile(r"you control a basic land"), lambda m: Condition("control_at_least", 1, "basic land")),  # Gleaming Bastion
    (re.compile(r"this land entered this turn"), lambda m: Condition("source_entered_this_turn")),  # Gleaming Bastion
    (re.compile(r"you control an? ([A-Za-z]+) or (?:an? )?([A-Za-z]+)"), lambda m: Condition("control_at_least", 1, f"{m[1]} or {m[2]}")),
    (re.compile(r"you control an? ([A-Za-z]+)"), lambda m: Condition("control_at_least", 1, _singular(m[1]))),
    (re.compile(r"it's your turn"), lambda m: Condition("your_turn")),
    (re.compile(r"it's not your turn"), lambda m: Condition("not_your_turn")),  # Eddymurk Crab
    (re.compile(r"it's your first, second, or third turn of the game"), lambda m: Condition("own_first_turns", 3)),  # Starting Town
    (re.compile(r"it's not a token"), lambda m: Condition("source_not_token")),
    (re.compile(r"you control no other creatures"), lambda m: Condition("control_no_other", what="creature")),
    (re.compile(r"that player didn't cast an? ([a-z]+) spell this turn"), lambda m: Condition("player_cast_none", what=m[1])),
    (re.compile(rf"that player has {_N_FIXED} or fewer cards in hand"), lambda m: Condition("player_hand_at_most", _number(m[1]))),
    (re.compile(rf"(?:{_SELF}) has no {_COUNTER} on it"), lambda m: Condition("source_no_counters", what=_counter_name(m[1]))),
    (re.compile(rf"(?:{_SELF}) has counters on it"), lambda m: Condition("source_any_counters")),  # The Ozolith
    (re.compile(r"it had counters on it"), lambda m: Condition("subject_had_counters")),  # The Ozolith: the creature that left
    (re.compile(rf"(?:(?:it|{_SELF}) has|there are) {_N_FIXED} or more {_COUNTER} on (?:it|{_SELF})"),  # Primal Amulet: "there are"
     lambda m: Condition("source_counters_at_least", _number(m[1]), _counter_name(m[2]))),
    (re.compile(r"you're the monarch"), lambda m: Condition("monarch")),
    (re.compile(rf"you have {_N_FIXED} or more cards in hand"), lambda m: Condition("hand_at_least", _number(m[1]))),
    (re.compile(r"you have no cards in hand"), lambda m: Condition("hand_none")),
    (re.compile(rf"(?:{_SELF}|he|she) was kicked(?: with its ({_MANA_SYMBOLS}) kicker)?"),
     lambda m: Condition("kicked", what=m[1] or "")),
    (re.compile(r"you have the city's blessing"), lambda m: Condition("citys_blessing")),
    (re.compile(rf"{_SELF} isn't prepared"), lambda m: Condition("not_prepared")),
    (re.compile(r"(?:it|that creature) has greater power or toughness than (?:this creature|CARDNAME)"), lambda m: Condition("subject_greater")),
    (re.compile(r"it doesn't have the same name as another creature you control or a creature card in your graveyard"),
     lambda m: Condition("subject_unique_name")),  # Guardian Project
    (re.compile(rf"{_SELF} isn't renowned"), lambda m: Condition("not_renowned")),
    (re.compile(r"this spell was foretold"), lambda m: Condition("foretold")),
    (re.compile(r"this spell was cast from your hand"), lambda m: Condition("cast_from_hand")),  # Apex of Power
    (re.compile(r"the discarded card wasn't a land card"), lambda m: Condition("discarded_nonland")),
    (re.compile(r"a permanent left the battlefield under your control this turn"), lambda m: Condition("revolt")),
    (re.compile(r"no mana was spent to cast it"), lambda m: Condition("no_mana_spent")),
    (re.compile(r"no colored mana was spent to cast it"), lambda m: Condition("no_colored_mana_spent")),  # Void Mirror  # Vexing Bauble: the spell that set it off  # Revolt (an ability word, CR 207.2c)
    (re.compile(rf"\{{([WUBRG])\}}\{{([WUBRG])\}} was spent to cast (?:it|{_SELF})"), lambda m: Condition("mana_spent_colors", what=m[1] + m[2])),  # Deceit
    (re.compile(r"you didn't cast a spell this turn"), lambda m: Condition("no_spell_cast_turn")),
    (re.compile(r"there are four or more card types among cards in your graveyard"), lambda m: Condition("delirium")),
    (re.compile(r"there are (two|three|four|five) or more card types among cards exiled with (?:this creature|CARDNAME)"),
     lambda m: Condition("exiled_with_types", count=_number(m[1]))),  # Keen-Eyed Curator
    (re.compile(r"the sacrificed creature's toughness was (\d+) or greater"), lambda m: Condition("sacrificed_toughness_at_least", int(m[1]))),  # Witch's Oven
    (re.compile(r"you've completed a dungeon"), lambda m: Condition("completed_dungeon")),  # White Plume Adventurer
    (re.compile(r"each player has (\d+) or less life"), lambda m: Condition("each_life_at_most", int(m[1]))),
    (re.compile(rf"{_SELF} is equipped"), lambda m: Condition("source_equipped")),
    (re.compile(r"no spells were cast last turn"), lambda m: Condition("no_spells_last_turn")),
    (re.compile(r"a player cast two or more spells last turn"), lambda m: Condition("two_spells_last_turn")),
    (re.compile(r"it's (day|night)"), lambda m: Condition(m[1])),
    (re.compile(rf"{_SELF} is tapped"), lambda m: Condition("source_tapped")),
    (re.compile(rf"(?:{_SELF} is|it's) untapped"), lambda m: Condition("source_untapped")),  # Howling Mine; Paradise Druid
    (re.compile(r"no creatures are on the battlefield"), lambda m: Condition("no_creatures")),  # Pestilence
    (re.compile(r"that player has no cards in hand"), lambda m: Condition("player_hand_at_most", 0)),  # Ghirapur Orrery
    (re.compile(r"you control at least (two|three) other ((?-i:[A-Z][a-z]+))"), lambda m: Condition("control_another", _number(m[1]), m[2])),  # Svyelun
    (re.compile(r"you control no other ([A-Za-z]+)"), lambda m: Condition("control_no_other", what=_singular(m[1]))),
    (re.compile(r"you cast (?:it|him|her)|it was cast"), lambda m: Condition("cast_it")),  # Doomsday Excruciator, Uldaros Theorix
    (re.compile(r"a modified creature died under your control this turn"), lambda m: Condition("modified_died")),
    (re.compile(rf"{_N_FIXED} or more of those creatures are attacking you and/or planeswalkers you control"),
     lambda m: Condition("attackers_at_least", _number(m[1]))),
    (re.compile(r"none of those creatures attacked you"), lambda m: Condition("attackers_at_most", 0)),
    (re.compile(r"that opponent has more life than another of your opponents"), lambda m: Condition("defender_more_life")),
    (re.compile(r"you were the monarch as the turn began"), lambda m: Condition("monarch_at_turn_start")),
    # Eminence: the ability only works from those two zones, which is where the game looks for it.
    (re.compile(rf"{_SELF} is in the command zone or on the battlefield"), lambda m: Condition("eminence")),
    (re.compile(rf"(?:there are {_N_FIXED} or more cards in your graveyard|{_N_FIXED} or more cards are in your graveyard)"),
     lambda m: Condition("graveyard_at_least", _number(m[1] or m[2]), "card")),
    (re.compile(r"an opponent was dealt noncombat damage this turn"), lambda m: Condition("opponent_dealt_noncombat_damage")),
    (re.compile(r"an opponent lost life this turn"), lambda m: Condition("opponent_lost_life")),  # Fireglass Mentor
    (re.compile(rf"(a player|an opponent) lost {_N_FIXED} or more life this turn"),  # Y'shtola, Night's Blessed; Knight of the Ebon Legion
     lambda m: Condition("lost_life_at_least", _number(m[2]), "opponent" if m[1] == "an opponent" else "player")),
    (re.compile(rf"there are {_N_FIXED} or more ([a-z]+(?: and/or [a-z]+)?|Lesson) cards in your graveyard"),  # Accumulate Wisdom: Lessons
     lambda m: Condition("graveyard_at_least", _number(m[1]), m[2].replace(" and/or ", " or "))),
    (re.compile(rf"a player has {_N_FIXED} or fewer cards in hand"), lambda m: Condition("any_hand_at_most", _number(m[1]))),
    (re.compile(r"an opponent has more cards in hand than you"), lambda m: Condition("opponent_more_cards")),
    (re.compile(rf"an opponent has {_N_FIXED} or less life"), lambda m: Condition("opponent_life_at_most", _number(m[1]))),
    (re.compile(r"you have (\d+) or more life"), lambda m: Condition("life_at_least", int(m[1]))),  # Felidar Sovereign, Serra Ascendant
    (re.compile(rf"you have exactly {_N_FIXED} cards in your hand"), lambda m: Condition("hand_exactly", _number(m[1]))),  # Triskaidekaphile
    (re.compile(r"you control a legendary creature"), lambda m: Condition("control_at_least", 1, "legendary creature")),  # Rivendell
]


def _condition(text: str) -> Condition | None:
    for pattern, build in _CONDITIONS:
        if m := pattern.fullmatch(text):
            return build(m)
    first, _, rest = text.partition(" or if ")  # "if A or if B": either holds (Gleaming Bastion)
    if rest and (head := _condition(first)) is not None and (tail := _condition(rest)) is not None:
        return dataclasses.replace(head, otherwise=tail)
    first, _, rest = text.partition(" and ")  # "if A and B": both must hold (Zimone)
    while rest:
        if (head := _condition(first)) is not None and (tail := _condition(rest)) is not None:
            return dataclasses.replace(head, also=tail)
        more, _, rest = rest.partition(" and ")
        first = f"{first} and {more}"
    return None


_SPELL_MASTERY = re.compile(r"^(?:Spell mastery|Domain|Delirium|Ferocious|Converge) \u2014 ")  # the condition stays in the sentence; an ability word is only a label (CR 207.2c)


_SPELL_COLORS = re.compile(r"the number of colors that spell is", re.I)  # Mana Cannons


# --- the sentences that only qualify the effect before them (follow.py) ---------------------------------------------------------------
# (here, after every class they name, since each is built as the module loads; `_parse` runs them in the order it lists them)

# "Copy target instant or sorcery spell. You may choose new targets for the copy." is one effect. The second sentence on its own has no
# copy to refer to, so the line isn't understood.
_merge_copy = Follows(Follow(NewTargets, (CopySpell, CopyTriggeringSpell, CopyTriggeredAbility, CopySpellTimes, CopyPreviousTarget),
                             lambda previous, marker: dataclasses.replace(previous, new_targets=True) if hasattr(previous, "new_targets") else previous),  # (CopySpellTimes's copies always may)
                      Follow(_TwiceFromGraveyard, CopySpell, set_fields(twice_from_graveyard=lambda m: True)),
                      Follow(_IfPermanentCopyGains, CopyTriggeringSpell, set_fields(permanent_changes=lambda m: m.changes)))


# Mana Drain's second sentence belongs to the Counter before it, and Chaos Warp's to its ChaosWarp; alone they aren't understood.
_merge_mana_drain = Follows(Follow(_ChaosPut, ChaosWarp), Follow(_DelayedMana, Counter, set_fields(delayed_mana=lambda m: True)))


# "... put them back in any order. You may shuffle." is one effect; "You may shuffle." alone isn't understood.
_merge_put_back = Follows(Follow(_MayShuffle, PutBackTop, set_fields(shuffle=lambda m: True)))


# "Each opponent loses X life. You gain life equal to the life lost this way." is one effect.
_merge_drain = Follows(Follow(_GainLifeLost, OpponentsLoseLife, lambda previous, marker: Drain(previous.amount)))


# "Change the target of target spell that targets only a player. The new target must be a player." is one effect; a lone "The new target
# must be ..." has nothing to refer to, so the line isn't understood.
_merge_new_target = Follows(Follow(NewTargetMustBe, ChangeTarget, set_fields(to=lambda m: m.kind), fits=lambda previous, marker: not previous.to))


# "Destroy all creatures. They can't be regenerated." becomes one destroy effect that skips regeneration.
_merge_no_regen = Follows(Follow(CannotRegenerate, (Destroy, DestroyAll), set_fields(no_regen=lambda m: True), strict=False))


# Threaten: "Gain control of target creature until end of turn. Untap that creature. It gains haste until end of turn." is one effect. A
# lone "Untap that creature." has nothing to refer to, so the line isn't understood; the haste sentence is an effect of its own anywhere else.
_merge_control = Follows(
    Follow(UntapThat, GainControl, set_fields(untap=lambda m: True)),
    Follow(PumpSource, GainControl, set_fields(haste=lambda m: True), strict=False,
           fits=lambda previous, marker: previous.untap and marker.modifier.keywords == frozenset({"haste"})
           and marker.modifier.power == marker.modifier.toughness == 0),
    Follow(_ItGains, GainControl, set_fields(haste=lambda m: True), strict=False,  # Act of Treason: "It gains haste until end of turn."
           fits=lambda previous, marker: previous.untap and marker.keywords == frozenset({"haste"})))


# Counter + "exile it instead" is one Counter(exile); Exile + "return it at the beginning of the next end step" is one Flicker; ExileTop +
# "you may play it" is one ExileTop(play), and Mill + "you may play that card this turn" one Mill(play_this_turn). A leftover second half
# isn't understood.
_merge_exile = Follows(
    Follow(ExileInstead, Counter, set_fields(exile=lambda m: True)),
    Follow(ReturnLater, Exile, lambda previous, marker: Flicker(previous.target, "end_step", marker.to, marker.under_owner, previous.another)),
    Follow(PlayExiled, ExileTop, set_fields(play=lambda m: m.until, spells_only=lambda m: m.spells_only), fits=lambda previous, marker: not previous.play),
    Follow(PlayExiled, Mill, set_fields(play_this_turn=lambda m: True)),  # Tablet of Discovery: "Mill a card. You may play that card this turn."
    Follow(_ChooseOneOfThem, ExileTop, set_fields(choose_one=lambda m: True), fits=lambda previous, marker: previous.count != 1 and not previous.play),
    Follow(_LeftoversToGraveyard, ExileTop, set_fields(leftovers_token=lambda m: m.token)),
    Follow(_FreeIfFromGraveyard, ExileTop, set_fields(free_from_graveyard=lambda m: True), fits=lambda previous, marker: bool(previous.play)),
    Follow(_IfExiledThen, ExileTop,  # Bonehoard Dracosaur
           lambda previous, marker: dataclasses.replace(previous, if_exiled=previous.if_exiled + ((marker.card_type, marker.effect),)),
           strict=False))  # after another exile (Feral Appetite), a later table folds it


_COPY_SENTENCES = (CopyToken, CopySubjectToken, CopyHostToken, CopySelfToken, CopyEachToken, CopyExiledWith)  # "Create a token that's a copy of ..."


_CONDITIONAL = Follows(
    Follow(_InsteadDraw, Draw, set_fields(more=lambda m: m.count, more_if=lambda m: m.condition)),
    Follow(_InsteadTake, Impulse, lambda previous, marker: dataclasses.replace(previous, more=marker.count or previous.count,
                                                                               more_if=marker.condition),
           fits=lambda previous, marker: previous.card_type is None and previous.rest == "bottom"),
    Follow(_InsteadMana, AddMana, set_fields(more=lambda m: m.units, more_if=lambda m: m.condition)),
    Follow(_StunPerNonlandDiscard, Discard, lambda previous, marker: DiscardThenStun(previous.count, marker.kind),
           fits=lambda previous, marker: previous.who == "you" and previous.count is not None and not previous.random),
    Follow(_ExileTokenAtEnd, (CreateTokens, *_COPY_SENTENCES), set_fields(exile_at_end=lambda m: True)),
    Follow(_EachAttackerDoesTheSame, object, lambda previous, marker: EachAttackerToo((previous,)),  # Curse of Opulence
           fits=lambda previous, marker: not target_kind(previous)),
    Follow(_ExileTokenAtEnd, ReturnFromGraveyard, set_fields(at_end=lambda m: "exile"), fits=lambda previous, marker: previous.to == "battlefield"),
    Follow(_TokenHasHaste, ReturnFromGraveyard, set_fields(haste=lambda m: True),  # Whip of Erebos: "It gains haste."
           fits=lambda previous, marker: previous.to == "battlefield"),
    Follow(_ReanimateRider, ReturnFromGraveyard, lambda previous, marker: dataclasses.replace(previous, **{marker.field: marker.value}),
           fits=lambda previous, marker: previous.to == "battlefield"),
    Follow(_ThatCreatureGains, ReturnFromGraveyard, set_fields(haste=lambda m: True),  # Dawn of the Dead: "... haste until end of turn."
           fits=lambda previous, marker: previous.to == "battlefield" and marker.keywords == frozenset({"haste"})),
    Follow(_InsteadTokens, CreateTokens, set_fields(more=lambda m: m.count, more_if=lambda m: m.condition)),
    Follow(_UntapThoseLands, RevealLands, set_fields(untap_if=lambda m: m.condition)),
    Follow(_UntapThatLand, FetchBasicLand, set_fields(untap_if=lambda m: m.condition)),
    Follow(_ManaForEachDestroyed, DestroyAll, set_fields(mana_each=lambda m: m.options)),
    Follow(_LifeForEachDestroyed, DestroyAll, set_fields(life_each=lambda m: m.life)),
    Follow(_DrawPerReturned, ReturnAnyNumber, set_fields(draw=lambda m: True)),
    Follow(_NoLifeGainForDamaged, Damage, set_fields(no_life_gain=lambda m: True)),
    Follow(_DrawPerUnable, Discard, set_fields(draw_per_unable=lambda m: True), fits=lambda previous, marker: previous.who == "each opponent"),
    Follow(_Otherwise, IfElse, set_fields(otherwise=lambda m: m.effects)),
    Follow(_IfFlip, FlipCoin, lambda previous, marker: FlipCoin(marker.effect, marker.on_win), fits=lambda previous, marker: previous.then is None),
    Follow(_IfFlip, FlipCoin, lambda previous, marker: dataclasses.replace(previous, otherwise=marker.effect),  # Krark: the other result
           fits=lambda previous, marker: previous.then is not None and previous.otherwise is None and marker.on_win != previous.on_win),
    Follow(_DrawIfYouControlledIt, ReturnToHand, set_fields(draw_if_yours=lambda m: True)),
    Follow(_ThatCreatureGains, Attach, set_fields(grant=lambda m: m.keywords), fits=lambda previous, marker: not previous.grant),
    Follow(_UntapThoseCreatures, (PumpEach, PutCountersOnEach), set_fields(untap=lambda m: True)),
    Follow(_LosesAbilitiesWhileSource, Tap, set_fields(strip_while_source=lambda m: True)),
    Follow(_LockedWhileTapped, Tap, set_fields(lock_while_tapped=lambda m: True)),
    Follow(_CounterIfReturned, ReturnToHand, set_fields(counter_on_source=lambda m: m.counter)),
    Follow(_ExileCastThisWay, (MayCastFromGraveyard, CastTargetFromGraveyardFree), set_fields(exile_after=lambda m: True)),
    Follow(_InsteadDamage, Damage, set_fields(instead=lambda m: m.amount, instead_if=lambda m: m.condition),
           fits=lambda previous, marker: previous.instead_if is None),
    Follow(_InsteadManaValue, Destroy, set_fields(instead_mana_value=lambda m: m.most, instead_if=lambda m: m.condition),
           fits=lambda previous, marker: previous.if_mana_value is not None),
    Follow(_PutFromAmongThem, Mill, set_fields(put=lambda m: m.kind, put_to=lambda m: m.to)),
    Follow(LoseLifeEqualToManaValue, RevealTopToHand, set_fields(lose_life=lambda m: True), strict=False),  # Dark Confidant
    Follow(_ThatAlsoGains, Pump, lambda previous, marker: dataclasses.replace(
        previous, modifier=dataclasses.replace(previous.modifier, keywords=previous.modifier.keywords | marker.keywords))),
    Follow(_ThatGainsIf, Pump, set_fields(more_keywords=lambda m: m.keywords, more_if=lambda m: m.condition)),
    Follow(_CounterInsteadIf, Counter, set_fields(firm_if=lambda m: m.condition), fits=lambda previous, marker: bool(previous.unless)),
    Follow(_InsteadSearch, SearchLibrary, lambda previous, marker: IfElse(marker.condition, (marker.search,), (previous,))),
    Follow(_InsteadSearch, SearchForLands, lambda previous, marker: IfElse(marker.condition, (marker.search,), (previous,))),
    Follow(_ToBattlefieldInstead, ReturnFromGraveyard, set_fields(battlefield_if=lambda m: m.condition),
           fits=lambda previous, marker: previous.to == "hand" and previous.battlefield_if is None),
    Follow(_InsteadPump, Pump, set_fields(instead=lambda m: m.modifier, instead_if=lambda m: m.condition),
           fits=lambda previous, marker: previous.instead is None),
    Follow(_InsteadPump, PumpEach, lambda previous, marker: IfElse(marker.condition, (replace(previous, modifier=marker.modifier),), (previous,))),
    Follow(_InsteadTargetLife, TargetGainLife, set_fields(instead=lambda m: m.amount, instead_if=lambda m: m.condition),
           fits=lambda previous, marker: previous.instead_if is None),
    Follow(_InsteadCountersOnSource, PutCountersOnSource, set_fields(instead=lambda m: m.count, instead_if=lambda m: m.condition),
           fits=lambda previous, marker: previous.instead_if is None and previous.counter == marker.counter),
    Follow(_InsteadUntapAll, UntapACreature, set_fields(all_if=lambda m: m.condition)),
    Follow(_ArtifactCreatureGetsCounter, Untap, set_fields(counter_if_artifact_creature=lambda m: True)),  # Tezzeret, Cruel Captain
    Follow(_SubtypeGetsCounter, Flicker, set_fields(counter_if=lambda m: m.subtype),
           fits=lambda previous, marker: previous.when == "now" and previous.to == "battlefield"),  # Essence Flux: "If it's a Spirit, ..."
    Follow(_GainsIfXAtLeast, PutCounters, set_fields(grant=lambda m: m.keywords, grant_at_least=lambda m: m.least)),  # Obsessive Pursuit
    Follow(_BecomesIfNotCreature, PutCounters, set_fields(becomes=lambda m: (m.power, m.toughness, m.subtype))),  # ... and his emblem
    Follow(_TheyGain, PutCountersOnEach, set_fields(grant=lambda m: m.keywords, grant_until_next_turn=lambda m: True),
           fits=lambda previous, marker: marker.until_next_turn),  # Elspeth, Storm Slayer
    Follow(_TheyGain, (PutCountersOnEach, PutCountersOnEachUpToX, DistributeCounters), set_fields(grant=lambda m: m.keywords),
           fits=lambda previous, marker: not marker.until_next_turn),
    Follow(_RecallAttachment, CreateTokens, lambda previous, marker: CreateTokenWithGraveyardAttachment(previous.token),
           fits=lambda previous, marker: previous.count == 1),
    Follow(_AttachItToToken, CreateTokens, lambda previous, marker: CreateTokenAttachSubject(previous.token),
           fits=lambda previous, marker: previous.count == 1),
    Follow(_PopulatedTokenRider, (Populate, *_COPY_SENTENCES), lambda previous, marker: dataclasses.replace(
        previous, haste=previous.haste or marker.haste, sacrifice_at_end=previous.sacrifice_at_end or marker.sacrifice)),
    Follow(_ItHas, CreateTokens, lambda previous, marker: dataclasses.replace(
        previous, token=dataclasses.replace(previous.token, oracle_text=marker.ability)),
           fits=lambda previous, marker: not previous.token.oracle_text),
    # The riders of a copy sentence (see `finish_copies`). "They gain haste" and "exile/sacrifice them" also follow attacking tokens
    # (_merge_attacking_tokens) and "exile those tokens" Twinflame's targets (_merge_target_copies), so those rows are not strict.
    Follow(_TokenHasHaste, _COPY_SENTENCES, lambda previous, marker: dataclasses.replace(
        previous, changes=dataclasses.replace(previous.changes or CopyChanges(), keywords=(previous.changes or CopyChanges()).keywords + ("haste",)))),
    Follow(_TokenGainsHaste, _COPY_SENTENCES, set_fields(haste=lambda m: True)),
    Follow(_TokenGainsHaste, CreateTokens, set_fields(haste=lambda m: True)),  # Siege-Gang Lieutenant, Loyal Apprentice
    Follow(_TokenGainsBlitz, CopyToken, set_fields(blitz=lambda m: True)),  # Jaxis
    Follow((_TheyGainHaste, _ItGains), _COPY_SENTENCES, set_fields(haste=lambda m: True), strict=False,  # "It gains haste until end of turn."
           fits=lambda previous, marker: getattr(marker, "keywords", frozenset({"haste"})) == frozenset({"haste"})),
    Follow(PumpSource, _COPY_SENTENCES, set_fields(haste=lambda m: True), strict=False,  # "It gains haste until end of turn."
           fits=lambda previous, marker: marker.modifier.keywords == frozenset({"haste"}) and marker.modifier.power == marker.modifier.toughness == 0),
    Follow((_ExileThoseTokens, _ExileThemLater), _COPY_SENTENCES, set_fields(exile_at_end=lambda m: True), strict=False),
    Follow(_SacrificeThemLater, _COPY_SENTENCES, set_fields(sacrifice_at_end=lambda m: True), strict=False),
    Follow(_SacrificeTokenUnless, CopySubjectToken, set_fields(sacrifice_unless=lambda m: m.cost)),  # Ashling, the Limitless
    # Lorehold Archivist's spell, The Scarab God: "Exile target creature card from a graveyard. Create a token that's a copy of it."
    Follow(CopySubjectToken, ExileFromGraveyard, lambda previous, marker: dataclasses.replace(previous, copy_token=True, copy_changes=marker.changes),
           strict=False, fits=lambda previous, marker: marker.count == 1 and not (marker.haste or marker.sacrifice_at_end or marker.exile_at_end)),
    Follow(_IfYouDo, ExileOwnGraveyard, set_fields(then=lambda m: m.effect), fits=lambda previous, marker: not isinstance(marker.effect, tuple)),
    Follow(_IfExiledThen, ExileFromGraveyard, set_fields(if_type=lambda m: m.card_type, then=lambda m: m.effect)),
)
