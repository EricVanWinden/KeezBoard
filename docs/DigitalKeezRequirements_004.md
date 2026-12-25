# Keezboard multi language

## Problem

Players who prefer Dutch currently encounter an English-only KeezBoard interface and game messages. This PBI lets each player choose English or Dutch, so Dutch-speaking players can play in their preferred language while mixed-language games remain usable. New or invalid browser preferences start in Dutch, while a saved language choice is retained for later visits.

## Out of scope

- Providing translations or a user-selectable option for a third language in this PBI. The implementation design should make adding another language straightforward; `/spec` will define the approach.
- Translating player-entered display names or generated room codes.
- Changing game rules, gameplay behavior, or player-count limits.

## Open questions

- None.

## Background

- This is a local hobby project; no Azure Boards work item is used.
- Existing game requirements: [DigitalKeezRequirements_001.md](DigitalKeezRequirements_001.md)
- AI player requirements, relevant to the two-human-plus-AI game check: [DigitalKeezRequirements_002.md](DigitalKeezRequirements_002.md)
- Requested verification: add a focused unit test for language selection and localized notices. The Product Owner will also validate by playing an actual game with two humans and an AI.
- The exact approach for making future languages easy to add is for `/spec`.

## Acceptance criteria

- **AC1:** Given the browser has no saved language preference or an unsupported saved value, when KeezBoard opens, then the interface is displayed in Dutch.
- **AC2:** Given a player is on the landing page, in the lobby, or in a game, when they choose English or Dutch, then all KeezBoard-provided interface text—including buttons, labels, instructions, game status, action prompts, notices, and application errors—is immediately shown in the selected language without reloading or interrupting gameplay.
- **AC3:** Given players in the same game have selected different languages, when a game notice or application message is displayed, then each player sees it in their selected language.
- **AC4:** Given a player selects a language, when they revisit KeezBoard in that browser, then their saved selection is used; changing one player’s selection does not change another player’s language.
- **AC5:** Given players use different languages in the same game, when the game is played, then gameplay and shared game outcomes remain unchanged, and player-entered display names and generated room codes remain as entered or generated.

## Discussion summary

- Product Owner: Eric Van Winden
- Review date: 2026-12-25
- Acceptance criteria: 5
- Open questions: 0
