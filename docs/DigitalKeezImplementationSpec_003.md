# PBI 003: Train a Keez RL model with PettingZoo

Status: Implemented 2026-12-23. Historical, may be outdated; ADRs and code are authoritative.

- Work item: PBI 003, `Train a Keez RL model with PettingZoo` (ID unavailable; no Azure DevOps work item used)
- Requirements source: [DigitalKeezRequirements_003.md](DigitalKeezRequirements_003.md), developer-confirmed 2026-12-23
- Historical spec: None

## Acceptance criteria

1. AC1: Given the Keez 4-player paired game engine, when a maintainer starts training, then a PettingZoo-compatible environment trains one cooperative team policy using the existing rules and produces a model artifact.
2. AC2: Given a 52-card four-player deck, when each evaluation round deals the existing 5-, 4-, and 4-card deal cycle, then the training environment uses the resulting board, hands, and legal moves to evaluate the policy under the existing game rules.
3. AC3: Given the trained cooperative policy controls both members of one team, when that team competes for 20 seeded evaluation rounds, then the evaluator records the combined pawns in home for both team members after each round.
4. AC4: Given the policy and a random legal-move baseline run under comparable seeded 4-player conditions, when both results are compared, then the policy shows a statistically significant improvement in average combined pawns in home; the actual seeds and their coverage are recorded in the benchmark report.
5. AC5: Given a successful or failed benchmark, when training finishes, then the system preserves the model artifact and writes a benchmark report containing configuration, seed coverage, baseline scores, policy scores, and the pass/fail result.
6. AC6: Given a model artifact is stored, when the maintainer selects a configurable output path, then the default location is the repository model-assets directory and the artifact and report remain available outside runtime gameplay code.
7. AC7: Given an experimental model that does not beat the random baseline significantly, when benchmark evaluation completes, then it remains available and is clearly marked experimental/failed rather than silently promoted.

## Root cause

Not applicable: this is a PBI, not a Bug.

## Solution sketch

Add a self-contained training package beside the game engine rather than integrating it into the FastAPI/runtime path. The package will provide an AEC PettingZoo environment, a PPO training entry point using the Stable-Baselines3 ecosystem, and a deterministic evaluator that compares a trained shared team policy with a random legal-move baseline in both paired seating orientations.

The existing `GameState`, `legal_actions`, `play_action`, and deal/rules engine remain authoritative. A seeded-deck seam makes paired 20-round comparisons reproducible without changing normal runtime randomness.

The CLI will accept timesteps, output path, seed list, evaluation-round count, and benchmark alpha. Defaults cover `1000-1019`, one-sided paired t-test at alpha 0.05, and `model-assets/<run-id>/`. Each run writes `policy.zip` and `benchmark-report.json`, including configuration, actual seeds, per-seed baseline/policy scores, team orientation coverage, statistics, and pass/fail status. Failed models remain as explicit experimental artifacts and are never copied or promoted as runtime assets.

## Implementation decisions

1. Use a PettingZoo AEC environment for one 4-player paired game - it matches the existing turn-by-turn engine and PettingZoo's turn model.
2. Train one shared cooperative team policy - all observations/actions come through the same PPO policy; it acts for both seats in the cooperative team.
3. Use Stable-Baselines3-compatible PPO with invalid-action masking - only existing `legal_actions` are selectable, preserving rules as the action authority.
4. Use 20 configurable seeded rounds (default `1000-1019`) - fixed coverage makes benchmark reports reproducible.
5. Compare paired policy/baseline differences with a one-sided paired t-test at alpha 0.05 - policy mean combined pawns in home must be significantly higher.
6. Mirror team seating: run the policy against random moves in seats 0/2 and 1/3, while using the same seeds and mirror orientation - this removes first-team/seat bias.
7. Record every artifact per run under `model-assets/<run-id>/` - configurable output remains outside runtime gameplay code and failed runs remain experimental.
8. Preserve normal runtime behavior; add seeded randomness only as an optional engine seam - no gameplay/UI/API changes for PBI 003.

## Seams

| Seam | Kind | Existing or new | Notes |
|------|------|-----------------|-------|
| KeezBoard AEC environment | public module / PettingZoo environment | new | Wraps a 4-player `GameState`; exposes team observations, masked legal actions, cooperative reward, terminate/truncate, and seed reset. |
| Seeded deck factory | game-engine extension | existing engine, new optional seam | Supplies deterministic training/evaluation randomness; normal games retain existing shuffled behavior. |
| Training CLI | maintainer command/module interface | new | Configures timesteps, seeds, rounds, output path, alpha, and run ID; writes artifact/report. |
| Policy artifact contract | file interface | new | `policy.zip` in a run directory, loadable by the future PBI 002 runtime integration. |
| Benchmark report contract | JSON file interface | new | Configuration, seed list, orientations, baseline/policy scores, paired statistics, pass/fail, and experimental status. |
| Engine rule interfaces | module APIs | existing | `start_game`, deal-cycle behavior, `legal_actions`, `play_action`, and pawn-home state remain the rule source of truth. |

## AC verification mapping

| AC | Interface or document | Check |
|----|-----------------------|-------|
| AC1 | AEC environment + training CLI + policy artifact | Unit test and training smoke prove a 4-player PettingZoo environment trains and writes `policy.zip`. |
| AC2 | AEC environment reset/step + deal-cycle seam | Unit test uses a 52-card 4-player setup and verifies 5/4/4 rounds, board/hands, and only existing legal moves. |
| AC3 | evaluator | Test 20 fixed seeds and verify one per-round combined-team pawns-in-home value is recorded for policy control. |
| AC4 | benchmark report/statistics | Test mirrored seat orientations and paired t-test p-value; verify policy improvement threshold and seed coverage. |
| AC5 | training CLI/report writer | Integration test for success and failure; report fields/configuration/artifact preservation are verified. |
| AC6 | CLI output path/default | Unit test verifies configurable path and default `model-assets/<run-id>/`; no runtime code imports assets. |
| AC7 | promotion/report status | Test below-threshold result remains on disk and marks `experimental`/`failed`, with no runtime-promotion side effect. |

## Contracts and data

No database or HTTP contract changes. Add a policy artifact and JSON benchmark report only. The policy format is a Stable-Baselines3-compatible archive (`policy.zip`). No runtime loader is added.

The report has one run record per file and includes version/configuration, seed list, paired team orientations, per-seed baseline/policy scores, mean scores, paired t-test statistic/p-value, alpha, pass/fail, and experimental status. Normal engine serialization remains backward-compatible; seeded training randomness is not persisted as room state.

## Risks and mitigations

- Training may be slow or unstable - expose deterministic CLI configuration, smoke-test at low timesteps, and evaluate the final artifact before promotion.
- The 52-card engine and turn loop can stall without a meaningful policy - validate deal cycles, legal-action masking, and existing three-deal stall behavior.
- PettingZoo/SB3 APIs and Python versions may drift - pin compatible dependency ranges and add import/API smoke tests.
- A 20-round paired t-test may fail normality assumptions - it remains the agreed test; report raw paired differences and seed coverage for independent interpretation.
- Reproducibility can differ across deck RNGs or library versions - seed all evaluator/baseline RNGs, record versions/configuration, and keep mirrored seeds explicit.
- A failed model could be mistaken for a promoted runtime model - per-run status and filename are required; PBI 003 performs no runtime promotion.
- Concurrent benchmark runs could overwrite artifacts - use unique run IDs and create-only/run-directory naming.
- Observation/reward design may exploit the evaluator - base reward on exact existing pawns in home, action validity, and team win/terminal state; never bypass engine moves.

## ADR candidates

- Separate training environment and runtime gameplay code - accepted by PBI 003 because runtime integration is PBI 002 scope.
- PettingZoo AEC plus Stable-Baselines3 PPO - significant long-lived training stack choice; settle in implementation as an ADR candidate if repository ADR conventions exist.
- Paired t-test versus another statistical test - settled here for PBI 003; no ADR needed unless policy/benchmarks become a broader product standard.

## Technical out of scope

- Lobby, HTTP/API, UI, and runtime model loading.
- Replacing humans or disconnected players.
- Difficulty tiers or multiple skill levels.
- Internet AI providers or external services.
- Player counts other than four.
- Post-training tuning of PBI 002 behavior.
- Automatic promotion of any artifact to runtime assets.
- Data repair or deletion of prior experimental runs.

## Amendments

None until implementation.
