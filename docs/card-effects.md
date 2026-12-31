# Card effects

Every effect, trigger and keyword the engine understands, and what it cannot play yet. To support a card, add its line here (see `CLAUDE.md`).

## Card effects

The `effects` package reads an instant's or sorcery's rules text one sentence at a time. It understands:

| Rules text | Example |
|---|---|
| Draw N cards. | Divination |
| You gain N life. / Each opponent loses N life. | |
| (This spell) deals N damage to any target / target creature / target player / ... | Lightning Bolt |
| Destroy target creature / artifact / enchantment / nonland permanent / ... | Murder |
| Counter target (noncreature / creature / instant or sorcery / artifact / enchantment) spell. | Counterspell, Negate |
| Exile target creature / artifact / nonland permanent / ... | |
| Exile target creature. Its controller gains life equal to its power. | Swords to Plowshares |
| Exile target creature. Its controller may search their library for a basic land card, ... | Path to Exile |
| Exile target player's graveyard. | Tormod's Crypt |
| Exile (another) target nonland permanent ... until this enchantment leaves the battlefield. | Banishing Light |
| Exile another target ...; When this leaves the battlefield, return the exiled card to the battlefield under its owner's control. | Oblivion Ring, Fiend Hunter |
| Exile target creature (you control), then return it to the battlefield under its owner's (your) control. / ... Return it to the battlefield (or its owner's hand) at the beginning of the next end step. | Cloudshift, Flickerwisp |
| Exile target spell. / Counter target spell. If that spell is countered this way, exile it instead ... | Dissipate |
| Exile the top N cards of your library. You may play it (them) this turn. / Until the end of your next turn, you may play those cards. | Reckless Impulse |
| Choose one / two / three / one or both / one or more — • mode • mode ... (also in "When ..., choose one —" and "{T}: Choose one —") | charms and commands, Cleanup Crew |
| Entwine {cost} / Escalate {cost} (mana costs only) | Barbed Lightning (entwine), Blessed Alliance (escalate) |
| Tap all creatures your opponents control. | Cryptic Command |
| Target player (or opponent) draws N cards / gains N life / loses N life. | |
| Exile target card from a graveyard. | |
| Return (another) target permanent to its owner's hand. Return all creatures to their owners' hands. | Cyclonic Rift, Evacuation, Rushing River |
| Return target (creature) card from your graveyard to your hand / to the battlefield. | Raise Dead, Zombify |
| Return another target (artifact, creature, Elf) card from your graveyard to your hand. ("Another" leaves out the dying creature's own card, unless an identical card is also there.) | Myr Retriever, Dutiful Attendant |
| Put target creature card from a graveyard onto the battlefield under your control. | Reanimate |
| Search your library for a (creature / legendary creature / Aura / Equipment / nonbasic land) card (with mana value N or less), (reveal it,) put it into your hand, then shuffle. | Demonic Tutor, Stoneforge-style |
| Search your library for a nonbasic land card / up to two Forest cards, put it onto the battlefield (tapped), then shuffle. | Skyshroud Claim |
| Return target creature card from your graveyard to the battlefield tapped. | |
| Search your library for a card, then shuffle and put that card on top. | Vampiric Tutor |
| {T}: Add one mana of any color / two mana in any combination of colors / {C}{C} / {G}. Spend this mana only to cast KIND spell(s) (of the chosen type) (or activate abilities of ...) (, and that spell can't be countered). (Activate only if ...). Any kind the filters read; the "or activate" clause is read but the mana is not yet offered for abilities. | Cavern of Souls, Maelstrom of the Spirit Dragon, Eldrazi Temple, Shrine of the Forsaken Gods, Secluded Courtyard, Rivaz of the Claw |
| Whenever you / a player tap(s) a KIND for mana, add / that player adds one mana of any type that KIND produced / an additional {X}. If you tap a KIND for mana, it produces twice / three times as much of that mana instead. Any kind the filters read. The trigger's mana is its own, once per tap, and is not multiplied (CR 106.12a, 106.12b); "any type it produced" is any type the permanent can make in that tap. A storage land's mana is not multiplied. | Kinnan, Bonder Prodigy; Nyxbloom Ancient; Mana Reflection; Mana Flare; Crypt Ghast |
| {T}: For each color among permanents you control, add one mana of that color. (Vivid ability word read.) This creature gets +1/+1 for each color among permanents you control. | Bloom Tender, Faeburrow Elder |
| {COST}, {T}: Add X mana in any combination of colors, where X is AMOUNT. (Any amount the effects read; X is worked out when the mana is wanted.) | Selvala, Heart of the Wilds |
| {T}: Add MANA. This mana can't be spent to pay generic mana costs. (Only a colored symbol of a cost takes it.) | Jegantha, the Wellspring |
| Whenever another creature enters, its controller may draw a card if its power is greater than each other creature's power. (The entering creature's controller chooses; a tie is not greater.) | Selvala, Heart of the Wilds |
| {COST}: Untap enchanted creature. (beside the existing "Tap enchanted creature.") | Freed from the Real |
| Put a -1/-1 counter (or any counter) on this creature: EFFECT. The counter is a cost, always payable (CR 118.3); the bot doesn't activate it, having no reason to. | Devoted Druid |
| (You may) tap or untap target permanent / creature. With "When CARDNAME enters and whenever ...", two triggers. | Derevi, Empyrial Tactician |
| You may activate abilities of creatures you control as though those creatures had haste. (CR 302.6: a summoning-sick creature's {T} abilities, mana abilities and mana-costing ones included, work; attacking still needs haste. Only its controller's creatures.) | Tyvar, Jubilant Brawler; Thousand-Year Elixir; Shang-Chi |
| Mill N cards, then (you may) return a KIND card (with mana value N or less) from your graveyard to the battlefield / your hand. (Chosen as the ability resolves, from everything in the graveyard; with "you may" the player may take none.) | Tyvar, Jubilant Brawler |
| {COST}: Put CARDNAME onto the battlefield from the command zone. Offered only while the card is in the command zone, at any time its owner has priority; not a cast, so no commander tax. | Derevi, Empyrial Tactician |
| Whenever another creature you control enters, you may pay {COST}. If you do, put a +1/+1 counter on it. If it's a SUBTYPE, put two +1/+1 counters on it instead. (The creature that entered gets the counters; the payment is asked as the trigger resolves.) | Emiel the Blessed |
| Compleated: a Phyrexian mana symbol in the walker's cost paid with 2 life (the payment does that only when mana will not do) makes it enter with two fewer loyalty counters, per symbol. | Vraska, Betrayal's Sting; Nissa, Ascended Animist |
| Search your library for up to N / any number of (kind) cards (not named CARDNAME) (that each have different names), (reveal them,) put them into your hand / onto the battlefield / into your graveyard, then shuffle. / ... then shuffle and put those cards on top in any order (the searcher chooses the order). | Buried Alive, Tiamat, Goblin Recruiter |
| Search your library for a (legendary) permanent / creature card with mana value less than CARDNAME's power, put that card onto the battlefield / into your hand, then shuffle. (The power is read as the ability resolves.) | Sisay, Weatherlight Captain |
| Reveal the top N cards of your library. Put all (kind) cards (with mana value N or less) revealed this way / from among them into your hand / onto the battlefield and the rest on the bottom of your library in any / a random order. | Goblin Ringleader, Muxus, Goblin Grandee |
| Look at the top N cards of your library. You may put a (kind) card from among them onto the battlefield. Put the rest on the bottom of your library in a random order. | Ureni of the Unwritten |
| You get an emblem with "..." (a loyalty ability's ultimate, usually). The emblem goes to the command zone, is never a permanent, and its text works like a permanent's static or triggered abilities; an emblem whose text the engine cannot read, or that has an activated ability, leaves the loyalty ability unread. | Elspeth, Sun's Champion; Ajani, Adversary of Tyrants; Sorin, Lord of Innistrad |
| You lose N life. | |
| Search your library for up to two basic land cards, reveal those cards, put one onto the battlefield tapped and the other into your hand, then shuffle. | Cultivate, Kodama's Reach |
| Search your library for a (Plains, Island, ...) card, put it onto the battlefield (tapped), then shuffle. | Farseek, Nature's Lore |
| Search your library for up to two basic land cards, put them onto the battlefield tapped, then shuffle. | Explosive Vegetation |
| Scry N. / Surveil N. | |
| Look at the top N cards of your library. Put one of them into your hand and the rest on the bottom. / You may reveal a creature card from among them... | |
| Take an extra turn after this one. / Target player takes an extra turn after this one. | Time Walk, Time Warp |
| After this (main) phase, there is an additional combat phase (followed by an additional main phase). | Relentless Assault |
| Untap all creatures that attacked this turn. / Untap all creatures you control. | Aggravated Assault |
| Untap target land (permanent, creature, ...). / Untap another target creature. / Untap up to two target lands. | |
| Untap all lands (artifacts, permanents, enchantments) you control. | |
| Return all creature tokens / all nontoken creatures to their owners' hands. | Perplexing Test |
| Untap it. / Untap this creature. (in "Whenever this creature attacks, untap it", or "equipped creature ... untap it") | |
| You become the monarch. | Thorn of the Black Rose |
| You take the initiative. | Underdark Explorer |
| Goad target creature. / Goad all creatures you don't control. | Disrupt Decorum |
| Whenever an opponent casts a spell / draws a card, (you may) draw a card / create a Treasure token unless that player pays {N}. | Rhystic Study, Mystic Remora, Smothering Tithe |
| Whenever you become the monarch, ... / Whenever an opponent becomes the monarch, ... | |
| Starting with you, each player votes for X or Y. For each X vote, ... / If X gets more votes (or the vote is tied), ... | Tivit, Seller of Secrets; Plea for Power; Capital Punishment |
| Starting with you, each player votes for a nonland permanent you don't control. Exile each permanent with the most votes or tied for most votes. | Council's Judgment |
| Investigate. | |
| Mill N cards. / Target player (or opponent) mills N cards. / Each opponent (or player) mills N cards. | |
| Discard N cards (at random). / Discard your hand. / Target player (or opponent) discards N cards (at random). / Each opponent (or player) discards N cards or their hand. | Mind Rot, Hymn to Tourach |
| Draw N cards, then discard N cards. / Each player discards their hand, then draws N cards. / Each player draws N cards. | Faithless Looting, Wheel of Fortune |
| Target player reveals their hand. You choose a (nonland / noncreature, nonland / ... with mana value N or less) card from it. That player discards that card. | Thoughtseize, Duress |
| Equip {N} (Equipment) | Swiftfoot Boots, Lightning Greaves |
| Equip—Pay N life. / Sacrifice a creature. / Discard a card. | Blood-style equipment |
| Whenever equipped (enchanted) creature dies / deals combat damage to a player, ... | Sword of Feast and Famine-style |
| When this is put into a graveyard from the battlefield, return it to its owner's hand. | Rancor |
| Enchanted (equipped) creature (land) has "{T}: ..." | Enchanted land has "{T}: Add {G}{G}." |
| Equipped creature gets +N/+N and has keywords. / Enchanted creature gets +N/+N and has keywords. | |
| Enchant creature / land / ... (Auras) | |
| Enchanted creature can't attack or block. | Pacifism |
| Destroy all creatures / artifacts / lands / nonland permanents / ... (optionally "you don't control", "you control") | Wrath of God, Armageddon |
| Exile all creatures / ... | |
| Destroy / exile all creatures with flying / without flying / with power 4 or greater / with toughness 2 or less / nonblack / white | Hurricane-style wipes |
| This spell deals N (or X) damage to each creature / each creature you don't control / each opponent / each player | Pyroclasm |
| ... damage to each creature with flying (and each player) | Electrickery-style |
| Each opponent (or each player) sacrifices a creature / artifact / enchantment / land / permanent. Target player (or opponent) sacrifices one. | Diabolic Edict |
| Sacrifice a creature. | Smothering Abomination |
| Two things joined by "and": "... and you gain 1 life", "You gain 1 life and draw a card", "You draw two cards and lose 2 life" | Blood Artist, Night's Whisper |
| Create N P/T color Subtype (artifact) creature token(s) (with flying, vigilance, ...). | Raise the Alarm |
| Create a P/T ... creature token with (flying and) "<an ability we understand>" | Pest: "When this creature dies, you gain 1 life." |
| Create N Treasure / Clue / Food token(s). | Smothering Tithe |
| Exile target monocolored permanent. | Vanishing Verse |
| Look at the top three cards of your library. Put one of them into your hand, put one of them on the bottom of your library, and exile one of them. You may play the exiled card this turn. (with fewer cards, the hand and the bottom come first) | Expressive Iteration |
| Exile target creature. Its controller manifests the top card of their library. | Reality Shift |
| Shuffle your library. As many times as you choose, you may exile the top card of your library. If the total mana value of the cards exiled this way is 13 or less, you may cast any number of spells from among those cards without paying their mana costs. (you are asked after each card, shown the running total; bots stop at 4 cards or total 9) | Dance with Calamity |
| Create a token that's a copy of target creature (you control). / Populate. | Growing Ranks |
| Create a 3/3 ... token, then populate. (the new token may be the one copied; "token with trample, then populate" too) | Horncaller's Chant |
| Create a token that's a copy of another target creature you control(, except it isn't legendary). It gains haste. Sacrifice it at the beginning of the next end step. (also five tokens) | Orthion, Tempestra |
| Target player draws cards equal to half the number of cards in their library and loses half their life. Round up each time. | Peer into the Abyss |
| Whenever equipped creature deals combat damage to a player, that player loses half their life, rounded up. ("that player" is who was hit) | Quietus Spike |
| When this Aura enters, put a +1/+1 counter on enchanted creature. / Have the base power and toughness of other creatures you control become equal to CARDNAME's power and toughness until end of turn. | Seismic Tutelage, Tanazir Quandrix |
| When this creature dies, return it to the battlefield tapped under its owner's control at the beginning of their next upkeep. | Phytotitan |
| Draw a card (two, three cards) at the beginning of the next turn's upkeep. ("You draw ..." and the plain wording; an enters trigger too.) The cards come at the next upkeep, whoever's it is, and only the player who cast it draws them. | Portent, Clairvoyance, Flare, Balduvian Rage, Heal, Carrier Pigeons, Pyknite, Arcane Denial |
| You may put a creature card from your hand onto the battlefield. If you do, sacrifice it unless you pay its mana cost reduced by {2}. | Flash |
| Mill four cards, then return a creature card and a land card from your graveyard to your hand / a creature card to the battlefield (tapped). ("Exile this land" as a cost works) | Sudden Reclamation, Tomb Fortress, Port of Karfell |
| When this creature enters, if it's not a token, each opponent creates a token that's a copy of it. The tokens are goaded for the rest of the game. | Life of the Party |
| You lose all but 1 life. / When this creature leaves the battlefield, you gain life equal to the life you lost when it entered. | Soulgorger Orgg |
| Create a token that's a copy of another target creature you control. (not the source itself) | |
| Create a token that's a copy of it, tapped and attacking. (the copy attacks whom the source attacks; it is never declared, so attack triggers don't see it) | |
| Target player loses half their life, rounded up / rounded down. | |
| Double the number of +1/+1 counters on target creature. | |
| When this creature dies, return it to the battlefield (tapped). / ... under its owner's control. (a token is gone for good) | |
| You may put a creature card from your hand onto the battlefield. | |
| Mill three cards, then return a creature card from your graveyard to your hand. (any two effects that each work alone join with ", then") | |
| You gain life equal to the amount of life you lost this turn. | |
| Destroy target permanent. Its controller creates a 3/3 green Beast creature token. / That creature's controller creates ... | Beast Within, Rapid Hybridization, Resculpt |
| Draw two cards and create two Treasure tokens. | Big Score, Seize the Spoils |
| Create a token that's a copy of target creature. If this spell was kicked, create five of those tokens instead. | Rite of Replication |
| For each opponent, create two 3/3 ... tokens with flying that attack that opponent this turn if able. They gain haste until end of turn. Exile them at the beginning of the next end step. | Furygale Flocking |
| Prevent all combat damage that would be dealt to you this turn. For each 1 damage prevented this way, create a 2/1 ... token with flying. | Inkshield |
| CARDNAME deals 4 damage divided as you choose among any number of targets. (a point at a time: the first to a target, the rest to targets or nowhere) | Magma Opus |
| Tap two target permanents. | Magma Opus |
| Exile X target creatures. For each creature exiled this way, its controller creates a 2/2 ... token. | Curse of the Swine |
| Destroy up to X target artifacts and/or enchantments. Create twice X 1/1 ... tokens with "<an ability we understand>". | Pest Infestation |
| Choose any number of target creatures you control. For each of them, create a token that's a copy of that creature, except it has haste. Exile those tokens at the beginning of the next end step. | Twinflame |
| Create a token that's a copy of (target creature / it / that creature / equipped or enchanted creature), except (it isn't legendary / it's N/N / it's a Spirit in addition to its other types / it's a 2/2 black Zombie in addition to its other colors and types / it has flying and haste). *The except clause is a list of changes the engine applies to the copy (`CopyChanges`); any other clause leaves the line unsupported. "It" is the permanent that set off the trigger, still there or not, or the source for its own trigger.* | Helm of the Host, Miirym, Impostor Syndrome, Vaultborn Tyrant, Ratadrabik of Urborg, Irenicus's Vile Duplication |
| Whenever another nontoken Dragon (or: legendary creature) you control enters (dies) / a nontoken creature you control deals combat damage to a player, ... | Miirym, Ratadrabik of Urborg, Impostor Syndrome |
| Put N +1/+1 (or -1/-1) counters on target creature / on each creature you control / on it. | |
| Put N +1/+1 counters on up to one target creature. (a loyalty ability may choose no creature) | Ajani, Caller of the Pride's +1 |
| This creature enters with N +1/+1 counters on it. | Hydras |
| Target creature gets +N/+N (and gains keywords) / gains keywords until end of turn. | Giant Growth |
| Creatures you control (or your opponents control) get +N/+N (and gain keywords) until end of turn. | |
| Target creature gets +X/+X (-X/-X, +X/+0, ...) until end of turn, for each ... / where X is ... | |
| Double target creature's (this creature's, each creature you control's, each Dragon you control's) power (and toughness) until end of turn, once or X times: it gets +P/+T equal to its current size, the creatures of "each" together; "Then it fights up to one target creature" follows it. "At the beginning of each combat, ..." happens in every player's combat, and "Whenever this creature attacks alone" only when it is the sole attacker. | Unleash Fury, Unnatural Growth, Grunn, Thrakkus, Exponential Growth, Dragonclaw Strike |
| "Whenever you cast a creature spell this turn, draw a card." / "Until end of turn (until the end of your next turn), whenever ..., ...": a delayed triggered ability (CR 603.7). The spell or ability sets it up as it resolves, in the wording a permanent's trigger has; it works until the turn ends, or the end of its controller's next turn, and "If this spell was kicked, whenever ..." sets it up only then. | Glimpse of Nature, Death Frenzy, Gnawing Crescendo, Warhost's Frenzy, Vizkopa Guildmage, Mountain Titan, Season of the Bold, Showdown of the Skalds, Thunder of Unity |
| "Choose target creature you control. Whenever that creature deals combat damage to a player or planeswalker this turn, draw that many cards.": a delayed ability about the creature just targeted. It watches that creature only, for combat damage (to a player, a planeswalker, or any), any damage, or attacking one of your opponents or the monarch, with the damage as "that many" / "that much" / "that damage"; "if this spell was kicked" works in it. "Draw that many cards" also reads for the permanents whose trigger carries a number (combat damage, life lost). | Hunter's Insight, Vigorous Charge, Maeve, Insidious Singer, Okoye, Mighty and Adored, April, Reporter of the Weird, Cold-Eyed Selkie, Fear of Failed Tests, Glint-Eye Nephilim, Professor Hulk, Starwinder, Vilis, Broker of Blood |
| Target creature becomes a 4/4 Dragon until end of turn. / has base power and toughness 0/1 until end of turn. | |
| Put N <kind> counters on target <permanent>. / Remove N (all) <kind> counters from target <permanent>. / Remove all counters from target <permanent>. | |
| Double the number of +1/+1 counters on each creature you control. | |
| Move a (or all) +1/+1 counter(s) from target creature onto another target creature. | |
| Until end of turn, this land becomes a P/T (color) (Subtype) (artifact) creature (with keywords). It's still a land. / Target land you control becomes a ... | Mutavault, Treetop Village |
| Each opponent (or player) creates a token. / Target opponent creates a token. | |
| Creatures you control get +N/+N and gain trample until end of turn. | Overrun |
| This creature gets +1/+0 until end of turn. (as an activated ability) | Shivan Dragon |
| Search your library for a basic land card, put it onto the battlefield tapped, then shuffle. | Rampant Growth |

- **Wording:** "of their choice" and a leading "You draw" / "You create" are read the same as without them.
- **Amounts that depend on the game:** "..., where X is ...", "... equal to ..." and "... for each ..." are worked out
  when the effect resolves. Supported: its (or this creature's) power, using its last known power if it has left the
  battlefield; counters of any kind on it ("charge counters on this artifact"); cards (or <type> cards) in your graveyard; the number of <type> you control; creatures on the battlefield; the amount of life
  you gained this turn; half your life total, rounded down or up; spells you've cast this turn; the greatest mana value among instant and sorcery spells you've
  cast this turn; opponents. "For each" multiplies drawing, life, tokens, +1/+1 counters and a pump ("+2/+2 until end of turn for each creature you control") ("create a 1/1 Saproling
  token for each +1/+1 counter on this creature"). A sentence a template already understands is never rewritten.
  "An X/X ... token" gets its size when it's created (Rootha, Mastering the Moment).
- **Target restrictions:** destroy and exile targets can say "an opponent controls",
  "you don't control" or "you control".
- **Counters:** +1/+1 and -1/-1 counters change power and toughness. Matching +1/+1 and -1/-1
  counters cancel out. Other kinds ("charge", "time") are only counted. "Put N <kind> counters on target <permanent>",
  "Remove N <kind> counters from target ...", "Remove all (<kind>) counters from target ..." and "Double the number of
  +1/+1 counters on each creature you control" work. "Move a (or all) <kind> counter(s) from target creature onto
  another target creature" moves up to that many; moved counters aren't "put", so Doubling Season doesn't double them.
  "Move any number of" isn't built.
- **Setting power and toughness:** "Target creature becomes a 4/4 (color) (Subtype) (creature) (with flying) until end of
  turn" and "has base power and toughness 0/1 until end of turn" set the base; counters and bonuses still add to it,
  whatever order they came in. Its types, subtypes and colors don't change.
- **Animating lands:** "Until end of turn, this land becomes a 3/3 green Ape creature with trample. It's still a land."
  (Mutavault, Blinkmoth Nexus, Treetop Village, Celestial Colonnade) and "Target land you control becomes a 3/3
  Elemental creature with haste until end of turn. It's still a land." The permanent keeps its types and gains
  Creature (and Artifact), the stated subtypes, colors, power and toughness, and keywords; "with all creature types"
  adds no subtype. It goes back to a plain card at end of turn. A land is summoning sick the turn it comes in, so it
  can't attack or use {T} abilities if animated that turn. Bots never activate these abilities.
- **Targets in a list:** "X target creatures" (Curse of the Swine) has exactly X targets, so X is limited to how many
  legal targets there are; "up to X target artifacts and/or enchantments" (Pest Infestation) and "any number of target
  creatures" (Twinflame) may have fewer, or none. Each is one list, and a list whose targets are all gone by the time the
  spell resolves makes it fizzle (a list that never had any still resolves, so "twice X tokens" still happens with no
  targets). "Create twice X ..." is twice the spell's X. A copy "except it has haste" has haste for good, and copies made
  together count as one "one or more creature tokens" event.
- **Tokens for other players:** "Each opponent (or player) creates ..." and "Target opponent creates ...". A token
  with "This creature can't block / attack / attack or block." gets that restriction.
- **Static abilities:** "(Other) (Elf) creatures you control get +1/+1 (and have flying)",
  "Creatures you control have haste" and "Creature tokens you control have haste" (Brudiclad). These apply only
  while their source is on the battlefield.
  - Either can be conditional, written "As long as X, ..." or "... as long as X.", and a creature can buff
    itself ("As long as you control an artifact, this creature gets +1/+1 and has flying."). The buff is checked
    every time power, toughness or keywords are looked at, so it switches on and off as the game changes.
    Conditions: you control a/N or more <type>, you control no <type>, it's your turn, you're the monarch,
    you have no cards in hand, you have N or more cards in hand, plus the graveyard, life, lands and cast
    conditions listed under triggers. A line with any other condition is ignored.
  - Who it affects can be a color ("Other red creatures you control"), a tribe in the plural ("Spirits you control"),
    or attackers only ("Attacking Pests you control"). Bonuses can scale: "This creature gets +1/+0 for each artifact
    you control", "... for each creature card in your graveyard", "+2/+2 for each Aura attached to it", and on an Aura
    "Enchanted creature gets +1/+1 for each Aura you control that's attached to a creature". "Enchanted creature gets
    +1/+1 and is goaded" goads it for as long as the Aura stays (the Aura's controller is the goader).
    "White creatures get +1/+1" (Crusade) affects every player's creatures. An Aura can give keywords, including
    "annihilator 2" (Eldrazi Conscription: when it attacks, the defending player sacrifices two permanents), a quoted
    ability (Fallen Ideal) and an extra creature type (Angelic Destiny: "is an Angel in addition"; lords see it).
    "As this enters, choose a creature type" (Patchwork Banner) names the most common type in your cards unless you
    choose; "Creatures you control of the chosen type get +1/+1" follows. "... for each time you've cast your
    commander from the command zone" scales a tribe (Vanguard of the Restless, which also returns from the
    graveyard when a Spirit enters if you pay {2}{W}). Veyran makes your instant and sorcery triggers happen twice.
  - Counters: "that many plus one +1/+1 counters" replacements can cover other creatures (Benevolent Hydra), any permanent
    (Kami of Whispered Hopes) or artifacts and creatures (Ozolith). "Enters with twice X" (Primo), "escapes with two
    +1/+1 counters" (Woe Strider), a copy "except it enters with X additional counters" (Altered Ego) and "enters with an
    additional counter for each creature that died this turn" (Gorma) are supported, as are "as long as it has ten or more
    counters" (Primordial Hydra) and "creatures you control with counters on them" (Nev). A creature that taps for as
    much mana as its power (Kami), a mana ability that removes a counter once each turn (Mana Bloom), "double the
    counters on this creature" and a spell that costs {1} less for each counter on a permanent (Zimone) work too.
  - Counters on cards: "Move all counters" and "Remove all counters ... draw a card for each" (Nexus Mentality, whose
    "choose both" needs a commander), "Put a +1/+1 counter on each of up to X target creatures" (Silkguard, which asks
    for X before the targets), a counter for each player's creature (Nils, whose attack tax makes each counter cost {1}),
    vow counters that keep a creature from attacking the caster (Promise of Loyalty), "each opponent loses all counters"
    (Final Act), and Zimone's Hypothesis (odd or even).
  - Shadrix Silverquill chooses two modes for two different players, or none. Rousing Refrain adds {R} for each card in an
    opponent's hand, keeps the mana until end of turn and suspends itself; Suspend N—{cost} exiles a card from your hand
    with time counters, one comes off each upkeep, and the last one casts it for free.
- **Current power, toughness and keywords:** printed values plus counters, static abilities and
  "until end of turn" effects. They count everywhere: combat, damage, targeting (granted hexproof),
  destroy (granted indestructible), state checks, and the labels players see ("Bear 4/4").
  "Until end of turn" effects wear off in the cleanup step. An effect on "creatures you control"
  affects only the creatures there when it resolves. `Game.power`, `Game.toughness` and
  `Game.has_keyword` are the way to read them.
- **Tokens:** they enter with summoning sickness, and "dies" triggers still happen when they leave.
  After leaving the battlefield they stop existing, so they never reach the graveyard or exile.
  Treasure is a mana source that's sacrificed when used, and it's spent after lands and other sources.
  "Create a 0/0 Fractal token. Put X +1/+1 counters on it." (or ", then put three ... on it") gives the new token the
  counters. Clue and Food work through their activated abilities. A token with a quoted ability
  ("When this token dies, you gain 1 life.") works when that ability is understood; otherwise the card isn't.
  "Put X +1/+1 counters on it, where X is the amount of mana spent to cast that spell." (Deekah) reads the mana paid
  for the spell that set off the magecraft trigger; a copy of a spell was never cast, so its Fractal gets none.
  Brudiclad's "Then you may choose a token you control. If you do, each other token you control becomes a copy of
  that token until end of turn." asks which token (or none); the others keep their counters and damage and get
  their own card back at cleanup.
- **Lands:**
  - Entering tapped: "This land enters tapped" (taplands, gain-lands, temples, triomes), and the conditional
    kinds: checklands ("unless you control an Island or a Swamp"; any land with that land type counts),
    fastlands ("two or fewer other lands"), slowlands ("two or more other lands"), and bond lands
    ("unless you have two or more opponents", so untapped in a 3+ player game), plus "unless you control two or more
    basic lands", "unless you control three or more other Islands", "unless your opponents control eight or more lands"
    (their lands added together), and the Snarls ("you may reveal a Mountain or Plains card from your hand"; you are
    asked, and it enters tapped if you decline or have no such card). Fetched and reanimated lands follow the same rules.
    More conditions: "unless you control a planeswalker / a basic land / a legendary creature / a Mount or Vehicle / a
    Mountain" (one type of land works for any of the five), "unless a player has 13 or less life" (any player, you
    included), "If you control two or more other lands, this land enters tapped", "If you were the starting player, this
    land enters tapped" (the game remembers who started), and a reveal of any one creature type ("you may reveal an
    Elemental card from your hand", with the Snarl wording kept for two land types). Any other "enters tapped unless
    <condition>" or "enters tapped if <condition>" (on a land or a creature) is read through the intervening-if grammar, the
    one the triggers use (#569): Starting Town's "it's your first, second, or third turn of the game" (each player's own turns are
    counted, so untapped on your first three and tapped from the fourth, or on anyone else's turn), The Lonely Mountain's "you
    control an Equipment", Eddymurk Crab's "it's not your turn". A new wording is one row of that grammar, which then serves
    triggers and statics too; a condition it does not know leaves the line unread.
  - "This land enters tapped with two charge (depletion, ...) counters on it": tapped, with the counters. The Vivid lands
    ("{T}, Remove a charge counter: Add one mana of any color") make their own color for free and any color for a counter,
    and only a mana of another color uses one (generic mana and the land's own color do not). The depletion lands ("{T},
    Remove a depletion counter: Add {G}{G}. If there are no depletion counters, sacrifice it") make two mana per tap and
    are sacrificed when the last counter goes; a land with none left makes no mana.
  - "This land enters tapped. As it enters, choose a color.": you choose one of the five as it enters and the land
    remembers it, and "{T}: Add one mana of the chosen color" makes only that color (Room of Refuge, not the five colors
    Scryfall lists for it). The Thriving lands and Gates, "choose a color other than red" and "{T}: Add {R} or one mana of
    the chosen color", leave their own color out of the choice and make it besides the chosen one. A land with no choice
    (it was never asked) makes nothing, or only its own color.
  - Storage lands (Hollow Trees, Fountain of Cho and the rest of their two cycles): "{T}, Remove any number of storage
    counters from this land: Add {G} for each storage counter removed this way" makes one mana for each counter and takes
    off as many counters as the mana you use (a land with none makes no mana). "You may choose not to untap this land during
    your untap step" asks you at your untap step, only while the land is tapped, whether to untap it or leave it tapped to
    collect a counter at upkeep ("if this land is tapped, put a storage counter on it"); the bot always untaps.
  - "When this land enters, sacrifice it unless you pay {1}" (Gateway Plaza and the other Guildgate-style lands): you are asked
    whether to pay (the land enters tapped, so it cannot pay for itself); with nothing to pay with, or if you decline, it is
    sacrificed. Tri-lands ("{T}: Add {W}, {U}, or {B}") make one mana of one of the three colors.
  - Station lands (Adagia, Evendo, Kavaron, Susur Secundi, Uthros): "Station" taps another untapped creature you control
    (you choose which) and puts charge counters equal to its power on the land, only as a sorcery. An ability written
    "12+ |" works only with that many charge counters on the land: Evendo's and Uthros's mana (a mana for each creature or
    artifact you control, besides the land's own {T} mana), Adagia's token copy of an artifact or enchantment (legendary),
    Kavaron's Robot and attack bonus, Susur Secundi's draw. The counters do not come off.
  - Hideaway N (the five Hideaway lands: Howltooth Hollow, Mosswort Bridge, Shelldock Isle, Spinerock Knoll, Windbrisk
  - **Exploit** (CR 702.110): when the creature enters you may sacrifice a creature (one of yours, itself included; the bots only give up one that is hardly worth keeping), and "When this creature exploits a creature, ..." then goes on the stack. Fell Stinger, Qarsi Sadist, Rakshasa Gravecaller, Sidisi, Undead Vizier and ten others work; the ones that need to know what was exploited (Profaner of the Dead, Silumgar Scavenger, Skull Skaab) or that give exploit to others (Colonel Autumn) wait.
    Heights): as the land enters you look at the top N cards, choose one to exile face down (the others go to the bottom in
    a random order; the other players are not told which). The land's ability plays that card for free, but only if its
    condition holds as the ability resolves: every hand empty, creatures you control with total power 10 or more, any
    library with 20 or fewer cards, one opponent dealt 7 or more damage this turn, or three or more creatures attacked this
    turn. A spell is cast without paying its mana cost; a land is played only if you still have a land drop (otherwise it
    stays hidden); you may decline. If the condition fails the cost is still paid and the card stays.
  - Karoos: "When this land enters, sacrifice it unless you return an untapped Mountain you control to its owner's
    hand." You are asked which land to return (or to sacrifice it); with no untapped land of the type it is sacrificed.
  - "At the beginning of your upkeep, if this land is tapped, put a storage counter on it" (the condition "if this
    land is tapped" works on any trigger).
  - Shocklands: you may pay 2 life or the land enters tapped. Life you can't spare (2 or less) isn't offered.
  - Painlands and Talismans: 1 damage when tapped for a colored mana. Colorless mana from them is free, and
    the payer picks painless sources first. Talismans make their colors now (they used to make colorless only).
  - Command Tower: only makes your commander's colors, whatever the card data lists.
  - Study Hall and Path of Ancestry: mana abilities with a "When that mana is spent to cast ..., scry" rider. The
    rider triggers when the auto-payer tapped the land for that ability while paying for the right spell: your
    commander (Study Hall scries the number of times it has been cast from the command zone, counting this cast) or
    a creature spell sharing a creature type with your commander (Path of Ancestry scries 1). The trigger goes on
    the stack above the spell. Study Hall tapped for its plain {C} spends no such mana, so it doesn't trigger then.
  - Mana with strings attached: "Spend this mana only to cast spells with mana value 5 or greater or spells with {X}" (Troyan)
    and "only on costs that contain {X}" (Elementalist's Palette) are only used for what they may pay for; "{T}, Sacrifice a
    Food: Add one mana of any color" (Gilded Goose, one Food per Goose) and "{T}, Mill a card: Add {C}" (Millikin, needs a
    library) pay their extra cost when the mana is spent; "Add one mana ... for each charge counter" (Astral Cornucopia,
    Palette) makes one mana per counter (the mana of one tap may be spent as different colors).
  - Every copy is made by `copy_of(card, changes, as_token=...)` (`effects/families/copying.py`): a token copy ("create a token that's a
    copy of ...", a copy of a permanent spell, Myriad, Encore's attackers, Twinflame, Rionya), a clone entering as a copy, a creature
    that becomes a copy until end of turn (Muddle), Hofri Ghostforge's Spirit copy. The "except ..." (`CopyChanges`) means the same
    thing in all of them, and a copy of a token is a token only if it is made as one. Nothing else builds a "Token ..." type line from
    a card (a test looks).
  - "The first creature spell you cast each turn costs {2} less to cast." (Radagast's family: a kind of spell, the amount, and "during
    each of your turns" for your own turn only; Momo, Friendly Flier's "non-Lemur creature spell with flying", a keyword printed on
    the card being a filter now). The reduction applies while no spell of that kind is in the turn's cast log, so the second one pays
    in full. "The first kicked spell" (Vine Gecko) and "face-down creature spell" (Kadena) are not read.
  - Creature types and counts (found by auditing real decks, #428): "Goblin spells you cast cost {1} less to cast." and "Red creature
    spells ..." (a creature type or a color and a type is a filter; Goblin Warchief, Dragonspeaker Shaman, Hazoret's Monument);
    "As an additional cost to cast this spell, sacrifice a Goblin." (Goblin Grenade); "X deals damage to any target (or target
    player or planeswalker) equal to the number of creatures (Goblins) you control" (Massive Raid, Goblin War Strike); "Add {R} for
    each creature you control / each Goblin on the battlefield." (Battle Hymn, Brightstone Ritual); "the number of Goblins on the
    battlefield" is an amount (Elves, Wolves, Dwarves and Werewolves read as Elf, Wolf, Dwarf and Werewolf).
  - Round two of the deck audit: a lord that affects every player's creatures of a type, "Other Goblins get +1/+1 and have
    mountainwalk." (Goblin King; the form with "you control" was there); "Whenever a Dragon you control attacks, ..." (Utvara
    Hellkite, Atarka; one attacking creature of the type, not "one or more"); a library search by creature type ("a Dragon creature
    card", "an Elf card"); "Reveal the top four cards of your library. Put all Goblin cards revealed this way into your hand and
    the rest on the bottom of your library in any order." (Goblin Ringleader); and Corrupted: "an opponent has three or more poison
    counters" as a condition, on a mana ability too (Glistening Sphere's activation). Not done: "Other Merfolk" (a type that is its
    own plural), defending-player effects (Silumgar), "one or more Goblins attack" (General Kreat), Blood Moon.
  - Poison counters from spells (Atraxa's deck): "Each opponent (each player) gets a poison counter." (Prologue to Phyresis, Ichor Rats),
    "... sacrifices a creature or planeswalker of their choice and gets a poison counter." (Vraska's Fall), and "Then each creature
    your opponents control gets -1/-1 until end of turn for each poison counter its controller has." (Phyresis Outbreak). Infect,
    toxic and losing at ten counters were already there.
  - Casting from your own graveyard on a permission: "You may cast this card from your graveyard." and "... as long as you
    control a Zombie." (Gravecrawler): the card's own mana cost, then back to the graveyard if it dies (the `Cast from graveyard:`
    action, with `GraveyardCast.requires`). "Once during each of your turns, you may cast a Zombie creature spell (a permanent
    spell with mana value 2 or less, an Aura or Equipment spell) from your graveyard." (Gisa and Geralf, Lurrus, Danitha): the
    `Cast from graveyard (permission):` action, one use a turn for each permanent that has the line (recorded in its
    `activated_turn`), not while it has lost its abilities. The ten known "Companion — ..." conditions are understood lines.
  - Playing from the top of the library: "You may play lands (and cast spells) from the top of your library." (Courser of
    Kruphix, Oracle of Mul Daya, Future Sight), with the spells limited to a kind or several ("artifact spells and colorless
    spells" Mystic Forge, "creature spells of the chosen type" Realmwalker, "Goblin spells", "instant and sorcery spells",
    "spells with flash or flying", "spells with mana value 4 or greater", "snow lands and snow spells") and, for an Equipment,
    only "as long as it is attached to a creature" (The Reality Chip). The game offers `Play land from the top of your library:`
    and `Cast from the top of your library:` for the top card when the permission allows it (a land uses the land drop; a
    spell is cast at its usual timing for its mana cost). "Play with the top card revealed" and "You may look at the top card"
    are accepted and change nothing: the engine does not hide a library. Wordings with a condition or a cost
    ("if you control", "by sacrificing", "once each turn") are not understood.
  - Exile and graveyard effects: Serra Paragon (once each turn, play a land or cast a permanent spell of mana value 3 or
    less from your graveyard; that permanent is exiled, and you gain 2 life, if it goes to the graveyard). Surge to
    Victory (exile an instant or sorcery from your graveyard, creatures get +X/+0, and each creature that connects this
    turn lets you cast a free copy of it). Fateful Tempest (a past-or-present vote: mill and damage, or exile cards you
    may play until your next turn ends). Abstract Performance (two piles of four; an opponent sends one to your
    graveyard, you may cast a spell from the other for free and take the rest).
  - Ancient Tomb ("{T}: Add {C}{C}. ... deals 2 damage to you."): two mana from one tap, and the damage is dealt
    once per tap however much of the mana is used. Bouncelands ("{T}: Add {B}{G}.") make both colors the same way.
  - City of Brass ("Whenever this land becomes tapped, it deals 1 damage to you."): hurts every time it's tapped
    for mana. Mana Confluence ("{T}, Pay 1 life: Add one mana of any color."): pays life (not damage), and is not
    used when you can't afford it. The payer picks painless sources first.
  - Cloudcrest Lake and Tempest's other nine ("{T}: Add {W} or {U}. This land doesn't untap during your next untap step.",
    `tests/test_untap_skipping_lands.py`, #835): its colored mana is a "pain" of no damage (`mana_pain`, `mana_skips_untap`), and a
    payment that used it (`Payment.stays_tapped`) sets `Permanent.skips_next_untap`; its {C} leaves it to untap as usual.
  - Bouncelands: "enters tapped" plus "When this land enters, return a land you control to its owner's hand."
    You choose the land and it can be itself; bots return the newest land.
  - **Prepare cards** (Secrets of Strixhaven, e.g. Eiganjo Dynastorian // Replenish): a creature whose card also has a spell half. "This creature enters prepared" and "... becomes prepared" (from any trigger the engine fires) make it prepared; while it is, you get a "Cast prepared: <spell>" action (with the spell's own timing and cost). It casts a copy of the spell, which ends instead of going to a graveyard, and the creature stops being prepared. The report checks both halves. "Target creature becomes prepared / unprepared" (Skycoach Waypoint, Hexhaven Dueling Arena's "creature that attacked this turn"), "each creature you control becomes prepared" (Codie) and the conditions "if this creature isn't prepared", "three or more artifact and/or creature cards in your graveyard", "a player has one or fewer cards in hand" and "an opponent has more cards in hand than you" work. Also: "choose up to one" modes (Biblioplex Tomekeeper), "Then if <condition>, <effect>" sentences, exiling cards from your graveyard ("you may exile eight cards ... If you do, this creature becomes prepared", and "Exile a creature card from your graveyard" as a cost), "Tap two untapped creatures you control" as a cost, "When X and whenever Y" as two triggers, and "Whenever one or more tokens you control enter". The spell halves of Carnivorous Cultivator, Eccentric Pestfinder, Eiganjo Dynastorian, Inspired Skypainter, Lorehold Archivist, Pigment Wrangler, Skycoach Conductor, Striding Shotcaller, Ursine Guide and Vastlands Scavenger work. The three cards whose text the issue cut off work, from their full Oracle text: Emeritus of Truce ("Then if an opponent controls more creatures than you, this creature becomes prepared", counted after the token it just made), Stensian Sanguinist ("Whenever you attack" is the same trigger as "whenever one or more creatures you control attack"; "Whenever that creature deals combat damage to a player this combat" is kept on the combat, so it ends with it) and Yavimaya Bloomsage ("if that creature has power 7 or greater" looks at the creature that just got the counter). Static lines with a condition also work for the rest of the report: Threshold ("Threshold — This creature gets +1/+1 as long as there are seven or more cards in your graveyard", Theorix Metamage and Void Extrapolator; an ability word in front of a static line is ignored, as it already was for triggers) and "As long as an opponent was dealt noncombat damage this turn" (Whiplash Wordsmith; combat damage and life loss do not count, and it ends with the turn). Alchemy "conjure" works for "Conjure a card named X onto the battlefield" (Galathul Galecaller, Ursine Guide, Crescendo Conductor): `load_deck` finds the names in the deck's text, looks them up in the same card source and keeps them in `Deck.conjured`, so nothing is fetched during a game; a name the source does not know is left out and conjuring it does nothing. A conjured card is marked `conjured`, which is all "a spell that isn't from your starting deck" checks, and "Whenever you conjure one or more cards" fires once per conjure. Conjuring into a hand or a graveyard is not built. "Each creature you control with a +1/+1 counter on it has vigilance" (Vigorbloom Vanguard; only that counter counts, and only your own creatures) and the mana restriction "This mana can't be spent to cast spells from your hand" (Heartwood Crafter; the mana still pays for abilities and for spells cast from the command zone or elsewhere) work. A spell counts as cast from hand when that exact card object is in the hand as it is paid for, so a second identical card in hand can make a flashback cast count as from hand. The two mana effects that last for a turn work too. Pyre Rhymer's Molten Tide makes each Mountain (any land with the Mountain subtype) you tap this turn add an additional {R}. Yavimaya Bloomsage's Channel lets you pay 1 life for {C} any time this turn; since mana is paid automatically, it is used only when your other mana cannot cover the cost, it can never pay you down to 0 life, and at most 10 life-paid {C} are offered for one payment. With these, all 70 prepare cards are fully playable in the report. Infinite Coursework works too: "tap enchanted creature" (with "It becomes unprepared") when the Aura enters, "doesn't untap during its controller's untap step", and "loses all abilities". A creature that loses all abilities has no keywords of its own, no triggered abilities (its own or ones that watch), no activated or mana abilities (a creature land can't tap for mana) and its static abilities stop; its size is kept, and abilities that another Aura or effect gives it still work, since the order effects were made in is not tracked.
  - Abilities from the hand: "{U/R}{U/R}, Discard this card: Create a Treasure token." (Magma Opus) is offered as
    "Activate from hand: <card>" at instant speed; the card is discarded as the cost and the effect goes on the stack.
  - More activated abilities (#73): costs that exile this permanent ("Exile this artifact", Perpetual Timepiece) or return it
    to its owner's hand (Rootha) are paid before the ability goes on the stack, so it outlives the source. An ability that
    says "Return this card from your graveyard to the battlefield tapped" (Teacher's Pest) is offered as "Activate from
    graveyard: <card>", and so is one whose cost is "Exile this card from your graveyard" (the Souls, Renew, Bonebind Orator): its
    targets are chosen while the card is still there, so "Return another target creature card" leaves it out, the card is exiled as the
    cost is paid, and an ability that says "Activate only as a sorcery" is only offered then. "Pay life equal to the number of colors in
    your commanders' color identity" (War Room) works.
    Alchemist's Refuge lets you cast every spell this turn at instant speed, Arcane Lighthouse takes hexproof and shroud
    off your opponents' creatures until end of turn, and Restless Spire's creature has first strike only during your turn.
    Also: "noncreature artifact or noncreature enchantment" and "noncreature, nonland permanent" as target kinds, "creatures
    named CARDNAME can't be blocked", "Spirits you control gain ... until end of turn", "Exile enchanted creature", a
    counter on each green creature that entered this turn (Oran-Rief), a land fetched untapped when you control four lands
    (Fabled Passage), a token if the exiled card is a creature (Feral Appetite), "draw two cards instead" with a condition
    (Zimone) and Quintorius's "draw two cards, then mill a card". The rest of #73's lines (mana abilities that spend
    other resources or restrict what the mana buys, Class levels, Priest of Forgotten Gods, Currency Converter, Opal Palace,
    Thunderclap Drake and Quintorius's Spirit sacrifice) were built with #80.
  - Rules text of #81: "Counter target spell unless its controller pays {N}" (the controller is asked), "Destroy target artifact,
    enchantment, or planeswalker", "Return six target nonland permanents ...", "target creature with mana value X",
    "gets +X/+X and gains hexproof and indestructible", "Then it fights up to one target creature", "Proliferate X times",
    Dig Through Time's look-seven-take-two (now the same Impulse as Stock Up's, #570), Commander's Insight, Culling Ritual (mana for each permanent destroyed), Mana Geyser,
    Biomass Mutation, Wave of Reckoning, Winds of Rath ("that aren't enchanted"), Volcanic Torrent (creatures and planeswalkers),
    damage to "each of one or two targets", draw-then-discard, mill-then-return, "You may sacrifice a permanent. If you do, draw two
    cards", "sacrifice X creatures" as an additional cost (Immoral Bargain, whose X is chosen at casting although its mana cost has no {X}), X limited by the number of players (Open the Way),
    "Arcane Denial"'s draws at the next upkeep, Flashback with a life payment or a sacrifice ("Flashback—Sacrifice a Mountain.", Lava Dart; "... three creatures.", Dread Return; `GraveyardCast.sacrifice`, `tests/test_flashback_sacrifice.py`), casting from the graveyard "by paying {2}{W}",
    cost reductions ("costs {2} less if you gained life this turn", "{X} less where X is the total power of your creatures",
    Aura spells, spells that target a creature, affinity for Auras), Pest Rescuer's extra life, haste while an opponent is at 10 or
    less life, and combat limits: Ghostly Prison's tax per attacker, and the same tax worded "for each of those creatures" with {1} (Baird, Steward of Argive), {W/P} (Archon of Absolution, Norn's Annex) or {X} (Sphere of Safety: the enchantments you control) (the taxes of all your attackers are added up and paid once, after they are chosen and tapped, as CR 508.1h-i says; a creature that taps to attack can't help pay it, and you are only offered an attacker if the new total is still affordable, also an attacker whose own defender charges nothing: it taps too, and may be the mana the tax counted on), "Inklings can't attack you", creatures enchanted by your Auras
    can't attack you, "can block only creatures with flying" and "creatures with power less than this creature's power can't block it".
    The rest of #81's lines (the Class levels, Anger, Cursed Mirror, Galazeth Prismari, Goldspan Dragon, Harmonic Prodigy,
    Flickering Ward, spell mastery and Quandrix Command) were built with #80. Guardian Augmenter's "Commander creatures you control
    get +2/+2" and "Commanders you control have hexproof" apply to your commander (a role, not a creature type; a token copy
    doesn't count), Bloodghast's landfall brings it back from the graveyard, and a flashback that pays 3 life is legal at 3 life.
    `tests/test_rules_text_81.py` plays the real Oracle text of the cards in #81 that no earlier test named.
  - Precon behavior sweep (#151 and the issues after it): `tests/test_prepare_sweep_151.py` plays the nine prepare creatures and
    their spell halves from real Oracle text, through real upkeeps, combats and draws. It found that "Put two +1/+1 counters on
    target creature. It gains trample until end of turn." (Pack a Punch) gave the trample to nothing; "it" now means the creature
    that got the counters, and still means the source when no creature was targeted before it.
    A copy of a permanent spell (Owlin Spiralmancer copying an X creature) now enters as a token, so it leaves no card in the
    graveyard when it dies; before, it entered as the real card.
    Fellwar Stone makes the colors the opponents' lands could produce (before, only Exotic Orchard did, so the artifact made no
    mana), and an Eldrazi Spawn's "Sacrifice this token: Add {C}." is a mana ability that works the turn the token arrives (it
    needs no {T}), where before the Spawn made no mana at all. A payment spends a Treasure or a Spawn only when nothing else will
    pay (before, a Spawn was taken first for generic mana and lands stayed untapped).
  - Trigger effects of #80: "sacrifice two lands", a search whose "it" is the card found (Bitterthorn), "Whenever one or more
    creatures die / enter" (once for everything that happens together, with "with mana value 3 or less" and "only once each turn"),
    "its controller loses 2 life and you gain 2 life" (Parasitic Impetus), "you may attach this Aura to that creature" and
    "if that enchantment is an Aura, you may attach it to the token", "tap up to one target creature and goad it", "return target
    nonland permanent card with mana value 3 or less", "exile target noncreature, nonland card", "exile up to one target nonland,
    nontoken permanent you don't control", a token copy of this creature, "create half X Food tokens, rounded up", "When you cast
    this spell, you gain half X life and draw half X cards", tapped Treasures equal to its power, "gets +X/+0 where X is that spell's
    mana value", "creatures you control gain flying and get +X/+X", "You may pay {2}. If you do, ..." (including a target), "pay {1}
    and discard a card", "remove a counter from it. If you do, draw a card", "It has "Sacrifice this token: Add {C}."", populate with
    a hasty token that is sacrificed at the end step, "put into a graveyard from the battlefield" (a token that dies counts, as the rules say; "nontoken" watchers ignore it), "becomes the target of a spell",
    decayed, "return this card from your graveyard to your hand" at upkeep (Squee), "exile that card from your graveyard" after a
    discard, and "mill a card, then exile a card from your graveyard at random. You may play the exiled card this turn".
    Built for #80 so far: Tomik, Nether Traitor, Prismari Pianist, Manaform Hellkite, Killian's "enchanted creatures attack" line,
    Hateful Eidolon, Pearl-Ear (a spell that targets a modified permanent), and Venerable Warsinger (the combat damage dealt is
    passed to the trigger as X, so "mana value X or less" resolves against it), Skyclave Apparition (the exiled card's owner gets a
    token when it leaves), Keen Duelist, Conspiracy Theorist (once per discard, not per card), and Laelia (cards exiled from your
    library and/or graveyard; cascade does not count yet), Spirit of Resilience, Zimone (a prime number of lands), Firemane
    Commando, Breena and Combat Calligrapher (another player's attack; the trigger carries the seat attacked), Claim Jumper and
    Archaeomancer's Map (land counts), and Goldspan Dragon and Galazeth Prismari (mana abilities given to your Treasures or
    artifacts; Goldspan's two mana need not be the same color),
    Armored Skyhunter, Songbirds' Blessing, Herald of Amity, Forum Filibuster, Ao the Dawn Sky and Plargg and Nassari (look at,
    reveal or exile cards from the top of the library, then put or cast from among them; an Aura enters on a host you choose,
    an Equipment may be attached; Forum Filibuster's graveyard return is chosen on resolution, not targeted).
    The copy family: Brudiclad (the other tokens become copies for good in the current wording; the older "until end of turn"
    wording still works), Rionya, Redoubled Stormsinger, Muddle (and the myriad keyword), Cursed Mirror, Thunderclap Drake,
    Hofri Ghostforge and Mirrorwing Dragon.
    The X family: a permanent that enters carries the X it was cast with, so Fractal Harness and Kinetic Ooze read it (Kinetic
    Ooze's "mana value X or less", "if X is 5 or more" and "if X is 10 or more"); Lattice Library, Brass Infiniscope (its mana
    sets up "when you next cast a spell with {X} this turn", for a spell that uses its mana too), Open the Way and Animist's
    Awakening (with Spell mastery), Unbound Flourishing (doubles X of a permanent spell; copies an instant or sorcery, or an
    activated ability, with {X} in its cost; a copied ability keeps its targets), and Oversimplify's current wording.
    Graveyard exile, return and cast: a card exiled by a permanent's ability is "exiled with" it (Currency Converter puts one into
    the graveyard for a Treasure or Rogue; Quintorius casts one free, and a spell that would go to a graveyard goes to the bottom of
    its owner's library; both are chosen as the ability resolves, not targeted), Excava (a finality counter: a creature with one is
    exiled instead of dying, and it leaves as the real card), Augusta, Renegade Bull (cast a copy of the exiled card for free) and
    Sevinne's Reclamation (a spell cast from a graveyard may copy itself as it resolves).
    Class enchantments (Intermediate Chirography, Advanced Reconstruction): a Class enters at level 1 and reads as the abilities of its
    level, so gaining a level (at sorcery speed, the next level only) swaps in the next level's text; it goes to the graveyard as the
    whole card. "Spells you cast from anywhere other than your hand cost {2} less" counts a card as cast from the hand if it is in it.
    The one-offs: Blossoming Bogbeast (a sentence may begin with "Then"), Anger (a static ability that works from the graveyard), Quandrix
    Command (its shuffle mode always shuffles your own graveyard), Opal Palace, Harmonic Prodigy, Forgotten Ancient, Deadly Brew, Priest of
    Forgotten Gods, Plumb the Forbidden (the number to sacrifice is asked as it is cast), Flickering Ward, Darksteel Mutation (its size,
    indestructible and lost abilities; it does not replace card types or creature types), Tragic Arrogance, Scriv (the Contract token and
    its trigger, which is told which seat is attacked) and Guardian of Faith (phasing: a phased-out creature, and what is attached to it,
    is out of the battlefield list until its controller's next untap step, with nothing leaving or entering).
    With these every unique card of the five precon decks is fully playable (the report on each deck in `examples/precons` lists no unsupported line).
  - Manifest (Reality Shift): the top card of the library enters face down as a 2/2 creature with no abilities. A creature
    card can be turned face up at any time you have priority for its mana cost ("Turn face up: ..."; not a stack
    action). It goes to the graveyard as the real card, and only its controller is shown what it is
    (`face_down_as` in the board).
  - Cycling {N}: an ability you can use from your hand at instant speed. Pay, discard the card, draw.
    Basic landcycling {N} and Plainscycling / Islandcycling / Swampcycling / Mountaincycling / Forestcycling {N}
    fetch a land to your hand instead (basic land, or any land with that type). The cost can be mana or "Pay N life"
    (offered only if it leaves you above 0 life).
  - Mana abilities that end with "Activate only if <condition>." (Temple of the False God, Mox Jasper) make mana only
    while the condition holds, checked each time you pay. "{1}, {T}: Add one mana of any color." (Hall of Oracles) works
    like a Signet. A filter or Signet can no longer tap for mana to pay for its own cost (a land with a plain
    {T}: Add {C} could before).
  - **Mana a payment doesn't use stays in the pool** (CR 106.4): Sol Ring tapped for a {1} spell made {C}{C}, and the other {C} pays for
    the next spell or ability that step, as the mana of a ritual does; the pool empties at the end of the step. Mana with a restriction
    (Jegantha's, which can't pay generic costs), mana that cost life or damage to make, and mana that took a counter off its permanent
    are not kept.
  - "{T}: Add {G} for each creature you control" (Gaea's Cradle, Elvish Archdruid) and "{2}, {T}: Add {B} for each Swamp
    you control" (Cabal Coffers): the amount is worked out each time you pay. Coffers' {2} is paid first, so it is only
    worth it with enough Swamps (the payment picks the first mana that fits).
  - Filter lands ("{W/B}, {T}: Add {W}{W}, {W}{B}, or {B}{B}."): paid like a Signet, so one Swamp becomes two white,
    two black or one of each. A filter land can't pay for its own ability, and tapped for it, it doesn't also make its plain
    "{T}: Add {C}" in the same payment (CR 107.5: it taps once; `tests/test_filter_land_taps_once.py`).
  - Exotic Orchard ("any color that a land an opponent controls could produce") and Reflecting Pool ("any type that
    a land you control could produce", colorless included): they read the other lands' mana, and a land of this
    kind adds nothing to another's, so two never feed each other. With nothing to read they make no mana.
  - Pathways (modal double-faced lands): the card shows both faces' names, and "Play land" is offered once for
    each face. The face you play is the permanent and makes only its own color. This applies to a land back face
    of any modal double-faced card; other double-faced cards use their front face only.
- **Equipment and Auras:** "Equip {N}" is an activated ability at sorcery speed that targets a creature you
  control (re-equipping moves the Equipment). An Aura chooses what it enchants when cast, and goes to the
  graveyard instead of entering if that target is gone when it resolves. Attached permanents change the
  creature's power, toughness and keywords, so granted haste, hexproof or shroud work as usual (shroud stops
  even the controller's equip). Equipment stays on the battlefield, unattached, when its creature leaves;
  an Aura goes to the graveyard. Labels show attachments ("Sword attached to Bear (seat 0, #1)").
  "Can't attack or block" is supported through Auras.
  - **Other equip costs:** "Equip—Pay 3 life.", "Equip—Sacrifice a creature.", "Equip—Discard a card." are paid like any
    ability cost. "Equip legendary creature {3}" (a restriction on what it can equip) isn't supported.
  - **Noncombat damage you deal:** "Whenever a source you control deals noncombat damage to an opponent, you draw that many cards" (Niv-Mizzet, Visionary) hears damage from a permanent's ability and from a spell you cast (the spell's controller is the dealer), to an opponent; combat damage, damage to you or to a creature, and an opponent's source do not count. Draws as many cards as the damage; with Niv-Mizzet, Parun it is an infinite loop.
  - **A Dinosaur you control is dealt damage:** "Whenever a Dinosaur you control is dealt damage, it deals that much damage to any target that isn't a Dinosaur" (Wrathful Raptors; `dinosaur_damaged`, fired from `Game.damage` for each permanent its controller has, with the damage as `x`). The damaged Dinosaur is the source of the damage, even if it died of it; the target kind `any non-<type>` is a creature, planeswalker or player that does not have that subtype. Only the Dinosaur type is read: other "a <type> you control is dealt damage" wordings are not built.
  - **Treasure engines (the Korvold cluster):** "you win the game" (`WinGame`; Revel in Riches' "At the beginning of your upkeep, if you control ten or more Treasures, you win the game": the other players lose in the state-based actions, as for Laboratory Maniac); "create a Treasure token for each creature that died this turn" (Mahadi; `all_creatures_died` counts creatures of every player, tokens too, and is 0 after the turn ends); "create that many Treasure tokens" (Old Gnawbone, with the combat damage as the number; also Clue and Food); and a group grant of an activated ability, "Lands you control have "{T}: Create a Treasure token."" (Bootleggers' Stash; `group_activated_grants`, offered for each permanent of that type its controller has, as `group_mana_grants` does for mana abilities). With Revel in Riches these are five of Korvold's combos.
  - **Thassa's Oracle's line (#682):**
    - Thassa's Oracle looks at the top X cards, where X is your devotion to blue counted as the trigger resolves. One of them may stay on top (`ORACLE_TOP_PROMPT`) and the rest go to the bottom in a random order. It wins if X is at least the number of cards left in the library; an empty library always wins.
    - Demonic Consultation names a card (`CONSULT_NAME_PROMPT`; the names in the library come first, most expensive first, then those in the hand and on the battlefield). It exiles the top six, then reveals until the named card turns up and puts it into the hand. A named card among the top six is exiled with them, and a name the library does not hold exiles all of it.
    - Tainted Pact exiles one card at a time and offers each (`PACT_TAKE_PROMPT`) until one is taken or a name is exiled for the second time.
    - Tymna the Weaver's "At the beginning of each of your postcombat main phases" is the second-main event. X is the number of opponents dealt combat damage this turn (`Seat.combat_damage_turn`), and the life is paid only if she has it (CR 119.4).
    - Sisay, Weatherlight Captain gets +1/+1 for each color among the other legendary permanents her controller controls. Each color counts once, and her own color counts only through another legend; her tutor reads her power with it.
  - **Exile the top cards and play them:** the permission can be said before or after the exile and lasts "this turn", "until the end of your next turn" (said first or last: "You may play it until the end of your next turn", Clockwork Percussionist) or "until your next end step" (Haste Magic, Opera Love Song: this turn when it is your turn and the end step is still to come, else through your next turn; the permission is kept to the turn, so it also covers your end step itself). "Choose one of them." after an exile of several cards (Heroes' Hangout, Riverwheel Sweep, Fireglass Mentor) lets only the chosen card be played (`CHOOSE_EXILED_PROMPT`; the others stay exiled); with a single card the sentence is not read. "If an opponent lost life this turn" (Fireglass Mentor) is a condition, and "Activate only during your turn and only once each turn." (Snowslope Hunter) is both restrictions at once. "You may play cards exiled this way until the end of your next turn" (Escape to the Wilds) is the same permission. "If you exiled a land card this way, create ..." and "If you exiled a nonland card this way, create ..." (Bonehoard Dracosaur) each happen once if any exiled card is of that kind, both if both are. "Until end of turn, you may cast spells from among them." (Apex of Power) gives no permission to play a land among them; "If this spell was cast from your hand" is a condition, and "add ten mana of any one color" reads like five. Urza, Lord High Artificer's "Shuffle your library, then exile the top card. ..." is Mind's Desire's sentence (#658).
  - **Modes once a turn, and a trigger on an opponent's spell (#658):**
    - "choose one that hasn't been chosen this turn —" (Breeches, Eager Pillager; Lita, Little Orphan Amphibian says it with a period) is a `Modal` with `fresh`. Each mode chosen is recorded on the source for the turn and not offered again until the next turn.
    - In a trigger set off by another creature ("Whenever a Pirate you control attacks"), a mode's own "it" ("Exile the top card of your library. You may play it this turn.") is the exiled card, not the creature.
    - "Whenever this creature ... becomes the target of a spell an opponent controls" (Tectonic Giant) is the `targeted_by_opponent` event. It fires beside `targeted` when the spell's controller is not the creature's controller.
  - **An opponent's top card, cast with mana of any color (#658):** `Game.exile_top_of_other` (Ragavan's) can now make the permission last for as long as the card stays exiled (`forever`), let mana of any type be spent on it (`any_mana`, as for Court of Locthwain), and leave a land among the cards unplayable (`spells_only`).
    - Stolen Strategy exiles the top card of each opponent's library, castable until end of turn as spells only.
    - Brainstealer Dragon does the same, playable for as long as the cards stay exiled, lands too.
    - Cunning Rhetoric takes the attacker's top card on `opponent_attacks_you`: an opponent attacked you or one of your planeswalkers, once a combat.
    - Brainstealer's "Whenever a nonland permanent an opponent owns enters the battlefield under your control, they lose life equal to its mana value" is `opponent_owned_enters`: the owner loses the life.
    - A land played from exile that came from another player's library is still that player's (CR 108.3).
    - Grenzo, Havoc Raiser: `ally_combat_damage` ("Whenever a creature you control deals combat damage to a player") carries the player dealt damage. A mode's "target creature that player controls" is limited to that player's creatures while the modes are offered and chosen. Its other mode takes that player's top card, castable until end of turn with mana of any color.
    - You Find Some Prisoners: "Exile the top three cards of target opponent's library. Choose one of them. Until the end of your next turn, you may play that card, ..." Only the chosen card may be played (`exile_top_of_other`'s `choose_one` and `next_turn`); the other two stay exiled.
    - In such a trigger, "for as long as it remains exiled", "as though it were mana" and "to cast it" are about the exiled card, not the creature.
  - **Sieges (#658):** "As this enchantment enters, choose Khans or Dragons." (`CHOOSE_SIEGE_PROMPT`).
    - Each "• Khans —" and "• Dragons —" line is read as an ability of its own, so the card is supported when both are.
    - As the Siege enters, the permanent keeps only the chosen line. It leaves the battlefield as the printed card (`real_card`).
    - Outpost Siege, Palace Siege and Citadel Siege are supported. Citadel's Dragons line is the new `opponent_combat` event ("At the beginning of combat on each opponent's turn"; "that player" is whose turn it is).
    - Frontier Siege's Khans line is the new `each_main` event (both main phases). Its Dragons line, "you may have it fight target creature you don't control", makes the creature that entered fight (`FightSubjectFirst`), not the Siege.
    - Monastery Siege (a cost increase for spells that target you) is not yet.
  - **Discard to exile the top cards, and Dragons that hit an opponent (#658):**
    - "You may discard a card. If you do, <the rest of the line>." and "... When you do, <the rest of the line>." are one `MayDiscardThen` (`MAY_DISCARD_PROMPT`). An "if you do" effect may not target or act on the source, since its targets would be chosen before the discard. "When you do" is a reflexive trigger that chooses its own targets (Inti, Seneschal of the Sun). "If you do, draw ..." stays the loot it was.
    - Party Thrasher: "exile the top two cards of your library, then choose one of them. You may play that card this turn." after the discard. Its "Noncreature spells you cast from exile have convoke." is the rules key `exile_convoke`.
    - Inti's "Whenever you discard one or more cards" is `discard_some`, heard once for the cards discarded together.
    - "Whenever one or more Dragons you control deal combat damage to an opponent" (Parapet Thrasher) is the `combat_damage_dealt` watch, which now carries the player dealt damage ("that opponent controls"). It is heard once for each player hit, and only a creature of the kind it names counts toward that once. "one or more Faeries" (Alela, Anowon, Feline Sovereign and the like) now matches a Faerie: the plural never matched before, so those triggers never fired.
    - "This creature deals 4 damage to each other opponent." is each opponent but the one hit (`DamageEachOtherOpponent`).
  - **Until another card, and an opponent's cards for each outlaw (#658):**
    - Unstable Amulet: "You may play it until you exile another card with this artifact." is `ExileTop`'s `play="until another"`. The card stays playable on later turns until the same Amulet exiles another card (`Permanent.playable_exile`); a second Amulet's card is not touched.
    - Laughing Jasper Flint: "exile the top X cards of target opponent's library, where X is the number of outlaws you control. Until end of turn, you may cast spells from among those cards, and mana of any type can be spent to cast those spells." (`ExileTopOfTargetMayCast`, spells only).
    - "outlaw" in a filter or a count is an Assassin, Mercenary, Pirate, Rogue or Warlock. Before, "the number of outlaws you control" counted nothing.
    - Its "Creatures you control but don't own are Mercenaries in addition to their other types." is the rules key `unowned_mercenaries`. It is applied where its controller counts the Mercenaries or outlaws they control; other checks of a creature's types do not see it yet.
  - **Rundvelt Hordemaster:** "exile the top card of your library. If it's a Goblin creature card, you may cast that card until the end of your next turn." The card is exiled either way; only a card of that kind may be cast (`ExileTop.only`).
  - **Ob Nixilis, Captive Kingpin:** "Whenever one or more opponents each lose exactly 1 life" is `opponent_lost_one`. It fires once for each spell or ability, however many opponents it made lose exactly 1 (as Master of Barbs' noncombat damage does).
  - **Plot** (CR 702.170; `zones.Plotted`): "Plot {cost}" gives a "Plot: <card>" action at a sorcery-speed moment (you pay the cost, the card goes from your hand to exile face up and is noted in `Seat.plotted`); from a later turn on, "Cast plotted: <card>" casts it from exile as a sorcery (an instant too, so only at a sorcery-speed moment) without paying its mana cost. The spell is not a graveyard cast and was not foretold; mana spent is 0 (`GraveyardCast("Plot", "{0}")`). The bot casts a plotted card when it is offered and plots a card when it has nothing else to do. Not built: "When this card becomes plotted, ..." (Aloe Alchemist, Longhorn Sharpshooter) and "if it wasn't cast or no mana was spent to cast it" (Freestrider Commando).
  - **Speed** (Howlsquad Heavy and the Aetherdrift cards; CR 702.178, 702.179): "Start your engines!" gives a player who controls the permanent speed 1 (`Seat.speed`, checked with the state-based actions); speed goes up by one, once each turn and to 4 at most, when an opponent loses life on their turn (`Game.change_life`, taken at once and not through the stack). "Max speed \u2014 <cost>: <effect>" (mana abilities and activated abilities, from the battlefield or the graveyard) is read as the ability with "Activate only if your speed is 4" (`Condition("max_speed")`, `_MAX_SPEED_LINE` in `effects/common.py`); a graveyard ability now honours its condition. "Max speed \u2014 Whenever ..." and "Max speed \u2014 This creature has ..." are not read, so those cards are not reported playable. "That token attacks this combat if able" (Howlsquad Heavy's Goblin) sets `Permanent.must_attack_turn`, which the attack declaration honours. Howlsquad Heavy completes Krenko's Staff of Domination and Skirk Prospector combos.
  - **Soulbond** (Tandem Lookout): when a creature with Soulbond enters, or another creature enters while it is unpaired, its controller may pair them (a prompt, "Don't pair" declines; a creature that is already paired is not offered). The pair is `Permanent.paired` on both and ends when either leaves, stops being a creature or changes controller (`Game._unpair`, run with the state-based actions). It is made as the creature enters, not through the stack, so it cannot be responded to. Tandem Lookout's "each of those creatures has 'Whenever this creature deals damage to an opponent, draw a card'" is read as a trigger of the Lookout that `Game.damage` sets off when the damage comes from either creature of its pair (combat or not, to an opponent only); with Niv-Mizzet, Parun it is an infinite loop. Other Soulbond cards are not read: their grants (keywords, +2/+2) are not built.
  - **Triggers on what is attached:** "Whenever equipped (or enchanted) creature dies / deals combat damage to a
    player, ..." (the Equipment's or Aura's controller gets the trigger). "Whenever enchanted creature deals damage to
    an opponent, you may draw a card" (Curiosity, Keen Sense, Ophidian Eye; any damage, combat or not) and its combat
    form (Sleeper's Robe): the opponent is an opponent of the Aura's controller, and damage to a creature or of 0 does not count. The damage an ability deals ("Niv-Mizzet deals 1 damage to any target") is dealt by the permanent, so it sets these off, and a spell's damage, which no permanent deals, does not; with Niv-Mizzet, Parun it closes the draw loop. "When this Aura is put into a graveyard
    from the battlefield, return it to its owner's hand" (Rancor) works for any permanent, and so does "When
    enchanted creature dies, return this Aura to its owner's hand": it comes back from the graveyard it is in.
    Exiled, it isn't returned. Other Aura returns on "When enchanted creature dies" work too: "return it to the
    battlefield under your control" (Changing Loyalty), "return this card from your graveyard to the battlefield"
    (Screams from Within) and "... at the beginning of the next end step" (Ghoulish Impetus) with you choosing what
    it enchants (it stays in the graveyard if nothing is legal), and Gift of Immortality's creature-then-Aura pair.
  - **Granting abilities:** "Enchanted (or equipped) creature has "{T}: Draw a card."" lets that creature activate it
    (a summoning-sick one can't use {T}). "Enchanted land has "{T}: Add {G}{G}."" makes the land tap for that mana
    instead of its own single mana. A quoted ability that isn't understood leaves the card unsupported.
  - **Reconfigure {N}:** an Equipment creature has two abilities at sorcery speed: attach to another creature you
    control (offered only if you have one), and "(unattach)" (offered only while attached). While attached it is
    not a creature; when unattached, when its creature leaves, or when it leaves the battlefield it is its real
    card again.
  - **"It" on the host:** "Whenever equipped (enchanted) creature attacks (deals combat damage to a player), put a
    +1/+1 counter on it" means the equipped creature. In "Whenever equipped creature dies, ... it" the creature is
    gone, so that line isn't understood.
  - **Not built:** Fortify and Fortifications, "Whenever this Equipment becomes attached", Wild
    Growth-style "whenever enchanted land is tapped for mana", and an equip bonus that scales ("+1/+1 for each").
- **Replacement effects:** statics that change what would happen, read from a permanent on the battlefield.
  - Rest in Peace: "If a card or token would be put into a graveyard from anywhere, exile it instead." (Leyline of the
    Void: only an opponent's cards.) Every route to a graveyard is covered: spells, dying, discarding, milling, cycling.
    Things still die, so dies triggers happen; a commander can still choose the command zone. Rest in Peace's "exile
    all cards from all graveyards" is supported.
  - Damage doubling: "If a source (you control) would deal damage to a permanent or player, it deals double (triple) that damage
    instead" (Furnace of Rath, Dictate of the Twin Gods, Angrath's Marauders, City on Fire, Fiery Emancipation, Gratuitous
    Violence for a creature you control, Charging Tuskodon for itself), the same to an opponent or an opponent's permanents
    (Twinflame Tyrant) or an opponent only (Fiendish Duo), noncombat only (Solphim), and "that much damage plus N" (Tomik).
    Spells count as sources you control. Doubling, "plus N" and prevention shields are all replacement effects, so the player being dealt the
    damage (the controller, for a permanent) chooses the order (CR 616.1) and is asked only when the order changes the result (3 damage with a
    shield of 2 and a doubler: 2 if the shield goes first, 4 if the doubling does); the least damage is listed first. Several stack (two doublers:
    four times).
    The source can be named: "a red source you control" (Torbran), "another red source" or "another source you control" (Embermaw
    Hellion, Thor), "a red or artifact source" (Mechanized Warfare), a creature type ("a Giant source", "a Lizard, Mouse, Otter, or
    Raccoon you control"), "an instant or sorcery source" (Pyromancer's Swath) and a spell ("a red instant or sorcery spell you
    control", "a red spell" whoever controls it). A spell counts as a source of the color and types of its card. "With an odd mana
    value", "that entered this turn", "plus X" and "prevent half" are not read.
  - Blightsteel Colossus, Darksteel Colossus, Legacy Weapon, Progenitus and Nexus of Fate: "If CARDNAME would be put into a
    graveyard from anywhere, reveal CARDNAME and shuffle it into its owner's library instead." It works from every zone
    (dying, discarding, milling, a resolved spell); a creature that is shuffled in never dies, and a commander can still
    choose the command zone.
  - Draw doubling: "If you would draw a card, draw two cards instead." (Thought Reflection) and the form that skips the first
    card of your draw step (Alhammarret's Archive, Teferi's Ageless Insight, Bard, King of Dale). Each one applies once to a draw,
    so two of them make four.
    Phial of Galadriel's "while you have no cards in hand" form looks at the hand before each card, and its "gain twice that much life while
    you have 5 or less life" looks at your life before the gain; both stack with the other doublers.
  - Doubling Season and Parallel Lives: tokens an effect creates under your control, and counters an effect puts on your
    permanents (including the counters a permanent enters with), are doubled. Several stack (two doublers: four times).
    Hardened Scales adds one to +1/+1 counters on your creatures first, then doubling applies.
  - Also in the current wording: Mondrak ("If one or more tokens would be created under your control, twice that many ..."),
    Branching Evolution (twice that many +1/+1 counters on a creature you control, after Hardened Scales' extra ones),
    The Wind Crystal (you gain twice that much life, after Pest Rescuer's extra one), and Academy Manufactor (a Clue, Food or
    Treasure token you would create becomes one of each, before any token doubling). All stack, and only the effect's
    controller's own events count.
  - Chatterfang, Squirrel General: "If one or more tokens would be created under your control, those tokens plus that many 1/1 green
    Squirrel creature tokens are created instead." Every batch of tokens its controller creates comes with as many 1/1 green Squirrels, applied
    after Academy Manufactor and before token doubling (so Doubling Season doubles the Squirrels too); two Chatterfangs each add that many
    Squirrels to what the other left, and the Squirrels it makes do not make more. His "{B}, Sacrifice X Squirrels: Target creature gets
    +X/-X until end of turn." asks for X (up to the Squirrels you control, himself included), sacrifices that many as a cost, and pumps by X.
  - Vorinclex, Monstrous Raider and Innkeeper's Talent at level 3: "If you would put one or more counters on a permanent or player,
    put twice that many ... instead" doubles every counter their controller puts, on any permanent or player (the counters a
    permanent enters with are put by its controller; poison from infect or toxic by the source's controller); Vorinclex's "If an
    opponent would put one or more counters ..." halves what each opponent puts, rounded down, after any doubling. Tekuthal,
    Inquiry Dominus: "If you would proliferate, proliferate twice instead." (each time sets off "Whenever you proliferate").
    "Proliferate twice." (Contagion Engine, Ezuri) and Deepglow Skate's "double the number of each kind of counter on any number of
    target permanents" are read too. Not read: Vorinclex's effect on loyalty abilities' costs.
  - Exiled instead of dying: "If a creature an opponent controls would die, exile it instead" (Liesa, Gisa), "If this creature
    would die, exile it instead", and the spells that say "If that creature would die this turn, exile it instead" (Lava
    Coil) or "If a creature dealt damage this way would die this turn" (Anger of the Gods). The creature is exiled, so it
    does not die and dies triggers do not happen. Not read: Frostwielder's "dealt damage by this creature this turn", damage
    prevention (Fog, "prevent the next N damage"), and "twice as much mana" (Mana Reflection).
  - Damage prevention (#235, first batch): "Prevent the next N damage that would be dealt to any target / target creature / you /
    this creature this turn" (an ability, a spell or a mode) is a shield that absorbs up to N from any sources and is then used
    up; "Prevent all damage that would be dealt to target creature this turn" is one that is never used up. Shields last the
    turn they were made. "Prevent all combat damage that would be dealt this turn" (Fog) stops combat damage to players and
    creatures until the turn ends. A permanent can prevent all damage dealt to itself, only combat damage to itself, only damage
    from creatures, or all damage to its controller. "Damage can't be prevented" (and "damage dealt by this creature can't be
    prevented") beats all of these. Prevented damage is not dealt, so there is no lifelink, poison, commander damage or combat
    damage trigger for it. Not read: sources of your choice (Circles of Protection), enchanted creature, divided and X shields,
    redirection; the full list is in issue #235.
  - Top-300 unplayable cards (#200, first batch): "search your library for a basic land card, put it onto the battlefield, then
    shuffle" (untapped, Prismatic Vista), Crop Rotation and Harrow; "lose life equal to its / that card's / that permanent's
    mana value" (Feed the Swarm, Withering Torment) with "creature or enchantment" targets; "return all attacking creatures to
    their owner's hand" (Aetherize); "untap up to N lands" (Frantic Search, Snap), asked one land at a time with a Done choice;
    Gamble (search for any card, then discard at random); the conditions "you control a creature with power N or greater"
    (Garruk's Uprising) and "you created a token this turn" (Mox Opal's Metalcraft-style mana, with the Metalcraft, Threshold,
    Hellbent, Delirium and Revolt word prefixes stripped); and "your devotion to <color>" as an amount (Gray Merchant of
    Asphodel). The rest of the list is in issue #200.
  - Popularity pass 1 (#200, #201, #202), the gaps shared by the most played cards: "You may play an additional land on each of
    your turns" (one more land drop for each, Exploration, Gitrog Monster); "You may play lands from your graveyard" (Crucible of
    Worlds), which uses a land drop; "Whenever you gain life, target opponent loses that much life" (Sanguine Bond, Vito) and
    its mirrors, where "that much" is the life actually gained or lost after doublers; "This artifact doesn't untap during your
    untap step" (Basalt Monolith, Mana Vault, with its upkeep payment and draw-step damage; a permanent that has lost its
    abilities untaps normally); the Enduring cycle (it returns when it dies as an enchantment that is not a creature, so it
    cannot die that way twice); "Creatures you control have {T}: Add one mana of any color" (Enduring Vitality; a summoning-sick
    creature still can't use it); "Equip legendary creature {N}" alongside a plain Equip line; Extort (a {W/B} payment per
    extort permanent on each spell you cast); and "You may look at the top card of your library any time", which is understood
    but changes nothing, since no player here uses the information. Not read: playing lands or casting spells from the top of
    the library (Oracle of Mul Daya), the Class level that adds a land drop (Druid Class), "chosen type in addition to its other
    types" (Roaming Throne).
  - Types in every zone (Maskwood Nexus, Arcane Adaptation, Leyline of Transformation, Conspiracy, Biotransference): "Creatures
    you control are every creature type", "... the chosen type in addition to their other types", "... the chosen type" or "...
    artifacts in addition to their other types. The same is true for creature spells you control and creature cards you own that
    aren't on the battlefield." While one is on the battlefield, every type check (a filter, `filters.subtypes_of`) reads the type
    line the game gives its controller's creatures, the creature spells they control and the creature cards they own elsewhere: a
    lord pumps them, a search for an Elf card finds them, Biotransference's "Whenever you cast an artifact spell" sees a creature
    spell. Conspiracy's chosen type replaces their creature types. An opponent's creature or card, and a card that isn't a creature,
    keep their own types. Not seen: the checks that read "Artifact" straight from a type line rather than through a filter.
  - Channel lands (#200): "Channel — {cost}, Discard this card: ..." is an ability used from the hand at any time, and
    "This ability costs {1} less to activate for each legendary creature you control" lowers only the generic part of the cost
    (Boseiju, Eiganjo, Otawara, Sokenzan, Takenuma). Their effects needed targets "attacking or blocking creature", "artifact,
    enchantment, or nonbasic land an opponent controls" and "artifact, creature, enchantment, or planeswalker"; "that player may
    search their library for a land card with a basic land type" (a dual land counts); "They gain haste until end of turn" after
    "Create two ... tokens"; and "return a creature or planeswalker card from your graveyard to your hand".
  - Chosen type and color (#200): Cavern of Souls, Unclaimed Territory and Pillar of Origins make one mana of any color
    only for a creature spell of the type named as they entered, and Delighted Halfling only for a legendary spell; the
    colorless mana of the land still pays for anything. Mana from Cavern of Souls or the Halfling that is spent on such a spell
    makes it uncounterable (a Cavern tapped for such a spell is treated as having made its colored mana). Kinnan's extra mana ("add one mana of any type that permanent produced") is not restricted, and it can be of the type the restricted mana would have been: the Halfling and Kinnan pay Freed from the Real's {U}, which repeats. "This creature is
    the chosen type in addition to its other types" adds the type to the permanent's type line (it goes to the graveyard as the
    card it was); "Other creatures you control of the chosen type get +1/+1" (Adaptive Automaton), "Creatures you control of the
    chosen color get +N/+N" (Heraldic Banner, Hall of Triumph), Metallic Mimic's extra +1/+1 counter for each other creature
    of its type that enters, and Roaming Throne's extra trigger for another creature of its type. Not read: Secluded
    Courtyard (mana for abilities too), cost reductions and "whenever you cast a spell of the chosen type" (Herald's Horn, Door
    of Destinies, Chronicle of Victory), "of the chosen color" for every player (Gauntlet of Power), and Caged Sun's extra mana.
  - Mana artifacts (#200): Chromatic Lantern ("Lands you control have {T}: Add one mana of any color"); Chrome Mox (you may exile a
    nonartifact, nonland card from your hand as it enters; its mana is any color of that card, none if it has none); Mox Amber (any
    color among your legendary creatures and planeswalkers); Mox Diamond (it enters only if you discard a land, otherwise it goes
    to the graveyard); Relic of Sauron (two mana, each one of its colors); Nyx Lotus (choose a color, mana equal to your
    devotion to it); The Great Henge (costs less by your greatest power; a counter and a card for each nontoken creature that
    enters). Mana that costs a creature or a card is used as an activated ability that puts the mana in your pool, which waits
    for the end of the step: Phyrexian Altar (sacrifice a creature), Springleaf Drum and Relic of Legends (tap an untapped
    creature, a legendary one for the Relic), Lion's Eye Diamond (discard your hand, sacrifice it). The three mana of "any one
    color" from Lion's Eye Diamond are chosen independently, as with Gilded Lotus. Not read: Throne of Eldraine, Herd Heirloom
    and Power Depot (restricted mana with other abilities), Forsaken Monument, Caged Sun.
    of its type that enters, and Roaming Throne's extra trigger for another creature of its type. Also read, for a
    permanent that named a creature type: "[Creature] spells [you cast] of the chosen type cost {N} less" (Herald's Horn, Urza's
    Incubator, which helps every player, and Gathering Stone's discount); Herald's Horn's upkeep look at the top card; watching
    triggers "of the chosen type" for casts, a creature entering, attacking or dying (Chronicle of Victory, Vanquisher's Banner,
    Kindred Discovery, Bloodline Pretender, Species Specialist, Reflections of Littjara); Door of Destinies, which pumps for each
    charge counter on it; and "Creatures of the chosen type have fear" for every player's creatures (Cover of Darkness). Not
    read: Secluded Courtyard (mana for abilities too), Gathering Stone's second ability, Morophon's reduction, "of the chosen
    color" for every player (Gauntlet of Power), and Caged Sun's extra mana.
  - Popular creatures (#200): "You may play two additional lands" (Azusa); "Untap all permanents you control during each other
    player's untap step" (Seedborn Muse); "{T}: Untap target Forest" (Arbor Elf, and the other basic land types); "Each spell you cast
    that's red or green costs {1} less" (once, even for a red-green spell); landfall "put a +1/+1 counter on each Plant creature you
    control" (Avenger of Zendikar), "create a Food token or a Treasure token" (you choose) and "create a 1/1 Insect token, or a copy
    of this creature with six or more lands" (Scute Swarm); "whenever one or more other creatures with power 2 or less enter"
    (Welcoming Vampire, once each turn); "whenever you create or sacrifice a token" (Mirkwood Bats) and "whenever you sacrifice a
    Clue / Food / Treasure / token / artifact / land" (Tireless Tracker); Orcish Bowmasters (the damage and "amass Orcs 1" when it
    enters and for each draw by an opponent except the one in their draw step; amass puts counters on your Army, or makes a 0/0
    Army token first); "each player sacrifices a creature or planeswalker / nontoken creature of their choice" and "each player
    who can't discards a card" (Plaguecrafter, Accursed Marauder); "that player sacrifices a creature" at an opponent's upkeep
    (Sheoldred, Whispering One); Laboratory Maniac (drawing from an empty library wins the game instead); and "you lose 1 life and
    create a Treasure token" on a second spell each turn (Lotho). Not read: Hullbreaker Horror, Imperial Recruiter, Terror of the
    Peaks, Disciple of Freyalise.
  - Popular creatures, second batch (#200): "Creatures your opponents control get -2/-2" (Elesh Norn); "Other permanents you control
    have indestructible" (Avacyn; a creature-only ability still never reaches a land or an artifact); "If an opponent would lose
    life during your turn, they lose twice that much" (Bloodletter of Aclazotz); "{T}: Put a +1/+1 counter on each artifact creature
    you control" (Steel Overseer); "Aura and Equipment spells you cast cost {1} less" (Danitha); a black-creature watch and
    "Sacrifice another black creature" (Ayara); "Whenever another creature enters, you may gain 1 life" (Soul's Attendant);
    Ragavan (a Treasure, and the top card of the damaged player's library, which you may cast until end of turn) with Dash (the
    alternative cost gives haste and returns the creature to its owner's hand at the next end step); Etali, Primal Storm (the top
    card of every library, cast for free in any number); a card cast from another player's library or exile (Plargg and Nassari,
    Etali, Ragavan) is its owner's: it goes to the owner's graveyard, hand or exile, not the caster's;
    Esper Sentinel ("draw a card unless that player pays {X}", X being its
    power, for the first noncreature spell an opponent casts each turn); Ledger Shredder (connive: draw, discard, and a counter if
    the discard wasn't a land); Phyrexian Metamorph (a copy of an artifact or creature, and an artifact too); and Imperial
    Recruiter ("a creature card with power 2 or less"). The Ferocious ability word is read like Metalcraft. Not read: Eternalize,
    Priest of Titania, Sanctum Weaver, Hullbreaker Horror, Syr Konrad, Braids.
  - Second popularity pass (the most played cards still missing one rules line): the Verge lands (a second color only with the right
    land), Spire of Industry, the Urza lands, the Spirit Guides (exile from hand for mana, no stack), opponents' creatures and
    artifacts entering tapped (Authority of the Consuls), untapping artifacts in other players' untap steps (Unwinding Clock),
    Explore, Silence and Ranger-Captain (opponents can't cast), Mental Misstep, Reprieve, Swan Song, the Elemental Blasts, Nature's
    Claim, Bedevil, Entomb and Buried Alive, Cabal Ritual and Rite of Flame, Gitaxian Probe, Greater Good and Altar of Dementia, Grave
    Pact, Bitterblossom, Command Beacon, Whispersilk Cloak and the other "can't be blocked" Auras and Equipment, "for each land" bonuses,
    tapping a target creature, and the keywords split second and rebound (Ephemerate). A Horizon land can now also tap for {C}.
  - The other half of a card (`Card.alternate`): an Adventure, a split card's second half and a modal card's back spell are
    cast from the hand under their own name, cost, color and mana value. A resolved Adventure goes to exile and the creature can
    be cast from there for as long as it stays; a countered or fizzled one goes to the graveyard. A split card has the first
    half's cost and mana value, not the sum. An Aftermath half is cast only from the graveyard (`CAST_GRAVEYARD`, like Flashback)
    and is exiled whether it resolves, is countered or fizzles. Still not played (listed as "Second face or half"): the Fuse
    option, a modal back that is a permanent, and melds.
  - Manifest dread (`Game.manifest_dread`, effect `ManifestDread`): look at the top two cards, one enters face down as a 2/2 (as
    for manifest; a creature card can be turned up for its mana cost) and the other goes to the graveyard. "Twice", "then put N
    +1/+1 counters on that creature" and "then attach this Equipment to that creature" are understood. "Whenever you manifest
    dread" and "when it dies this turn, manifest dread" are not.
  - Stun counters (`Game.untap`): a tapped permanent with a stun counter loses one instead of untapping, in the untap step and when an
    effect untaps it; an untapped one keeps its counters. "Tap target creature and put a stun counter on it" (and N counters), the
    "up to one/two/three" and "one or two" forms with "put a stun counter on each of them", and the same inside triggers are
    understood; "creatures your opponents control" is now a kind the plural patterns accept. "Draw two cards, then discard two
    cards. When you discard one or more nonland cards this way, tap up to that many target creatures and put a stun counter on
    each of them." (Seasoned Cryomancer, `DiscardThenStun`, `Game.tap_and_stun_up_to`): the creatures are chosen once the
    discards are known, one at a time with the choice to stop (CR 603.12), never the same one twice; discarded lands do not count.
    Not understood: conditional counters ("if it's your turn"), counters on the source itself, "twice X", and the Siege/Battle cards.
  - "Change the target of target spell (or ability, or activated ability) with a single target" (`ChangeTarget`, `Game.change_target`):
    only a spell or ability with exactly one target (not a list of targets) can be aimed at; you pick another legal target for it, from
    the point of view of the spell's controller, and "unless that spell's controller pays {2}" (Divert) is asked of that player. Also
    "that targets only a player / a single creature / this creature" (Rebound, Muck Drubb, Silver Wyvern), "The new target must be a
    player / a creature" (folded into the effect), "to this creature" with an optional "you may" (Hydroelectric Specimen), "you may
    change the targets of target instant or sorcery spell" (Goblin Flectomancer, each target may stay) and Spellskite's "Change a target
    of target spell or ability to this creature" (you pick which target when it has several). "This creature" is the permanent whose ability
    is being aimed or is resolving (`Game.targeting_source`). Not understood: Willbender (morph), Reflecting Mirror's X, Torchling's
    forced block and Return the Favor's Spree.
  - Third popularity pass (`tests/test_popular_pass3.py`), the most played cards still missing a line: the Landscape fetch lands
    ("a basic Swamp, Forest, or Island card", Myriad Landscape's two lands that share a type); "Target creature you control deals
    damage equal to its power to ..." to a creature or planeswalker, any target, or each other creature and each opponent;
    "the greatest power among (other) creatures you control" as an amount; "this or that" additional costs made only of a
    sacrifice, a discard or life (`AdditionalCost.options`; a mana option such as Redirect Lightning's is not); search for a creature
    "with mana value X or less" onto the battlefield and "Shuffle CARDNAME into its owner's library"; Deflecting Swat's "choose new
    targets" (each target may stay); and a few single lines (Mithril Coat, Untimely Malfunction, Rakdos Charm, Damn).
  - Leftovers of the third popularity pass: an additional cost may offer several ways to pay, including mana ("pay 5 life or pay {2}",
    "sacrifice a creature or pay {3}{B}", three-way costs); the choice is made before targets (CR 601.2b) and a way counts as
    affordable only if the mana it adds can be paid. "You may cast a spell with mana value N or less from your hand without paying its
    mana cost" (Rishkar's Expertise); "Non-Human creatures you control get +3/+3"; "Until end of turn, creatures you control gain
    trample and get +X/+X"; "Return target spell or nonland permanent an opponent controls to its owner's hand"; and a mode named
    in front of its text ("\u2022 Sell Contraband \u2014 Create a Treasure token") reads as the mode itself.
  - "When this creature enters, if {U}{U} was spent to cast it, ..." (the Incarnations: Deceit, Catharsis, Emptiness, Vibrance,
    Wistfulness; `Condition("mana_spent_colors")`): the payment records the types each mana spent on the cost itself could be
    (`Payment.spent`, carried as `StackItem.mana_types_spent` onto the permanent), and the condition holds when that many of them
    could have been the color, generic mana included (CR 601.2h: which color a hybrid symbol or a dual land paid is the caster's
    choice, taken in their favour, so two duals count for both colors). Evoke pays through the same path. "Return up to one other
    target <permanent> to its owner's hand" reads with the bounce template.
  - "Damage can't be prevented this turn." (`NoPreventionThisTurn`, `Game.no_prevention_turn`; Impractical Joke, Pyrewood Gearhulk's
    trigger): for the rest of the turn no shield, Fog or static prevention holds, as with Sunspine Lynx on the battlefield. "Deals N
    damage to up to one target creature or planeswalker" joins the "up to one target creature" form.
  - Reflexive triggers with an intervening "if" (`ReflexiveTrigger`, `Game.reflexive_trigger`; Earthbender Ascension): "Put a quest
    counter on this enchantment. When you do, if it has four or more quest counters on it, put a +1/+1 counter on target creature
    you control. It gains trample until end of turn." The counter always goes on; the "When you do" part is queued as a trigger of
    its own as the ability resolves (CR 603.12), so it chooses its target then and is removed with none (CR 603.3d), and its "if"
    is checked as it triggers and resolves (CR 603.4). In a watching trigger, the "it" of that clause and of an "It gains ..." after
    a targeted sentence is not the permanent that set it off. "When you do, <effect>" without an "if" is not read yet.
  - Multiversal Passage (`chooses_basic_land_type`, `CHOOSE_LAND_TYPE_PROMPT`): "As this land enters, choose a basic land type. Then
    you may pay 2 life. If you don't, it enters tapped." and "This land is the chosen type." The type is chosen first, then the shock
    question; the land becomes that type alone (CR 305.7) and so taps for its color (CR 305.6), counts as that type for conditions
    and searches on the battlefield, and leaves as the printed card.
  - "CARDNAME deals damage equal to the number of <things> to <target>" with the source as "it", "he" or "she" (Smaug the
    Magnificent, Jet, Cat-Gator, Stadium Headliner, Coordinated Maneuver): the amount grammar's count ("Treasures you control",
    "creatures you control") sets X as the effect resolves, then the source deals X damage, as Massive Raid's form already did.
    A sum of two counts (Slash of Light) and "this Spacecraft" (Warmaker Gunship) are not read yet.
  - "Target opponent exiles a creature they control and their graveyard." (Strategic Betrayal; `TargetExiles`, `Game.exile_chosen`):
    the opponent chooses the creature, as for an edict, so hexproof and indestructible don't help; with no creature the graveyard
    still goes. "Target player exiles a <kind> they control" reads for the sacrifice kinds. End of the Hunt's "with the greatest
    mana value" form is not read yet.
  - Earthbend N (`Earthbend`, `Game.earthbend`; Ba Sing Se, Earthbending Lesson, Earth Village Ruffians, Haru, Rebellious Captives):
    target land you control becomes a 0/0 creature with haste that's still a land, for good (the animation outlasts the turn, unlike a
    crewed Vehicle's), and gets N +1/+1 counters; when it dies or is exiled it returns to the battlefield tapped as a land again
    (`Permanent.earthbent`, `RETURN_WHEN_EXILED`). "Earthbend X, where X is ..." and "then earthbend N" in the middle of a sentence
    are not read yet.
  - Blood tokens (`BLOOD`, CR 111.10g; Voldaren Epicure, Blood Fountain and about 40 more): "Create a Blood token" makes a token
    artifact with "{1}, {T}, Discard a card, Sacrifice this token: Draw a card.", read like Treasure, Clue and Food; the ability
    is offered only with a card to discard and the mana to pay.
  - "Target creature with power 2 or less" (Escape Tunnel, Ragged Playmate): a target kind may end in "with power N or less";
    the creature's power as the target is chosen counts (`Game.target_options`), counters and pumps included, so a 2/2 with a
    +1/+1 counter is not a legal target, and the ability has none if nothing qualifies (CR 115.5).
  - Conditional dual lands (`mana_lines`): "{T}: Add {C}." with "{T}: Add {W} or {U}. Activate only if this land entered this turn or
    if you control a basic land." (Gleaming Bastion, Hidden Lair, Dark Fortress, Gathering Place, Training Compound) read as the
    Verge lands do, one line per condition, so the colors come only while the condition holds; "A or if B" is a `Condition` with
    `otherwise` (either holds), "this land entered this turn" and "you control a basic land" are new conditions. The Tainted lands
    ("{T}: Add {W} or {B}. Activate only if you control a Swamp.") now take the same path and no longer make their colors without a
    Swamp.
  - Blight as an additional cost (`AdditionalCost.blight`, `Game.blight`): "As an additional cost to cast this spell, you may
    blight 1." (Requiting Hex) is a choice between blighting and paying nothing more, offered only while you control a creature;
    the counters go on a creature you choose as the cost is paid. "If this spell's additional cost was paid, you gain 2 life."
    (`IfAdditionalCostPaid`) is settled as the spell is cast, as the kicked riders are. Blight as an activated-ability cost or
    an effect ("you may blight 2. If you do, ...") is not read yet.
  - Three single cards from the popularity passes (`tests/test_remaining_cards.py`): Victimize (choose two creature cards in your graveyard,
    sacrifice a creature, and if you do they return tapped), Malakir Rebirth ("that creature gains 'When this creature dies, return it to the
    battlefield tapped' until end of turn": `Permanent.returns_when_dies` holds the turn, and the game puts the trigger on the stack when
    it dies that turn) and Traverse the Outlands ("up to X basic land cards, where X is the greatest power among creatures you control").
  - Creatures that have to block (`tests/test_small_leftovers.py`): "All creatures able to block target creature this turn do so" (`Permanent.lured_turn`),
    the same on an Aura or Equipment ("... enchanted/equipped creature ...": Lure, Nemesis Mask, checked in `Combat._lured`), and "Target creature
    blocks this turn if able" / "... blocks this creature this turn if able" (`must_block_turn`, `must_block_what`: Torchling's ability). A creature that
    cannot block the attacker is not forced. "Put a stun counter on it" with nothing earlier to follow is the creature itself
    (`PutStunOnSource`); before, such a trigger was accepted and did nothing.
  - Morph, Megamorph and Disguise (`tests/test_morph.py`): a card with `Morph {cost}` can be cast face down for {3} (`Cast face down: <name>`,
    sorcery speed, as a colorless nameless 2/2 creature spell; a countered or dying one is the real card in the graveyard) and enters
    face down like a manifested card, keeping the real card and the cost to turn it up (`Permanent.turn_up_cost`). `Turn face up: ...`
    pays that cost, not the mana cost, at any time; Megamorph then adds a +1/+1 counter and "When/As this creature is turned face up"
    triggers (event `turned_face_up`); a Disguise creature has ward {2} while face down. Turning up is not entering, so "when it
    enters" does not happen. A morph cost may also be a sacrifice ("another creature", "two Mountains"), a card of a color to reveal, a
    card to discard, a return to hand, or life (`MorphCost`; it is offered only when it can be paid). Not read:
    "Whenever you turn a permanent face up".
  - Fourth popularity pass (`tests/test_popular_pass4.py`): keyword abilities are read from the rules text they stand for
    (`_KEYWORD_RULES` in `effects/common.py`, reminder text stripped first): Outlast, Fabricate, Soulshift, Modular, Evolve, Mentor,
    Mobilize, Bloodthirst, Renown and Transmute. Evolve's "greater power or toughness" is the condition `subject_greater`
    (`condition_holds` now takes the permanent the trigger is about); Mentor's target is "attacking creature with lesser power"
    (`target_options`); Mobilize makes tapped and attacking Warriors (`Game.tokens_join_attack`) that are sacrificed at the end step;
    Bloodthirst counts only if an opponent took damage this turn; Renown sets `Permanent.renowned`; Transmute searches for
    "mv=self", the discarded card's mana value, and is offered only at sorcery timing. Dredge (`dredge_of`) offers to mill N
    instead of each draw (`Game._dredge`); Umbra armor (`rules_statics` key `umbra_armor`) saves what its Aura enchants from
    destruction (`Game._saved_from_destruction`). An Aura may enchant a Forest, a Mountain, an Equipment, "artifact or creature you control"
    and the like (`_ENCHANT_HEAD`); Utopia Sprawl adds mana of the color chosen as it entered. Not understood: Mobilize X, "red or green
    creature" Auras, Dog Umbra and Umbra Mystic, Gift, Spree, Ninjutsu, Foretell.
  - Transforming double-faced cards and day/night (`tests/test_transform.py`): a `transform` card keeps its back face as `Card.flip`
    (mana value that of the front face); `Game.transform` swaps `Permanent.card` for it and keeps the front in
    `Permanent.transformed_from`, so counters, damage and Auras stay and the card leaves as its front face. A card is fully playable
    only if its back face is too (`unsupported_lines`). "Transform this creature", "When it transforms into CARDNAME", "Exile this Saga,
    then return it to the battlefield transformed" and "When it dies, return it ... transformed" are understood. Daybound and
    nightbound follow the day/night rule (`Game.day_night`, `_update_day_night` at each untap step: the previous turn's player cast no
    spells or two or more), and only that rule turns them over; the older "if no spells were cast last turn" werewolves use the
    upkeep conditions `no_spells_last_turn` and `two_spells_last_turn`. Not understood: Disturb, Craft, Living metal, More Than Meets the
    Eye, Meld, and transform costs or conditions that no template reads yet.
  - Distribute counters (`tests/test_distribute_counters.py`): "Distribute four +1/+1 counters among any number of target creatures you
    control" (Verdurous Gearhulk, The Earth Crystal, Elven Rite, Grove's Bounty with X) is `DistributeCounters`: the counters are
    given out one at a time as it resolves, so any split works, and nothing is targeted; a creature with hexproof or protection from the
    source is left out. Not understood: -2/-1 counters, "Vehicles and/or creatures", a "where X is" clause, and a second sentence
    on the same line (Glint Weaver, Undercity Upheaval).
  - Standard's removal and lands (`tests/test_standard_removal_and_lands.py`): the target kinds "creature, enchantment, or planeswalker"
    (Get Lost), "creature without flying" / "with flying" (Charring Bite: the creature's keywords now, granted ones included) and
    "non-outlaw creature" (Shoot the Sheriff: not an Assassin, Mercenary, Pirate, Rogue or Warlock); "Tap up to one target creature.";
    Settle the Wreckage is `ExileAttackers`; a land that "becomes a 3/3 creature with vigilance and all creature types" with no
    duration stays one (`Animate.for_good`, `Game.animate_for_good`: its keywords and quoted ability are written on its card), and
    Great Hall of the Biblioplex's "If this land isn't a creature, it becomes a 2/4 Wizard creature with "...""; Mistrise Village's
    "The next spell you cast this turn can't be countered." (`Seat.next_uncounterable_turn`); Demolition Field's searches.
  - Ninjutsu and Commander ninjutsu (`tests/test_ninjutsu.py`): `Ninjutsu {cost}` is the action `Ninjutsu: <card>`, offered to the
    active player once blockers are declared (`declare_blockers`) when they have an unblocked attacker (one that is neither blocked nor
    stays blocked) and the mana; Commander ninjutsu also from the command zone. Paying returns the attacker to its owner's hand and puts
    the ability on the stack (`Game._ninjutsu`); when it resolves the card, if it is still there, enters tapped and attacking the same
    player or planeswalker (`Game.ninjutsu_enter`) without being declared as an attacker. Not understood: Silver-Fur Master's discount
    and the many ninjas' own combat-damage triggers that no template reads yet ("that player discards", "target creature that player
    controls", "a Ninja you control deals combat damage").
  - Sneak (`tests/test_sneak.py`, #853): `Sneak {cost}` (CR 702.190) is the action `Sneak: <card>`, offered from the hand any time its
    controller could cast an instant during their own declare blockers step, with an unblocked attacker to return, the mana and a legal
    target (`Game._sneak_cards`). It casts the card for its sneak cost (`AlternativeCost.sneak`, forced as madness forces one); the
    attacker goes back to its owner's hand as the cost is paid, after targets are chosen (`Caster._pay_extras`, CR 601.2h), and a
    permanent spell enters tapped and attacking whom that creature attacked (`StackItem.sneaked`). Sorceries too: Splinter's
    Technique, Oroku Saki and eleven more.
  - Ninja combat-damage triggers (`tests/test_ninja_triggers.py`): a self trigger of "deals combat damage to a player" may speak of
    "that player" (`Event.maybe_player`: "that player discards two cards", "look at that player's hand"), and a target may be
    "creature that player controls" (`Game.targeting_player` while the trigger's targets are chosen, the resolving item's `player`
    after: Throat Slitter, Mistblade Shinobi). "Whenever a Ninja you control deals combat damage to a player" and "one or more Ninja or
    Rogue creatures you control deal ..." are watches on the new occurrence `combat_damage_dealt` (the second once per combat, via
    the batch Combat.deal_damage opens). Yuriko's reveal-and-drain is `RevealTopToHandDrain`; "Activate only during your turn." and a
    bare creature type as a target ("target Ninja you control") are read. Not understood: Skullsnatcher, Silent-Blade Oni, Coiling
    Stalker, Moon-Circuit Hacker, the counter-removing ninjas, Orochi Soul-Reaver (manifest), Silver-Fur Master.
  - Foretell (`tests/test_foretell.py`): `Foretell {cost}` is two actions. `Foretell: <card>` is offered on your own turn whenever you
    have priority and {2}: the card goes from the hand to exile and is recorded in `Seat.foretold` as (turn, card). From a later turn
    `Cast foretold: <card>` casts it from exile for the foretell cost at the card's usual timing, as a cast with a `GraveyardCast("Foretell",
    cost)` way (so X in the foretell cost works) whose `StackItem.foretold` makes "If this spell was foretold, ..." true (Poison the
    Cup, Starnheim Unleashed). Not understood: cards that grant foretell (Dream Devourer, Bohn), reduce its cost (Cosmos Charger, Ranar),
    count foretold cards (Niko Defies Destiny, Alrund), or foretell from elsewhere (Ethereal Valkyrie, The Foretold Soldier).
  - The card discarded to cast a spell (`tests/test_discarded_card.py`): the cards an additional cost discards are kept in
    `StackItem.discarded`, and "If the discarded card wasn't a land card, ..." (`Condition("discarded_nonland")`) reads them as the
    spell resolves (Grab the Prize). A copy of the spell has no discarded card. Not understood: other questions about what was discarded.
  - Combat damage to a player or planeswalker (`tests/test_combat_damage_player_or_walker.py`): "Whenever this creature deals combat
    damage to a player or planeswalker, ..." is the event `combat_damage_to_player_or_walker`, set off by combat damage to a player and
    to a planeswalker, with "that player" the player or the planeswalker's controller (Psychic Frog and 13 more).
  - Revolt (`tests/test_revolt.py`): `Seat.permanent_left_turn` is the last turn a permanent (a token too) left the battlefield under
    that player's control, and "a permanent left the battlefield under your control this turn" is `Condition("revolt")`. Fatal Push:
    "Destroy target creature if it has mana value 2 or less." targets any creature and checks its mana value as it resolves
    (`Destroy.if_mana_value`); "Revolt — Destroy that creature if it has mana value 4 or less instead if ..." is folded into it by a
    `Follow` row (`instead_mana_value`, `instead_if`).
  - Evoke paid by exiling a card (`tests/test_evoke_by_exiling.py`): "Evoke—Exile a white card from your hand." is an evoke cost with
    no mana (`AlternativeCost(evoke=True, exile_color=...)`): another card of that color is exiled from the hand, and the creature is
    sacrificed when it enters (Solitude, Grief). Solitude's "exile up to one other target creature. That creature's controller gains
    life equal to its power." is read like Swords to Plowshares. Not understood: Fury's divided damage, Subtlety and Endurance.
  - Drawing one more (`tests/test_draw_plus_one.py`): Quantum Riddler's "As long as you have one or fewer cards in hand, if you would
    draw one or more cards, you draw that many cards plus one instead." (`Replacements.draw_plus_one_at_most`) adds one to each draw
    instruction (not to each card) while the hand is that small, once for each such permanent, before any doubling.
  - Paradoxical Outcome (`tests/test_return_any_number.py`): "Return any number of target nonland, nontoken permanents you control to
    their owners' hands." is `ReturnAnyNumber`, and "Draw a card for each card returned to your hand this way." is folded into it by a
    `Follow` row; a card that goes to another owner's hand is not counted.
  - Returning lands instead of paying (`tests/test_return_instead_of_paying.py`): "You may return an Island you control to its owner's
    hand rather than pay this spell's mana cost." is an alternative cost (`AlternativeCost.returns`, `return_count`): with one, two or
    three Islands (Daze, Gush, Ensnare, Thwart, Tidal Bore), offered only while you control that many.
  - Damage instead (`tests/test_damage_instead.py`): "CARDNAME deals 4 damage instead if <condition>." after a damage sentence, with or
    without an ability word (Metalcraft, Delirium, Hellbent), is folded into the `Damage` before it (`instead`, `instead_if`) and checked
    as it resolves (Galvanic Blast, Unholy Heat, Cackling Flames, Firecannon Blast, Thermal Blast).
  - Mishra's Bauble (`tests/test_look_at_library_top.py`): "Look at the top card of target player's library." (`LookAtTopOfLibrary`) tells
    only its controller the card; the delayed draw was already read.
  - Reveal and take (`tests/test_reveal_take_rest_to_graveyard.py`): "Reveal the top four cards of your library." is read like "Look at
    ...", "You may put a permanent (creature or land, creature or enchantment) card from among them into your hand." takes one, and "Put
    the rest into your graveyard." (`RestOnBottom("graveyard")`) completes the `Impulse` (Malevolent Rumble, Grisly Salvage, Commune with
    the Gods, Scout the Borders). Not understood: "a creature card and/or a land card" (two cards).
  - Casting from the graveyard as an ability resolves (`tests/test_cast_from_graveyard_on_attack.py`): Bilbo, Thief in the Night's "you
    may cast an artifact, instant, or sorcery spell from your graveyard" (`MayCastFromGraveyard`, `Game.may_cast_from_graveyard`) offers
    the cards of those types you can pay for now, timing ignored (CR 608.2g); "If an instant or sorcery spell cast this way would be put
    into your graveyard, exile it instead." is folded into it.
  - Karakas (`tests/test_return_legendary_creature.py`): "legendary creature" is a target kind, so "{T}: Return target legendary creature
    to its owner's hand." is read.
  - Thundertrap Trainer (`tests/test_take_noncreature_nonland.py`): "You may reveal a noncreature, nonland card from among them and put it
    into your hand." takes from a look like the other kinds.
  - Domain (`tests/test_domain.py`): `Game.basic_land_types` counts the basic land types among the lands a player controls (CR 205.3i; a
    dual land counts both of its types), as the amount "the number of basic land types among lands you control" (Tribal Flames, Briar
    Hydra, Exploding Borders) and in "This spell costs {1} less to cast for each basic land type among lands you control." (Leyline
    Binding). The "Domain —" label in front of a spell's sentence is dropped, like "Spell mastery —" (an ability word, CR 207.2c).
  - Countering free spells (`tests/test_counter_free_spells.py`): Vexing Bauble's "Whenever a player casts a spell, if no mana was spent
    to cast it, counter that spell." is a cast watcher with `Condition("no_mana_spent")`, which `Game.condition_holds` checks against the
    spell that set it off (its new `spell` argument, the trigger's `carried` spell as it resolves), and `CounterTriggeringSpell`.
  - Atraxa, Grand Unifier (`tests/test_take_each_card_type.py`): "For each card type, you may put a card of that type from among the
    revealed cards into your hand." is an `Impulse` of card type `EACH_CARD_TYPE`: `Game.look_at_top` offers each of the eight card types
    in turn (CR 205.2a), and a card of two types is taken for one of them.
  - Lander tokens and "scry and create" (`tests/test_lander_and_scry_tokens.py`): "Create a Lander token" makes `LANDER`, an artifact with
    "{2}, {T}, Sacrifice this token: Search your library for a basic land card, put it onto the battlefield tapped, then shuffle." (Biotech
    Specialist and about 20 more), and "scry 1 and create a Treasure token" is split like "draw a card and create ..." (Greedy Freebooter).
  - Paying life instead (`tests/test_pay_life_instead.py`): "If you control a Swamp, you may pay 4 life rather than pay this spell's mana
    cost." is an alternative cost (`AlternativeCost.life`, `requires`) offered only while you control that kind of permanent (Snuff Out).
  - Activation locks (`tests/test_activation_lock.py`): "Activated abilities of artifacts, creatures, and planeswalkers can't be activated."
    (Clarion Conqueror) is the rule key `lock:Artifact,Creature,Planeswalker`, like Stony Silence's `lock:Artifact`; it stops mana abilities
    of those too (a Treasure, a mana creature) but not a land's or an enchantment's.
  - "You may sacrifice another ..." (`tests/test_may_sacrifice_another.py`): The Sackville-Bagginses' "you may sacrifice another creature or
    artifact. If you do, draw a card and create a Treasure token." is `MaySacrificeThen` with `another` (the source is not offered) and two
    effects after "If you do"; "When The Sackville-Bagginses enter" (a plural name) is read as entering.
  - Draw limits (`tests/test_draw_limit.py`): "Each opponent can't draw more than one card each turn." (Narset, Parter of Veils) and "Each
    player can't draw ..." are the rule keys `draw_limit:opponents` and `draw_limit:each`: a second draw in a turn draws nothing.
  - Moon-Circuit Hacker (`tests/test_discard_unless_entered.py`): "If you do, discard a card unless this creature entered this turn." after
    its optional draw (`DiscardUnlessSourceEntered`, by the creature's `entered_turn`).
  - Boomerang Basics (`tests/test_bounce_draw_if_yours.py`): "If you controlled that permanent, draw a card." is folded into the
    `ReturnToHand` before it (`draw_if_yours`; Geistwave too).
  - Searching for one of two kinds (`tests/test_search_either_kind.py`): "search your library for a basic Plains card or a creature card
    with mana value 1 or less, reveal it, put it into your hand, then shuffle." (Starfield Shepherd) and "a basic land card or a Gate
    card" (Gatecreeper Vine, Spinewoods Armadillo) search for either kind.
  - Floodpits Drowner (`tests/test_shuffle_stunned.py`): a target kind may end in "with a <kind> counter on it", and "Shuffle this creature
    and target creature with a stun counter on it into their owners' libraries." is `ShuffleSourceAndTarget`
    (`Game.shuffle_permanents_into_libraries`).
  - Mockingbird's current wording (`tests/test_clone_from.py`): "the amount of mana spent to cast this creature" is read like "... to cast
    CARDNAME".
  - Granted life ward (`tests/test_granted_ward.py`): Hexing Squelcher's "Other creatures you control have "Ward—Pay 2 life."" is the
    keyword `ward—pay 2 life`, whose cost `Game.ward_of` gives as "Pay 2 life".
  - Colorless watches (`tests/test_colorless_watch.py`): "Whenever you cast a colorless spell" and "Whenever another colorless creature you
    control enters" (Glaring Fleshraker).
  - Modes by what you control (`tests/test_modal_if_you_control.py`): "Choose one. If you control a Wizard as you cast this spell, you may
    choose two instead." (Flame of Anor; `Modal.more_if_control`, `more_max`).
  - Keywords by color (`tests/test_keyword_by_color.py`): Scion of Draco's "Each creature you control has vigilance if it's white,
    hexproof if it's blue, ..." is a buff for each color (`StaticBuff.color`); its "{2} less for each basic land type" is Domain's
    reduction.
  - Two targets, two amounts (`tests/test_two_target_damage.py`): Reckless Rage's "deals 4 damage to target creature you don't control
    and 2 damage to target creature you control".
  - Coin flips (`tests/test_coin_flip.py`): "Flip a coin." (`FlipCoin`, `Game.flip_coin`, CR 705) with "If you win the flip, ..." or
    "If you lose the flip, ..." folded in (Mana Crypt); an outcome with a target is not read, since its target would be chosen before
    the flip.
  - Blocked only by some (`tests/test_blocked_only_by.py`): "This creature can't be blocked this turn except by creatures with haste."
    (Gingerbrute; also defender, flying, and Walls) is the keyword `only blocked by keyword:haste` until end of turn, checked like the
    static "can't be blocked except by ..." restrictions.
  - Entering triggers nothing (`tests/test_enter_triggers_suppressed.py`): "Creatures entering don't cause abilities to trigger." (Torpor
    Orb) and "Artifacts and creatures entering ..." (Doorkeeper Thrull) are the rules static `no_enter_triggers`: the enters triggers of
    those, and every watcher's, trigger no times (`Game._trigger_times`).
  - Nonbasic lands enter tapped (`tests/test_popular_pass2.py`): Archon of Emeria's "Nonbasic lands your opponents control enter
    tapped." is the rules static `enter_tapped:opp:nonbasic land`.
  - Counter an instant (`tests/test_counter_instant.py`): "Counter target instant spell." (Dispel; "sorcery" too).
  - If and otherwise (`tests/test_if_else.py`): "If you control a Demon, each opponent loses 2 life and you gain 2 life. Otherwise, you
    lose 2 life." (Unholy Annex) is an `IfElse`, the "Otherwise, ..." sentence folded in by a Follow row; neither part may have a
    target, and an "Otherwise" with no "If" before it is not read.
  - Damage from what an Aura enchants (`tests/test_host_damage_life.py`): "Whenever enchanted creature deals damage, you gain that much
    life." (Spirit Link, Armadillo Cloak) is the event `host_damage`, with the damage as its X. The creature's own "Whenever this creature deals damage, you
    gain that much life." (Exalted Angel and seven others, `tests/test_deals_damage_gain.py`, #847) is the event `deals_damage`, fired
    by `Game.damage` for any damage it deals, combat or not.
  - Return a permanent as a cost (`tests/test_return_cost.py`): "Return a Forest you control to its owner's hand: ..." (Quirion Ranger,
    Scryb Ranger; "a land" for Meloku) is `ActivatedAbility.bounce_other`, offered only while you control one.
  - Chalice of the Void (`tests/test_chalice.py`): "Whenever a player casts a spell with mana value equal to the number of charge
    counters on this artifact, counter that spell." is a cast watch with the qualifier `mv_is_charge`.
  - Auras that count enchantments (`tests/test_aura_per_enchantment.py`): "Enchanted creature gets +1/+1 for each enchantment you control
    and has first strike." (Ethereal Armor) and "... +2/+2 for each other enchantment on the battlefield." (Ancestral Mask: every
    player's, not the Aura itself).
  - Delver of Secrets (`tests/test_delver.py`): "Look at the top card of your library. You may reveal that card. If an instant or sorcery
    card is revealed this way, transform this creature." is one effect (`RevealTopTransform`); such a card is always revealed.
  - Screaming Nemesis (`tests/test_screaming_nemesis.py`): "it deals that much damage to any other target" is a `Damage` of the X the
    "is dealt damage" trigger carries, `another` so not to itself; "If a player is dealt damage this way, they can't gain life for the
    rest of the game." sets `Seat.no_life_gain`.
  - Look and put up to two (`tests/test_look_put_up_to.py`): "Look at the top six cards of your library. Put up to two creature cards with
    mana value 3 or less from among them onto the battlefield. Put the rest on the bottom ..." (Collected Company; "permanent" for Storm
    the Festival, "noncreature, nonland permanent" for United Battlefront) is `LookPutUpTo` (`Game.look_and_put_up_to`).
  - Sacrifice instead of paying (`tests/test_return_instead_of_paying.py`): "You may sacrifice two Mountains rather than pay this spell's
    mana cost." (Fireblast) is Daze's alternative cost with `sacrificed`.
  - Explore and the Map token (`tests/test_explore.py`): "Target creature you control explores." (CR 701.44, `Game.explore`: a land
    goes to the hand; otherwise a +1/+1 counter, and the card may go to the graveyard) and "create a Map token" (Spyglass Siren).
  - Blink with a counter (`tests/test_daydream.py`): "... then return that card to the battlefield under its owner's control with a
    +1/+1 counter on it." (Daydream: `Flicker.counters`).
  - Discard or sacrifice a land (`tests/test_discard_or_sacrifice_land.py`): "You may discard a card or sacrifice a land. If you do, draw
    two cards." (Highway Robbery); only what can be paid is offered.
  - Converge (`tests/test_converge.py`): "Converge — Exile target nonland permanent if its mana value is less than or equal to the number of
    colors of mana spent to cast this spell." (Prismatic Ending: `ExileIfConverge`). The colors spent are counted from the spell's
    `mana_types_spent`, each mana as one color it could be (`colors_spent`, a matching).
  - More kinds of look-and-take (`tests/test_impulse_kinds.py`): "You may reveal a colorless card from among them ..." (Ancient Stirrings;
    a land is colorless) and "You may reveal any number of creature cards from among them and put the revealed cards into your hand."
    (Lead the Stampede).
  - A graveyard card on top of its library (`tests/test_card_to_library_top.py`): "Put target card from a graveyard on top of its owner's
    library." (Noxious Revival), any player's graveyard.
  - "Red spells and white spells you cast cost {1} less to cast." (Thornscape Familiar, `tests/test_creature_triggers.py`): Goblin
    Anarchomancer's reduction, once for a spell of both colors.
  - Spell taxes (`tests/test_spell_taxes.py`): "Spells cost {1} more to cast." (Sphere of Resistance), "Noncreature spells ..." (Thalia,
    Guardian of Thraben; Thorn of Amethyst) and "Spells your opponents cast ..." (Grand Arbiter Augustin IV) are `cost_increases`, added
    to the total cost before reductions (CR 601.2f), whichever player controls them.
  - Orim's Chant (`tests/test_orims_chant.py`): "Target player can't cast spells this turn." (`TargetCantCast`, Silence's `cast_barred`)
    and, kicked, "Creatures can't attack this turn." (`Game.no_attacks_turn`).
  - Show and Tell (`tests/test_show_and_tell.py`): each player in turn order chooses an artifact, creature, enchantment or land card from
    their hand; then they all enter at once (`Game.each_puts_from_hand`).
  - Arclight Phoenix (`tests/test_arclight_phoenix.py`): "if you've cast three or more instant and sorcery spells this turn" (the
    `cast_this_turn` condition with a count), and "At the beginning of combat on your turn, ... return this card from your graveyard"
    triggers from the graveyard as Squee's upkeep one does (`Game._graveyard_returns`).
  - Jeskai Revelation (`tests/test_jeskai_revelation.py`): "Return target spell or permanent to its owner's hand." (Sink into Stupor's
    template).
  - "gains haste and gets +X/+0 until end of turn" (`tests/test_eldrazi_linebreaker.py`): the X pump with the keyword first (Eldrazi
    Linebreaker).
  - Soul-Scar Mage (`tests/test_soul_scar_mage.py`): "If a source you control would deal noncombat damage to a creature an opponent
    controls, put that many -1/-1 counters on that creature instead." is the rules static `noncombat_wither`; a spell's damage counts
    as its controller's.
  - Hollow One (`tests/test_hollow_one.py`): "This spell costs {2} less to cast for each card you've cycled or discarded this turn."
    counts `Seat.discards_turn`, kept by `Game._count_discard` for a discard (`Game._discarded`) and a cycle.
  - Luminous Rebuke and nine others (`tests/test_tapped_target_discount.py`, #834): "This spell costs {3} less to cast if it targets a
    tapped creature." (`tapped_target_reduction`) takes the amount off once the targets are chosen (CR 601.2f) and only if one is a
    tapped creature; the spell is offered with the discount while a tapped creature is there to target, and when only the discount
    pays for it, only a tapped creature can be chosen.
  - Free the Fae (`tests/test_free_the_fae.py`): "Mill four cards. Then put an instant, sorcery, or Faerie card from among the milled cards
    into your hand." is a `Mill` with `put` and `put_to` "hand"; only the milled cards count.
  - Accumulate Wisdom (`tests/test_accumulate_wisdom.py`): "Put each of those cards into your hand instead if there are three or more
    Lesson cards in your graveyard." takes every card looked at (`_InsteadTake` with count 0).
  - Nyxborn Hydra, bestowed (`tests/test_aura_per_enchantment.py`): "Enchanted creature gets +1/+1 for each +1/+1 counter on this Aura and
    has reach and trample." counts the counters on the Aura itself.
  - Land Grant (`tests/test_land_grant.py`): "If you have no land cards in hand, you may reveal your hand rather than pay this spell's mana
    cost." is a free alternative cost (`AlternativeCost.no_lands_in_hand`), offered only with no land card among the others in hand.
  - Masked Vandal (`tests/test_masked_vandal.py`): "you may exile a creature card from your graveyard. If you do, exile target artifact or
    enchantment an opponent controls." is `MayExileFromGraveyardThen`; the target is chosen as the trigger goes on the stack.
  - Winding Way (`tests/test_winding_way.py`): "Choose creature or land. Reveal the top four cards ... Put all cards of the chosen type
    revealed this way into your hand and the rest into your graveyard." (`ChooseTypeRevealTop`).
  - "When this artifact enters or is put into a graveyard from the battlefield" (`tests/test_ichor_wellspring.py`, Ichor Wellspring): one
    more of a permanent's own events that a line can name together.
  - From the library to the graveyard (`tests/test_from_library_to_graveyard.py`): "When this card is put into your graveyard from your
    library, you may put it onto the battlefield." (Narcomoeba) and "..., you may exile it. If you do, ..." (Creeping Chill, a sorcery whose
    ability works from the graveyard) are the event `library_to_graveyard`, set off by a mill or a surveil (`Game._from_library_to_graveyard`).
  - Class levels (`tests/test_class_level_trigger.py`): "When this Class becomes level 2, ..." (Stormchaser's Talent) is the event
    `class_level_2` (and `class_level_3`), set off by `Game.class_level_up`.
  - Spellstutter Sprite (`tests/test_spellstutter.py`): "counter target spell with mana value X or less, where X is the number of Faeries you
    control" is the target kind "spell with mana value at most your Faeries": the count when targets are chosen, and again as it resolves.
  - Discard unless (`tests/test_discard_unless.py`): "Then discard two cards unless you discard an artifact card." (Thirst for Knowledge;
    "an instant or sorcery card or a creature card with flying", Steamcore Scholar): the first card discarded decides (`Game.discard_unless`).
  - Another named (`tests/test_another_named.py`): "if you control another creature named CARDNAME" (Faerie Miscreant) is the condition
    `another_named`: another creature you control with this one's name.
  - Thought-Knot Seer (`tests/test_thought_knot_seer.py`): "target opponent reveals their hand. You choose a nonland card from it and exile
    that card." is a `TargetChooseDiscard` with `exile`: the chosen card goes to exile, not the graveyard, and is not a discard.
  - Refurbished Familiar (`tests/test_refurbished_familiar.py`): "each opponent discards a card. For each opponent who can't, you draw a
    card." is a `Discard` with `draw_per_unable`: an opponent with an empty hand gives you a card.
  - Ichorid (`tests/test_ichorid.py`): "you may exile a black creature card other than this card from your graveyard. If you do, return this
    card to the battlefield." is a `MayExileFromGraveyardThen` with `other` around `ReturnThisFromGraveyard`, heard from the graveyard.
  - Combustion Technique (`tests/test_combustion_technique.py`): "deals damage equal to 2 plus the number of Lesson cards in your graveyard"
    is an `Amount` with `plus`.
  - Recruiter of the Guard (`tests/test_recruiter_of_the_guard.py`): "a creature card with toughness 2 or less" is the search kind
    `creature|t<=2`, beside Imperial Recruiter's power (`|p<=2`).
  - Void Mirror (`tests/test_void_mirror.py`): "if no colored mana was spent to cast it, counter that spell." is the condition
    `no_colored_mana_spent`; a mana that could have been colored (a painland's) counts as colored.
  - Restless Cottage (`tests/test_restless_cottage.py`): "create a Food token and exile up to one target card from a graveyard." is two
    effects; the exile may have no target (`ExileFromGraveyard.optional_target`), and the Food is made anyway.
  - Sneaky Snacker (`tests/test_sneaky_snacker.py`): "When you draw your third card in a turn, return this card from your graveyard ..." is
    the event `third_draw`, heard from the graveyard (`Game.draw`).
  - Tablet of Discovery, Ark of Hunger (`tests/test_tablet_of_discovery.py`): "Mill a card. You may play that card this turn." is a `Mill`
    with `play_this_turn`: the milled card may be played from the graveyard this turn (`Seat.graveyard_play`, the zone play `Milled`), once.
  - Dark Confidant (`tests/test_dark_confidant.py`): "reveal the top card of your library and put that card into your hand. You lose life
    equal to its mana value." is a `RevealTopToHand` with `lose_life` (not a draw).
  - Pinnacle Emissary (`tests/test_pinnacle_emissary.py`): a token's quoted combat restriction ("This token can block only creatures with
    flying.") is an ability a token may have.
  - Weapons Manufacturing (`tests/test_weapons_manufacturing.py`): "create a colorless artifact token named Munitions with "..."" is a
    noncreature named token with its quoted ability; the "it" inside the quote is the token's, not the trigger's subject.
  - Hearth Elemental (`tests/test_hearth_elemental.py`): "This spell costs {X} less to cast, where X is the number of cards in your graveyard
    that are instant cards, sorcery cards, and/or have an Adventure."
  - Magmatic Hellkite (`tests/test_magmatic_hellkite.py`): "Its controller searches their library for a basic land card, puts it onto the
    battlefield tapped with a stun counter on it, then shuffles." is a `TargetControllerMayFetchBasicLand` that is not optional, with `stun`.
  - Delirium (`tests/test_delirium.py`): Dragon's Rage Channeler's "this creature gets +2/+2, has flying, and attacks each combat if able" as
    long as there are four or more card types in your graveyard; Violent Urge's "Delirium — If ..., that creature gains double strike until
    end of turn." is a `Pump` with `more_keywords` and `more_if` (the ability word is only a label).
  - Witch's Oven (`tests/test_witchs_oven.py`): "If the sacrificed creature's toughness was 4 or greater, create two Food tokens instead."
    is the condition `sacrificed_toughness_at_least` (the toughness of what the ability's cost sacrificed).
  - White Plume Adventurer (`tests/test_white_plume_adventurer.py`): "untap a creature you control. If you've completed a dungeon, untap all
    creatures you control instead." is an `UntapACreature` with `all_if` (the condition `completed_dungeon`, `Seat.dungeons_completed`).
  - Elven Passage (`tests/test_elven_passage.py`): "You may behold an Elf. If you do, untap that land." is the condition `behold`: an Elf you
    control or an Elf card in your hand.
  - Choose a card name (`tests/test_chosen_name.py`): "As this artifact enters, choose a card name." keeps the name on the permanent
    (`Permanent.chosen_name`, asked with `CHOOSE_NAME_PROMPT` among the cards in view, an opponent's permanent with an activated ability
    first). Pithing Needle's "Activated abilities of sources with the chosen name can't be activated unless they're mana abilities." is the
    rules static `name_lock` (`Game.name_locked`: on the battlefield, cycling and hand abilities, and abilities from the graveyard);
    Disruptor Flute's "Spells with the chosen name cost {3} more to cast." is a cost increase of kind "chosen name".
  - Grafdigger's Cage (`tests/test_grafdiggers_cage.py`): "Creature cards in graveyards and libraries can't enter the battlefield." is the
    rules static `cage_enter` (`Game.caged`): reanimation, persist and undying, unearth, searches and look-at-the-top effects that put a
    creature card onto the battlefield leave it where it is. "Players can't cast spells from graveyards or libraries." is `cage_cast`
    (`Game.casts_from_graveyards_barred`): flashback, escape, disturb, Serra Paragon, graveyard permits, the top of the library, milled
    cards and effects that cast from a graveyard; lands are still played.
  - Mindbreak Trap (`tests/test_mindbreak_trap.py`): "If an opponent cast three or more spells this turn, you may pay {0} rather than pay
    this spell's mana cost." is an `AlternativeCost` with `opponent_spells`; "Exile any number of target spells." is `ExileSpells`
    (`Game.exile_spell`: not a counter, so a spell that can't be countered is exiled too).
  - Damping Sphere, Sunspine Lynx (`tests/test_damping_sphere_sunspine_lynx.py`): "If a land is tapped for two or more mana, it produces {C}
    instead of any other type and amount." is the rules static `damp_lands` (`own` in `payment.py`: Ancient Tomb, a bounceland, Gaea's
    Cradle, the Urza lands and a land an Aura gives "{T}: Add {G}{G}" each make one {C}; a creature that makes several is not a land).
    "Each spell a player casts costs {1} more to cast for each other spell that player has cast this turn." is `spell_count_tax`.
    "Players can't gain life." is `no_life_gain`; the Lynx's "it deals damage to each player equal to the number of nonbasic lands that
    player controls" is `DamageEachPlayerPerNonbasic`. The Urza lands look for the land types Urza's Mine, Power-Plant and Tower, not
    the card names.
  - Kozilek's Command, Murktide Regent (`tests/test_kozileks_command_murktide.py`): the Command's modes "Target player scries X, then draws a
    card." (`TargetScriesThenDraws`), "Exile target creature with mana value X or less." (the target kind `creature|mv<=x`) and "Exile up
    to X target cards from graveyards." (`ExileUpToXFromGraveyards`). Murktide's "enters with a +1/+1 counter on it for each instant and
    sorcery card exiled with it" counts the cards its delve exiled (`StackItem.delved`); "Whenever an instant or sorcery card leaves your
    graveyard" is the event `instant_sorcery_left_graveyard`, once for each such card, heard when cards are delved, exiled to escape or
    as a cost, and when a spell is cast from the graveyard.
  - Teferi, Time Raveler (`tests/test_teferi_time_raveler.py`): "Each opponent can cast spells only any time they could cast a sorcery." is
    the rules static `opp_sorcery_speed` (`_cast_barred`: their own main phase with an empty stack, CR 307.1); "+1: Until your next turn,
    you may cast sorcery spells as though they had flash." is `GrantSorceryFlash` (`Seat.sorcery_flash`, cleared at its controller's untap
    step); the −3 targets "artifact, creature, or enchantment".
  - Kaito, Bane of Nightmares (`tests/test_kaito_bane_of_nightmares.py`): "During your turn, as long as Kaito has one or more loyalty
    counters on him, he's a 3/4 Ninja creature and has hexproof." is `your_turn_creature`: at its controller's untap step, or as it
    enters on their turn, `Game.animate` makes it a 3/4 Ninja creature with hexproof that is still a planeswalker, and the cleanup step
    reverts it; "draw a card for each opponent who lost life this turn" is the amount `opponents_lost_life`.
  - Karn, the Great Creator (`tests/test_karn_the_great_creator.py`): "Activated abilities of artifacts your opponents control can't be
    activated." is the rules static `lock_opp:Artifact` (`_ability_barred`, mana abilities too); the +1 is `AnimateByManaValue`
    (`Game.animate_until_next_turn`: `Permanent.animated_until` keeps it a creature through the cleanup step until its controller's next
    untap step); the −2 is `WishArtifact` (`Game.wish_artifact`): an artifact card from `Seat.sideboard` (outside the game) or a
    face-up one from exile (not a foretold card), or nothing.
  - Tezzeret, Cruel Captain (`tests/test_tezzeret_cruel_captain.py`): "If it's an artifact creature, put a +1/+1 counter on it." folds
    into the `Untap` before it (`counter_if_artifact_creature`); in his emblem, "If it's not a creature, it becomes a 0/0 Robot artifact
    creature." folds into the `PutCounters` before it (`becomes`, `Game.become_creature_for_good`, keeping its own subtypes). An
    emblem's "At the beginning of combat on your turn" triggers, as a permanent's does.
  - The Theorist, Jace Beleren (`tests/test_the_theorist_jace_beleren.py`): "At the beginning of each opponent's draw step" is the event
    `other_draw_step`; "For each opponent, return up to one target artifact or creature that player controls to its owner's hand." is
    `ReturnPerOpponent`, a target (or none) for each opponent in turn order (`per_player = "opponent"`, which leaves out the caster).
  - Standard's Lizards (`tests/test_lizard_payoffs.py`): "Whenever you attack with one or more Lizards" is the event `tribe_attack`
    (the attackers' subtypes as facts, `attacked_with_tribe`); "Activate only if ... and only once each turn." sets `once_per_turn` beside
    the condition; "Whenever one or more opponents are dealt noncombat damage" is the event `opponents_noncombat_damage`, set off once for
    each spell or ability however many opponents it hits (`Game.resolving_heard`); Gev's "Other creatures you control enter with an
    additional +1/+1 counter on them for each opponent who lost life this turn." is `Replacements.enter_counters_per_opponent_loss`;
    Ingris's "that creature deals 1 damage to each opponent." is `SubjectDamagesEachOpponent` (the attacker is the source); a target
    kind may list creature types ("Lizard, Mouse, Otter, or Raccoon you control").
  - Taking a card from a revealed hand (`tests/test_reveal_and_choose.py`): "That player reveals their hand." follows an effect that
    targeted a player (Stinging Vitriol, `TargetChooseDiscard` with no target of its own); "You choose an artifact or creature card from
    it. Exile that card." (`only`); Thought-Stalker Warlock is `DiscardByLifeLoss`. A spell's "Cycling {N}" line is not a step of the
    spell (`spell_effects`).
  - Valiant (`tests/test_valiant.py`): "Whenever this creature becomes the target of a spell or ability you control for the first time
    each turn" is the event `valiant`, set off by a spell cast, an ability activated or a trigger put on the stack (`Game._valiant`).
  - Standard's Dwarves and Equipment (`tests/test_dwarf_equipment.py`): an equip ability (`ActivatedAbility.equip`) costs what its target
    makes it cost: Dwarven Mauler's "Equip abilities you activate that target this creature cost {2} less" (`equip_target_discount`),
    Dragonfire Blade's {1} less for each color of the creature (`discount_target_colors`); only creatures it can be paid for are offered,
    and it is legal when the cheapest one can be. Storied gives an enduring story (`Seat.enduring_story`, checked with the state-based
    actions) and Kili makes the first equip each turn free with one (`Seat.equip_turn`). "hexproof from monocolored" is a keyword the
    targeting reads. Thorin attaches the Equipment it targets to the creature it targets, then a reflexive trigger about that creature
    deals damage equal to its power. "This ability costs {1} less to activate for each Equipment you control" works on the battlefield
    too (The Lonely Mountain); "as long as you control another Dwarf" is the condition `control_another`; "a Dwarf or Equipment card" and
    "another Dwarf or Equipment you control" are kinds; Chainsaw's "+X/+0, where X is the number of rev counters on this Equipment".
  - Standard's Jund Sacrifice deck (`tests/test_jund_sacrifice.py`): Gene Pollinator's "Tap an untapped permanent you control" is a
    cost like Springleaf Drum's; Wolverine "fights up to one other target creature", and damage dealt to him first heals what was
    already dealt (`heals_before_damage`, not while he has lost his abilities). Mutagen tokens are named tokens; "Activated abilities
    of artifact tokens you control cost {1} less to activate" is the rules static `token_ability_discount`. The Misty Mountains Cold's
    "Then if you control four or more Treasures, sacrifice this Saga. If you do, create ..." is `SacrificeSelfThenCreate`. Lively
    Dirge's Spree modes: the Entomb search, and `ReturnUpToTotalManaValue` (the cards are chosen one by one under what is left of the
    total, then return together). "When this enchantment enters and at the beginning of your upkeep, ..." is two triggers; "the number
    of permanents you've sacrificed this turn" counts every sacrifice (`Seat.sacrificed`), and "If X is three or more, that creature
    gains lifelink" rides on the counters (`grant_at_least`). Rottenmouth Viper: its caster picks how many nonland permanents to
    sacrifice among the numbers that pay for the rest (a Treasure spent on mana can't also be sacrificed; it is offered only if one
    does), and `PunishPerCounter` asks each opponent, for each blight counter it had, to lose 4 life, sacrifice or discard
    (`Game.punish`).
  - Cards whose effects the engine already had, read from new wordings (`tests/test_parse_only_batch.py`; picked with Forge's card scripts:
    every effect on them also appears on a card that already played): "At the beginning of each player's draw step" (an event heard by
    every player, `to="everyone"`; Kami of the Crescent Moon, Font of Mythos, Howling Mine with "if this artifact is untapped",
    Nekusar); flickering "up to one target" or "two target ... then return those cards" (Displacer Kitten, Teleportation Circle,
    Displace, Ghostly Flicker: `Flicker.distinct`); "target artifact, enchantment, or land" (Acidic Slime) and "legendary permanent"
    (Minamo, Empress Galina); "Counter target spell, activated ability, or triggered ability." (Disallow, Voidslime); "Destroy all
    artifacts, creatures, and enchantments." (Nevinyrral's Disk, Akroma's Vengeance) and In Garruk's Wake; "... and you untap all lands
    you control" (Sword of Feast and Famine); "deals combat damage to an opponent" for your creatures (Coastal Piracy); "you may draw a
    card. If you do, discard a card." in a trigger (Mask of Memory, Smuggler's Copter and some twenty looters); "Other artifact creatures
    you control" and "All creatures ..." in a static ability (Master of Etherium, Concordant Crossroads, Night of Souls' Betrayal). An
    "Artifact creatures you control get ..." buff now reaches artifact creatures (it was read as a creature type and reached none).
  - The same, batch 2 (`tests/test_parse_only_batch_2.py`): a target "with power (toughness, power or toughness) N or less (greater)"
    is checked against the permanent as it is, counters and pumps included (Valorous Stance, Warping Wail, Abzan Charm); "multicolored
    spell / permanent" (Null Elemental Blast); damage to "target creature you don't control" (Mizzium Mortars) or "creature or
    planeswalker an opponent controls" (Skysovereign); "Destroy all (non-)Dragon creatures." (Crux of Fate). Static abilities for "Other
    Elf creatures" and "Other Merfolk" (every player's: Elvish Champion, Lord of Atlantis), "All Slivers" (Crystalline Sliver),
    "All Sliver creatures get +1/+1." and "... have flying." (every player's, itself included: Muscle Sliver, Winged Sliver and the
    rest, `tests/test_all_slivers_get.py`, #852), "Zombie tokens you control" (Eternal Skylord), "Creatures you control with +1/+1 counters on them" (Badgermole) and "Other nontoken
    creatures you control" (Thraben Watcher). "Each player draws ... and loses ..." / "..., then discards ..." (Stormfist Crusader,
    Burning Inquiry); "At the beginning of each player's upkeep, that player loses 2 life and draws two cards." (an event with "that
    player", and a trigger's "that player X and Y" is two sentences about the same player: Seizan, Ob Nixilis, Unshackled); "... and that
    player mills ten cards" (Sword of Body and Mind). One-word variants: "up to one ... and up to one ..." (Sword of Sinew and Steel),
    "up to two other target", "up to one / another target ... card from your graveyard to the battlefield", "artifact and/or enchantment
    cards", "target card from a graveyard", "Tap all creatures target player controls.", "Return a creature you control to its owner's
    hand." (Whitemane Lion), "four basic land cards" and "up to ten land cards" (Planar Engineering, Reshape the Earth), "fights up to one
    target", "Untap two other target legendary creatures." (Ioreth), "a ... token that's tapped and attacking" (Skyknight Vanguard), "Put a
    -1/-1 counter on each creature." (every player's), "all non-Zombie creatures get ...", "two extra turns" (Time Stretch), "sacrifice
    this enchantment / this land" with "if no creatures are on the battlefield" (Pestilence). "Untap those creatures." after a pump or
    counters on each (Jeskai Ascendancy, Virtue of Loyalty); "That creature gains ..." after an Equipment attached itself (Silver Shroud
    Costume); "put that many +1/+1 counters on it" (Hungering Hydra, Necropolis Regent; "Whenever you discard one or more cards" carries
    how many; a batch of "one or more" tokens carries no count, so Woodland Champion stays unread); a named mode ("• Pray for Protection
    — ...") and a two-word ability word before a cost ("Smear Campaign — {1}, {T}: ...") are only labels.
  - The same, batch 3 (`tests/test_parse_only_batch_3.py`): "Each player may play an additional land on each of their turns." (Rites of
    Flourishing, Ghirapur Orrery); "Artifacts" and "Creatures and nonbasic lands your opponents control enter tapped." (Manglehorn,
    Thalia, Heretic Cathar); an Equipment's or Aura's "As long as equipped (enchanted) creature is legendary (white, blue, ...), it gets
    (has) ..." holds only while the creature is (Champion's Helm, Edge of the Divinity, Clout of the Dominus), and "gets +N/+N and can't
    be blocked" (Aether Tunnel); "Each other Human you control gets ... and has ..." (Coppercoat Vanguard); "Other Merfolk you control"
    is yours only (Svyelun, beside Lord of Atlantis's every player's), and "you control at least two other Merfolk" counts two;
    "Activated abilities of creatures your opponents control can't be activated." (Linvala); "Each player can't cast more than one
    noncreature spell each turn." (Deafening Silence); "... on it / on that creature instead" wordings of the +1/+1 counter doublers
    (Corpsejack Menace, Conclave Mentor); "This creature has first strike during your turn." and "deals 1 damage to them" (the
    player who drew: Razorkin Needlehead); "Creature spells with flying you cast cost {1} less" (Warden of Evos Isle) and "Artifact and
    enchantment spells"; a "permanent card" to search for (Wargate, Tezzeret's emblem); "return target creature card with mana value
    less than or equal to Alesha's power" (Alesha, Carmen); "create that many N/N ... creature tokens" after damage (Hornet Nest, Living
    Hive, Shroofus: a "Whenever a Saproling you control deals combat damage" watcher carries the damage) and after "Sacrifice all
    creatures you control" (Hellion Eruption: how many were sacrificed); "Each creature gets ..." (every player's: Essence Pulse, The
    Meathook Massacre); "create a ... token and a ... token" (Specimen Collector); "Draw a card for each Island you control, then
    discard two cards."; "... and add {B}." (Carnival of Souls); "For each token you control, create ..." (Cadira, Moogles' Valor);
    "as long as it's untapped" (Dragonlord Ojutai); "if that player has no cards in hand" (Ghirapur Orrery, Asylum Visitor); "for as long
    as this creature remains on the battlefield" (Sower of Temptation: whoever controls it); "gain life equal to the power of target
    creature you control" (Wall of Reverence); "Each player searches their library for a basic land card" (Field of Ruin) and "That
    player may search ..." (Volatile Fault); "Sacrifice a creature or land." (Dredge, Thalia and The Gitrog Monster); "Whenever you
    sacrifice a permanent" (Juri, Havoc Jester); "reveal an artifact card from among them and put it into your hand" (Adaptive
    Omnitool); "+1/+1 for each charge counter on Excalibur II".
  - The same, batch 4 (`tests/test_parse_only_batch_4.py`): "Destroy all nonartifact creatures." (Organic Extinction, Their Name
    Is Death) and "Destroy all creatures with no counters on them." (Damning Verdict); "Return all land cards from your graveyard to
    the battlefield tapped." (Splendid Reclamation, Aftermath Analyst, World Shaper); "thirteen" (Army of the Damned, Triskaidekaphile);
    a sentence that opens with "Until end of turn," and gets or gains is read as the same sentence with the duration at the end
    (Triumph of the Hordes, Resplendent Angel), never one that sets up a trigger or a permission ("whenever", "you may");
    "Exile each opponent's graveyard." (Soul-Guide Lantern); "for each colorless creature you control" (Tomb of the Spirit Dragon) and
    "You gain 4 life for each creature you control with power 4 or greater" (Shamanic Revelation; Ferocious is a label on a spell, as
    Delirium is); mana of one color as much as an amount, worked out when the mana is wanted: "Add {G} for each +1/+1 counter on this
    creature" (Gyre Sage), "an amount of {G} equal to Marwyn's power", "{3}, {T}: Add {B} for each basic Swamp you control" (Cabal
    Stronghold), "for each black creature card in your graveyard" (Crypt of Agadeem); a land tapped for a costed mana ability can't
    also tap for its plain one; "Other enchantments you control have shroud." and "Enchanted creatures you control have shroud."
    (Sterling Grove, Greater Auramancy); "All Zombies gain menace until end of turn." (Lord of the Accursed: every player's);
    "target nonartifact, nonblack creature" (Shriekmaw); "When this creature dies, put it on the bottom of its owner's library."
    (Murderous Rider); "if you have 40 or more life, you win the game" (Felidar Sovereign, Test of Endurance) and "if you have exactly
    thirteen cards in your hand"; "as long as you have 25 (30) or more life" (Angel of Vitality, Serra Ascendant); "Activate only if
    you control a legendary creature." (Rivendell); `Tokens`, `Creature tokens` and `Foods you control have "{T}: Add ..."` (Jaheira,
    Springleaf Parade, Night of the Sweets' Revenge); "Whenever one or more artifact creatures you control deal combat damage to a
    player" (Thopter Spy Network).
  - The same, batch 5 (`tests/test_parse_only_batch_5.py`): amounts "your life total" (Storm Herd, Ajani, Caller of the Pride),
    "each creature your opponents control" (Match the Odds), "the greatest mana value among artifacts you control" (One with the
    Machine, Muzzio), "tapped creatures" and "attacking Elves" you control (Throne of the God-Pharaoh, Dwynen), "each other Dinosaur
    (creature) you control" (Earthshaker Dreadmaw, Goldnight Redeemer: not the source) and "each Zombie card in your graveyard";
    "This creature enters with a +1/+1 counter on it for each ..." with any such amount, counted as it enters (Golgari Grave-Troll,
    Diregraf Colossus, Squad Captain, Bloodcrazed Paladin); "Target player mills half their library, rounded down." (Traumatize);
    "Destroy all creatures that entered this turn." (Force of Despair); "Counter target spell with mana value 4 or greater."
    (Disdainful Stroke); "a blue instant card" to search for (Merchant Scroll); "Return all legendary permanent cards from your
    graveyard to the battlefield." (Primevals' Glorious Rebirth); "Whenever a player draws a card" (Spiteful Visions: whoever drew);
    "Whenever a legendary creature you control deals combat damage to a player" (Vraska Joins Up); "deals 1 damage to each opponent and
    each creature (and planeswalker) they control" (Tectonic Hazard, End the Festivities, Goblin Chainwhirler); "You gain N life for
    each creature destroyed this way." after a wipe (Fumigate, Righteous Fury, Ob Nixilis, the Ascended); "Choose a creature type."
    followed by "Draw a card for each permanent you control of that type.", "Destroy all creatures that aren't of the chosen type." or
    "Return all creatures that aren't of the chosen type to their owners' hands." (Distant Melody, Kindred Dominance, Raise the
    Palisade), the type named as the spell resolves.
  - Landfall, batch 1 (`tests/test_landfall_triggers.py`): a sentence "If <condition>, <effect>." whose condition is read and whose
    effect has no target and doesn't point back at what an earlier sentence chose ("it", "that", "those", ...) is an `IfElse` checked
    as it resolves (Omnath, Locus of the Roil's "If you control eight or more lands, draw a card."; Rapier Wit's "put a stun counter
    on it" stays unread). "If this is the first (second, third) time this ability has resolved this turn" counts the resolutions of
    that ability of that permanent this turn (`Permanent.resolved_turn`, `StackItem.resolution`; Tannuk, Memorial Ensign, Inner-Flame
    Igniter, Teething Wurmlet). "Gain control of target creature for as long as you control this creature" lasts while its controller
    controls the source (`Permanent.control_keeper`; Roil Elemental, Dragonlord Silumgar, Mind Flayer, Aladdin), and does nothing if
    the source is already gone (CR 611.2b). Ob Nixilis, the Fallen's "you may have target player lose 3 life. If you do, put three
    +1/+1 counters on Ob Nixilis." and Geode Rager's "goad each creature target player controls." (`GoadEachOfTarget`).
  - Standard's landfall decks (`tests/test_standard_landfall.py`): "Affinity for Forests" counts a land type (Sapling Nursery), and
    "Treefolk and Forests you control gain indestructible until end of turn" reaches every permanent of either type
    (`KindsGainUntilEndOfTurn`). Keen-Eyed Curator's condition counts the card types among the cards still exiled with it
    (`exiled_with_types`). Pit of Offerings exiles up to three target cards from graveyards (`ExileUpToNFromGraveyards`) and taps for
    {C} or a color of the cards still exiled with it. Esper Origins cast from a graveyard comes back on its back face, Summon: Esper
    Maduin, with a finality counter (`TransformIfCastFromGraveyard`, done as the spell leaves the stack); its chapters are "Reveal the
    top card of your library. If it's a permanent card, put it into your hand." (`RevealTopToHand.only`) and "Other creatures you
    control get +2/+2 ..." (`PumpEach.other`).
  - Harmonize and Standard's Dragons (`tests/test_harmonize_and_dragons.py`): "Harmonize {cost}" is a way to cast the card from the
    graveyard, then exile it (`GraveyardCast.harmonize`); its caster may tap one untapped creature they control (summoning sickness
    doesn't matter) to pay {X} less, X being its power, and is offered only creatures that leave the rest payable without them. "Whenever
    you commit a crime" (`commit_crime`) is heard when a spell or ability its player controls targets an opponent, a permanent or spell
    they control, or a card in their graveyard (`Game._targets_chosen`). "Until end of turn, target creature you control becomes a Hero
    with base power and toughness 3/4 and gains flying and vigilance." keeps the creature's types (Secret Identity). Sarkhan, Dragon
    Ascendant beholds a Dragon for a Treasure, and "becomes a Dragon in addition to his other types" until end of turn
    (`BecomesTypeUntilEndOfTurn`, undone in the cleanup step).
  - Standard's Azorius Momo deck (`tests/test_standard_azorius_momo.py`): "you may remove a +1/+1 counter from this creature. If you
    do, put a +1/+1 counter on each other creature you control." (`RemoveCounterFromSourceThen`, which asks; `PutCountersOnEach.other`,
    Guiding Hydra). "Return up to one target non-Faerie, nonland permanent you control ... If a permanent was returned this way, put a
    +1/+1 counter on this creature." (`ReturnToHand.counter_on_source`, Nurturing Pixie). "Put a +1/+1 counter on each creature target
    player controls." (`PutCountersOnEach.target`) and "Target creature gains your choice of double strike or lifelink until end of
    turn." (`GainChosenKeyword`, Practiced Offense). Sage of the Skies: "if you've cast another spell this turn" counts the spell
    itself, and its "copy this spell" copies the spell the cast trigger came from (a copy of a creature spell is a token).
  - Standard's Dimir graveyard decks (`tests/test_standard_dimir_graveyard.py`): Impending N (Overlord of the Balemurk) is an alternative
    cost; the permanent enters with N time counters and its card without the Creature type (the card it is waits in `real_card`), and at
    the beginning of its controller's end step loses a time counter, becoming the creature with the last. "mill four cards, then you may
    return a non-Avatar creature card or a planeswalker card" is one card of either kind. Doomsday Excruciator: "if it was cast" and
    "each player exiles all but the bottom six cards of their library face down" (`EachExilesAllButBottom`). Collect evidence N (Deadly
    Cover-Up): after the mana, its caster may exile cards with total mana value N or more from their graveyard (`StackItem.evidence`); then
    every card with the name of the chosen card from an opponent's graveyard is exiled from its owner's graveyard, hand and library, and
    they draw for each from the hand (`Game.exile_name_everywhere`). Uldaros Theorix: up to one nonland card of each card type is exiled
    from the graveyard (chosen as it resolves), and copies with total mana value 6 or less are cast free (`ExileEachTypeCastCopies`).
  - Standard's Jeskai Artifacts deck, part one (`tests/test_standard_jeskai_craft.py`): "Craft with artifact {cost}" is an activated
    ability at sorcery speed that exiles the card and another artifact you control or an artifact card from your graveyard
    (`ActivatedAbility.craft`), then returns the card on its back face (`CraftReturn`). Braided Net taps a permanent whose activated
    abilities can't be activated until it untaps (`Permanent.locked_while_tapped`); Braided Quipu goes third from the top of its
    owner's library. Clay-Fired Bricks searches for a "basic Plains card"; Spring-Loaded Sawblades hits a "target tapped creature an
    opponent controls"; Bladewheel Chariot taps "two other untapped artifacts" to become a creature. "When this artifact enters or leaves
    the battlefield" is two triggers (Cryogen Relic), which stuns "up to one target tapped creature". Perilous Snare's Max speed ability
    targets a "creature or Vehicle you control".
  - Standard's Jeskai Control deck (`tests/test_standard_jeskai_control.py`): "Whenever you activate a loyalty ability" is the event
    `activate_loyalty` (Ajani Unrelenting), and "deals 4 damage to each creature except for tokens you control" spares only its
    controller's tokens (`DamageEach.spare_own_tokens`). Chandra, Torch of Defiance's +1 exiles the top card; its controller may cast it,
    paying its costs, and if they don't she deals 2 damage to each opponent (`Game.exile_top_cast_or_damage`); "this emblem" is a source
    like "this creature". "Target instant or sorcery card in your graveyard gains flashback until end of turn. The flashback cost is equal
    to its mana cost." (Flashback, Snapcaster Mage) records the card for the turn (`Seat.flashback_granted`, read by
    `Game.graveyard_casts_for`). Ral, Crackling Wit's emblem "Instant and sorcery spells you cast have storm." is the rules static
    `grant_storm`.
  - Pauper Ruby Storm (`tests/test_pauper_ruby_storm.py`, #648): Glimpse the Impossible's cards still exiled at the next end step go to the
    graveyard, an Eldrazi Spawn each (`ExileTop.leftovers_token`, `Game.leftovers_to_graveyard_at_end_step`); "If this spell was cast
    using teamwork, create a Treasure token." (Crossover Collaboration); Splice onto Arcane (`splice_cost`, `_choose_splices`: as an Arcane
    spell is cast, each other card in hand with splice may add its cost and its effects; it stays in hand); "Draw a card. If this spell
    wasn't cast from your hand, draw two cards instead." and "Flashback—{1}{U/R}{U/R}, Discard a card." (`GraveyardCast.discard`, a real
    discard: Twinned Vision); "put a +1/+1 counter on it and it gains haste until end of turn" in a "this turn" trigger, and Learn
    (`Game.learn`: a Lesson from the sideboard, or discard a card to draw a card: First Day of Class); a token with no printed size whose
    quoted "This token's power and toughness are each equal to ..." defines it, counting "instant and sorcery cards in your graveyard plus
    the number of cards with flashback you own in exile" (Seize the Storm).
  - Power equal to the number of creatures you control (`tests/test_power_equal_to_creatures.py`, #848): "CARDNAME's power is equal to
    the number of creatures you control." is a characteristic-defining ability (CR 604.3) like Overbeing of Myth's "power and toughness
    are each equal to ...", read by the same `power_toughness_amount`, which now says whether it sets the toughness too; the toughness
    stays as printed (Suki, Kyoshi Warrior, Ironroot Warlord, Zurgo's Vanguard and five more; and eleven whose power counts artifacts,
    Swamps, lands, cards in hand or in the graveyard: Zendikar Incarnate, Dakmor Sorceress, Sylvan Yeti, ...).
  - Casting without paying the mana cost, batch 1 (`tests/test_cast_free.py`, #655): "then you may cast a spell from your hand with mana
    value less than or equal to that damage without paying its mana cost" (Buster Sword: the damage is the trigger's X; "less than or
    equal to" is a cap, so `_clauses` no longer reads it as an amount); Etali, Primal Conqueror's "each player exiles cards from the top
    of their library until they exile a nonland card. You may cast any number of spells from among the nonland cards exiled this way"
    (`ExileUntilNonlandCast(None, set_aside=False)`) and its back face's "they get that many poison counters" (`PlayerGetsPoison`);
    Isochron Scepter's imprint of "an instant card with mana value 2 or less" and "You may copy the exiled card. If you do, you may cast
    the copy without paying its mana cost." (`CopyImprintedCastFree`); Mizzix's Mastery, one target or, overloaded, every instant and
    sorcery card in your graveyard (`ExileEachThenCastCopies`); Beseech the Mirror's card exiled by the search (`Game.tutor` to
    "exile"), cast free if bargained and its mana value is 4 or less, otherwise put into the hand (`SearchExileCastIfKicked`); Dauthi
    Voidwalker's "instead exile it with a void counter on it" (`Replacements.void_counter`, `Game.void_exiled`) and its sacrifice
    ability, which plays one of those cards for free as the ability resolves (`Game.play_void_card_free`; a land only with a land drop
    left), as Quintorius's does.
  - Casting without paying the mana cost, batch 2 (`tests/test_cast_free.py`, #655): Omniscience's "You may cast spells from your hand
    without paying their mana costs." and One with the Multiverse's "Once during each of your turns, you may cast a spell from your hand
    or the top of your library without paying its mana cost." are rules statics (`free_from_hand`, `free_once`) that add a cost option,
    "Without paying its mana cost" (`Caster._free_ways`, `Seat.free_once_turn`; never from the command zone; the bot takes it);
    Electrodominance's "a spell with mana value X or less from your hand"; Malcolm, Alluring Scoundrel's "Draw a card, then discard a
    card. If there are four or more chorus counters on Malcolm, you may cast the discarded card ..." (`LootCastIfCounters`: not a land,
    and only while the card is in the graveyard); Gix, Yawgmoth Praetor's "Whenever a creature deals combat damage to one of your
    opponents, its controller may pay 1 life. If they do, they draw a card." (the event `combat_damage_to_your_opponent`, heard by the
    damaged player's opponents) and "Discard X cards" as a cost (`ActivatedAbility.discard_x`), whose exiled cards are played free as the
    ability resolves (`Game.exile_top_play_free`, as Gix's ruling has it); Fallen Shinobi's "that player exiles the top two cards of
    their library. Until end of turn, you may play those cards without paying their mana costs." (Ragavan's exile with `count` and
    `Seat.exile_free`).
  - Casting without paying the mana cost, batch 3 (`tests/test_cast_free.py`, #655): Dracogenesis's "You may cast Dragon spells without
    paying their mana costs." (the rules static `free_type:Dragon`: the free cost option for its controller's spells of that subtype, from
    anywhere they may be cast); Descendants' Path's upkeep reveal (`Game.reveal_top_cast_kindred_free`: a creature card sharing a creature
    type with one of your creatures may be cast free, else it goes to the bottom); Improvisation Capstone's "Exile cards ... until you exile
    cards with total mana value 4 or greater" with any number cast free, and Paradigm (`Seat.paradigms`: the spell is exiled as it
    resolves; the first of its name is offered as a free copy at the beginning of each of its owner's first main phases while it stays
    exiled); Arcane Bombardment (a random instant or sorcery from the graveyard joins the cards exiled with it, and copies of all of those
    may be cast free: `Game.cast_copies_free`); Aminatou's Augury (`Game.exile_top_cast_one_of_each_type`: a land put onto the
    battlefield, then one spell of each nonland card type, cast as it resolves; a spell of several types uses the first not used yet);
    Mind's Dilation's "that player exiles the top card of their library. If it's a nonland card, you may cast it" (the "it" is the exiled
    card, not the spell that set it off).
  - Casting without paying the mana cost, batch 4 (`tests/test_cast_free.py`, #655): Jodah, the Unifier's "Legendary creatures you
    control get +X/+X, where X is the number of legendary creatures you control." (a static buff whose "Legendary" is the supertype) and
    its legendary cascade, "Whenever you cast a legendary spell from your hand, exile cards ... until you exile a legendary nonland card
    with lesser mana value" (`Game.cascade` with a `kind`; the cast trigger carries the spell, so its mana value is the bound); Gríma,
    Saruman's Footman's cascade through the damaged player's library to an instant or sorcery card (`Game.cascade(owner=...)`); Geode
    Golem's "cast your commander from the command zone without paying its mana cost" (`Game.cast_commander_free`: the tax is still paid,
    CR 903.8); Cemetery Tampering's "you may mill three cards. Then if there are twenty or more cards in your graveyard, you may play the
    exiled card" (the mill is optional on its own, the card is its Hideaway's); Planetarium of Wan Shi Tong's free cast of the top card
    after a scry or surveil, once each turn (counted on the permanent when a card is cast); and Ignite the Future's "If this spell was cast
    from a graveyard, you may play cards this way without paying their mana costs." (a marker folded into the ExileTop before it, which
    then marks the cards in `Seat.exile_free`).
  - Casting without paying the mana cost, batch 5 (`tests/test_cast_free.py`, #655): Mind's Desire (shuffle, then the top card may be
    played free this turn: `Seat.exile_free`); Breaching Dragonstorm's "exile cards ... until you exile a nonland card. You may cast it
    without paying its mana cost if that spell's mana value is 8 or less. If you don't, put that card into your hand." and its "When a
    Dragon you control enters, return this enchantment to its owner's hand." (an enters watch may begin "When" as well as "Whenever");
    Mnemonic Deluge (three copies of an instant or sorcery card from any graveyard); Fight Rigging's "Then if you control a creature with
    power 7 or greater, you may play the exiled card" (its Hideaway's); Aetherworks Marvel's "Whenever a permanent you control is put into
    a graveyard" (a permanent only goes there from the battlefield, so the watch no longer needs those words) and its look at the top six,
    one spell cast free, the rest on the bottom; Invoke Calamity (up to two instants and/or sorceries with total mana value 6 or less from
    the hand and the graveyard, exiled afterwards: `_cast(exile_after=True)`).
  - Casting without paying the mana cost, batch 6 (`tests/test_cast_free.py`, #655): Kefka, Dancing Mad's "During your turn, Kefka has
    indestructible." ("During your turn, ..." is a static condition like "as long as it's your turn") and its end-step cast from cards
    exiled at random from each opponent's graveyard, each owner losing life equal to the mana value of their spell cast; Chaos Wand (a
    cascade through the target opponent's library to an instant or sorcery card); Memory Plunder's "target instant or sorcery card from
    an opponent's graveyard" (the graveyard target kind "opponents"); Possibility Storm (a spell cast from a hand, by any player, is
    exiled and replaced by the first card from the top of its caster's library that shares a card type with it, cast free; everything
    exiled goes to the bottom; the watch reads "from their hand"); Clive's Hideaway's "if you control four or more legendary
    creatures". The "During your turn" condition also makes some 30 other cards playable ("During your turn, this creature has first
    strike." and the like); with it, two readings of the creatures a static ability affects were put right: "Equipped creatures you
    control" are those with an Equipment attached, not a creature type (Zamriel, Kemba, Dalakos), and a plural in "-ies" is the type in
    "-y" when the list of creature types says so ("Allies" are Allies, "Armies" Armies; "Zombies" stay Zombies).
  - Casting without paying the mana cost from a graveyard, a hand or a library (`tests/test_cast_free_from_zones.py`, #655): Torrential
    Gearhulk's and Goblin Dark-Dwellers' "you may cast target instant (or sorcery) card (with mana value 3 or less) from your graveyard
    without paying its mana cost. If that spell would be put into your graveyard, exile it instead." (`CastTargetFromGraveyardFree` with
    `exile_after`); Sword of Once and Future's "Then you may cast an instant or sorcery spell with mana value 2 or less from your graveyard
    without paying its mana cost" (a free `MayCastFromGraveyard`, chosen as it resolves); Silent-Blade Oni's "look at that player's hand.
    You may cast a spell from among those cards without paying its mana cost." (`Game.cast_from_hand_free`; the card goes back to its
    owner); Villainous Wealth (the target opponent exiles the top X cards, and only the spells with mana value X or less among them may be
    cast: `Game.exile_top_play_free(spells_most=...)`).
  - Casting without paying the mana cost, batch 8 (`tests/test_cast_free_8.py`, #655): Submerge and the Legates' "If an opponent controls
    a Forest and you control an Island, you may cast this spell without paying its mana cost." (an `AlternativeCost` with `requires` for
    your land and `opponent_requires` for theirs); "Put target creature (artifact, creature, or enchantment, land, ...) on top of its
    owner's library." (Submerge, Griptide, Banishment Decree, Azorius Charm's mode); Sunbird's Invocation (the top X cards, X the mana
    value of the spell cast from your hand, one spell with mana value X or less cast free, the rest to the bottom) and Cosmic Cube (the top
    six, the free spell's mana value at most the greatest power among your attacking creatures): `LookTopCastOneFree` takes an amount
    and a cap; Rashmi, Eternities Crafter (the top card cast free if it's a spell with lesser mana value than the first spell you cast
    that turn, else put into your hand: `Game.reveal_top_cast_if_lesser`).
  - Casting without paying the mana cost, batch 9 (`tests/test_cast_free_9.py`, #219): Tibalt's Trickery (after the counter, the
    spell's controller mills 1, 2 or 3 at random, exiles until a nonland card with another name, may cast it free, and puts the other
    exiled cards on the bottom: `Game.tibalts_trickery`); Sunforger's "Unattach this Equipment" cost (`ActivatedAbility.unattach_source`:
    only while attached, CR 602.2) and "Search your library for a red or white instant card with mana value 4 or less and cast that card
    without paying its mana cost. Then shuffle." (`Game.search_cast_free`: a card that can't be cast is not offered and stays in the
    library); The Key to the Vault (look at as many cards as the combat damage, exile a nonland one, the rest to the bottom, then cast it
    free or leave it exiled: `Game.look_top_exile_cast_free`).
  - Villainous choice (CR 701.56; `tests/test_cast_free.py`, #655): "Each opponent (Target opponent) faces a villainous choice — A, or B."
    is a `VillainousChoice`: each player facing it chooses one option for themselves (`Game.villainous_choice`), and "They ..." / "that
    player" in an option is that player. The two options are split at the ", or " where both read as effects. Ensnared by the Mara is
    the first card read this way ("exile cards ... until they exile a nonland card, then you may cast that card", or "exiles the top four
    cards ... and deals damage equal to the total mana value"); the bot facing a choice takes the first option.
  - Guff Rewrites History (`tests/test_cast_free.py`, #655): "For each player, choose target nonenchantment, nonland permanent that
    player controls. ..." takes one target for each player who controls one, and a per-player target can be left out only when the
    effect says "up to one" (`optional_target`); the owners shuffle them into their libraries, and each player who controlled one exiles
    until a nonland card, puts the rest on the bottom and may cast it free (`Game.guff_rewrites_history`).
  - Jin-Gitaxias // The Great Synthesis (`tests/test_cast_free.py`, #655): "Exile Jin-Gitaxias, then return it to the battlefield
    transformed under its owner's control." and the Saga's "Exile this Saga, then return it to the battlefield (front face up)."
    (`FlickerSelf`, through `Game.flicker`); "You have no maximum hand size for as long as you control this Saga." (`Permanent.no_max_hand`,
    kept on the permanent the chapter resolved for); "You may cast any number of spells from your hand without paying their mana costs."
    (cast as the chapter resolves: `Game.cast_any_from_hand_free`).
  - Court of Locthwain (`tests/test_cast_free.py`, #655): "exile the top card of target opponent's library. You may play that card for
    as long as it remains exiled, and mana of any type can be spent to cast it." (`Seat.exile_any_mana`: such a card is cast with each
    colored, colorless, hybrid or Phyrexian symbol paid as generic mana, `casting.any_type_cost`), and "If you're the monarch, until end
    of turn, you may cast a spell from among cards exiled with this enchantment without paying its mana cost." (cast as the ability
    resolves, like Quintorius's card).
  - Token copies, batch 1 (`tests/test_copy_tokens.py`, #656): "create a token that's a copy of target token you control" (Esika's
    Chariot, Caretaker's Talent); Mechanized Production's "Then if you control eight or more artifacts with the same name as one another,
    you win the game." (a condition, `same_name_artifacts`); Ocelot Pride's "for each token you control that entered this turn, create a
    token that's a copy of it" (`CopyEachToken.entered_this_turn`; "for each token you control" now copies only yours, not every
    player's); Kambal's "Whenever one or more tokens your opponents control enter, for each of them, create a tapped token that's a copy
    of it." (`CopyEachEnteredToken`: the tokens created with the one that set it off, `Permanent.entered_with`); and Ondu Spiritdancer's
    "you may ... Do this only once each turn." (`TriggeredAbility.once_if_done`: it triggers each time, and once it has been done that
    turn it is declined without asking).
  - Token copies, batch 2 (`tests/test_copy_tokens.py`, #656): a copy that "has haste and "At the beginning of the end step, sacrifice
    this token."" (Electroduplicate) or "... exile this token." (Heat Shimmer): the quoted ability after "has haste and", and "sacrifice
    this token." / "exile this token." (`ExileSelf`); Devastating Onslaught's "Those tokens gain haste until end of turn."; For the Common
    Good's "Then tokens you control gain indestructible until your next turn." (every token, not only creatures:
    `KindsGainUntilEndOfTurn.until_next_turn`); Clone Legion's "For each creature target player controls, create a token that's a copy
    of that creature." (`CopyEachOfTargetPlayer`); and Oltec Matterweaver's "target artifact token you control".
  - Token copies, batch 3 (`tests/test_copy_tokens.py`, #656): City of Death's "target non-Saga token you control"; Cleaver Skaab's
    "Create two tokens that are copies of the sacrificed creature." (`StackItem.sacrificed_cards`, `CopySacrificed`); Fractured Identity's
    "Exile target nonland permanent. Each player other than its controller creates a token that's a copy of it." (`ExileOthersCopy`);
    Bramble Sovereign's "that creature's controller creates a token that's a copy of that creature" (`CopySubjectForItsController`); and
    Octomancer's "target creature token that entered the battlefield this turn" (a filter state, "entered this turn").
  - Copies with changes, batch 1 (`tests/test_copy_changes.py`, #657): Saw in Half (`Game.saw_in_half`: two copies at half power and
    toughness, rounded up, for the dead creature's controller); "becomes a copy of" with an except clause (`Game.become_copy`): until end of
    turn for Sarkhan, Soul Aflame (of the Dragon that entered), for good for Thespian's Stage, Sunfrill Imitator and Irma, Part-Time Mutant
    (of a target; what leaves the battlefield is still its own card), where "except it has this ability" keeps the ability's own text
    (`CopyChanges.keeps_ability`) and "its name is CARDNAME" its own name; and Sakashima the Impostor's "{2}{U}{U}: Return CARDNAME to its
    owner's hand at the beginning of the next end step." (`ReturnSelfAtNextEndStep`).
  - Copies with changes, batch 2 (`tests/test_copy_changes.py`, #657): Vanishing N (CR 702.63a: it enters with N time counters, one is
    removed at your upkeep if there is one, and it is sacrificed when the last goes; Dreamtide Whale, Deep Forest Hermit); clones whose
    except clause is "it has vanishing 3 if that creature doesn't have vanishing" (Flesh Duplicate), "it's a Vehicle artifact with crew 3
    and it loses all other card types" (Imposter Mech), "it has CARDNAME's other abilities" (Sakashima of a Thousand Faces, whose "legend
    rule" line turns the legend rule off for its controller) and a quoted "you may exile this enchantment. If you do, return it to
    the battlefield under its owner's control." (Estrid's Invocation). Exiling a clone (a flicker, "exiled with") now moves and remembers
    its own card, not the card it copied, so a flickered clone comes back.
  - Token copies, batch 4 (`tests/test_copy_tokens.py`, #656): Flamerush Rider's "create a token that's a copy of another target attacking
    creature and that's tapped and attacking. Exile the token at end of combat." (`Game.copy_attacking_creature`); Hashaton's "Whenever you
    discard a creature card" (event `discard_creature`) and "create a tapped token that's a copy of that card, except it's a 4/4 black
    Zombie." (`CopyDiscardedCard`: the card discarded); and Calix's "Whenever Calix or an enchanted creature you control deals combat
    damage to a player" (event `self_or_enchanted_combat_damage`) with "a copy of a nonlegendary enchantment you control".
  - Mimic Vat (`tests/test_copy_tokens.py`, #656): "Whenever a nontoken creature dies, you may exile that card. If you do, return each
    other card exiled with this artifact to its owner's graveyard." (`Game.imprint_dead`: only a card still in its owner's graveyard is
    exiled) and "Create a token that's a copy of a card exiled with this artifact." (`CopyExiledWith`, with the usual riders).
  - Flip a coin until you lose a flip (`tests/test_flip_until_lose.py`, CR 705, #656): `Game.flip_until_lose` keeps the flips won for
    "for each flip you won" (`Amount("flips_won")`; "For each flip you won, create a token that's a copy of that creature." reads as
    "... for each flip you won"), and every flip won is a "Whenever a player wins a coin flip" (event `coin_flip_won`) for each player's
    permanents: Mirror March, Okaun, Eye of Chaos, Zndrsplt, Eye of Wisdom, Crazed Firecat.
  - Rolling a d20 (`tests/test_die_rolls.py`, CR 706): "roll a d20." (`Game.roll_die`) keeps the result for "equal to the result" and
    "where X is the result" (`Amount("die_result")`): Ancient Copper Dragon's Treasures, Ancient Gold Dragon's Faerie Dragons, Ancient
    Silver Dragon's draw and its "You have no maximum hand size for the rest of the game." (`Seat.no_max_hand`).
  - A d20's table (`tests/test_die_rolls.py`, CR 706.2): the rows under "Roll a d20." ("1\u20149 | Create a Treasure token.") are joined to
    its line (`common._TABLE_ROW`) and read as one `RollTable`: the row the result falls in happens. A row that targets or acts on the
    source is not read yet (Component Pouch). Hoarding Ogre, Chaos Channeler, Lightfoot Rogue and others; and Delina, Wild Mage
    (`Game.delina_roll`): each roll makes a copy of the target, not legendary, tapped and attacking whom Delina attacks and exiled at end of
    combat, and on 15 or more its controller may roll again.
  - Blitz (`tests/test_blitz.py`, CR 702.152): "Blitz {2}{R}" is an alternative cost; cast for it, the creature has haste and "When
    this creature dies, draw a card." (`Permanent.blitzed`) and is sacrificed as the next end step begins (Mayhem Patrol, Night Clubber,
    Riveteers Requisitioner, Workshop Warchief). Jaxis, the Troublemaker's copy "gains haste and "When this token dies, draw a card."" the
    same way (`CopyToken.blitz`).
  - Pauper Spy combo (`tests/test_pauper_spy_combo.py`, #647): "target player reveals cards from the top of their library until they reveal
    a land card, then puts those cards into their graveyard" (`Game.mill_until_land`, Balustrade Spy); Mesmeric Fiend's hand card exiled
    until it leaves, then returned to its owner's hand (`Permanent.held_from_hand`; the two-trigger wording like Oblivion Ring's);
    "{T}: Add {G} for each creature you control with defender" (Overgrown Battlement); "Put a -0/-1 counter on this creature: Add {G}.
    Activate only once each turn." (`OnceCounterMana.put`, Wall of Roots: no {T}, so summoning sickness does not matter). Every counter
    named like "+N/+N" or "-0/-1" changes power and toughness now, not only +1/+1 and -1/-1 (CR 122.1a). "deals 1 damage ... for each
    creature card in your graveyard" (Lotleth Giant).
  - Pauper Tron (`tests/test_pauper_tron.py`, #646): "Each player who controls a permanent named Bonder's Ornament draws a card."
    (`EachWithNamedDraws`); "Search your library for an instant card or a card with flash" (the kind "instant or flash", Mystical
    Teachings); "Counter target spell if its mana value is 2 or less. If this spell was kicked, ... 4 or less instead." (`Counter.if_mv_at_most`,
    `kicked_mv_at_most`, Prohibit); "You shuffle up to four cards from your graveyard into your library." (`Game.shuffle_from_graveyard`,
    Stream of Thought); "Each attacking creature doesn't untap during its controller's next untap step." (Tangle); "Prevent all damage that
    would be dealt by creatures this turn." (`Game.creature_fog_turn`, Ethereal Haze).
  - Damage prevention, first slice (`tests/test_damage_prevention.py`, #235; CR 615): "Prevent all damage that would be dealt to you this
    turn." (Riot Control), "... combat damage ... to players this turn." (Commencement of Festivities), "... this turn to creatures you
    control." (Divine Light, Sivvi's Ruse), "... this turn by creatures your opponents control." (Obscuring Haze, Thwart the Enemy), "...
    combat damage that would be dealt by target attacking creature this turn." (Restrain, Kor Haven) and Maze of Ith's "... to and dealt
    by that creature this turn" are rules for the turn (`Game.prevent_this_turn`, `Game.prevention_rules`, checked in
    `Game._prevention_capacity`). Statics: Fog Bank's "... to and dealt by this creature.", an Aura's "... dealt by enchanted creature."
    (Muzzle, Defang) and "... combat damage that would be dealt to and dealt by enchanted creature." (Ghostly Possession), Dolmen Gate's
    "... to attacking creatures you control.", "Prevent all noncombat damage that would be dealt to you and other permanents you control."
    (The Wanderer), "... to you and creatures you control." (Blessed Sanctuary), "... to other creatures you control." (Tajic), and
    "Combat damage can't be prevented." (Frenzied Baloth). "Target player shuffles their graveyard into their library." (Blessed Respite).
  - Damage prevention, second slice (`tests/test_damage_prevention_2.py`, #235): the Circles and Runes of Protection's "The next time a
    red (artifact) source of your choice would deal damage to you this turn, prevent that damage." and Story Circle's "... a source of
    your choice of the chosen color ..." (`Game.shield_from_source`: a permanent or a spell on the stack of that quality is chosen as it
    resolves, and its next damage to you this turn is prevented once, CR 615.7); statics that prevent part of the damage
    (`Game._partial_prevention`, ordered with doubling by the affected player): Gisela's "prevent half that damage, rounded up" to you and
    your permanents, Guardian Seraph's "prevent 1 of that damage" from an opponent's source, and Temple Altisaur's "prevent all but 1 of
    that damage" to another Dinosaur you control. None of them applies to damage that can't be prevented (`Game._unpreventable`).
  - Most-played cards, batch 1 (`tests/test_most_played_batch.py`, #200): Plaza of Heroes' "one mana of any color among legendary
    permanents you control" (Mox Amber's rule, for any legendary permanent; `ManaPayer._legendary_colors`); Sanctum Weaver's "{T}: Add X
    mana of any one color, where X is the number of enchantments you control." (`one_color_mana_amount`; as with a power's worth, the
    payment lets each of the X be its own color); Inspiring Call (a card for each creature you control with a +1/+1 counter, and those
    creatures gain indestructible: `PumpEach.with_counter`); "loses <keyword>" as a pseudo-keyword (`characteristics.LOSES`, checked first in
    `Game.has_keyword`): Colossus Hammer's "gets +10/+10 and loses flying" and Shadowspear's "Permanents your opponents control lose hexproof
    and indestructible until end of turn." (`PumpEach.permanents`: not only creatures); Fountainport's "Sacrifice a token" cost; Cruel
    Celebrant's "this creature or another creature or planeswalker you control dies" (a planeswalker put into a graveyard is heard as
    dying, CR 700.4); Tragic Slip's "Morbid — That creature gets -13/-13 until end of turn instead if a creature died this turn."
    (`Pump.instead`); and Warstorm Surge and Be'lakor's "Whenever a creature (another Demon) you control enters, it deals damage equal to
    its power to any target.": the creature that entered deals it, so its deathtouch and lifelink count (`Amount("subject_power")`).
  - Ability-word conditions, batch 1 (`tests/test_ability_word_conditions.py`): Dispatch's "Metalcraft — If you control three or more
    artifacts, exile that creature." (`ExileThatIf`: the creature the first sentence tapped, exiled
    only if the condition holds as it resolves); Puresteel Paladin's "Equipment you control have equip {0} as long as ..." (`free_equip_while`: while
    it holds, any equip ability may be paid with {0}, CR 702.6); Demonic Counsel and Traverse the Ulvenwald's "Delirium — If ..., instead
    search your library for ..." (the second search replaces the first: an `IfElse`; "a creature or land card" is a search kind);
    Stitch Together's "Threshold — Return that card from your graveyard to the battlefield instead if ..." (`ReturnFromGraveyard.battlefield_if`);
    "this creature gets +1/+1 and can't block" while a condition holds (Putrid Imp, Frightcrawler, Childhood Horror, Dirty Wererat);
    "equipped (enchanted) creature gets +2/+2 until end of turn" in a trigger (`PumpHost`: Adventuring Gear, Skyclave Pick-Axe, Leering
    Emblem, Mantle of Leadership); and "This spell costs {2} less to cast as long as ..." read like "... if ..." (Drag to the Roots).
  - Counters on permanents, batch 1 (`tests/test_counters_batch.py`, #219): "put a +1/+1 counter on each attacking creature you control"
    (Drana, Liberator of Malakir) and "... a -1/-1 counter on each creature your opponents control" (Archfiend of Ifnir:
    `PutCountersOnEach.attacking`, `.opponents`); "Creatures you control with +1/+1 counters on them can't be blocked." (Herald of Secret
    Streams; any group a static reads may now be made unblockable); Wave Goodbye's "each creature without a +1/+1 counter on it"
    (`MassFilter.counter`: only that kind of counter counts); Mondrak's "Sacrifice two other artifacts and/or creatures" cost; Elspeth, Storm
    Slayer's "Those creatures gain flying until your next turn." (`PutCountersOnEach.grant_until_next_turn`); Persist's "Return target
    nonlegendary creature card ... with a -1/-1 counter on it."; Scavenging Ooze's "If it was a creature card, put a +1/+1 counter on this
    creature and you gain 1 life." (the follow-up of an exile from a graveyard may be several effects, and one about "this creature" is
    given the ability's source); and Slip Out the Back's "It phases out." (`PhaseOutThat`, the creature just targeted).
  - Counters on permanents, batch 2 (`tests/test_counters_batch_2.py`, #219): addendum, "If you cast this spell during your main phase"
    (a condition, `your_main_phase`: a spell that resolves in your main phase was cast in it, since a step ends only with the stack empty,
    CR 117.4), with Unbreakable Formation's "put a +1/+1 counter on each of those creatures and they gain vigilance until end of turn" and
    Sphinx's Insight's and Arrester's Admonition's plain ones; Tribute to the World Tree (`DrawOrCountersByPower`: the creature that entered);
    "Permanents you control with counters on them have ward {1}." (Innkeeper's Talent's level 2); Tarrian's Soulcleaver ("another artifact
    or creature is put into a graveyard", and `PutCounterOnHost` now reads "equipped creature" too); Undying Malice and Feign
    Death (`GrantReturnWhenDies`: it comes back tapped with a +1/+1 counter); and Luminous Broodmoth (a watch "without flying", and the
    creature returned with a flying counter; a creature that died has flying if it had a flying counter, so it comes back only once).
  - Library search and look (`tests/test_library_batch.py`, #219): "sacrifice it. When you do, ..." (Riveteers Overlook and its cycle,
    `SacrificeSelfWhenYouDo`: a reflexive trigger, CR 603.12, only if it was sacrificed); "a Forest card and a Plains card" (Krosan Verge,
    `SearchForLands.each_type`: one of each, and the second still found without the first); a search into the graveyard for any kind of
    card (Goblin Engineer, and "a nonlegendary card": Unmarked Grave); Coiling Oracle's "Otherwise, put that card into your hand." (put
    there, not drawn); "You may put a land card from among them into your hand." (Satyr Wayfinder); the cost "Discard a creature card"
    (or a land or artifact card: Survival of the Fittest, Fauna Shaman, Trade Routes, `ActivatedAbility.discard_kind`); "a historic card"
    (Monumental Henge); and Elixir of Immortality's "Shuffle this artifact and your graveyard into their owner's library."
  - Land searches, batch 2 (`tests/test_land_searches_2.py`, #219): "Whenever a modified creature you control deals combat damage to a
    player" (Kodama of the West Tree, Araña, SP//dr: the event `modified_combat_damage`; modified is CR 700.9: a counter, or an Equipment
    or Aura its controller controls attached); Scapeshift (`SacrificeLandsSearch`: the player says how many lands to sacrifice, and finds
    as many land cards as were sacrificed); and Entish Restoration ("If you control a creature with power 4 or greater, instead search
    ..." now replaces a land search too).
  - Searches keyed to a sacrificed creature (`tests/test_sacrifice_searches.py`, #219): Eldritch Evolution's "a creature card with mana
    value X or less, where X is 2 plus the sacrificed creature's mana value" (the kind `mv<=sacrificed+2`, read like Birthing Pod's "equal
    to 1 plus"), and Neoform's "put that card onto the battlefield with an additional +1/+1 counter on it" (`SearchLibrary.counters`).
  - Two piles (`tests/test_piles.py`, #219): Fact or Fiction, Sphinx of Uthuun and Unesh ("An opponent separates those cards into two
    piles. Put one pile into your hand and the other into your graveyard.") and Steam Augury (you separate, an opponent chooses the pile
    for your hand), with `RevealSplit` and `Game.reveal_split`. The opponent is the next one in turn order, as for Abstract Performance;
    one card at a time is put into a pile (one may be empty, CR 700.3). The bot separates by mana value, evenly, and takes the bigger pile.
  - Landfall (`tests/test_landfall_batch.py`, #219): Scythecat Cub (`CounterOrDoubleOnSecond`: a +1/+1 counter, or the second time
    the ability resolves in a turn, double the counters instead), Omnath, Locus of Creation (4 life the first time, {R}{G}{W}{U} the
    second, 4 damage to each opponent and each planeswalker they control the third: `DamageEach.walkers`), and Emeria Shepherd ("If that
    land is a Plains, you may return that nonland permanent card to the battlefield instead.": the condition `subject_land_type`, read
    on the land that entered; the card always goes to the battlefield then, the "may" is not asked).
  - Landfall by land type (`tests/test_landfall_land_type.py`): `subject_land_type` is checked as the ability resolves, on the land
    that entered, so any effect's condition may name it. Oran-Rief Hydra ("If that land is a Forest, put two +1/+1 counters on this
    creature instead.": `PutCountersOnSource.instead`), Akoum Hellkite ("..., this creature deals 2 damage instead.": `Damage.instead`),
    Guul Draz Overseer ("..., those creatures get +2/+0 until end of turn instead.": an `IfElse` of the two `PumpEach`) and Koth, the
    Geomancer ("If that land is a Mountain, add {R}."). "That land" in the condition is not what the ability acts on.
  - Ascend on an instant or sorcery (`tests/test_ascend_spells.py`, CR 702.131b): its controller gets the city's blessing as it resolves
    if they control ten or more permanents (Pride of Conquerors, Secrets of the Golden City); the Ascend line is not a step of the spell.
    Fiery Impulse's "Spell mastery — ... deals 3 damage instead." is read by Akoum Hellkite's sentence.
  - Landfall on an instant (`tests/test_spell_landfall.py`): "Landfall — If you had a land enter the battlefield under your control
    this turn, ... instead." is the condition `land_entered`: Groundswell and Tomb Hex (a `Pump.instead`), Mysteries of the Deep (a
    `Draw.more`) and Rest for the Weary ("that player gains 8 life instead.": `TargetGainLife.instead`). Another player's land does not count.
  - Exile or reveal until a nonland card, then cast it free (`tests/test_exile_until_cast_free.py`): "Exile cards from the top of your
    library until you exile a nonland card. You may cast that card without paying its mana cost." (`ExileUntilNonlandCastFree`: not a
    cascade, the exiled cards stay exiled, that one too if it isn't cast; Nico Minoru, Runaway, Wanda's Vision, Q, Your Illustrious Host)
    and Treasure Keeper's "reveal ... until you reveal a nonland card with mana value 3 or less ... Put all revealed cards not cast this
    way on the bottom" (a `Cascade` below 4, `reveal`: cast from the library, not from exile).
  - Exile a card from a graveyard, copy it, cast the copy free (`tests/test_exile_copy_cast_free.py`): Renegade Bull's `ExileThenCastCopy`
    with the card's kind ("instant or sorcery", "nonland", "noncreature, nonland"), its mana value ("3 or less", "less than [or equal to]
    this creature's power": `mv<power` is fixed as the target is chosen) and whose graveyard ("your", "a", "an opponent's"): Shiko,
    Paragon of the Way, Flawless Forgery, Narset, Enlightened Exile and Arcane Proxy.
  - Level up and levelers (`tests/test_level_up.py`, CR 702.87, 711): "Level up {cost}" is "{cost}: Put a level counter on this creature.
    Activate only as a sorcery." A leveler on the battlefield reads as the band its level counters are in (`leveler_view`, the whole card
    in `real_card`, as a Class's): that band's power/toughness and abilities beside its own, and none of a band below its first. It is
    read again whenever level counters are put on it, moved onto it or removed, and when it is turned face up. 21 cards, among them Hexdrinker, Student of Warfare,
    Coralhelm Commander and Kazandu Tuskcaller.
  - Adapt (`tests/test_adapt.py`, CR 701.46a): "Adapt N." puts N +1/+1 counters on its source if it has none as the ability resolves
    (`Adapt`): Trollbred Guardian, Skatewing Spy, Aeromunculus and four more. An activated ability that "costs {1} less to activate for each
    other artifact you control" (Etherium Pteramander) does not count its own source.
  - "Whenever one or more +1/+1 counters are put on this creature, ..." (`tests/test_counters_put_trigger.py`, CR 122.6): the event
    `plus_counters_put`, fired once per placement (x: how many) when +1/+1 counters are put on it, moved onto it, or as it enters with
    them. Knighted Myr, Herd Baloth, Scurry Oak, Dusk Legion Duelist, Generous Pup and five more.
  - Monstrosity (`tests/test_monstrosity.py`, CR 701.37): "Monstrosity N." (or X, the ability's X) puts N +1/+1 counters on its source
    and makes it monstrous (`Permanent.monstrous`) if it isn't yet; "When this creature becomes monstrous, ..." is the event
    `becomes_monstrous`, with N as its X; "this creature is monstrous" is the condition `source_monstrous`, for "As long as ..."
    statics and intervening ifs. 19 cards, among them Fleecemane Lion, Hydra Broodmaster, Polis Crusher and Splitting Slime.
  - Melee (`tests/test_melee.py`, CR 702.121): "Whenever this creature attacks, it gets +1/+1 until end of turn for each opponent you
    attacked with a creature this combat." (`MeleePump`: each opponent once, as the attackers were declared (`Combat.attacked`); an attack on a planeswalker isn't one on its
    controller).
    Melee granted by a static (Adriana, Captain of the Guard) triggers too, once for each instance, as an attacker is declared.
  - "Whenever one or more +1/+1 counters are put on (another|a) <creature or permanent> you control, ..." (`tests/test_counters_put_on_yours.py`):
    the watch `plus_counters_put_on`, observed where `plus_counters_put` fires, x being how many: Enduring Scalelord, Shalai and Hallar
    ("deals that much damage to target opponent"), Wildwood Scourge ("another non-Hydra creature"). Spider-Man, New Champion's
    "deals that much damage to any target" is read by the same sentence.
  - "If one or more +1/+1 counters would be put on <whom>, that many plus one +1/+1 counters are put on it instead." for whom the exact
    Hardened Scales sentences don't name (`tests/test_plus_one_counters.py`, `Replacements.plus_one_kinds`): a kind of permanent you
    control (Solid Ground's "a permanent", Caradora's "a creature or Vehicle", Mauhur's "an Army, Goblin, or Orc") or itself (Mowu).
  - Jump-start (`tests/test_jump_start.py`, CR 702.133): cast from the graveyard for its mana cost and a discarded card, then exiled (a
    `GraveyardCast` like flashback's with a discard): Quasiduplicate, Chemister's Insight, Radical Idea and three more.
  - Heroic, "Whenever you cast a spell that targets this creature, ..." (`tests/test_heroic.py`): the event `cast_targeting_self`, fired by
    `Caster._cast` once per spell for each of the caster's own permanents it targets (not for an opponent's spell, nor an ability, which
    isn't cast). 42 cards, among them Hero of Iroas, Akroan Crusader, Phalanx Leader and Cleon, Merry Champion.
  - Support N (`tests/test_support.py`, CR 701.34): "Put a +1/+1 counter on each of up to N other target creatures." (N optional,
    distinct, "another" `PutCounters`): Gladehart Cavalry, Relief Captain, Shoulder to Shoulder and eight more.
  - Training (`tests/test_training.py`, CR 702.149): "Whenever this creature attacks with another creature with greater power, put a
    +1/+1 counter on this creature." (a `_KEYWORD_RULES` row and the event `attacks_with_greater`, fired by `Combat.declare_attackers`
    with the powers as the attackers are declared): Gryff Rider, Rural Recruit, Apprentice Sharpshooter and Torens, Fist of the Angels.
  - Arrest-style Auras (`tests/test_arrest.py`, CR 602.5): "Enchanted creature (or permanent, or artifact) can't attack or block, and its
    activated abilities can't be activated." gives the host the pseudo-keyword `NO_ACTIVATING` beside can't attack and can't block, read
    by `Game._ability_barred` (its mana abilities too); with "... unless they're mana abilities" (Faith's Fetters, Realmbreaker's Grasp)
    it is `NO_ACTIVATING_NONMANA`, and its mana abilities still work. Arrest, Prison Term, Petrify, Suppression Bonds and eight more.
    The same row reads an Aura that stops only part of it (`tests/test_attached_restrictions.py`): "can't attack." (Cessation, Forced
    Worship), "can't block." (Sluggishness), "can't block, and its activated abilities can't be activated." (Demotion) and "can't
    attack, block, or crew Vehicles." (Revoke Privileges; Intercessor's Arrest and Bound in Gold with "... unless they're mana
    abilities"), the last a pseudo-keyword `CANT_CREW` that `Game._crew_candidates` leaves out when crewing.
    Brainwash's "Enchanted creature can't attack unless its controller pays {3}." is a cost to attack (`AttachedBuff.attack_tax`, added by
    `Combat._attack_tax`, CR 508.1d), and Serra Bestiary's "... its activated abilities with {T} in their costs can't be activated."
    stops those (`NO_ACTIVATING_TAP`; its mana abilities are taken to have {T}) but not the others (`tests/test_aura_attack_tax.py`).
  - "protection from each color" is a protection keyword like "from all colors" (Akroma's Will, Iridescent Angel, Etched Champion,
    Eldritch Immunity, Pristine Angel), and "You and permanents you control gain hexproof until end of turn." gives the player hexproof
    for the turn too (`HexproofThisTurn`; Lazotep Plating, Dawn's Truce, whose "If the gift was promised, permanents you control also
    gain indestructible ..." is read without its "also"). "Permanents you control gain ..." (Heroic Intervention) now reaches every
    permanent: it was read as a creature type, "Permanent", and gave nothing (`tests/test_protection_each_color.py`).
  - Three Tree City's "{2}, {T}: Choose a color. Add an amount of mana of that color equal to the number of creatures you control of
    the chosen type." is a costed mana ability by a count (`mana_by_count`, as Cabal Stronghold's), the count the amount
    `you_control_chosen_type` its source chose as it entered; the mana is any one color (each unit any color, as Sanctum Weaver's)
    (`tests/test_three_tree_city.py`).
  - Syr Konrad, the Grim's "Whenever another creature dies, or a creature card is put into a graveyard from anywhere other than the
    battlefield, or a creature card leaves your graveyard, ..." is three watches (`_watch_triggers`): a creature dying, a creature card
    put into any graveyard (`Watch.from_zone` "not_battlefield": `Game._move_card` says when the card comes from the battlefield, so a
    death counts once) and a creature card leaving his controller's graveyard (`card_left_graveyard`, for each card
    `Game._left_graveyard` is told of) (`tests/test_syr_konrad.py`).
  - Guardian Project's "if it doesn't have the same name as another creature you control or a creature card in your graveyard" is a
    condition on the creature that entered (`subject_unique_name`; the "it" is only looked at, so the trigger isn't about the creature)
    (`tests/test_guardian_project.py`).
  - Mass reanimation (`tests/test_mass_reanimation.py`): Living Death (`LivingDeath`, `Game.living_death`: each player exiles the
    creature cards in their graveyard, sacrifices their creatures, then puts the exiled cards onto the battlefield, CR 608.2c) and Rise of
    the Dark Realms (`ReturnAllFromAllGraveyards`: every graveyard's creature cards under its caster's control).
  - Field of the Dead's "if you control seven or more lands with different names" is a condition (`lands_different_names`)
    (`tests/test_field_of_the_dead.py`).
  - Bident of Thassa's "Creatures your opponents control attack this turn if able." (`OpponentsCreaturesAttack`: each opponent's creature
    gets `must_attack_turn`) and Champion of Lambholt's "Creatures with power less than this creature's power can't block creatures you
    control." (`weaker_cant_block_yours`, read by `Combat._can_block` for every attacker its controller controls)
    (`tests/test_bident_and_champion.py`).
  - Drannith Magistrate's "Your opponents can't cast spells from anywhere other than their hands." (a rules static, `opp_hand_only`,
    read by `Game._can_cast` for a cast from the command zone, a graveyard or any other zone) and Mindcrank's "that player mills that
    many cards" (the life the trigger saw lost) (`tests/test_drannith_and_mindcrank.py`).
  - "Whenever an opponent plays a land" (Burgeoning) is the event `opponent_plays_land`, heard from `Game._land_played`, which every
    land play goes through (from the hand or any zone that allows one; a land put onto the battlefield is not played)
    (`tests/test_burgeoning.py`).
  - Removing a creature from combat (`Game.remove_from_combat`, CR 506.4: its attack goes, and as a blocker it leaves each block):
    "Remove target attacking creature you control from combat and untap it." (Reconnaissance), "Remove target attacking or blocking
    creature from combat." (Labyrinth of Skophos, Hollowhenge Spirit) and "you may untap it and remove it from combat." (the Gustcloak
    cycle) (`tests/test_remove_from_combat.py`).
  - "it deals N damage to any target" in a trigger about another creature (`_event_body` makes the `Damage` a `DamageFromSubject`: the
    creature is the source, CR 120.3; a card's own "When this creature enters, it deals ..." is still the card's): Dragon
    Tempest, Scourge of Valkas ("where X is the number of Dragons you control") and Extra Arms ("Whenever enchanted creature attacks")
    (`tests/test_subject_deals_damage.py`).
  - An amount "plus N" ("Draw cards equal to the number of cards in your hand plus one.", Sea Gate Restoration): `_amount` reads the
    amount before it and adds N (`tests/test_amount_plus.py`).
  - "Put any number of cards from your hand on the bottom of your library, then draw that many cards plus one." (Valakut Awakening,
    `BottomFromHandThenDraw`): `Game.bottom_any_from_hand` asks for one card at a time until "Done" (`tests/test_bottom_from_hand.py`).
  - "Each opponent draws a card, then you draw a card for each opponent who drew a card this way." (Cut a Deal,
    `OpponentsDrawThenYouDraw`): an opponent with an empty library draws nothing and isn't counted (`tests/test_cut_a_deal.py`, CR 121.3).
  - "If it's a Spirit, put a +1/+1 counter on it." after an immediate blink (Essence Flux) folds into the `Flicker` by one `Follow` row
    (`counter_if`): the card that returns gets the counter if it has that creature type (`tests/test_essence_flux.py`).
  - "Enchanted creature loses all abilities and is a green Elk creature with base power and toughness 3/3." (Kenrith's Transformation,
    Frogify, Reprobation, Ichthyomorphosis and four more): like Darksteel Mutation, the lost abilities and the base size apply and the
    color and creature type are not replaced (`tests/test_aura_base_size.py`, CR 613.4b).
  - "Whenever you tap this land for mana, target opponent creates a 1/1 colorless Spirit creature token." (Forbidden Orchard): the
    self event `tapped_for_mana`, fired by `Payment._spend_mana` as it taps the source; with a target it is not a mana ability and uses
    the stack (`tests/test_tapped_for_mana.py`, CR 605.1b).
  - "Each creature you control with a counter on it has "{T}: Add {G}."" (Rishkar, Peema Renegade): a group mana grant whose kind,
    `WITH_COUNTER`, `Payment._mana_sources` gives only a creature with a counter on it (`tests/test_counter_mana_grant.py`).
  - "Equipped creature has ward {2}, is an Assassin in addition to its other types, and can't be blocked." (Brotherhood Regalia): one
    `AttachedBuff` with the keyword, the creature type and "can't be blocked" (`tests/test_regalia.py`).
  - "Add {B} for each charge counter on this enchantment." (Black Market's first-main-phase trigger): `AddManaForEach` counting the
    counters on its own source (`tests/test_black_market.py`).
  - "if you control the artifact with the greatest mana value or tied for the greatest mana value" (Padeem, Consul of Innovation): the
    condition `greatest_artifact`, against every player's artifacts (`tests/test_greatest_artifact.py`).
  - The Theros gods' "As long as your devotion to red is less than five, CARDNAME isn't a creature." (Purphoros, Thassa, Heliod, Nylea;
    Karametra's "devotion to green and white is less than seven"): `Game._devotion_gods`, a state check like `_vehicles`, swaps in the
    card without its creature type while the devotion is short and the real card once it is enough; a hybrid symbol of both colors
    counts once, and the god leaves the battlefield as its real card (`tests/test_devotion_gods.py`, CR 700.5).
  - "it gets +1/+0 until end of turn for each other attacking creature that shares a creature type with it." (Shared Animosity):
    `PumpPerSharedAttacker` counts the other attackers as it resolves (`tests/test_shared_animosity.py`).
  - "Whenever you put one or more +1/+1 counters on a creature you control" (Terrasymbiosis, Casey Jones) and "... on this creature"
    (Exemplar of Light) are the "counters are put on" triggers; who put them is not told apart (`tests/test_you_put_counters.py`).
  - "each noncreature artifact you control becomes a 4/4 artifact creature until end of turn." (Cyberdrive Awakener): Tezzeret the
    Seeker's `AnimateArtifacts` with `noncreature` (`tests/test_cyberdrive_awakener.py`).
  - "Another target creature gains lifelink until end of turn." (Heliod, Sun-Crowned; Saru, Selfless Savior; Consume Strength's second
    sentence): the `Pump` template with "another", which keeps the source out and, in a spell, the creature already targeted
    (`another` and `distinct`, `tests/test_another_target_pump.py`, CR 115.3). 59 cards whose only gap it was are fully playable.
  - Target kinds "creature with flying" / "without flying" (and reach, defender, trample, deathtouch, haste, vigilance: Plummet, Pit
    Trap's "attacking creature without flying") and "artifact or land" (Demolish, Price of Freedom): the targeting read them already, the
    parser's `_PERMANENT_KIND` now does (`tests/test_target_kinds_flying.py`). 59 cards whose only gap these were are fully playable.
  - Target kinds "noncreature artifact" (Crush), "artifact creature" (Pia Nalaar) and "noncreature permanent" (Bramblecrush, Primal
    Command), read by `_PERMANENT_KIND` (`tests/test_target_kinds_artifacts.py`). 24 cards whose only gap these were are fully playable.
  - A target "... defending player controls" (Master of Diversion, Kogla, Captain America's Shield's "Whenever equipped creature
    attacks"): `Game.target_options` keeps only the permanents of the player the source, or the creature it is attached to, attacks;
    out of combat there is none (`tests/test_defending_player_target.py`, CR 506.2).
  - Damage to "target opponent or planeswalker" (Searing Flesh, Ral, Storm Conduit, Jeskai Charm): a `_DAMAGE_KIND`, offered each opponent
    and each planeswalker, not the caster (`tests/test_opponent_or_planeswalker.py`). 21 cards whose only gap it was are fully playable.
  - "Its controller loses / draws / mills / discards ..." after a targeted effect (Dream Fracture, Vapor Snag, Didn't Say Please, Launch
    Party): `ItsControllerDoes` reads the rest as "you ..." and has the previous target's controller do it, a spell's or a permanent's
    (the last one, if it has left the battlefield). A rest with "you" in it, and the sentence without a target before it (Fate
    Foretold), are not read (`tests/test_its_controller.py`).
  - The sentences after "Return target creature card from your graveyard to the battlefield." fold into the return (`Follow` rows):
    "It gains haste." / "That creature gains haste.", "Exile it at the beginning of the next end step." or "... sacrifice it", "If it
    would leave the battlefield, exile it instead of putting it anywhere else." (the replacement unearth has, CR 702.84a) and Liliana,
    Death's Majesty's "That creature is a black Zombie in addition to its other colors and types." (Whip of Erebos, Apprentice
    Necromancer, Goryo's Vengeance, Footsteps of the Goryo; `tests/test_reanimation_riders.py`).
  - "Up to two / Two / One or two target creatures [you control] each get ... / gain ... / can't ..." (Symbiosis, Ghostform, Unearthly
    Blizzard, Nefashu, Quickbeam, Upstart Ent): the sentence with one target ("Target creature gets ..."), once for each target, every
    one after the first a different creature (CR 115.3); with "up to" each may be left out. Last in `_TEMPLATES`, so a reading of the
    whole sentence wins (`tests/test_each_of_targets.py`). 35 cards whose only gap it was are fully playable.
    The same for "Destroy / Exile / Tap / Untap / Return [up to] two target <kind>s [to their owners' hands]." (Undo, Garruk
    Wildspeaker's "Untap two target lands.") and "deals N damage to each of [up to] two targets / target creatures" (Jagged Lightning,
    Dual Shot; `tests/test_each_of_targets_verbs.py`).
  - Damage "divided as you choose among one or two / one, two, or three / any number of / up to N targets" or "target creatures
    [and/or planeswalkers] [your opponents control]", "target attacking or blocking creatures", "target creatures with flying"
    (Magic Missile, Electrolyze, Fury, Inferno Titan, Dragonlord Atarka): Magma Opus's reading, a point at a time to a target, the
    same target allowed again, so each target chosen is dealt at least 1 (CR 601.2d). Read only when the points can't come to more
    targets than allowed: Forked Lightning's 4 among one, two, or three stays a gap (`tests/test_divided_damage.py`).
  - "Exile [up to] two / three / four target cards from a single graveyard." (Shred Memory, Ebony Charm, Scarab Feast): "Exile
    target card from a graveyard." once for each target, each a different card, every one after the first from the graveyard of the
    first (`ExileFromGraveyard.same_graveyard`, checked as targets are chosen; `tests/test_single_graveyard.py`).
  - Curses, "Enchant player" (CR 303.4): the Aura is cast targeting a player and enters with `Permanent.enchanted_player` (never
    `attached_to`); it is put into its owner's graveyard once that player has left the game (CR 704.5m). "Whenever enchanted player is
    attacked, ..." (`enchanted_player_attacked`, from combat.py; an attack on one of their planeswalkers is not an attack on them) and
    "Each opponent attacking that player does the same." (`EachAttackerToo`): Curse of Opulence, Verbosity, Disturbance, Vitality. The
    bot puts a Curse on an opponent. Gold tokens (Gild, The First Iroan Games) are predefined (`tests/test_curses.py`).
    "At the beginning of enchanted player's upkeep, ..." (`enchanted_player_upkeep`, with "that player" the enchanted player): Curse
    of the Bloody Tome.
  - Bolas's Citadel: the top-of-library permission's "If you cast a spell this way, pay life equal to its mana value rather than pay its
    mana cost." (`TopOfLibrary.pay_life`): the spell is cast with that life as an alternative cost (CR 118.9), offered only to a player with
    that much life (CR 119.4); "Sacrifice ten nonland permanents" is an activation cost (`tests/test_bolas_citadel.py`).
  - The Ozolith: "Whenever a creature you control leaves the battlefield" now lets "it" be the creature that left (`permanent_leaves` is a
    subject event), with the conditions "it had counters on it" and "CARDNAME has counters on it"; "put those counters on CARDNAME"
    (`PutSubjectCountersOnSource`, put, not moved: CR 122.6) and "move all counters from CARDNAME onto target creature"
    (`MoveAllCountersFromSource`; `tests/test_ozolith.py`).
  - Arena of Glory, Generator Servant: "If any of that mana is spent on a creature spell, it gains haste until end of turn." is a
    `ManaSpentTrigger` (`haste`): the creature spell is marked as it is cast and gains haste as it enters. A filter mana ability may
    "Exert this land" (`mana_exerts`): it doesn't untap during its controller's next untap step (CR 701.39;
    `tests/test_arena_of_glory.py`). (Hall of the Bandit Lord's "{T}, Pay 3 life: Add {C}." with the rider is not read yet.)
  - Underworld Breach: "Each nonland card in your graveyard has escape. The escape cost is equal to the card's mana cost plus exile three
    other cards from your graveyard." (`grants_escape`): `Game.graveyard_casts_for` adds an Escape cast for the card's mana cost while
    its controller has the Breach (CR 702.138; `tests/test_underworld_breach.py`).
  - Kutzil, Malamet Exemplar: "Whenever one or more creatures you control each with power greater than its base power deals combat damage
    to a player" (`pumped_combat_damage`, from combat.py once per player hit); base power is `Game.base_power` (printed, or set by an
    effect; CR 208.1), so a counter or a bonus counts and a new base does not (`tests/test_kutzil.py`).
  - Disciple of Freyalise: "you may sacrifice another creature. If you do, you gain X life and draw X cards, where X is that creature's
    power." (life gain joins draws and tokens in what "If you do" may do; `tests/test_disciple_of_freyalise.py`).
  - Commander's Plate: "protection from each color that's not in your commander's color identity" (an `outside_identity` protection
    token that `Game.protected_from` turns into the colors outside its controller's identity) and "Equip commander {3}" (the target kind
    "commander you control"; `tests/test_commanders_plate.py`).
  - Adeline, Resplendent Cathar: "for each opponent, create a 1/1 ... token that's tapped and attacking that player or a planeswalker
    they control" (`TokenAttackingEachOpponent`): one token per opponent, attacking that player (a planeswalker of theirs is not chosen
    yet), never declared (CR 508.4; `tests/test_adeline.py`).
  - "Any number of target nonland permanents you control phase out." (Clever Concealment) is Guardian of Faith's `PhaseOut` with a wider
    target and without "other" (`tests/test_phase_out_permanents.py`, CR 702.26).
  - A player with hexproof or shroud (`tests/test_player_hexproof.py`, CR 702.11c, 702.18c): "You have hexproof." and "You have
    shroud." are rules statics (`you_hexproof`, `you_shroud`) that `Game._player_untargetable` reads beside protection and Veil of
    Summer's hexproof from colors, so the player isn't offered as a target of an opponent's spell or ability (with shroud, of anyone's):
    Leyline of Sanctity, Ivory Mask, Teyo, the Shieldmage, Spirit of the Hearth, True Believer and three more.
  - Graft N (`tests/test_graft.py`, CR 702.58): a `_KEYWORD_RULES` row, "This creature enters with N +1/+1 counters on it. Whenever
    another creature enters, you may move a +1/+1 counter from this creature onto it." (`MoveCounterFromSourceOntoSubject`, bound to the
    source and the creature that entered; nothing moves once either has left): Simic Initiate, Vigean Hydropon and Llanowar Reborn (a land).
  - A target "with a +1/+1 counter on it" (or a -1/-1 or stun counter; `tests/test_target_with_counter.py`): the qualifier is part of
    `_PERMANENT_KIND`, so every template that reads a target kind takes it, and `Game._target_options` offers only the permanents with
    such a counter: Helium Squirter, Plaxcaster Frogling, Vigean Graftmage, Sporeback Troll, Crumbling Ashes, Liliana, Death Wielder and
    seven more.
  - Becoming a copy (`tests/test_becomes_a_copy.py`, #219): Mirage Mirror ("becomes a copy of target artifact, creature, enchantment, or
    land until end of turn"), Shifting Woodland (of a target permanent card in your graveyard until end of turn), The Mycosynth Gardens
    (of a target nontoken artifact you control with mana value X, for good) and Likeness Looter (of a creature card in your graveyard with
    mana value X, "except it has flying and this ability"), with `BecomeCopyOfTarget.until_end_of_turn`. An "{X}" activated ability now
    has its X chosen before its targets (CR 602.2b), and only an X that leaves a target "with mana value X" is offered.
  - Token copies, batch (`tests/test_token_copies_batch.py`, #219): "Create a token that's a copy of target artifact, creature, or land."
    (Relm's Sketching) and "... of another target creature or artifact you control, except it's an artifact in addition to its other
    types." (Saheeli, the Sun's Brilliance), read by the general token-copy sentence; Rhys the Redeemed ("For each creature token you
    control, create a token that's a copy of that creature."); and Lazotep Quarry ("Exile target creature card with mana value X from your
    graveyard.", X chosen before the target, then the 4/4 black Zombie copy of it).
  - Dethrone and clones (`tests/test_dethrone_and_clones.py`, #219): Dethrone (CR 702.105: a +1/+1 counter when the creature attacks the
    player with the most life or tied for most life, queued in `combat.py` beside Annihilator; Treasonous Ogre, Grenzo's Cutthroat ...), a
    clone "except it has haste and dethrone" (Dack's Duplicate), Progenitor Mimic's "if this creature isn't a token" (the condition
    `source_not_token`) and Jwari Shapeshifter's "any Ally creature on the battlefield".
  - Tempting offer (`tests/test_tempting_offer.py`, #219): "<effects>. Each opponent may <the same>. For each opponent who does, <the
    same>." (Tempt with Discovery, Vengeance, Bunnies, Glory; `TemptingOffer`): the caster does it, each opponent in turn order may do it
    for themselves (`TEMPT_PROMPT`; the bot declines), then the caster does it once more for each who did. The three sentences must say
    the same thing ("their" for "your"), and none may target. Tempt with Immortality, Reflections and Mayhem are not read yet.
  - Lieutenant (`tests/test_lieutenant.py`, #219): "Those tokens gain haste until end of turn." / "That token gains ..." after created
    tokens (Siege-Gang Lieutenant, Loyal Apprentice: a Follow row), and "As long as ..., this creature gets +2/+2 and other creatures you
    control get +2/+2 and have trample." read as two buffs with the one condition (Thunderfoot Baloth, Angelic Field Marshal; a line
    of which only one half is read gives no buff at all).
  - Ferocious and Coven (`tests/test_ferocious_and_coven.py`, #219): Coven's "if you control three or more creatures with different powers"
    (the condition `different_powers`: Dawnhart Wardens, Redemption Choir, Stalwart Pathlighter, Sigarda ...), Temur Battle Rage's "That
    creature also gains trample until end of turn if ..." (the Violent Urge fold, the other way round) and Stubborn Denial's "If ...,
    counter that spell instead." (`Counter.firm_if`: the "unless its controller pays {1}" isn't offered then).
  - Miracle (`tests/test_miracle.py`, #219, CR 702.94): the first card a player draws in a turn, if it has "Miracle {cost}", may be
    revealed and cast for that cost (`miracle_cost`, `Game._miracle`, `MIRACLE_PROMPT`). As for madness the choice is made as the card
    is drawn, not from a trigger; a cost that can't be paid leaves it in hand. An alternative cost with {X} in it (Entreat the Angels'
    "Miracle {X}{W}{W}") now has X chosen for it.
  - Spectacle (`tests/test_spectacle.py`, #219, CR 702.137): "Spectacle {cost}" is an alternative cost (`AlternativeCost.spectacle`)
    offered only once an opponent has lost life this turn (Light Up the Stage, Body Count, Skewer the Critics ...). "If its spectacle cost
    was paid" is not read yet (Rafter Demon, Rix Maadi Reveler).
  - Converge amounts (`tests/test_converge_amounts.py`, #219, CR 702.119): "where X is the number of colors of mana spent to cast this
    spell" and "... a +1/+1 counter on it for each color of mana spent to cast it" (the amount `colors_spent`, from the spell's own mana,
    or the permanent's when its ability resolves; "Converge —" is only a label): Painful Truths, Crystalline Crawler, Radiant Flames,
    Sweep the Skies, Kaleidoscorch ...
  - Fuse (`tests/test_fuse.py`, #219, CR 702.102): a split card whose halves both have Fuse may be cast from the hand as one spell
    (`CAST_FUSED`, `fused`): both costs paid, the left half's instructions then the right's, one spell of the halves' card types (a sorcery
    if either half is). Wear // Tear, Far // Away, Beck // Call, Toil // Trouble ...
  - "This creature can't attack (or block, or attack or block) unless <condition>" (`tests/test_attack_block_unless.py`, #219, CR 508.1c,
    509.1b): a `CombatRestriction("unless")` whose condition is any the engine reads (`_condition`), checked for the creature as attackers
    and blockers are declared (`Combat._unless_unmet`); with a condition it can't read the line stays unread. Wayward Swordtooth, Topiary
    Stomper, Slumbering Dragon, Bast, Panther Goddess, The Lion-Turtle, Goblin Cohort, Felhide Brawler ...
  - "This creature can't attack unless defending player controls an Island" (`tests/test_attack_unless_defender.py`, #219, CR 508.1c): or a
    Swamp, Mountain, Forest or Plains, a permanent of a color, a creature with flying (`CombatRestriction("unless_defender_controls")`); the
    creature may attack only the opponents who control one (`Combat._barred_from_attacking`). Serpent of the Endless Sea, Whimwader,
    Lurking Green Dragon, Hammerhead Shark, Zhou Yu ...
  - Named legendary tokens and Threshold's discard (`tests/test_named_tokens_and_threshold.py`, #219, CR 111.4): "create Voja, a legendary 2/2
    green and white Wolf creature token" makes the token "Create a 2/2 ..." would, named and legendary (`_named_token`: Tolsimir Wolfblood,
    Kiora, the Rising Tide, Verix Bladewing, The Spear of Leonidas ...; a second Voja falls to the legend rule); and "Then discard a card
    unless there are seven or more cards in your graveyard" (Shoreline Looter), an `IfElse` that discards only when the condition fails.
  - Two tracked decks' commanders (`tests/test_commanders_yshtola_korvold.py`): the condition "if a player (an opponent) lost 4 or more
    life this turn" (`Condition("lost_life_at_least")`: the most any one of them lost this turn; Y'shtola, Night's Blessed, Knight of the
    Ebon Legion) and "sacrifice another permanent" (`SacrificeAnother`, any of its controller's permanents but the source; Korvold,
    Fae-Cursed King).
  - Gleaming Splendor (`tests/test_gleaming_splendor.py`): "Two target players each draw a card." (two `TargetDraw` with `distinct`: two
    different players, CR 115.3).
  - The Cabbage Merchant (`tests/test_cabbage_merchant.py`): "Whenever a creature deals combat damage to you, sacrifice a Food token."
    (the event `combat_damage_to_you`, heard by the player dealt combat damage; "a Food/Treasure/Clue token" is read as that kind).
  - Swift Reconfiguration (`tests/test_swift_reconfiguration.py`): "Enchanted permanent is a Vehicle artifact with crew 5 and it loses all
    other card types." (`vehicle_crew`; `Game._vehicles`, a state-based pass, swaps the card for a Vehicle artifact with "Crew N", its
    supertypes kept, while the Aura is attached; the real card waits in `Permanent.vehicled` and is back once it is gone or leaves).
  - Hazel's Brewmaster (`tests/test_hazels_brewmaster.py`): "exile up to one target card from a graveyard and create a Food token." and
    "Foods you control have all activated abilities of all creature cards exiled with this creature." (`exiled_abilities_kind`:
    `Game._activations` gives each Food the activated abilities of the creature cards still in exile in its `exiled_with`; their mana
    abilities are not given).
  - Opposition Agent (`tests/test_opposition_agent.py`): "You control your opponents while they're searching their libraries." and "While
    an opponent is searching their library, they exile each card they find. ..." (`opposes_searches`; `Game._searcher` asks the
    Agent's controller the search's choices, CR 722.2, and `Game._found` exiles each card found for them, playable for as long as it
    remains exiled with mana of any type, in `tutor`, `fetch_basic_land`, `search_for_lands`, `search_library_or_graveyard`,
    `transmute_artifact` and `search_cast_free`).
  - Contaminant Grafter (`tests/test_contaminant_grafter.py`): "Whenever one or more creatures you control deal combat damage to one or
    more players, proliferate." (the event `creatures_combat_damage_players`, fired once for each player whose creatures hit anyone in
    the damage step, however many players were hit; "to a player" stays once per player hit).
  - Voidwing Hybrid (`tests/test_voidwing_hybrid.py`): "When you proliferate, return this card from your graveyard to your hand." (the
    `proliferate` event also reads "When"; `Game.proliferate` lets the cards in the graveyard that return themselves hear it).
  - Brokers Ascendancy (`tests/test_brokers_ascendancy.py`): "put a +1/+1 counter on each creature you control and a loyalty counter on
    each planeswalker you control." (`PutCountersOnEach` and `LoyaltyOnEach`, which adds to `Permanent.loyalty`).
  - Venerated Rotpriest (`tests/test_venerated_rotpriest.py`): "Whenever a creature you control becomes the target of a spell, target
    opponent gets a poison counter." (the event `creature_targeted`, heard by the targeted creature's controller once for each creature
    a spell targets; `TargetGetsPoison`).
  - Norn's Decree (`tests/test_norns_decree.py`): "Whenever one or more creatures an opponent controls deal combat damage to you, that
    opponent gets a poison counter." (the event `opponent_creatures_combat_damage_you`, once for each opponent whose creatures hit
    you) and "Whenever a player attacks, if one or more players being attacked are poisoned, the attacking player draws a card." (the
    event `player_attacks_poisoned`, fired only when a player attacked is poisoned, CR 603.4; "the attacking player" and "that
    opponent gets" are read as the player the trigger is about).
  - Vraska, Betrayal's Sting (`tests/test_vraska_betrayals_sting.py`): "Target creature becomes a Treasure artifact with ... and loses
    all other card types and abilities." (`BecomeTreasure`: for good, through `Game.become_card`; name, colors, mana cost and
    supertypes stay, and it leaves as its real card) and "If target player has fewer than nine poison counters, they get a number of
    poison counters equal to the difference." (`PoisonUpTo`).
  - Ixhel, Scion of Atraxa (`tests/test_ixhel.py`): "each opponent who has three or more poison counters exiles the top card of their
    library face down. You may look at and play those cards for as long as they remain exiled, and you may spend mana as though it
    were mana of any color to cast those spells." (`ExileTopOfEachOpponentMayCast` with `min_poison`, as Brainstealer Dragon's).
  - Skrelv, Defector Mite (`tests/test_skrelv.py`): "Choose a color. Another target creature you control gains toxic 1 and hexproof from
    that color until end of turn. It can't be blocked by creatures of that color this turn." (`ChosenColorShield`, `Game.choose_color`:
    the keywords "toxic N", `HEXPROOF_FROM_COLOR` + the color and `NOT_BLOCKED_BY` + "color:" + the color, read by combat damage,
    `Game.target_options` and `Combat._can_block`).
  - Tekuthal, Inquiry Dominus (`tests/test_tekuthal.py`): the cost "Remove three counters from among other artifacts, creatures, and
    planeswalkers you control" (`ActivatedAbility.remove_among`; `Game._counters_among`, loyalty included; payable only with that many,
    removed one at a time with `REMOVE_AMONG_PROMPT`).
  - Ajani, Sleeper Agent (`tests/test_ajani_sleeper_agent.py`): "+1: Reveal the top card ... If it's a creature or planeswalker card,
    put it into your hand. Otherwise, you may put it on the bottom of your library." (`RevealTopToHand` with `may_bottom`), "Distribute
    three +1/+1 counters ... They gain vigilance until end of turn." (`DistributeCounters.grant`, only the creatures given one) and an
    emblem with "Whenever you cast a creature or planeswalker spell, ..." (a new cast kind).
  - Teferi, Master of Time (`tests/test_teferi_master_of_time.py`): "You may activate loyalty abilities of Teferi on any player's turn
    any time you could cast an instant." (`instant_loyalty`: `Game._can_activate` lets its loyalty abilities skip sorcery timing, still
    once each turn), "Target creature you don't control phases out." (`PhaseOutTarget`) and "Take two extra turns after this one."
    (`ExtraTurn(2)`).
  - Oko, Thief of Crowns (`tests/test_oko_thief_of_crowns.py`): "Target artifact or creature loses all abilities and becomes a green
    Elk creature with base power and toughness 3/3." (`BecomeElk`, for good through `Game.become_card`) and "Exchange control of target
    artifact or creature you control and target creature an opponent controls with power 3 or less." (`ExchangeFirst` and
    `ExchangeControl`, `gain_control` each way; nothing is exchanged if either target is gone, CR 701.12b).
  - Tamiyo, Field Researcher (`tests/test_tamiyo_field_researcher.py`): "Choose up to two target creatures. Until your next turn, whenever
    either of those creatures deals combat damage, you draw a card." (`WatchCombatDamage`: a delayed ability about each creature with
    `DelayedTrigger.until_your_turn`, ended as the controller's next turn begins) and "Tap up to two target nonland permanents. They
    don't untap during their controller's next untap step." (`Tap.skip_untap`).
  - Explore on entering (`tests/test_explore_on_entering.py`, #795): "When this creature enters, it explores." (`ExploreSelf`, bound to
    `DEAD_SOURCE`: a creature gone by then still explores, without the +1/+1 counter, CR 701.44; `Game.explore` puts the counter only on
    a creature on the battlefield). Fifteen cards, among them Cenote Scout and Merfolk Branchwalker.
  - Kinship (`tests/test_kinship.py`, #796): "At the beginning of your upkeep, you may look at the top card of your library. If it shares a
    creature type with this creature, you may reveal it. If you do, <reward>." (`Kinship`, `Game.kinship`: a creature or kindred card that
    shares a type may be revealed; the reward is a sentence the other templates read, with no target, its "this creature" only while the
    creature is still there; Leaf-Crowned Elder's "you may play that card without paying its mana cost" casts a nonland card for free).
    "Each creature you control gains/gets ... until end of turn." is read as "Creatures you control gain/get ..." (Waterspout Weavers).
    Twelve cards, among them Leaf-Crowned Elder and Wolf-Skull Shaman.
  - Embalm (`tests/test_embalm.py`, #797): "Embalm {cost}" (CR 702.128a, `embalm_cost`, `Game._embalm`): from the graveyard at sorcery
    speed, pay it and exile the card for a token copy that is a white Zombie in addition to its types, with its own power and toughness
    and no mana cost (made as eternalize's is, `Game._zombie_copy`). Eleven cards, among them Sacred Cat and Angel of Sanctions.
    Encore, eternalize, embalm and unearth are activated abilities (`Game._keyword_payment`): not offered for a card a Pithing Needle
    names, and paid as an ability's cost, with no spell's taxes or reductions.
  - Scavenge (`tests/test_scavenge.py`, #798): "Scavenge {cost}" (CR 702.97a) is read as the ability its reminder text gives, "{cost}, Exile
    this card from your graveyard: Put N +1/+1 counters on target creature. Activate only as a sorcery.", N the card's printed power (a
    card whose power is "*" is not read). Eleven cards, among them Deadbridge Goliath and Slitherhead.
  - Fading (`tests/test_fading.py`, #799): "Fading N" (CR 702.32a): it enters with N fade counters (`statics.enters_with_counters`), and at
    the beginning of its controller's upkeep a fade counter is removed, or, with none to remove, it is sacrificed (`Fade`, beside
    vanishing's `Vanish`). Eleven cards, among them Blastoderm and Cloudskate.
  - Unleash (`tests/test_unleash.py`, #800): "Unleash" (CR 702.98a): its controller chooses as it enters whether it gets a +1/+1 counter
    (`UNLEASH_PROMPT`, `unleashes`), and it can't block as long as it has a +1/+1 counter on it, however it got one (the "unleashed" combat
    restriction, gone with its abilities). Eleven cards, among them Rakdos Cackler and Thrill-Kill Assassin.
  - Sunburst (`tests/test_sunburst.py`, #801): "Sunburst" (CR 702.44a, `has_sunburst`): it enters with a +1/+1 counter for each color of
    mana spent to cast it if it's a creature, and a charge counter for each otherwise; none if it wasn't cast (the colors are converge's,
    `colors_spent` of the mana spent on it). Ten cards, among them Pentad Prism and Etched Oracle.
  - Assist (`tests/test_assist.py`, #802): "Assist" (CR 702.132a, `has_assist`, `Casting._assist`): as the spell is cast its caster may choose
    another player (`ASSIST_PROMPT`, "No one" first), who pays any amount of what is left of its generic mana with their own mana
    (`ASSIST_PAY_PROMPT`), the caster paying the rest. A spell is offered only when its caster could pay it all. Ten cards, among them
    Charging Binox and Huddle Up.
  - Battle cry (`tests/test_battle_cry.py`, #803): "Battle cry" (CR 702.91a) is the attack trigger its reminder text gives, "Each other
    attacking creature gets +1/+0 until end of turn." (`PumpEach` with `attacking` and `other`; the sentence, and "Other attacking
    creatures [you control] get ...", read on their own too). Nine cards, among them Hero of Bladehold and Goblin Wardriver.
  - Casualty (`tests/test_casualty.py`, #804): "Casualty N" (CR 702.153a, `casualty_of`, `Casting._casualty`): as the spell is cast its
    caster may sacrifice a creature with power N or greater (`CASUALTY_PROMPT`, "Don't sacrifice" first); when they do, the spell is
    copied by a trigger of its own (Twinning Staff adds to it apart). Nine cards, among them A Little Chat and Illicit Shipment ("Casualty X"
    is not read).
  - Conspire (`tests/test_conspire.py`, #841): "Conspire" (CR 702.78a, `Caster._conspire`, `CONSPIRE_PROMPT`, "Don't conspire" first):
    as the spell is cast its caster may tap two untapped creatures they control that share a color with it; when they do, it is copied
    by a trigger of its own, like casualty's. Eight cards, among them Burn Trail and Barkshell Blessing.
  - Prototype (`tests/test_prototype.py`, #842): "Prototype {cost} — P/T" (CR 702.160, 718) is an alternative way to cast it
    (`AlternativeCost.prototype`): the spell, and the permanent it becomes, has the prototype's mana cost, mana value, colors, power and
    toughness and keeps its abilities and types; the card itself (`StackItem.whole`, `Permanent.real_card`) is what goes to the graveyard
    or anywhere else. Twelve cards, among them Blitz Automaton and Combat Thresher.
  - Awaken (`tests/test_awaken.py`, #849): "Awaken N—{cost}" (CR 702.113) is an alternative way to cast the spell
    (`AlternativeCost.awaken`) that adds an `Awaken` effect with its own target, a land you control: it gets N +1/+1 counters and becomes
    a 0/0 Elemental creature with haste that's still a land, for good (`Game.awaken`, `Permanent.awakened`). Twelve cards, among them
    Part the Waterveil, Ruinous Path and Coastal Discovery.
  - Mayhem (`tests/test_mayhem.py`, #850): "Mayhem {cost}" is a `GraveyardCast` (`mayhem`) offered only for a card its owner
    discarded this turn (`Seat.discarded_on`, written by `Game._discard_into_zone`); once the card leaves the graveyard the record is
    dropped, so back there it is a new object (CR 400.7). Timing rules still apply. Ten cards, among them Electro's Bolt and
    Ultimate Green Goblin.
  - Rebel searchers (`tests/test_rebel_search.py`, #844): "{3}, {T}: Search your library for a Rebel permanent card with mana value 2
    or less, put it onto the battlefield, then shuffle." (a `SearchLibrary` for "Rebel permanent|mv<=2"; Lin Sivvi's "mana value X or
    less" is the X paid). Eighteen cards: the Rebel searchers and the Mercenary ones (#845, Cateran Enforcer and the rest).
  - Squad (`tests/test_squad.py`, #837): "Squad {cost}" (CR 702.157a) is paid like multikicker (`kicker_costs`, `is_multikicker`,
    `MULTIKICKER_PROMPT`), and its enters trigger, only when it was paid, makes a token copy for each time (`CopySelfToken(per_kick=True)`);
    a token copy is not kicked, so it makes no more. Eleven cards, among them Galadhrim Brigade and Zephyrim.
  - Enlist (`tests/test_enlist.py`, #838): "Enlist" (CR 702.154a, `Combat._enlist`, `ENLIST_PROMPT`): once the attackers are declared,
    each with enlist may tap an untapped creature its controller controls that isn't attacking and has no summoning sickness, for +X/+0
    until end of turn, X that creature's power, negative too (the "when you do" trigger is done at once; a creature that may only use
    abilities as though it had haste can't be enlisted). Nine cards, among them Linebreaker Baloth.
  - Firebending (`tests/test_firebending.py`, #839): "Firebending N" (CR 702.189a, `Firebend`): an attack trigger adds N {R}, and that
    much {R} stays in the pool as the combat steps end (`Seat.combat_mana`, `Game._empty_pools`), less what was spent, until end of
    combat. Nine cards, among them Rough Rhino Cavalry ("Firebending X, where X is ..." is not read).
  - Ravenous (`tests/test_ravenous.py`, #840): "Ravenous" (CR 702.156a) is read as its two abilities, "This creature enters with X +1/+1
    counters on it." and "When this creature enters, if X is 5 or more, draw a card." (`_KEYWORD_RULES`); the condition reads only the X
    the trigger carries, the X it was cast with (`condition_holds(trigger=True)`), not a resolving spell's. Eight cards, among them
    Hormagaunt Horde and Tervigon.
  - Riot (`tests/test_riot.py`, #805): "Riot" (CR 702.136a, `riots`, `RIOT_PROMPT`): as it enters its controller chooses a +1/+1 counter
    or haste; the haste is the effect's (`Permanent.rioted`), so it stays when the creature loses its abilities. Eight cards, among them
    Zhur-Taa Goblin and Burning-Tree Vandal.
  - Tap and freeze (`tests/test_tap_and_freeze.py`, #806): "Tap up to two target creatures [you don't control]. Those creatures don't untap
    during their controller's next untap step." is Tamiyo's template ("nonland permanents ... They don't untap") widened: two `Tap` with
    `skip_untap` (CR 502.3). Frost Breath, Snow Day, Said // Done and the others, Adverse Conditions and Saiba Trespassers' channel.
  - Afterlife (`tests/test_afterlife.py`, #807): "Afterlife N" (CR 702.135a) is the dies trigger its reminder text gives, "Create N 1/1
    white and black Spirit creature tokens with flying." (read by the token template; N from 1 to 3). Seven cards, among them Imperious
    Oligarch and Seraph of the Scales.
  - Amplify (`tests/test_amplify.py`, #808): "Amplify N" (CR 702.38a, `amplify_of`, `AMPLIFY_PROMPT`): as it enters its controller may
    reveal, one at a time and of its choice, other creature or kindred cards in hand that share a creature type with it, and it gets N +1/+1
    counters for each.
    Seven cards, among them Kilnmouth Dragon and Canopy Crawler.
  - Transmute Artifact (`tests/test_transmute_artifact.py`): sacrifice an artifact, search for an artifact card; one of no greater mana
    value comes in free, a greater one if the difference is paid, else it goes to the graveyard (`TransmuteArtifact`, `Game.transmute_artifact`).
  - Tezzeret the Seeker (`tests/test_tezzeret_the_seeker.py`): a "−X" loyalty cost (`ActivatedAbility.loyalty_x`: X chosen from 0 to its
    loyalty and removed, CR 606.4) and "Artifacts you control become artifact creatures with base power and toughness 5/5 until end of
    turn." (`AnimateArtifacts`: they keep their subtypes).
  - Finale of Devastation (`tests/test_finale_of_devastation.py`): "Search your library and/or graveyard for a creature card with mana value
    X or less and put it onto the battlefield. If you search your library this way, shuffle." (`SearchLibraryOrGraveyard`,
    `Game.search_library_or_graveyard`: a graveyard card is offered as "<name> (graveyard)") and "If X is 10 or more, creatures you control
    get +X/+X and gain haste until end of turn." (`x_at_least` and `PumpEachX`).
  - Veil of Summer (`tests/test_veil_of_summer.py`): "Draw a card if an opponent has cast a blue or black spell this turn." (the condition
    `opponent_cast_this_turn`), "Spells you control can't be countered this turn." (`UncounterableThisTurn`, `Seat.uncounterable_turn`) and
    "You and permanents you control gain hexproof from blue and from black until end of turn." (`HexproofFromThisTurn`, `Seat.hexproof_from`,
    read by `Game.target_options` for the player and their permanents).
  - Gemstone Caverns (`tests/test_gemstone_caverns.py`): "If this card is in your opening hand and you're not the starting player, you may
    begin the game with it on the battlefield with a luck counter on it. If you do, exile a card from your hand." (`begins_with_luck`, at
    the start of the game in `Game.setup`; `HAND_EXILE_PROMPT`) and "{T}: Add {C}. If it has a luck counter on it, instead add one mana of
    any color." (`counter_any_color`, read by `Payment`).
  - Nezahal, Primal Tide (`tests/test_nezahal.py`): "Discard three cards: Exile Nezahal. Return it to the battlefield tapped under its
    owner's control at the beginning of the next end step." (`FlickerSelf(end_step, tapped)`; `Game.flicker` returns it tapped).
  - Valley Floodcaller (`tests/test_valley_floodcaller.py`): "You may cast noncreature spells as though they had flash." (`flash:noncreature`,
    `_flash_covers`); "Birds, Frogs, Otters, and Rats you control get +1/+1 until end of turn. Untap them." (`PumpEach.subtype` "Bird|Frog|
    Otter|Rat", any of them; "Untap them." folds into it as "Untap those creatures." does).
  - Endurance (`tests/test_endurance.py`): "up to one target player puts all the cards from their graveyard on the bottom of their library
    in a random order." (`TargetGraveyardToBottom`, `Game.graveyard_to_bottom`).
  - The Pacts (`tests/test_pacts.py`: Pact of Negation, Pact of the Titan, Slaughter Pact, Summoner's Pact): "At the beginning of your next
    upkeep, pay {3}{U}{U}. If you don't, you lose the game." (`PayAtUpkeepOrLose`, `Game.pay_at_next_upkeep_or_lose`: at its controller's
    next upkeep, paid when it can be; otherwise `Seat.lost_by_effect`, CR 104.3e).
  - Braids, Arisen Nightmare (`tests/test_braids.py`): "you may sacrifice an artifact, creature, enchantment, land, or planeswalker. If you
    do, each opponent may sacrifice a permanent of their choice that shares a card type with it. For each opponent who doesn't, that player
    loses 2 life and you draw a card." (`SacrificeOrPay`, `Game.sacrifice_or_pay`; an opponent with nothing of a shared type can't be spared).
  - The Reaver Cleaver (`tests/test_reaver_cleaver.py`): "Equipped creature gets +1/+1 and has trample and "Whenever this creature deals
    combat damage to a player or planeswalker, create that many Treasure tokens."" (`_ATTACHED_GRANTED_TRIGGER` reads a pump joined by
    "and", and keywords before the quoted ability).
  - Ziatora, the Incinerator (`tests/test_ziatora.py`): "you may sacrifice another creature. When you do, Ziatora deals damage equal to that
    creature's power to any target and you create three Treasure tokens." (`MaySacrificeThen.reflexive`: the rest is a reflexive trigger,
    CR 603.12, that carries the sacrificed creature's power on `PendingTrigger.sacrificed_power`; "... equal to <amount> to any target and
    you <action>" is two clauses).
  - Ruthless Technomancer (`tests/test_ruthless_technomancer.py`): "you may sacrifice another creature you control. If you do, create a
    number of Treasure tokens equal to that creature's power." (`MaySacrificeThen`; `Game.may_sacrifice` records the sacrificed creature's
    last power for "the sacrificed creature's power"); "Sacrifice X artifacts: Return target creature card with power X or less from your
    graveyard to the battlefield. X can't be 0." (the kind `creature|p<=x`, X filled in as targets are chosen; `ActivatedAbility.x_not_zero`;
    the sacrificed X is now announced before targets, CR 601.2b, and only an X that leaves a target is offered).
  - Xorn (`tests/test_xorn.py`): "If you would create one or more Treasure tokens, instead create those tokens plus an additional Treasure
    token." (`ReplacementEffects.extra_treasure`, applied in `Game._create_token_batch_now` once per Xorn, before Chatterfang).
  - Baral, Chief of Compliance (`tests/test_baral.py`): "Whenever a spell or ability you control counters a spell, ..." (the event
    `counter_spell`, heard as `countered_spell` from `Game.counter` by the controller of the resolving spell or ability; countering an
    ability does not count).
  - Ashling, the Limitless (`tests/test_ashling_the_limitless.py`): "Elemental permanent spells you cast from your hand gain evoke {4} as
    you cast them." (the static `grant_evoke:Elemental:{4}`, offered by `Caster._granted_evokes`); "Whenever you sacrifice a nontoken
    Elemental, ..." (the event `sacrifice_nontoken_type`, with the sacrificed permanent as the subject); "The token gains haste until end of
    turn."; "At the beginning of your next end step, sacrifice it unless you pay {W}{U}{B}{R}{G}." (`CopySubjectToken.sacrifice_unless`,
    `Game.sacrifice_at_your_next_end_step_unless`: another player's end step passes it by).
  - Discover (CR 701.57, `tests/test_discover.py`): "discover N" and "discover X, where X is ..." (`Discover`, `Game.discover`): exile from the
    top until a nonland card with mana value N or less, cast it free or else put it into the hand, the rest on the bottom in a random order.
    Pantlaza, Sun-Favored: "where X is that creature's toughness" (the Dinosaur that entered, `Amount("subject_toughness")`).
  - Jace, Multiverse Architect (`tests/test_jace_multiverse_architect.py`): "they may pay {2}. If they don't, creatures they control can't
    attack Jaces you control this turn." (`PayOrCantAttackWalkers`, `Seat.cant_attack_walkers`: `Combat._attackable` leaves those
    planeswalkers out that turn); "Draw two cards, then put a card from your hand on the bottom of your library." (`DrawThenPutBack(bottom=
    True)`); "Reveal cards from the top of your library until you reveal a creature or planeswalker card. Put that card onto the battlefield
    and the rest on the bottom of your library in a random order." (`RevealUntilPut`); and the target kind "planeswalker or creature".
  - The Ur-Dragon (`tests/test_ur_dragon.py`): Eminence's "As long as CARDNAME is in the command zone or on the battlefield, other Dragon
    spells you cast cost {1} less to cast." (`eminence_reductions`, counted from the command zone and the battlefield in
    `Caster.cost_reduction`, not for a spell with its own name); and "Whenever one or more Dragons you control attack, ..." (the `type_attack`
    event, x the attackers of that type, from `Combat.declare_attackers`).
  - Giada, Font of Hope (`tests/test_giada.py`, CR 614.1c): "Each other Angel you control enters with an additional +1/+1 counter on it
    for each Angel you already control." (`ReplacementEffects.enter_per_kind`, counted in `Game._enter` before the creature joins the
    battlefield, so it doesn't count itself and Giada entering gets none).
  - A state trigger (`tests/test_state_triggers.py`, CR 603.8): "When you control no Islands (Swamps, Mountains, Forests, Plains),
    sacrifice this creature." triggers whenever its controller controls no land of that type, checked with the state-based actions
    (`Game._state_triggers`), once until it has resolved or left the stack. Dandân, Pirate Ship, Skeleton Ship, Gorilla Pack ...
  - The legend rule (`tests/test_legend_rule.py`, CR 704.5j): a player who controls two or more legendary permanents with the same name
    chooses one (`LEGEND_PROMPT`), and the rest are put into their owners' graveyards with the other state-based actions (`Game._legend_rule`,
    not destroyed, so indestructible doesn't help); a legendary permanent that is dying anyway isn't counted, and Sakashima of a Thousand
    Faces or Mirror Box ("The "legend rule" doesn't apply to permanents you control.") turns it off for its controller.
  - Waterbend (`tests/test_waterbend.py`, #219): "Waterbend {N}" in an activated ability's cost is {N} generic mana, and while it is paid
    each untapped artifact and creature its controller has can be tapped for {1} of it (`ActivatedAbility.waterbend`, `Payment._waterbending`,
    beside Convoke's sources); so is "Ward—Waterbend {4}" for the player paying the ward. Katara, Bending Prodigy, Giant Koi, Yue, the
    Moon Spirit, The Unagi of Kyoshi Island ... (waterbend as a spell's additional cost, and "whenever you waterbend", are not read yet).
  - "Whenever this creature attacks and isn't blocked" (`tests/test_attacks_unblocked.py`, #219, CR 509.1h): the `attacks_unblocked`
    event, set off once blockers are declared for each attacker none block; its "defending player" is the player it attacks (read as "that
    player"), and "that player gets a poison counter" is read too. Eternal of Harsh Truths, Abyssal Nightstalker, Swamp Mosquito, Crypt
    Cobra, Suq'Ata Assassin, Wildfire Eternal, Elusive Tormentor.
  - Cipher (`tests/test_cipher.py`, #219, CR 702.99): as a spell with cipher resolves, its caster may exile it encoded on a creature they
    control (`ENCODE_PROMPT`, `Permanent.encoded`); that creature then has "Whenever this creature deals combat damage to a player, its
    controller may cast a copy of the encoded card without paying its mana cost" (`CastEncodedCopy`, `Game._triggers_of`). With no
    creature, when declined, or when it doesn't resolve (its targets gone), the card goes to the graveyard. Last Thoughts, Whispering
    Madness, Stolen Identity, Arcane Heist ...
  - Free casts from the hand and a graveyard (`tests/test_cast_free_from_hand.py`, #219): "you may cast a spell from your hand without
    paying its mana cost" with no limit (Maelstrom Archangel) or of a kind ("an instant or sorcery spell", "a noncreature spell": Omnispell
    Adept; `MayCastFromHandFree.kind`), and "cast target instant or sorcery card from a graveyard" (anyone's: Impulsivity), with "If that
    spell would be put into a graveyard (or their graveyard), exile it instead."
  - Token copies, batch 5 (`tests/test_token_copy_wordings.py`, #219, CR 707.2, 707.9): Skyclave Relic's "create two tapped tokens that
    are copies of this artifact" (tapped only for a copy of the card itself); a token copy "except it enters with an additional +1/+1
    counter on it" (Littjara Mirrorlake; `copy_counters`, a creature only); Kindred Charge's copy of each creature you control of a
    creature type named as it resolves (`CopyEachOfChosenType`) and Hate Mirage's copies of up to two target creatures you don't
    control, both with haste and exiled at the next end step.
  - Energy (`tests/test_energy.py`, #471, #645): "You get {E}{E}." puts energy counters on the player (`GetEnergy`,
    `Game.change_energy`), and "Pay {E}{E}" (or "Pay eight {E}") is a cost paid from them (`ActivatedAbility.energy`), so
    "Equip—Pay {E}{E}." works too (Inventor's Axe). Energy spent in other ways ("pay any amount of {E}") is not read yet.
  - Auras and Equipment that grant a triggered ability (`tests/test_granted_triggers.py`, #645): 'Enchanted creature has "Whenever this
    creature deals combat damage to a player, you may draw a card."' (Sixth Sense), and 'Equipped creature gets +1/+0, has "Whenever you
    cast a noncreature spell, this creature deals 1 damage to each opponent," and is a Wizard in addition to its other types.' (Black Mage's
    Rod). The quoted ability is read as a creature's own (`granted_triggers`), and the creature it is attached to hears it like its own
    (`Game._triggers_of`). Job select is living weapon with a 1/1 colorless Hero token, and For Mirrodin! (CR 702.163a,
    `tests/test_for_mirrodin.py`, #851) with a 2/2 red Rebel: Kemba's Banner, Dragonwing Glider and five more.
  - The Pauper decks one card short (`tests/test_pauper_near_complete.py`, #645): "This spell costs {1} less to cast for each card you've
    drawn this turn." and "The owner of target nonland permanent puts it into their library second from the top or on the bottom." (Deem
    Inferior, `Game.put_second_or_bottom`); "It doesn't untap during its controller's next untap step." after a tap (Sleep of the Dead,
    `Permanent.skips_next_untap`); Benevolent Blessing's protection "doesn't remove Auras and Equipment you control that are already
    attached to it" (`spares_your_attachments`); Extract a Confession sacrifices the greatest power "if evidence was collected"
    (`EachSacrifices.greatest_if_evidence`); "the sacrificed permanent's mana value" (Reckoner's Bargain). An additional cost's sacrifice
    now records the power, toughness and mana value of what it sacrificed on the spell, so Fling deals the sacrificed creature's power
    (it dealt 0 before). "Create a tapped 2/2 ... token" (Melded Moxite).
  - Standard's Izzet Spellementals deck (`tests/test_standard_izzet_spellementals.py`): Get Out's "Counter target creature or enchantment
    spell." and "Return one or two target creatures and/or enchantments you own to your hand." Sunderflock costs {X} less, "where X is the
    greatest mana value among Elementals you control" (`reduced_by_greatest`, The Great Henge's power reduction generalized), and "return
    all non-Elemental creatures to their owners' hands". Hydro-Man, Fluid Felon: "if Hydro-Man is a creature, he gets +1/+1" (the condition
    `source_is_creature`), and "Until your next turn, he becomes a land and gains "{T}: Add {U}."" (`Game.become_land_until_next_turn`:
    a Legendary Land with its abilities and that mana ability, which reverts in its controller's untap step like Karn's animation).
  - Standard's Azorius Control deck (`tests/test_standard_azorius_control.py`): "Power-up — {cost}: ..." is an activated ability that can
    be activated only once and costs its source's mana cost less if that entered this turn (`ActivatedAbility.power_up`; `Cost.minus`
    takes each colored symbol from the same color, else from the generic part, CR 601.2f). "Put a +1/+1 counter and an indestructible
    counter on Captain Marvel." Petrified Hamlet: "When this land enters, choose a land card name." (`ChooseCardName`), and "Lands with
    the chosen name have "{T}: Add {C}."" (the rules static `name_mana_c`).
  - Standard's Jeskai Artifacts deck, part two (`tests/test_standard_jeskai_artifacts.py`): "exile all artifacts and creatures with mana
    value 2 or less until this artifact leaves the battlefield" (`ExileAll.until_leaves`, Pinnacle Starcage), whose other ability puts
    what it holds into its owners' graveyards for good and makes a Robot for each (`PutLinkedExileIntoGraveyards`); "Sacrifice this
    artifact." as an effect. "Search your library for an artifact card with mana value equal to 1 plus the sacrificed artifact's mana
    value" (Repurposing Bay, Birthing Pod) reads the mana value the cost sacrificed (`StackItem.sacrificed_value`). A watch "with mana value
    3 or greater" (Simulacrum Synthesizer). The Irencrag becomes Everflame, Heroes' Legacy for good (`BecomeCard`, `Game.become_card`:
    the card it was is what leaves). "Harness The Mind Stone." marks it (`Permanent.harnessed`), and its "∞ — At the beginning of your
    end step, ..." is that trigger with the intervening "if CARDNAME is harnessed"; "exile up to one other target nonland permanent you
    control, then return that card" is a `Flicker` that may have no target.
  - Standard's Dimir Midrange deck (`tests/test_standard_dimir_midrange.py`): "It loses all abilities for as long as The Wondrous Wasp
    remains on the battlefield." after a Tap, and Tishana's Tidebinder's "that permanent loses all abilities for as long as this creature
    remains on the battlefield" set `Permanent.loses_abilities_while` (`Game.strip_while`); the board view counts it stripped while
    that source is on the battlefield. "Counter (up to one) target activated or triggered ability." is `CounterAbility`, whose target is
    any ability on the stack. Wan Shi Tong: "put X +1/+1 counters on him. Then draw half X cards, rounded down." and "put a +1/+1 counter
    on Wan Shi Tong and draw a card." Teamwork N (We Say Thee Nay!): after the mana is paid, its caster may tap untapped creatures with
    total power N or more (`StackItem.teamwork`), and the counter asks {4} instead of {2} (`Counter.unless_teamwork`).
  - Disturb (`tests/test_disturb.py`): `Disturb {cost}` on the front of a transforming card is the action `Cast with disturb: <card>`,
    offered for a card in your graveyard at the back face's usual timing. The back face is cast (`whole` is the card, as with
    Aftermath) for the disturb cost as a `GraveyardCast("Disturb", cost, exile_after=True)`, so a countered or fizzled spell is exiled; a
    permanent enters as the back face (`transformed_from` the card) and "If CARDNAME would be put into a graveyard from anywhere, exile
    it instead" (`Replacements.graveyard_self`) exiles it when it leaves. Not understood: the back faces whose own abilities have no
    template yet (Dennick, Mirrorhall Mimic, Brine Comber, and others).
  - Warp (`tests/test_warp.py`): `Warp {cost}` is an alternative cost (`AlternativeCost.warp`), offered only when casting from the
    hand. A creature cast for it is exiled as the next end step begins (`Game._warp_exile`) and its owner may then cast it from exile
    (`exile_play`) from a later turn, for its full mana cost. "Creature or artifact" is a watch kind for entering and dying (a non-creature
    artifact that goes to a graveyard is announced as dying), and "..., if you've gained N or more life this turn" is read after the effect.
    Not understood: Warp costs that are not mana (Timeline Culler), Warp-Strike, and the other abilities of the Warp cards that have no
    template yet (Memorial Team Leader, Starwinder, Quantum Riddler, ...).
  - Gift (`tests/test_gift.py`): "Gift a card / a Treasure / a Food / a tapped Fish / an Octopus / an extra turn" asks as the spell is
    cast whether to promise it (`Game._choose_gift`: the first option is no gift, then one per opponent; only offered when what a
    promised gift adds can be done). A promised gift is a kick that costs nothing (`kicked` is 1), so the card's text is read
    with "the gift was promised" as "this spell was kicked": `IfKicked` adds an effect (with its targets), `KickedReplaces` stands in for
    the effect before it ("instead ..."), `IfNotKicked` is "if the gift wasn't promised". The opponent gets the gift before the spell's
    other effects, or as a permanent enters (`Game._give_gift`). Not understood: "that creature's controller", a promised gift inside a
    sentence ("... if the gift was promised."), "instead" with two cards from a graveyard, Kitnap, Octomancer, Starforged Sword.
  - Leftover templates (`tests/test_leftovers_4.py`): delirium (four card types in your graveyard, as a static and as an activation
    condition), "is equipped", "each player has N or less life", "you didn't cast a spell this turn", lords for two tribes ("Wolves and
    Werewolves"), tapping an untapped creature of a given type as a cost, "you attack with three or more creatures", "the end step" and
    "When ... dies" wordings, a sacrifice of the creature with the greatest power, "return two target ... cards", the Gift damage to
    that creature's controller, and a dead creature coming back transformed at the next end step.
  - `effects.py` is now the `infernal_machine/effects/` package, one module per purpose (`common`, `targets`, `outcomes`,
    `statics`, `costs`, `triggers`, `activated`, `mana`, `spells`), each importing only from the ones before it; `from
    infernal_machine.effects import ...` still works, so the game and the tests did not change. Every reader gives the same
    answer for all 32,115 cards as before the split.
  - Mana payment left `game.py` for `infernal_machine/payment.py` (#284), the way combat did: `ManaPayer` holds which permanents can
    make which mana, what pays a cost, and tapping them (with `ManaSource` and `Payment`). `Game` keeps thin methods that call it
    (`_pay_cost`, `_mana_sources`, `_spend_mana`), so the effects and the tests did not change. Casting followed in
    `infernal_machine/casting.py`: `Caster` holds the ways to cast a spell, its costs and options (kicker, buyback, gift, modes,
    X), its targets and putting it on the stack; names that stay in `game.py` (the prompts, `StackItem`, the card helpers) are
    reached as `g.NAME`, so either module can be imported first.
  - Events are a registry (`effects/events.py`): each "Whenever ..." an ability can wait for is declared once, with its rules
    text and, for the ones the game announces to a player's permanents, the occurrence that sets it off and who hears it
    (the player or each opponent). The game says what happened (`Game.happened("discarded", seat)`) and every event declared
    for it fires, so a new event for an occurrence the game already announces needs only a declaration. An event the game
    does not declare is an error, not a trigger that silently never fires; `tests/test_events.py` checks that every declared
    event is announced somewhere and every announcement names a declared event.
  - Rooms: one card with two doors. Either door is cast from the hand (the card itself is the front door, `alternate` the back); the Room
    enters as one permanent that reads as only its unlocked doors (`room_view`; the whole card waits in `real_card` and goes to the
    graveyard whole). "When you unlock this door, ..." triggers for that door only, as it enters and when a locked door is unlocked by
    paying its mana cost (`Unlock: ...`, a sorcery-speed special action). Eight of the 28 Rooms play so far; the others wait on manifest
    dread, stun counters and the like. Also read now: "deals N damage to target creature an opponent controls", enchantment creature tokens,
    and "a +1/+1 counter on each of up to two target creatures".
  - Hullbreaker Horror: "return target spell you don't control to its owner's hand" (a spell kind that names whose it is, like the rest of the
    spell targets), so its "choose up to one" mode trigger reads; a mode with nothing to aim at is not offered.
  - Sylvan Library: each seat remembers the cards it drew this turn (`drawn_cards`); at the draw step the player may draw two more, then
    chooses two of the cards drawn this turn (the draw step's own card too) and for each pays 4 life (not at 4 or less) or puts it on top
    of the library.
  - Urza's Saga: a chapter that says 'This Saga gains "..."' (`GainsAbility`) adds the line to the permanent's text for as long as it stays
    (the card goes back to the graveyard as printed; a gained "{T}: Add {C}." also tells a land what it makes), and "search for an
    artifact card with mana cost {0} or {1}, put it onto the battlefield" (read as mana value 1 or less). A land with no mana of
    its own is no longer a mana source.
  - Teferi's Protection: on top of the Ring's player protection, "your life total can't change" until your next turn
    (`Seat.life_locked`; `change_life` does nothing while it holds), "all permanents you control phase out" (the existing phasing,
    with what is attached), and a spell's own "Exile CARDNAME." sentence (it is exiled instead of going to the graveyard).
  - The One Ring: "you gain protection from everything until your next turn" (`Seat.protected`: nothing can target the player, damage
    to them is prevented, and it ends when their next turn begins), only "if you cast it" (`Permanent.cast`; a copy of the spell is not
    a cast). A "for each" amount in a later clause is now worked out when that clause is done, so "put a burden counter on it, then
    draw a card for each burden counter on it" draws for the counter just put there.
  - One filter grammar (`filters.py`): targets, mass effects, searches, graveyard returns, watching triggers and cost
    reductions all name a kind of card ("black creature", "nonland, nontoken permanent an opponent controls", "creature card with
    mana value 3 or less", "R|G"), and they all read it with `parse_filter` instead of four separate matchers. A "permanent" is
    now a card with a permanent type, so an instant no longer counts as one.
  - Rules-changing statics (#204), read from the permanent's own text:
    - "Creature spells you control can't be countered" / "Spells you control can't be countered": a counterspell does nothing
      to them.
    - "You may cast spells / creature spells / sorcery spells / Spirit spells as though they had flash": castable at instant
      speed by its controller.
    - "Your opponents can't cast spells during your turn" / "... during combat"; "Each player can't cast more than one spell each
      turn" / "You can't cast more than one spell each turn"; "You can't cast creature spells" / "noncreature spells".
    - "Activated abilities of artifacts can't be activated" (Stony Silence), including their mana abilities; Grand Abolisher
      ("During your turn, your opponents can't cast spells or activate abilities of artifacts, creatures, or enchantments"),
      where a land's mana ability is not stopped.
    - "Each land is a Swamp / Forest in addition to its other land types" (Urborg, Yavimaya, for every player's lands) and "Lands
      you control are every basic land type" (Dryad of the Ilysian Grove): the land can also tap for that color. Only plain
      basic-style lands get the extra mana; a land that is already special (a painland's pain, a filter land, a bounce land) and
      conditions that look for a Swamp are not changed. Not read: "Enchanted land is a Swamp", "pay {2} more to cast it with
      flash", "each opponent can cast spells only at sorcery speed" (Teferi, Time Raveler).
  - Panharmonicon and Yarok: a triggered ability of a permanent you control that triggers because an artifact or creature
    (or any permanent) entered triggers an additional time; each such permanent adds one. Both the entering
    permanent's own "When this enters" and watching "Whenever another creature enters" abilities count.
    "This ability triggers only once each turn" still holds.
- **Copying:**
  - Clone: "You may have this creature enter the battlefield as a copy of any creature on the battlefield." (also
    "a creature you control", and artifacts, enchantments or lands). It is decided as it enters, with a "Don't copy
    anything" choice, so the copy's enters abilities trigger. A copy has the other card's printed characteristics,
    not its counters or damage; a copy of a token isn't a token. It goes to the graveyard as the Clone card.
    Bots copy the biggest creature. What it may copy is a kind ("any creature", "any nonland permanent", "any artifact or
    enchantment", "a creature you control", "a creature an opponent controls", "a creature you control with power 4 or
    greater", "enter tapped as a copy of any land": tapped when it is a copy), or a card: "any creature card in a graveyard"
    (Body Double, Echoing Deeps; the card stays where it is, unless the line ends "When you do, exile that card.": Superior
    Spider-Man's Mind Swap, an ability word the line may start with), "any permanent that entered this turn" (Sakashima's Protege),
    "any creature on the battlefield with mana value less than or equal to the amount of mana spent to cast CARDNAME"
    (Mockingbird). The "except ..." clause is a list of changes
    (`CopyChanges`, shared with token copies): it isn't legendary (also "if that permanent is legendary"), N/N, a type or a
    color in addition to its other types, "it's an artifact", "it's legendary and snow in addition to its other types",
    "it's a 4/4 black Zombie" (that color and creature type and no other), "its name is CARDNAME" (the copy keeps the clone's own
    name, as Superior Spider-Man does; "he's a 4/4 Spider Human Hero in addition to his other types" is read with its pronouns),
    keywords, a quoted ability (only one the engine
    understands), "an additional +1/+1 counter if it's a creature" (also two), "an additional loyalty counter if it's a
    planeswalker", X additional counters. Any other clause (a new name, "loses all other card types", "doesn't copy its
    color", conditional abilities) leaves the line unsupported. Phantasmal Image, Spark Double, Vesuva, Glasspool Mimic,
    Malleable Impostor, Phyrexian Metamorph, Altered Ego, Machine God's Effigy, Moritte of the Frost.
  - **Copy a spell, batch 1 (#659):**
    - Jin-Gitaxias, Progress Tyrant: "Whenever you cast an artifact, instant, or sorcery spell" is a cast watch for any of the three. Its copy of an artifact spell becomes a token. Its "counter that spell" for an opponent's spell keeps "This ability triggers only once each turn."
    - Kitsa, Otterball Elite: "Activate only if Kitsa's power is 3 or greater." is the condition `source_power_at_least`, checked against the creature's power at the time.
    - Storm of Saruman: "copy it, except the copy isn't legendary" (`CopyTriggeringSpell.changes`), so a legendary permanent spell's token copy can stay beside the original.
  - **Copy a spell, batch 2 (#659):**
    - Wild Ricochet: "You may choose new targets for target instant or sorcery spell." is `ChangeTarget` (each target may stay). "Then copy that spell." copies the spell it just targeted (`CopyPreviousTarget`), and its copy may get new targets.
    - Bonus Round: "Until end of turn, whenever a player casts an instant or sorcery spell, that player copies it and may choose new targets for the copy." The copy belongs to the caster, not to Bonus Round's controller (`CasterCopiesSpell`).
    - Sword of Wealth and Power: in its combat damage trigger, "When you next cast an instant or sorcery spell this turn, copy that spell." is about that next spell, not the creature.
  - **Copy a spell, batch 3 (#659):**
    - Krark, the Thumbless: "flip a coin. If you lose the flip, ... If you win the flip, ..." keeps both results (`FlipCoin.otherwise`). "return that spell to its owner's hand" (`ReturnTriggeringSpellToHand`) and "copy that spell, and you may choose new targets for the copy" are about the spell cast.
    - Zada, Hedron Grinder: "that targets only Zada" is the same watch as Mirrorwing Dragon's "that targets only this creature". "copy that spell for each other creature you control that the spell could target. Each copy targets a different one of those creatures." makes the copies Zada's controller's (`CopyForEachOtherCreature`).
    - Expansion // Explosion: "Copy target instant or sorcery spell with mana value 4 or less." A bigger spell is not a legal target.
  - **Copy a spell, batch 4 (#659):**
    - Pyromancer's Goggles and Primal Wellspring: "{T}: Add {R}. When that mana is spent to cast a red instant or sorcery spell, copy that spell and you may choose new targets for the copy." is the mana-spent rider Study Hall uses, with a copy instead of a scry (`ManaSpentTrigger.copy`). The copy is made only when that permanent was tapped to pay for the spell; mana floated earlier does not count.
    - Primal Amulet: "Then if there are four or more charge counters on it, you may remove those counters and transform it." (`MayRemoveCountersTransform`; "there are N or more ... counters on it" is the source-counters condition).
    - Sunken Palace (its mana also copies an ability) is not read yet.
  - **Copy a spell, batch 5 (#659):**
    - Nalfeshnee: "Whenever you cast a spell from exile" is a cast watch for spells cast from exile (foretold and plotted ones too). Its "If it's a permanent spell, the copy gains haste and "At the beginning of the end step, sacrifice this permanent."" changes only a permanent spell's copy (`CopyTriggeringSpell.permanent_changes`). "sacrifice this permanent" is read like "sacrifice this creature".
    - Twinning Staff: "If you would copy a spell one or more times, instead copy it that many times plus an additional time." is the rules key `twinning`. Each copying gets one more copy for each Staff its controller has, which may have new targets: a storm of 2 makes 3 copies, not 4 (`Game.copy_spell`'s `extra`).
  - **Copy a spell, batch 6 (#659):**
    - Chain of Smog: "That player may copy this spell and may choose a new target for that copy." The player it targeted may copy it (`CHAIN_COPY_PROMPT`), and so on down the chain.
    - Chain of Vapor: "Then that permanent's controller may sacrifice a land of their choice. If the player does, they may copy this spell ..." The controller of the permanent returned (as it left) sacrifices a land for the copy.
    - The question's options are "No" then "Yes", and the bot always answers No, so a chain between bots (or with any player who takes the first option) always ends.
    - Wondrous Crucible: "mill two cards, then exile a nonland card at random from your graveyard. Copy it. You may cast the copy without paying its mana cost." With no nonland card there, nothing is exiled.
  - **Copy a spell, batch 7 (#659):**
    - Wandering Archaic: "they may pay {2}. If they don't, you may copy that spell." reads like "that player may pay {2}. If the player doesn't, ..."; a "you may" after it stays optional. The copy is the Archaic's controller's.
    - Explore the Vastlands: "Each player looks at the top five cards of their library and may reveal a land card and/or an instant or sorcery card from among them. Each player puts the cards they revealed this way into their hand and the rest on the bottom of their library in a random order." (`EachLooksTakesLandAndSpell`) and "Each player gains 3 life."
  - "Copy target instant or sorcery spell (you control). You may choose new targets for the copy." The copy goes on
    the stack above the spell and resolves first. It isn't cast (no cast triggers) and isn't a card, so it vanishes
    instead of going to the graveyard, even if countered. With the second sentence its controller picks targets
    again (the old ones are still choices); without it the copy keeps them.
    "..., then return it to its owner's hand." (Narset's Reversal) copies first, then the spell leaves the stack for its
    owner's hand without resolving. "Whenever you cast a Faerie or Wizard permanent spell, copy it." (Archmage of Echoes):
    a watch for either of two types and a permanent; the copy of a permanent spell becomes a token. The target may also be a
    "creature spell you control" (Double Major: "except it isn't legendary if the spell is legendary" is an except clause
    applied to the copy) or a "permanent spell you control" (Lithoform Engine), an "activated or triggered ability you
    control" (Lithoform Engine) or an "instant spell, sorcery spell, activated ability, or triggered ability" (Return the
    Favor). "..., except that the copy is red." (Fork) makes the copy that color only. "If this spell was cast from a
    graveyard, copy that spell twice instead." (Increasing Vengeance) looks at how the copying spell was cast. "Whenever you
    cast an instant or sorcery spell, you may pay {3}. If you do, copy that spell." (Mirari, Riku of Two Reflections) asks
    on resolution. "When you cast your next instant or sorcery spell this turn, copy that spell." (Doublecast, Teach by
    Example, Galvanic Iteration) is Pigment Wrangler's delayed copy in other words. "Whenever you cast an instant or sorcery
    spell, copy it for each other instant and sorcery spell you've cast before it this turn." (Thousand-Year Storm) counts
    the instants and sorceries in this turn's cast log before the one being cast.
  - Abilities: "Whenever you activate an ability, if it isn't a mana ability, you may pay {2}. If you do, copy that ability.
    You may choose new targets for the copy." (Rings of Brighthearth; also "of an artifact" for Kurkesh, and Illusionist's and
    Battlemage's Bracers for the equipped creature's). The game raises "activated" for every activated ability that uses the
    stack (loyalty abilities included; mana abilities are paid with, not activated). "{2}, {T}: Copy target triggered ability
    you control. You may choose new targets for the copy." (Strionic Resonator; "twice ... the copies" for Mister Fantastic)
    targets a triggered ability of yours on the stack. A copy of an ability keeps its X and (unless new targets are chosen) its targets.
  - Token copies are one sentence shape, "Create a token that's a copy of <what>(, except <changes>).", for every <what> the
    engine can find: "target <permanent kind>" ("another target ...", "target nonlegendary creature you control"), "target
    creature card in your graveyard" (Feldon of the Third Path; the card stays), "it" / "that creature" / "that artifact" /
    "that card" (the permanent that set a trigger off, still there or not; Flameshadow Conjuring, Mirrorworks, Riku), "this
    creature" / CARDNAME / "this Equipment" (the source; Splinter Twin's granted ability), "equipped creature" / "enchanted
    artifact" (Helm of the Host), and "For each token (artifact, creature) you control, create a token that's a copy of that
    permanent." (Second Harvest). "Two tokens that are copies of" makes two. The sentences that may follow are riders folded
    into it: "It gains haste." / "That token gains haste." / "Those tokens gain haste." (the copy keeps haste), "It gains haste
    until end of turn.", "Sacrifice it (that token, them) at the beginning of the next end step." (Kiki-Jiki, The Fire
    Crystal) and "Exile it (that token, those tokens) at the beginning of the next end step." (Flameshadow Conjuring,
    Felhide Spiritbinder). "(You may) exile it. If you do, create a token that's a copy of that creature, except ..." after a
    creature dies (Nightmare Shepherd, Hofri Ghostforge) exiles the card from the graveyard first and copies it only if that
    worked; Hofri's copy sends the exiled card back when it leaves. "Exile target creature card from a graveyard. Create a
    token that's a copy of it, except it's a 4/4 black Zombie." (The Scarab God) is the exile with a copy of what it exiled.
    Populate was added earlier.
- **Control change:** "Gain control of target creature." (permanent), "Gain control of target creature until end of turn.
  Untap that creature. It gains haste until end of turn." (Threaten), and Control Magic ("Enchant creature. You
  control enchanted creature."). The permanent moves to the new controller's battlefield, is summoning sick for
  them (haste fixes that), and leaves combat. Its owner doesn't change, so it goes to its owner's graveyard if it
  dies. Threaten's effect ends in the cleanup step; Control Magic's ends as soon as the Aura stops being
  attached or leaves, and the creature goes back to whoever controlled it before. A lone "Untap that creature."
  isn't understood. Bots aim Control Magic at an opponent's creature.
  Its "It gains haste" gives the creature taken haste (`_ItGains` folds into `GainControl`, #843; it used to give it to the spell).
  Four threaten cards add a sentence of their own (`tests/test_threaten_riders.py`): Goatnap's "If that creature is a Goat, it also
  gets +3/+0 until end of turn." (`PumpThatIfType`, a type an Aura gives counting), Bond of Passion's "CARDNAME deals 2 damage to any other target." (not a target
  the spell already chose, `Damage.not_chosen`), In Thrall to the Pit's "If this spell was kicked, sacrifice that creature at the
  beginning of the next end step." (`SacrificeThatAtEndIfKicked`) and Pack's Betrayal's "If you control a Wolf or Werewolf, scry 2."
  Three more (`tests/test_threaten_equipment_treasure.py`): Price of Loyalty's "If mana from a Treasure was spent to cast this spell,
  that creature gets +2/+0 until end of turn." (`PumpThatIfTreasure`, `StackItem.treasure_mana`), Awaken the Sleeper's "If it's
  equipped, you may destroy all Equipment attached to that creature." (`Game.may_destroy_equipment_on`) and Unexpected Request's "You
  may attach an Equipment you control to that creature. If you do, unattach it at the beginning of the next end step."
  (`Game.attach_equipment_until_end_step`). Caught Red-Handed's "Suspect it." suspects the creature it took (below).
- **Suspect** (`tests/test_suspect.py`, #874, CR 701.60): a suspected creature (`Permanent.suspected`, set by `Game.suspect`) has menace
  and "can't block" (`Game.has_keyword`) until it leaves the battlefield; it can't become suspected again. Read: "Suspect it." after a
  target (Caught Red-Handed; It Doesn't Add Up, the creature it returned), "When this creature enters, suspect it." (the creature itself:
  an "it" with no target before it is the source), "When this Aura enters, suspect enchanted creature." and "Suspect up to one target
  creature." (Reasonable Doubt). Asking whether it is suspected: Repeat Offender's "If this creature is suspected, put a +1/+1 counter
  on it. Otherwise, suspect it.", Agrus Kos's "choose up to one target creature. If it's suspected, exile it. Otherwise, suspect it.",
  Rubblebelt Braggart's "Whenever this creature attacks, if it's not suspected, you may suspect it." (an intervening "if", CR 603.4) and Eliminate the Impossible's "If
  any of them are suspected, they're no longer suspected." (its opponents' creatures). "suspected" is a state a target kind can ask for
  (Deadly Complication's "target suspected creature you control. You may have it become no longer suspected."); an ability's sacrifice
  cost records whether the creature was suspected (Agency Coroner's "If the sacrificed creature was suspected, draw two cards instead.",
  `StackItem.sacrificed_suspected`); Presumed Dead's granted "When this creature dies, return it to the battlefield under its owner's
  control and suspect it." (`GrantReturnSuspected`).
- **Vehicles:** "Crew N" is an ability at instant speed: tap untapped creatures you control, one at a time, until their
  total power is N or more (summoning-sick creatures can crew, the Vehicle can't crew itself). Until end of turn the
  Vehicle is an artifact creature, with its printed power and toughness, so it can attack (not the turn it arrived)
  and block, and it dies like a creature. It goes back to being a plain card at end of turn or when it leaves. It
  can't be crewed twice in a turn, and bots crew whenever they can.
- **Sagas:** "I — ...", "II — ..." and "I, II — ..." chapters. A Saga enters with a lore counter and its
  chapter I triggers; each of its controller's turns, after the draw step, it gets another and the matching chapter
  triggers. Once the last chapter's ability has resolved it is put into the graveyard. A Saga is all or nothing: if
  any chapter isn't understood it has none, and the report lists its lines.
- **Protection:** "Protection from red" (and "from red and from blue"), printed or given by Equipment, an Aura, a
  static ability, or "gains protection from red until end of turn". The protected permanent can't be targeted,
  damaged, blocked, enchanted or equipped by the source. What counts about the source is its colors, its card types
  and whether it is monocolored, multicolored or colorless, so these work too: "protection from everything", "from
  all colors", "from monocolored" / "multicolored", "from creatures" / "artifacts" / "enchantments" / "instants" /
  "sorceries" / "planeswalkers". Protection from creatures stops creatures blocking it and creature damage and
  abilities, but not a Bolt. An Aura or Equipment of a type it is protected from falls off. A spell that targeted it
  before it gained protection fizzles.
  - **"Protection from the color of your choice"** (Mother of Runes, Gods Willing), as "Target creature (you
    control) gains protection from the color of your choice until end of turn" or "This creature gains ...": the
    controller picks one of the five colors as it resolves. Bots take the first (white).
- **Ward:** when an opponent's spell or ability targets a warded permanent, a ward trigger goes on the stack and the
  spell or ability is countered unless its controller pays. The cost can be mana ("Ward {2}"), life ("Ward—Pay 3
  life."), discarding ("Ward—Discard a card.") or a mix ("Ward—{1}, Pay 2 life."); if they can't pay they aren't
  asked, and bots always pay when they can. Ward can also be given: "Other creatures you control have ward {1}",
  "Equipped creature has ward {2}". You can't ward yourself. Not supported: tapping or sacrificing as a ward cost.
- **Exile until it leaves:** Oblivion Ring, Banishing Light and Fiend Hunter exile a permanent, and when the source
  leaves the battlefield for any reason the exiled card comes back under its owner's control as a new permanent
  (summoning sick, without counters or attachments, and its "enters" abilities happen again). Tokens exiled this way
  are gone for good, and a commander that went to the command zone instead isn't returned. If the source has left
  by the time the exile ability resolves, nothing is exiled. "Another target" can't be the source itself.
- **Flicker and delayed returns:** "Exile target creature you control, then return it to the battlefield under its
  owner's (or your) control" (Cloudshift, Ephemerate) brings it back at once; "Exile target creature. Return it to the
  battlefield under its owner's control at the beginning of the next end step" (Flickerwisp's "another target
  permanent" too) or "...to its owner's hand at the beginning of the next end step" waits. It comes back as a new
  object with no counters, summoning sick, and its enters triggers happen again. A token is gone for good. Cast
  during the end step itself, the card waits for the next turn's end step.
- **Exiling a spell:** "Exile target (kind of) spell." and "Counter target spell. If that spell is countered this way,
  exile it instead of putting it into its owner's graveyard." The spell goes to its owner's exile, not the graveyard.
- **Exile, then play it:** "Exile the top card (or N cards) of your library. You may play it this turn" and
  "...Until the end of your next turn, you may play those cards." The cards sit in exile and show up as "Cast from
  exile: ..." and "Play land from exile: ..." until the permission ends (a land uses your land drop; each card can
  be played once). "Your next turn" is the next turn that comes round to you in normal order. Without "you may play",
  "Exile the top N cards" just exiles them. Bots play exiled cards like cards in hand.
- **Modal spells:** you choose the modes as you cast. Only modes that have a legal target are offered, a mode can't
  be chosen twice, and "one or both" / "one or more" let you stop with "Done choosing modes" once you have enough.
  Chosen modes happen in the order printed. If any mode isn't supported, the whole card is unsupported, and the
  report lists the mode.
  - **Confluence** ("Choose three. You may choose the same mode more than once."; "Choose up to four" for Moment of
    Reckoning): you make that many picks, and a mode may be picked again. A mode with no legal target is not offered,
    but one possible mode is enough to fill all the picks; each pick chooses its own targets. "Choose X" and the
    pawprint Seasons ("worth of modes") are not read.
  - **Pawprint modes** ("Choose up to five {P} worth of modes. You may choose the same mode more than once.", a Season): each
    mode costs the pawprints written before it; you keep picking until the five are spent or you say "Done choosing modes", and a
    mode that no longer fits is not offered. Season of Gathering, Season of Loss and Season of Weaving work ("Choose artifact or
    enchantment. Destroy all permanents of the chosen type.", "Choose an artifact or creature you control. Create a token that's a
    copy of it.", "Draw a card for each creature that died under your control this turn.", "Exile target nonland permanent. Its
    controller draws a card.", "Return target permanent card with mana value 3 or less from your graveyard to the battlefield with an
    indestructible counter on it." for Season of the Burrow); Season of the Bold (a delayed trigger) is not read, and neither is
    "Choose X". A creature with a keyword counter (flying, indestructible, lifelink ...) has that keyword (CR 122.1b).
  - **Spree** ("+ {1}{U} — Counter target spell."): you choose one or more modes, each once, and pay the mana cost plus the cost of every mode you chose; a mode you could not pay for on top of the ones already chosen is not offered, and the modes happen in printed order (CR 702.172). It works for a card whose every mode is read: Three Steps Ahead, Insatiable Avarice, Explosive Derailment, Phantom Interference and Unfortunate Accident. The others wait on one mode each (Return the Favor copies an ability, Requisition Raid puts a counter on each creature "target player controls", Shifting Grift exchanges control ...).
  - **Entwine {cost}:** offered (yes or no) when every mode has a target and the extra cost can be paid; paying it
    does all the modes. **Escalate {cost}:** each mode beyond the first adds the cost, and a mode that would cost
    more than the caster has isn't offered. Only mana costs are understood ("Escalate\u2014Discard a card" leaves
    the card unsupported). Bots always entwine when they can, and keep adding modes while they can pay.
  - **Modal triggers and abilities** ("When this creature enters, choose one \u2014", "{T}: Choose one \u2014"): the
    modes are chosen when the ability goes on the stack, before its targets. It isn't put on the stack if no
    mode has a legal target (and can't be activated at all). One mode that isn't understood leaves the whole
    ability unsupported.
- **Zones:** bounced permanents go to their owner's hand, and tokens stop existing. A commander headed for the
  hand can go to the command zone instead. Cards keep their owner: a creature you reanimate from an opponent's
  graveyard enters under your control, but goes back to their graveyard when it dies. Graveyard targets are
  checked again on resolution, and a spell with no legal graveyard target can't be cast.
- **Land ramp:** the player picks each land from the matching cards in their library ("basic land", or lands
  with the listed land types, which includes non-basic lands like Steam Vents for "Island or Mountain"),
  then the library is shuffled. Lands put onto the battlefield trigger landfall. A land put into the hand is
  revealed when the card says so.
- **Extra turns, monarch and goad:**
  - Extra turns go to the player who asked, right after the current turn; the latest one asked for goes first,
    and regular turn order then carries on from where it was.
  - The monarch draws a card at their end step. Combat damage dealt to the monarch by a creature makes that
    creature's controller the monarch. If the monarch loses, the active player becomes monarch.
  - **The initiative:** "You take the initiative" makes you venture into the Undercity (`undercity.py` has the
    rooms: Secret Entrance, Forge, Lost Well, Trap!, Arena, Stash, Archives, Catacombs, Throne of the Dead
    Three). You also venture at your upkeep while you hold it, and combat damage to the holder from a creature
    takes it (each hit is checked on its own, so two players' creatures hitting at once give it to the first
    one resolved). If the holder loses, the active player takes it. Each room's ability goes on the stack and
    uses the normal targeting, so the player chooses targets and the next room (when there are two exits);
    leaving the last room completes the dungeon and the next venture starts over. The Throne's creature enters
    with three +1/+1 counters and hexproof until its controller's next turn begins. Bots take the first exit and
    put the Forge's counters on their own creature. "Whenever you take the initiative" and "if you have the
    initiative" aren't understood.
  - **Voting:** "Starting with you, each player votes for X or Y" (and, for Council's Judgment, for a nonland
    permanent you don't control), with the card's own outcome: "For each X vote, ..." (Tivit),
    "If X gets more votes [or the vote is tied], ..." (Plea for Power), or "Exile each permanent with the most votes
    or tied for most votes". The vote goes round in turn order starting with the caster, and every vote is public.
    Only outcomes that need no target are understood, and a vote with no outcome is ignored with its card. Bots
    vote against an opponent's permanent, and for the first word otherwise. Capital Punishment's two-part
    outcome ("Each opponent sacrifices a creature for each death vote and discards a card for each taxes vote") is
    two per-vote outcomes; the second part takes the first's subject if it has none.
  - An additional combat phase goes right after the current phase (after combat ends, if it comes from inside
    combat), with an additional main phase after it if the card says so. Cast before combat, it simply gives
    you two combats, and creatures tapped in the first can't attack in the second.
  - A goaded creature must attack each combat if able, and not the goader if another opponent can be attacked.
    It lasts until the goader's next untap step. "Goad all creatures you don't control" goads every creature
    each opponent controls.
  - "Whenever you become the monarch" and "Whenever an opponent becomes the monarch" trigger only when the
    monarch actually changes.
  - "... unless that player pays {N}": the player who cast the spell or drew the card is asked whether to pay
    when the trigger resolves, and is only asked if they can. Understood only for effects that need no target
    (draw, create a token, gain or lose life).
- **Scry, surveil and mill:** scrying and surveilling look at the top cards one at a time and choose to keep
  each on top or put it on the bottom (scry) or into the graveyard (surveil). When two or more stay on top the
  player is asked which goes on top next (bots keep the order). Only the scrying player sees the cards. Surveil's graveyard cards are public. Milling
  more cards than the library holds just mills what's there, and the player loses on their next draw.
- **Discard:** the player discards the cards they choose, unless it says "at random" (then nobody is asked) or
  "their hand" (all of it goes, in order, and nobody is asked). Discarding more cards than the hand holds just
  empties it, and every discard is public. Thoughtseize-style effects reveal the hand to everyone, then the
  caster picks from the cards that fit ("nonland", "noncreature, nonland", "mana value 3 or less"); if none fit,
  the hand is only revealed. The three sentences are understood only together. Bots discard their worst card
  (a land if more than half the hand is lands, otherwise the most expensive spell), and take the most expensive
  card they can see; cards from an opponent's hand they don't know count as worth nothing. Not understood: "Discard
  a card, then ..." followed by anything but a draw, "whenever you discard", madness, and discarding "that many".
- **Library and mana tricks:** Chaos Warp ("The owner of target permanent shuffles it into their library, then reveals the top
  card. If it's a permanent card, they put it onto the battlefield": the owner shuffles and reveals, a token just
  vanishes, an Aura stays on top), Sensei's Divining Top ("{T}: Draw a card, then put this artifact on top of its
  owner's library"), and Mana Drain (the {C} equal to the countered spell's mana value, X included, arrives at the
  beginning of your next main phase and is lost at the end of it).
- **Keywords:**
  - **Prowess:** whenever you cast a noncreature spell, +1/+1 until end of turn.
  - **Shadow:** it can block or be blocked only by creatures with shadow. **Skulk:** it can't be blocked by creatures
    with greater power. **Devoid** is accepted: the card data already has no color.
  - **Changeling** (and the older "this card is every creature type"): the card's type line lists every creature type
    (`infernal_machine/creature_types.py`, from Scryfall's catalog), so a Goblin lord, a trigger that watches Goblins and a
    tribal attack restriction all see it. Players are shown "every creature type". A type added by a later set is missing
    until it is added to that list. Not read: giving or taking away creature types (Maskwood Nexus, Amoeboid Changeling).
  - **Fear:** only artifact and black creatures can block it. **Intimidate:** only artifact creatures and creatures that share a
    color with it. **Horsemanship:** only creatures with horsemanship. **Islandwalk, Swampwalk, Mountainwalk, Forestwalk and
    Plainswalk:** it can't be blocked while the defending player controls a land of that type (snow and nonbasic landwalk are
    not read). A printed "This creature can't be blocked." works like the granted one.
  - **Blocking limits** read from the creature's own text: "can't be blocked by creatures with power N or less / greater" (by
    the blocker's current power), "by artifact creatures", "by Walls", "by blue creatures" (any color), "by creatures with
    flying"; "can't be blocked except by black creatures" / "by creatures with flying"; "can't be blocked by more than one
    creature" (further blockers are not offered the block); "can't be blocked except by three or more creatures" (fewer
    blockers than that and it is unblocked instead, as with menace); "can't block creatures with power N or greater"; and
    "can't block and can't be blocked". The group forms ("each creature you control can't be blocked by more than one
    creature") and the activated "{1}{G}: can't be blocked this turn" forms are not read.
  - **"You may have this creature assign its combat damage as though it weren't blocked."** (Thorn Elemental and eight others,
    `tests/test_as_unblocked.py`, #846, CR 510.1c): when it is blocked, its controller is asked (`AS_UNBLOCKED_PROMPT`, Yes or No); yes,
    all its damage goes to the player or planeswalker it attacked and none to the blockers, which still deal theirs. Lost abilities: not
    asked.
  - **"This creature can block an additional creature each combat."** (Ghastbark Twins and nine others,
    `tests/test_extra_blocks.py`, #836, CR 509.1a): its controller is asked again after its first block, about the other
    attackers; a creature blocking several divides its damage among them, lethal to each in the order its controller picks and the
    rest to the last (CR 510.1d); "whenever this creature blocks" is heard once; "all creatures able to block this creature do so"
    binds each block it has (CR 509.1c). Lost abilities: one block.
  - **Flanking:** when it is blocked, each blocker without flanking gets -1/-1 until end of turn (done as the blockers are
    set, not from a trigger on the stack). **"All creatures able to block this creature do so."** forces every untapped
    creature that can block it to, and they are not asked about other attackers. **"{2}{U}: This creature can't be blocked
    this turn."** and **"Target creature can't block this turn."** (as an ability, a spell or an enters trigger) last until end
    of turn. Not read: "can't block this creature" (only one attacker), "up to two target creatures can't block", and "target
    creature with power N or less can't be blocked".
  - **Being blocked:** "Whenever this creature becomes blocked, ..." goes on the stack once the blockers are set, with the
    player attacked as "defending player" and the number of blockers past the first. **Bushido N** (+N/+N when it blocks or
    becomes blocked), **Afflict N** (the defending player loses N life) and **Rampage N** (+N/+N for each blocker past the
    first) use it, and so does "blocks or becomes blocked, ..." in the card's own words. **"This creature must be blocked if
    able."**: its defender picks one untapped creature that can block it (no question if only one can), and a creature
    blocks only one attacker. Not read: "becomes blocked by a creature" and "blocks a creature" (they need to know which
    creature), and "defending player discards a card".
  - **"This creature attacks each combat if able.":** the creature is never offered "Don't attack"; its controller still
    picks whom it attacks. A creature that can't attack (tapped, summoning sick, defender) is not asked.
  - **Infect:** its damage to a player is that many poison counters instead of life loss, and its damage to a creature is
    that many -1/-1 counters instead of marked damage. **Wither:** the creature part only. **Toxic N:** combat damage to a
    player also gives N poison counters (several Toxic keywords add up). A player with ten or more poison counters loses the
    game. Poison shows in the board view and the text client. Toxic granted by another card is not read.
  - **Living weapon:** a 0/0 black Phyrexian Germ token is created and the Equipment attached to it when it enters.
  - **Echo {cost}:** at your next upkeep after it enters you pay once (you are asked, if you can) or sacrifice it.
  - **Delve:** exiling cards from your graveyard pays for generic mana. The engine exiles as few as will do, and you
    choose which. **Cascade:** a trigger above the spell exiles cards from your library until a nonland card that costs
    less; you may cast it for free, and the rest go to the bottom in a random order (a cascade spell's X counts as 0 on
    the card but its chosen X counts for the comparison).
  - **Convoke:** while the spell is paid for, each untapped creature you control (summoning sick ones too) can be tapped for
    {1} or for one mana of its color; a colorless creature pays only generic mana. **Improvise:** the same with artifacts,
    for generic mana only. They count as extra mana sources after your lands and mana creatures, so creatures are tapped
    only for what the lands can't cover (a creature that makes mana is used for its mana, once), and they come out of the
    castability check like any other source. "Each creature that convoked this spell ..." lines are not read.
  - **Devour N:** as it enters you may sacrifice any number of other creatures (asked one at a time, then Done); it
    gets N +1/+1 counters for each. The bot never devours.
  - **Replicate {cost}:** you choose how many times to pay when you cast (any affordable number); a trigger above the
    spell makes that many copies, each with new targets. A copy of an Aura spell becomes a token Aura. **Storm** (a copy
    for each spell cast before it this turn, by anyone) and **Gravestorm** (a copy for each permanent put into a
    graveyard this turn) use the same trigger.
  - **Ascend:** with ten or more permanents you get the city's blessing for the rest of the game, if you control a
    permanent with Ascend ("as long as you have the city's blessing" works in static abilities).
  - **Affinity for <type>s:** costs {1} less for each of that type you control.
- **Reanimation Auras** (Animate Dead): "Enchant creature card in a graveyard" is cast on a creature card in any
  graveyard; when it resolves the creature comes back under your control and the Aura is attached to it, and if the
  Aura leaves the battlefield the creature is sacrificed. The tapped version (Dance of the Dead) is understood
  too, but its other lines are not. Necromancy (it becomes an Aura as it enters) is not built.
- **Kaalia of the Vast:** "Whenever this creature attacks an opponent, you may put an Angel, Demon, or Dragon creature
  card from your hand onto the battlefield tapped and attacking that opponent." It attacks the same player and
  triggers nothing for attacking. A legendary card's short name ("Kaalia", "Edgar") is read as the card itself.
- **Cumulative upkeep {1}** (Mystic Remora): at your upkeep it gets an age counter and you pay the cost once for each
  counter, or sacrifice it. You are asked if you can pay. Mana costs only; "Cumulative upkeep—Pay 1 life" is not built.
- **Reordering the library:** "Look at the top three cards of your library, then put them back in any order. You may
  shuffle." (Ponder, Sensei's Divining Top's first ability) and "Draw three cards, then put two cards from your hand on
  top of your library in any order." (Brainstorm). You choose the order; the first card you pick goes on top.
- **Look at the top N (impulse effects):** "Look at the top four cards of your library. Put one of them into
  your hand and the rest on the bottom of your library in any order." and "Look at the top five cards... You may
  reveal a creature card from among them and put it into your hand. Put the rest on the bottom..." are understood
  only as a whole. The rest go to the bottom in a random order (the engine picks the order for "any order").
  The take can be two ("Put two of them into your hand": Stock Up, Drawn from Dreams, Dark Bargain; the second choice offers
  what is left), the rest can go into your graveyard instead (Glimpse the Future, Sleight of Hand's "the other"), the rest can be
  named in a later sentence ("Put one of those cards into your hand. ... Put the rest on the bottom of your library in a random
  order.": Consult the Star Charts, whose X is the lands you control and whose kicker makes it two, and Fomori Vault), and a
  condition can raise the take (Flow State: "If there is an instant card and a sorcery card in your graveyard, instead put two of
  them into your hand ..."). "Put up to two of them" (Thassa's Intervention, The Mana Rig) is not read.
  The optional reveal shows everyone the card; the plain version keeps it private. Bots take the highest
  mana value card.
- **Tutors:** the searcher picks from the matching cards in their library, which is then shuffled. Other players
  only learn which card unless it says "reveal it". If nothing matches, the library is just shuffled.
  "With mana value 3 or less / 3 or greater / 3" works for searches and for graveyard targets
  ("Return target creature card with mana value 2 or less from your graveyard to your hand"); only the cards that
  match are offered. "A land card" can go onto the battlefield (any land, not just a basic). Reanimate's "You lose
  life equal to its mana value" follows the card it put onto the battlefield.
  The kind can also be "legendary" or "legendary creature", "nonbasic land", or a subtype: "Aura", "Equipment",
  "Vehicle", "Saga" ("an Equipment card with mana value 2 or less"). The same kinds work for cards in a
  graveyard ("Return target legendary creature card from your graveyard to your hand"). "Return ... to the
  battlefield tapped" is supported. Land searches also cover "a nonbasic land card" and "up to two Forest (or
  Mountain or Forest) cards" onto the battlefield, tapped or not. "Your opponents control" works in "Return all
  creatures your opponents control to their owners' hands" and in destroy and exile all. Tribal cards work too: a
  capitalized subtype before "card" ("an Elf card", "target Goblin card from your graveyard"), but only a single
  word (not "Time Lord"). Cards in a graveyard are offered by name, so two copies of a card are one choice.
- **Targets:** "another target ..." (bounce, destroy, exile) can't be the source itself, and "up to one target ..."
  (bounce, destroy, exile) adds a "No target" choice at the end of the list; the spell can be cast even when there
  is nothing to target. Bots take a real target when there is one.
  - **"Up to two (three, four) target creatures"** (also artifacts, enchantments, permanents, nonland permanents,
    lands, creature tokens, and creature cards in your graveyard) for bounce, destroy and exile: one target prompt
    per target, each with "No target", and a target already chosen can't be chosen again by the same effect.
  - **More kinds of target:** "creature token", "nontoken creature", "tapped / untapped / attacking creature" and
    "land", each also with "you control" / "an opponent controls".
- **Mass effects:** nothing is targeted, so hexproof doesn't help. A restriction ("with flying", "with power 4 or
  greater", "nonblack") is checked when the effect resolves, using the permanent's current keywords and stats, so
  a creature that was given flying until end of turn counts. Only the keywords the engine knows are accepted; "with a
  +1/+1 counter on it" and similar aren't supported. Indestructible permanents survive
  "destroy all" but not exile or sacrifice. Everything leaves the battlefield at the same moment, so a
  creature watching for deaths triggers for every other creature that died with it, and a creature with
  "Whenever this creature or another creature dies" sees itself go too. The same is true when several
  creatures die to damage at once. A player chooses their own creature to sacrifice, in turn order.
  - **More restrictions:** "with mana value N or less / greater" (any permanent, not just creatures), "nontoken",
    "creature tokens", "legendary", "tapped" / "untapped", "nonbasic" (lands), plus the existing keywords, power,
    toughness and color. **"Except":** "except (for) artifact (enchantment, legendary, white, ...) creatures",
    "except (for) creatures with flying" and "except for tokens" leave those alone. "Your opponents control" works
    in all of them.
  - **Wipes that give something back:** "Destroy all creatures. For each creature destroyed this way, its controller
    creates a 1/1 white Spirit creature token." (also for exile): a token per creature that really left, to its
    last controller; an indestructible survivor gives nothing. "Then create a 3/2 ... token for each nontoken creature
    you controlled that was destroyed this way." (Ceaseless Conflict) pays only the caster, and "Each player creates a
    0/0 ... Fractal creature token and puts a number of +1/+1 counters on it equal to the total power of the creatures
    they controlled that were exiled this way." (Oversimplify) gives everyone one token, as big as what they lost (as
    it last was); with no counters it dies at once.
  - **Sacrifice:** "Each player (opponent) sacrifices two lands", "...a nonland permanent", "...an artifact or
    enchantment", "...all creatures they control", "...a creature with the greatest power among creatures they
    control" (they choose among the tied greatest), and "Sacrifice all creatures you control." With fewer
    than asked, they sacrifice what they have.
  - **Also:** "deals N damage to each creature your opponents control" and "All creatures get -2/-2 until end of turn."
    Farewell works as a plain modal spell ("Choose one or more" with "Exile all graveyards"). "That are one or more colors / colorless / multicolored / monocolored" works in destroy and exile all ("Exile all
    nonland permanents that are one or more colors"), and so do "an attacking / tapped / untapped creature" in the
    sacrifice effects. Not built: other "that are ..." conditions.
- **Regeneration:** "Regenerate target creature.", "{B}: Regenerate this creature." and "Regenerate each creature you
  control." give a shield that lasts until end of turn (several stack). The next time the creature would be
  destroyed, by a destroy effect or by lethal damage or deathtouch, it is tapped, loses all its damage and leaves
  combat instead (a blocked attacker stays blocked). "It can't be regenerated" and "They can't be regenerated" after
  a destroy effect make that effect skip shields. Exile, sacrifice and zero toughness aren't destruction, so shields
  don't help. Activating in response works like any ability, but bots don't regenerate on their own.
  "Sacrifices the creature with the greatest power" isn't supported yet.
- **Fight, proliferate, persist and undying:**
  - "Target creature you control fights target creature you don't control." (also "fights another target creature")
  - "It fights target creature you don't control." / "Then that creature fights up to one target creature an opponent controls.": the creature the sentence before it gave a pump or counters to is the one that fights; with no sentence before it, the source creature fights ("When this creature enters, it fights up to one target creature you don't control."). "Then it fights" after nothing is not read. Epic Confrontation, Hunt the Weak, Chelonian Tackle, Swift Kick, Savage Smash and the like work; the ones with a condition on the counters (Ancient Animus), another sentence ("exile it instead", excess damage) or a color in the target (Hunt the Hunter) do not.
    and "Target creature you control deals damage equal to its power to target creature you don't control." (a bite,
    one-sided). It takes two targets; each deals damage equal to its power to the other at the same time, with its
    deathtouch and lifelink. If either target is gone or they are the same creature, nothing happens.
  - "Proliferate." lets you pick any permanents (yours or an opponent's) that have counters, or planeswalkers; each gets
    one more of every kind it has. You choose one at a time and finish with "Done". Bots pick only their own.
  - Persist and undying: when the creature dies with no -1/-1 (persist) or +1/+1 (undying) counter on it, it comes
    back from the graveyard under its owner's control with one. It is a dies trigger, so it uses the stack and
    can be answered; a token or a card that went somewhere else instead (a commander in the command zone) doesn't return.
- **Exile:** each player has an exile zone. Exiled creatures don't "die", so dies triggers don't fire.
  A commander heading to exile or the graveyard can go to the command zone instead.
- **Targets:** chosen when the spell is cast. If every target is gone when it resolves, the spell
  does nothing ("fizzles"). Hexproof and shroud are respected, and a spell with no legal target can't be cast.
- **Partial text:** if any sentence isn't understood, the spell still resolves but does nothing,
  and the `resolve` event is marked `"unsupported": true`. The engine never does half of what a card says.
- **Triggered abilities on permanents:** these use the same effect list as spells.

  | Trigger | Example |
  |---|---|
  | When this creature enters, ... | Mulldrifter: "When Mulldrifter enters, draw two cards." |
  | When this creature dies, ... | |
  | Whenever this creature attacks, ... | |
  | Whenever this creature blocks, ... | |
  | When this creature enters or dies, ... (also "attacks or blocks"; one ability per event) | |
  | Whenever a creature you control attacks, ... (once per attacker) | |
  | Whenever you draw a card, ... (once per card; the opening hand doesn't count) | |
  | Whenever an opponent draws a card / gains life / loses life, ... | Sheoldred, the Apocalypse |
  | Whenever you draw your second card each turn, ... | |
  | Whenever an opponent sacrifices a creature, ... | |
  | Whenever you discard a card / an opponent discards a card, ... | Megrim |
  | Whenever an opponent searches their library, ... | Ob Nixilis, Unshackled (the event; its effect is not built yet) |
  | Whenever a Pest (Elf, token, creature token) you control dies / another Elf you control enters, ... | |
  | Whenever (another) creature (permanent) you control leaves the battlefield, ... | |
  | Whenever a creature enters / dies, ... its controller ... | |
  | Whenever this creature deals combat damage to a player, ... | |
  | At the beginning of your upkeep / end step, ... | |
  | At the beginning of each upkeep / each end step, ... (every player's turn) | Tendershoot Dryad |
  | At the beginning of combat on your turn, ... | |
  | Whenever you gain life / lose life, ... (once per event, not per point) | Dina, Soul Steeper |
  | Whenever you sacrifice a creature, ... | Smothering Abomination |
  | Whenever another creature / a nontoken creature you control / an artifact ... enters, ... | Soul Warden |
  | Whenever a land you control enters, ... (Landfall) | |
  | Whenever (this creature or) another creature (you control) dies, ... | Zulaport Cutthroat |
  | Whenever a creature an opponent controls dies, ... | Yahenni, Undying Partisan |
  | When enchanted creature dies, ... | |
  | Whenever one or more cards leave your graveyard, ... (once per event) | Quintorius, History Chaser |
  | Whenever a player sacrifices a permanent / another permanent, ... | Merchant of Venom |
  | Whenever you lose life for the first time each turn, ... | |
  | Whenever a creature (a permanent) you control becomes tapped, ... (attacking, tapping for mana or as a cost, or a tap effect; not entering tapped) | Quest for Renewal (whose creatures also untap in each other player's untap step while it has four quest counters) |
  | Whenever you cycle a card (another card), ... / Whenever you cycle or discard a card, ... | Drannith Healer, Pitiless Vizier |
  | Whenever you scry, ... / Whenever you surveil, ... / Whenever you scry or surveil, ... (scry 0 and surveil 0 are no event) | Denzilore Fatehold, Nimrodel Watcher |
  | Whenever you attack with a creature alone, ... (also "a creature you control attacks alone"; "it" is the attacker; the Exalted keyword) | Black Panther, Aven Squire |
  | Whenever one or more creatures you control attack, ... (once) | |
  | Whenever an opponent attacks with creatures, if two or more of those creatures are attacking you and/or planeswalkers you control, ... | Mangara |
  | Whenever a creature enters under an opponent's control, ... (or "a creature an opponent controls enters"; "you may have that player lose 1 life") | Blood Seeker |
  | Whenever a creature (with power 4 or greater / toughness 4 or greater / power 2 or less / with flying / with a +1/+1 counter on it) you control enters, dies or attacks, ... | Kiora, Kheru Bloodsucker, Raid Bombardment ("the player or planeswalker that creature is attacking"), Skyclave Shadowcat |
  | Whenever you cast a spell from your graveyard / from anywhere other than your hand, ... (and "a player casts a spell from their graveyard") | |
  | Whenever you cast a multicolored spell, ... ("the number of colors that spell is" is an amount) | Tome of the Guildpact, Mana Cannons |
  | Whenever a player casts a spell, that player gains X life, where X is the number of cards in all graveyards with the same name as that spell. | Aven Shrine |
  | Whenever a creature card is put into your graveyard from anywhere, ... (dying, discarding, milling, cycling and spells all count; tokens are not cards) | |
  | Whenever you expend 4, ... (as the mana you have spent on spells this turn reaches 4) | |
  | At the beginning of your draw step, ... ("draw an additional card", "two additional cards", and "remove two hour counters" work) | Well of Ideas, Midnight Oil |
  | At the beginning of each other player's draw step, that player draws an additional card. | Well of Ideas |
  | At the beginning of each opponent's upkeep / each opponent's end step / an opponent's end step, ... ("that player" is whose turn it is; "if that player didn't cast a creature spell this turn"; damage equal to the cards in their hand, or minus 4) | Predatory Advantage, Price of Knowledge, Viseling |
  | "Power and toughness are each equal to the number of cards in your hand" is a base size; "Players have no maximum hand size" and "Your maximum hand size is equal to the number of hour counters on this enchantment" decide who discards at cleanup. | Overbeing of Myth, Price of Knowledge, Midnight Oil |
  | Whenever you cast or copy an instant or sorcery spell, ... (Magecraft) | Archmage Emeritus |
  | Whenever you cast an instant or sorcery spell with mana value 5 or greater (from your hand), ... | Dirgur Focusmage |
  | Whenever one or more creatures (creature tokens) you control deal combat damage to a player, ... (once per player hit) | Striding Shotcaller |
  | Whenever you gain life for the first time each turn, ... | Leech Collector |
  | Whenever an opponent draws their second card each turn, ... | Faerie Mastermind |
  | Whenever you cast your first / second / third spell each turn, ... (and an opponent's "their second spell") | Monologue Tax |
  | At the beginning of your first / second main phase, ... | Scathing Shadelock |
  | Whenever you cast a (creature / noncreature / instant or sorcery) spell, ... | |
  | Whenever you cast a red (or other color) / Aura / "Aura, Equipment, or Vehicle" / historic spell, ... | Sram, Senior Edificer |
  | Whenever a player / an opponent casts a spell, ... | |
  | Whenever you cast your first spell with {X} in its mana cost each turn, ... (X is that spell's X) | Zimone, Infinite Analyst |
  | Whenever a creature (token) you control deals combat damage to a player, ... (once per creature) | Ohran Frostfang |
  | Whenever equipped / enchanted creature attacks, ... | |
  | Whenever you attack with two or more creatures, ... | Firemane Commando |
  | Whenever a creature attacks you (or a planeswalker you control), ... (once per attacker) | |

  - Triggers go on the stack the next time a player would get priority. The active player's go
    first, so they resolve last, and players can respond to them.
  - Targets are chosen when a trigger goes on the stack. A trigger with no legal target is removed.
  - "You may" abilities ask their controller when they resolve.
  - A card can call itself by its full name, its short legendary name ("Omnath"),
    "this creature" (or "this Aura", "this Equipment", "this Class", ...), or "it".
  - "This ability triggers only once each turn." is respected.
  - Intervening "if" clauses are checked when the ability triggers and again when it resolves (CR 603.4).
    Supported: "if a card left your graveyard this turn", "if you gained life this turn", "if an opponent
    controls more lands than you", "if you've cast an instant or sorcery spell this turn", "if you control
    seven or more Plains", "if you control no Snakes", "if you control an artifact", "if it's your turn", "if you're
    the monarch", "if you have no cards in hand", "if you gained 2 or more life this turn", "if two or more creatures
    died this turn" (any player's), "if there are three or more creature cards in your graveyard", "if a player has one
    or fewer cards in hand", "if an opponent has more cards in hand than you", "if this creature isn't prepared", "if
    this land is tapped", "if you control no other creatures" (the source doesn't count itself), "if a modified
    creature died under your control this turn" (a creature with counters, or with Equipment or an Aura of yours on it),
    and "if two or more of those creatures are attacking you and/or planeswalkers you control". A trigger with any
    other "if" clause is ignored. Not built: "a spell with the same name as ..." and the wording of Tomik's trigger.
  - Paying life counts as losing it. A creature that's sacrificed sees itself go
    ("Whenever you sacrifice a creature" on the creature itself triggers).
  - A trigger whose effect isn't understood is ignored.
  - In triggers about another creature (enters, dies, attacks, attacks you, deals combat damage), "it" and
    "that creature" mean that creature ("put a +1/+1 counter on it"), but only when every effect is about "it".
  - In triggers about another player (an opponent draws, gains or loses life, discards, searches their library, or casts a spell), "that player"
    and "they" mean that player ("they lose 2 life", "deals 2 damage to that player"), but only for effects that
    target a player. Anywhere else a line that says "it", "they" or "that player" is ignored.
  - Ability words like "Landfall —" are ignored when reading the trigger. A creature that dies still sees
    its own death ("Whenever this creature or another creature dies").
- **Activated abilities on permanents:** these also use the same effect list.

  | Cost | Example |
  |---|---|
  | Mana, {T}, sacrifice this, pay N life | Mind Stone: "{1}, {T}, Sacrifice this artifact: Draw a card." |
  | Planeswalker loyalty (+1, −3, 0) | "−3: Destroy target creature." |
  | Sacrifice a creature / another creature / an artifact (land, enchantment, permanent) | "Sacrifice a creature: Draw a card." |
  | Discard a card | "{1}, Discard a card: Draw a card." |
  | Exile a card from your graveyard | "{1}, Exile a card from your graveyard: You gain 1 life." |
  | Remove a counter, or two to five, from this (+1/+1 or a named one) | "{2}{G}, Remove a +1/+1 counter from this creature: Destroy target artifact or enchantment." / "Remove three spore counters from this creature: Create a 1/1 green Saproling creature token." (the Thallids) |
  | Sacrifice a Food / Treasure / Clue | "{1}, Sacrifice a Food: Target creature gains indestructible until end of turn. Tap it." |
  | Sacrifice X creatures (of a type) | Chatterfang: "{B}, Sacrifice X Squirrels: Target creature gets +X/-X until end of turn." (X is asked, then that many are sacrificed; plurals like "two Squirrels" read too) |

  - They can be activated whenever you have priority, unless they say "Activate only as a sorcery".
    "Activate only once each turn" is respected.
    "Activate only if <condition>" (and "... as a sorcery and only if ...") uses the same conditions as triggers,
    plus "you control two or more white permanents". "Target creature can't be blocked this turn" is understood.
  - Loyalty abilities: one per planeswalker per turn, at sorcery speed, and loyalty can't go below 0.
  - Creatures can't use {T} abilities the turn they arrive (unless they have haste).
  - A permanent can't tap itself for mana to pay for its own {T} or sacrifice ability.
  - Abilities go on the stack, so players can respond, and counterspells can't target them.
  - Card costs ("Sacrifice a creature", "Discard a card", "Exile a card from your graveyard") are paid when you
    activate, and the ability isn't offered unless you can pay. You can sacrifice only your own permanents; the
    source itself counts unless it says "another". Bots don't use abilities that cost their own cards. Costs
    can name two to four cards ("Sacrifice two creatures", "Discard two cards", "Exile three cards from your
    graveyard"); ward costs still pay one card.
  - "Scry N, then reveal the top card of your library. If it's a land card, put it onto the battlefield
    (tapped). Otherwise, draw a card." (Thrasios, Triton Hero) is understood as a whole or not at all.
  - **Ability words that are a condition (#427):** Raid reads "if you attacked this turn" (the condition `attacked_this_turn`: you declared an attack
    with at least one creature this turn, CR 508.1) in a trigger's "if" clause (Storm Fleet Spy, Mardu Skullhunter) and in "This creature enters with a
    +1/+1 counter on it if you attacked this turn" (War-Name Aspirant, applied as it enters). Lieutenant reads "if you control your commander"
    (`control_commander`: a commander of yours is on the battlefield, not in the command zone; Loyal Subordinate, Loyal Apprentice). Enrage is a trigger
    on the new event `damaged`, "Whenever this creature is dealt damage" (Imperial Ceratops): it fires for any damage above 0, even a lethal blow.

- **Hidden cards:** a drawn card's name goes only to the player who drew it.
- **Replays:** the same `seed` gives the same shuffles.
- **Landfall wordings (#427):** "you may have <it> deal / lose / become / gain / get ..." in a trigger is read as the optional effect itself ("you may have
  this creature deal 1 damage to target player or planeswalker", Cosi's Ravager; "you may have target land you control become a 3/3 Elemental creature with
  haste until end of turn. It's still a land.", Embodiment of Fury). "This creature can attack this turn as though it didn't have defender" (Skyclave Squid,
  Krotiq Nestguard, any trigger or activated ability) sets `Permanent.defender_ok_turn`, which `Combat._can_attack` checks; the "it" in that sentence and in
  "It's still a land." is the creature itself, not the permanent that set the trigger off.

## What the engine can't play yet

```
python -m infernal_machine.report deck.txt
```

The report looks the deck up in Scryfall's bulk data (downloaded to `.cache/oracle_bulk.json` on first use) and prints:
- how many cards are fully playable,
- the missing pieces grouped by kind, such as activated abilities, tokens or exile, with the most-affected kind first,
- every rules-text line the engine doesn't understand yet.

Use it to decide which effects to add next. In code: `deck_report(deck)` and `unsupported_lines(card)` in `report.py`.

**Checked against real cards (#25).** The five Secrets of Strixhaven precon decks in `examples/precons` were loaded from Scryfall and run through the report, and bot games were played with them. Of their 391 distinct cards, 326 are fully playable; the 65 that are not need triggers (42 cards), other rules text (15), activated abilities (8) or tokens (1), one card needing two kinds. Wording gaps found that way were fixed (Land Tax, Assassin's Trophy, Pawn of Ulamog, Ribtruss Roaster, Pest Rescuer, Springbloom Druid, Witch of the Moors, Drumbellower, Quandrix Apprentice). Playing bots against each other also found a crash: a spell that targets "a creature with mana value X" (Entrancing Melody) let the player pick an X that no creature had; it is now only offered for X values that have a target. To repeat it, load the decks with `CachedSource(ScryfallSource(), path)` (or `BulkSource`) and give each seat a `BotPlayer`.
