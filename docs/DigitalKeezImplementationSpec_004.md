# PBI 004: KeezBoard multi-language English/Dutch UI

Status: Draft

- Work item: PBI 004, `Keezboard multi language` (hobby project; no Azure Boards work item or URL supplied)
- Requirements source: [DigitalKeezRequirements_004.md](DigitalKeezRequirements_004.md), developer-confirmed current and authoritative on 2026-12-25
- Historical specs: [DigitalKeezImplementationSpec_001.md](DigitalKeezImplementationSpec_001.md), [DigitalKeezImplementationSpec_002.md](DigitalKeezImplementationSpec_002.md), [DigitalKeezImplementationSpec_003.md](DigitalKeezImplementationSpec_003.md)

## Acceptance criteria

Copied verbatim from the requirements snapshot.

1. AC1: Given the browser has no saved language preference or an unsupported saved value, when KeezBoard opens, then the interface is displayed in Dutch.
2. AC2: Given a player is on the landing page, in the lobby, or in a game, when they choose English or Dutch, then all KeezBoard-provided interface text—including buttons, labels, instructions, game status, action prompts, notices, and application errors—is immediately shown in the selected language without reloading or interrupting gameplay.
3. AC3: Given players in the same game have selected different languages, when a game notice or application message is displayed, then each player sees it in their selected language.
4. AC4: Given a player selects a language, when they revisit KeezBoard in that browser, then their saved selection is used; changing one player’s selection does not change another player’s language.
5. AC5: Given players use different languages in the same game, when the game is played, then gameplay and shared game outcomes remain unchanged, and player-entered display names and generated room codes remain as entered or generated.

## Solution sketch

Add one browser-owned internationalization layer for English and Dutch, backed by locale catalogs and a single translation function. The landing page, lobby, game status, hand/action prompts, board labels, notices, and error presentation render through that layer. A language control remains available at all times and changes `documentElement.lang`, the saved browser locale, and the rendered UI immediately without a WebSocket or page reload.

The engine creates each game notice in both English and Dutch and stores the two rendered strings together. `public_state` delivers both strings to every browser, and each browser displays the variant matching its locally selected language; the browser does not translate engine-generated notices. Application/API errors and static interface text remain browser-localized, with HTTP errors retaining their current English details for compatibility. Existing string-valued persisted notices remain loadable and are converted through a legacy notice mapper, with an explicit fallback for unrecognized historical text.

Keep player names and room codes as opaque values. Keep engine rules, legal-action objects, card/deck identities, move mutation, winner IDs, and state persistence unchanged except for the notice representation. Static UI and browser-rendered messages use versioned locale catalogs; the engine's notice helper owns the English/Dutch notice templates. Adding a language requires extending these catalogs/templates and selector wiring, not separate game logic.

## Implementation decisions

1. Store the browser selection as `keez:language` with only `nl` or `en`; default to `nl` and normalize all unsupported/missing values to `nl` - exact implementation of AC1 and isolation per browser/storage origin.
2. Keep locale selection and rendering in the browser, while the engine creates both notice variants - each player's language remains independent and is not stored in shared game state.
3. Use static HTML `data-i18n` attributes plus one JavaScript catalog/translation seam - all existing DOM surfaces update immediately and future strings are centralized.
4. Store each engine-generated notice as `{en, nl}` rendered strings - the engine owns notice wording and mixed-language clients can display their own variant without translating the notice.
5. Preserve HTTP English `detail` fields and add a stable error code/key where practical - existing clients remain compatible while the browser translates application errors.
6. Keep legacy persisted string notices readable - implement legacy notice normalization/fallback during load or public-state delivery, so saved games do not fail after the notice contract changes.
7. Keep display names and room codes untouched - only labels and translated templates are localized.

## Seams

| Seam | Kind | Existing or new | Notes |
|------|------|-----------------|-------|
| Locale catalog and selector | Browser module | New | Catalogs English/Dutch; localStorage restore/default; immediate rerender and `lang` update. |
| Static DOM translation | Existing HTML | Existing + translated attributes | Landing/lobby/game headings, labels, buttons, instructions, and error containers. |
| Dynamic UI renderer | Existing JS UI functions | Existing, localized | Lobby, turn/deal status, action prompts, board labels, card/suit text, notices, reconnect and stopped-room messages. |
| Bilingual notice model | Engine/persistence interface | Existing, extended | Engine creates and stores English/Dutch strings together; legacy string notices are mapped or explicitly passed through. |
| Public state and API errors | HTTP/WebSocket contract | Existing, extended compatibly | Preserve English detail text; provide stable neutral error key/params or use exact-detail mapping for the client. |

## AC verification mapping

| AC | Interface or document | Check |
|----|-----------------------|-------|
| AC1 | Locale bootstrap and unit seam | Test missing, unsupported, and invalid storage values select Dutch; valid `en`/`nl` restores correctly. |
| AC2 | Catalog, DOM/JS renderers, and live rerender | Exercise landing, lobby, game, action, notice, and error surfaces; switching locale must update all without reload or state mutation. |
| AC3 | Bilingual engine notices + browser rendering | Verify one shared notice contains both translations and two browser views select their respective language without changing shared state. |
| AC4 | localStorage/bootstrap | Reload after each selection and verify only that browser is changed; separate browser/storage contexts remain independent. |
| AC5 | Existing engine/public-state tests plus language switch smoke | Verify move acceptance, winner state, player names, and room codes are unchanged after locale switches and mixed-locale play. |

## Contracts and data

No database schema or game-rule migration is required. `keez:language` is browser-local storage only. Notice values change from English-only strings to records containing English and Dutch rendered strings in persistence and `public_state`; legacy string notices remain readable and are converted with a mapper, and no card, player, room-code, partner, seat, or legal-action field changes shape. HTTP error payloads retain existing `detail` text; new stable `code`/`params` fields are backward-compatible additions. Player-entered names and generated room codes remain opaque. No server round-trip or reload is required for a language change.

## Risks and mitigations

- One hard-coded string may remain after selectors are added - inventory every static/JS/server-provided user string and test the full landing/lobby/game/error set in both locales.
- Dynamic names or ranks may break localized notice wording - construct both strings from the same engine notice data and test representative dynamic values.
- English and Dutch notice wording may drift - generate the pair through one engine helper and test both variants for each notice type.
- Legacy persisted notices may be English-only - convert known existing formats with an explicit, tested legacy mapper and pass through unrecognized text without losing it.
- Duplicate or incomplete catalog keys can silently display English text - add catalog completeness tests that every Dutch key exists for the English set and every key used at runtime exists in both locales.
- Changing locale could rerender stale state or interrupt play - locale change only updates rendering/catalog state and never mutates room/game state or socket state.
- API error mappings could drift from the browser - retain English `detail`, map stable exact source details for compatibility, and add an error-code contract for new errors.
- Translation wording can be ambiguous - keep established terms from the rules baseline and verify Dutch acceptance by the PO during browser validation.
- Multiple players could share storage or reconnect and lose isolation - selection is keyed per browser origin and never sent in room state or player records.

## ADR candidates

None. Browser-side locale catalogs and bilingual notice records are bounded PBI implementation choices, not repository-wide architecture policy. No existing ADR convention or accepted ADR was found.

## Documentation gaps and assumptions

- No Azure Boards work item is available; PBI 004 is derived from the explicit requirements snapshot and `feature/004_multi_language` branch.
- No repository-specific spec directory override exists; existing specs live in `docs/` and use `DigitalKeezImplementationSpec_<id>.md`.
- No accepted ADR directory or ADR conventions were found.
- [README.md](../README.md) links to a missing `docs/DigitalKeezImplementationSpec.md`; this PBI does not silently fix that unrelated documentation gap.
- The requirements snapshot has zero open questions and all five ACs are settled.

## Technical out of scope

- Third languages and browser locale auto-detection.
- Translating player-entered display names or generated room codes.
- Translating server logs/training reports or rule-model internals.
- Changes to game rules, player counts, seat limits, board geometry, or shared outcomes.
- External translation services, accounts, or server-side per-player locale persistence.
- Data repair for historical notices beyond backward-readable/fallback compatibility.

## Amendments

- 2026-12-25: Per developer confirmation, changed engine-generated notices from browser-translated keys/parameters to stored English/Dutch text pairs; each browser selects its own variant.
