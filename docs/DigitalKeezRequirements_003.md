# Digital Keez Requirements 003

## Title

Train a Keez RL model with PettingZoo

## Problem

The project needs a maintained, reproducible way to train an AI policy before runtime gameplay integration. PBI 002 is too large if it combines training and in-game behavior, so PBI 003 establishes the training environment, model artifact, and benchmark evidence that PBI 002 can consume.

## Out of scope

- Lobby, API, and UI integration.
- Human-versus-AI gameplay integration.
- Difficulty levels or multiple skill tiers.
- Internet AI providers or external AI services.
- Training for player counts beyond four.
- Post-training tuning of PBI 002 behavior.

## Open questions

- None.

## Background

- Existing requirements: [DigitalKeezRequirements_001.md](DigitalKeezRequirements_001.md)
- AI gameplay requirements: [DigitalKeezRequirements_002.md](DigitalKeezRequirements_002.md)
- Existing implementation reference: [DigitalKeezImplementationSpec_001.md](DigitalKeezImplementationSpec_001.md)
- Game rules baseline: [KeezBoardRulesEnglish.md](KeezBoardRulesEnglish.md)
- PBI 002 requires runtime model loading and inference to consume the model produced here.
- This is a hobby project and no Azure DevOps work item is used.

## Acceptance criteria

- AC1: Given the Keez 4-player paired game engine, when a maintainer starts training, then a PettingZoo-compatible environment trains one cooperative team policy using the existing rules and produces a model artifact.
- AC2: Given a 52-card four-player deck, when each evaluation round deals the existing 5-, 4-, and 4-card deal cycle, then the training environment uses the resulting board, hands, and legal moves to evaluate the policy under the existing game rules.
- AC3: Given the trained cooperative policy controls both members of one team, when that team competes for 20 seeded evaluation rounds, then the evaluator records the combined pawns in home for both team members after each round.
- AC4: Given the policy and a random legal-move baseline run under comparable seeded 4-player conditions, when both results are compared, then the policy shows a statistically significant improvement in average combined pawns in home; the actual seeds and their coverage are recorded in the benchmark report.
- AC5: Given a successful or failed benchmark, when training finishes, then the system preserves the model artifact and writes a benchmark report containing configuration, seed coverage, baseline scores, policy scores, and the pass/fail result.
- AC6: Given a model artifact is stored, when the maintainer selects a configurable output path, then the default location is the repository model-assets directory and the artifact and report remain available outside runtime gameplay code.
- AC7: Given an experimental model that does not beat the random baseline significantly, when benchmark evaluation completes, then it remains available and is clearly marked experimental/failed rather than silently promoted.

## Discussion summary

- Product Owner: Eric Van Winden
- Review date: 2026-12-23
- Acceptance criteria: 7
- Open questions: 0
