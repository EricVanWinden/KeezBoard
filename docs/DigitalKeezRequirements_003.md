# Digital Keez Requirements 003

## Title

Train even- and odd-player Keez RL models with PettingZoo

## Problem

Maintainers need reproducible policies for AI players across all supported Keez board sizes. The current training package trains a cooperative policy for four players, while the game supports paired play with 4, 6, or 8 players and individual play with 3, 5, or 7 players. As a result, maintainers cannot produce a model intended for every supported configuration. This PBI establishes two reusable models and benchmark evidence before runtime gameplay integration.

## Out of scope

- Lobby, API, and UI integration.
- Human-versus-AI gameplay integration.
- Training both model types in a single CLI invocation.
- Difficulty levels or multiple skill tiers.
- Internet AI providers or external AI services.
- Training for player counts outside 3–8 or changes to the existing game rules.
- Post-training tuning of PBI 002 behavior.

## Open questions

- None.

## Background

- Existing requirements: [DigitalKeezRequirements_001.md](DigitalKeezRequirements_001.md)
- AI gameplay requirements: [DigitalKeezRequirements_002.md](DigitalKeezRequirements_002.md)
- Existing implementation reference: [DigitalKeezImplementationSpec_001.md](DigitalKeezImplementationSpec_001.md)
- Game rules baseline: [KeezBoardRulesEnglish.md](KeezBoardRulesEnglish.md)
- PBI 002 requires runtime model loading and inference to consume the appropriate model produced here.
- This is a hobby project and no Azure DevOps work item is used.

## Acceptance criteria

- AC1: Given a maintainer starts a training CLI run, when the required model-selection argument is missing or is not `even` or `odd`, then the CLI reports a clear error and does not start training.
- AC2: Given a maintainer selects the even model, when training completes, then one model artifact trained using 4-, 6-, and 8-player games is available for all three configurations and controls both partners of a team without count-specific retraining.
- AC3: Given a maintainer selects the odd model, when training completes, then one model artifact trained using 3-, 5-, and 7-player games is available for all three configurations and plays for an individual player without count-specific retraining.
- AC4: Given training or evaluation runs for any supported player count, when a game is dealt and played, then the PettingZoo-compatible environment uses the existing board layout, legal moves, game rules, and 5-, 4-, and 4-card deal cycle, with 13 cards per player in the deck.
- AC5: Given either model is evaluated for a supported player count, when its results are compared with a random legal-move baseline, then the comparison uses the same seeds for policy and baseline and at least 20 seeded rounds for that count; runs with fewer rounds are exploratory and cannot pass the benchmark.
- AC6: Given the even model is evaluated for 4, 6, and 8 players, when each configuration is benchmarked separately, then each must show a statistically significant improvement over the random baseline in average combined team pawns in home for the model to pass.
- AC7: Given the odd model is evaluated for 3, 5, and 7 players, when each configuration is benchmarked separately, then each must show a statistically significant improvement over the random baseline in average individual pawns in home, and the model's observed win rate must be at least the baseline's, for the model to pass.
- AC8: Given a model is benchmarked, when the benchmark completes, then its report records results separately for every supported player count, including configuration, seed coverage, baseline and policy scores and win rates, and pass/fail status. The model artifact is retained if any configuration fails, and the model is marked experimental/failed rather than silently promoted.
- AC9: Given a maintainer selects an output path, when a model and its report are written, then the default location is the repository model-assets directory, the artifact and report remain outside runtime gameplay code, and concurrent CLI runs do not mix or overwrite one another's outputs.

## Discussion summary

- Product Owner: Eric Van Winden
- Review date: 2026-12-25
- Acceptance criteria: 9
- Open questions: 0
