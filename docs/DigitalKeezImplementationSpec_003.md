# PBI 003: Train even- and odd-player Keez RL models with PettingZoo

Status: Implemented 2026-12-25. Historical, may be outdated; ADRs and code are authoritative.

- Work item: PBI 003, `Train even- and odd-player Keez RL models with PettingZoo` (ID unavailable; no Azure DevOps work item used)
- Requirements source: [DigitalKeezRequirements_003.md](DigitalKeezRequirements_003.md), developer-confirmed 2026-12-25
- Historical spec: The 2026-12-23 4-player-only implementation assumptions are superseded by this document.

## Acceptance criteria

ACs below are copied from the requirements source and remain the source of truth.

1. AC1: Given a maintainer starts a training CLI run, when the required model-selection argument is missing or is not `even` or `odd`, then the CLI reports a clear error and does not start training.
2. AC2: Given a maintainer selects the even model, when training completes, then one model artifact trained using 4-, 6-, and 8-player games is available for all three configurations and controls both partners of a team without count-specific retraining.
3. AC3: Given a maintainer selects the odd model, when training completes, then one model artifact trained using 3-, 5-, and 7-player games is available for all three configurations and plays for an individual player without count-specific retraining.
4. AC4: Given training or evaluation runs for any supported player count, when a game is dealt and played, then the PettingZoo-compatible environment uses the existing board layout, legal moves, game rules, and 5-, 4-, and 4-card deal cycle, with 13 cards per player in the deck.
5. AC5: Given either model is evaluated for a supported player count, when its results are compared with a random legal-move baseline, then the comparison uses the same seeds for policy and baseline and at least 20 seeded rounds for that count; runs with fewer rounds are exploratory and cannot pass the benchmark.
6. AC6: Given the even model is evaluated for 4, 6, and 8 players, when each configuration is benchmarked separately, then each must show a statistically significant improvement over the random baseline in average combined team pawns in home for the model to pass.
7. AC7: Given the odd model is evaluated for 3, 5, and 7 players, when each configuration is benchmarked separately, then each must show a statistically significant improvement over the random baseline in average individual pawns in home, and the model's observed win rate must be at least the baseline's, for the model to pass.
8. AC8: Given a model is benchmarked, when the benchmark completes, then its report records results separately for every supported player count, including configuration, seed coverage, baseline and policy scores and win rates, and pass/fail status. The model artifact is retained if any configuration fails, and the model is marked experimental/failed rather than silently promoted.
9. AC9: Given a maintainer selects an output path, when a model and its report are written, then the default location is the repository model-assets directory, the artifact and report remain outside runtime gameplay code, and concurrent CLI runs do not mix or overwrite one another's outputs.

## Root cause

Not applicable: this is a PBI, not a Bug.

## Solution sketch

Add a required `--model {even,odd}` selection to the training CLI. The even mode uses one count-agnostic PPO policy to train and evaluate 4-, 6-, and 8-player paired games, controlling both partners of a team. The odd mode uses one count-agnostic PPO policy to train and evaluate 3-, 5-, and 7-player individual games, controlling one individual player. Training cycles through the selected mode's supported player counts rather than creating separate models per count.

The existing `GameState`, `start_game`, `legal_actions`, `play_action`, board layouts, and deal/rules engine remain authoritative. A parameterized PettingZoo AEC/Gym environment supplies observations and legal-action masks for 3–8 players, with fixed-size model observations padded for unused seats and explicit player, seat, deal, and hand context. Opponents use random legal moves in training and benchmarking.

The benchmark creates separate results for every supported player count. The even benchmark compares average combined team pawns in home. The odd benchmark compares average individual pawns in home and also requires the policy win rate to meet or exceed baseline win rate. Policy and baseline use the same seeds; fewer than 20 distinct seeded rounds for a count are exploratory and cannot pass.

The report contains one record per supported count, seed coverage, baseline/policy scores and win rates, statistical result, and pass/fail status. A failed count or insufficient coverage retains the artifact but marks the overall model `experimental/failed`; no runtime promotion occurs.

## Implementation decisions

1. Require `--model even|odd` - a clear, missing-safe selector prevents ambiguous or 4-player-only training.
2. Train one artifact per player family - shared observations and engine interactions support 4/6/8 or 3/5/7 without count-specific retraining.
3. Preserve the existing engine as rule authority - the environment adapts counts and controlled seats but does not duplicate rules.
4. Use random legal-opponent moves - policy and baseline comparisons measure policy quality under the same opponent behavior.
5. Benchmark every supported count separately - a per-count result prevents one successful configuration from masking another.
6. Use the same seeds and at least 20 rounds per count - the seeds make policy/baseline comparisons reproducible and insufficient coverage cannot pass.
7. Use fixed-size count-agnostic observations - stable PPO model input supports every player count in a family with padding for unused seats.
8. Isolate output directories - UUID defaults and create-only explicit run IDs prevent concurrent runs from mixing or overwriting outputs.
9. Retain failed artifacts and never promote them - report status is authoritative and runtime gameplay code remains unchanged.

## Seams

| Seam | Kind | Existing or new | Notes |
|------|------|-----------------|-------|
| Training CLI | maintainer command/module interface | existing CLI, new model selector/count orchestration | Requires `--model`, validates `even` or `odd`, routes to one family, and writes isolated run output. |
| Keez PettingZoo AEC environment | public module/PettingZoo environment | existing, updated for 3–8 players | Uses existing engine start/deal/move APIs and masks by existing `legal_actions`. |
| Keez Gym training environment | Gymnasium environment | existing, updated for family/count mode | Advances random-opponent turns and returns count-agnostic observations and shaping rewards. |
| Seeded engine deal seam | game-engine extension | existing | Verifies 52 cards, 13 cards per player, and 5/4/4 deal order for all 3–8 configurations. |
| Even benchmark | evaluator/module interface | existing 4-player benchmark, generalized | Controls opposite-seat partners and compares average combined pawns in home separately for 4, 6, and 8. |
| Odd benchmark | evaluator/module interface | new | Controls one individual seat and compares individual pawns in home plus observed win rate separately for 3, 5, and 7. |
| Policy artifact contract | file interface | existing format, updated model contract | `policy.zip` is family-specific and reusable across supported counts; no runtime loader is added. |
| Benchmark report contract | JSON file interface | existing report, generalized | Includes family/configuration, seed coverage, policy/baseline scores and win rates, statistical result, and pass/fail status per count. |

## AC verification mapping

| AC | Interface or document | Check |
|----|-----------------------|-------|
| AC1 | Training CLI parser | Missing/invalid `--model` tests prove clear errors and no training call. |
| AC2 | Even environment and training CLI | Tests prove 4/6/8 training coverage, partner control, and reuse of one even artifact. |
| AC3 | Odd environment and training CLI | Tests prove 3/5/7 training coverage, individual control, and reuse of one odd artifact. |
| AC4 | Parameterized AEC/Gym environment and engine | Tests prove existing layouts/rules/legal moves, 52-card deal, 5/4/4 cycle, and 13 cards per player for every count. |
| AC5 | Benchmark evaluator | Fixed-seed tests prove policy/baseline seed equality and 20-round minimum; fewer-round runs remain non-passing. |
| AC6 | Even benchmark/report | Per-count tests prove statistically significant improvement in combined team pawns in home for 4, 6, and 8. |
| AC7 | Odd benchmark/report | Per-count tests prove significant individual-pawn improvement and policy win rate at least baseline for 3, 5, and 7. |
| AC8 | Artifact/report writer | Report tests prove separate count records, complete coverage/scores/win rates/status, retained artifact, and experimental/failed status on failure. |
| AC9 | CLI output-path/run-directory writer | Tests prove default `model-assets`, outside-runtime storage, UUID isolation, and no overwrite for colliding explicit run IDs. |

## Contracts and data

No database, HTTP, lobby, UI, or runtime gameplay contract changes.

The existing `policy.zip` artifact remains outside runtime gameplay code and becomes a family-specific, count-agnostic model:

- Even artifact: compatible with 4, 6, and 8 player observations and controls both opposite-seat partners.
- Odd artifact: compatible with 3, 5, and 7 player observations and controls one individual seat.

The benchmark report is JSON and contains model family, configuration for every supported count, seed list and coverage, baseline/policy scores and win rates, paired statistical values, alpha, per-count pass/fail, and overall experimental/failed status. Event detail remains outside the main report or in the existing events file if needed.

The existing report format is not backward-compatible with 4-player-only assumptions. The PBI 003 implementation must replace that contract rather than silently mixing 4-player and 3–8 records.

## Risks and mitigations

- Count-agnostic observation changes may invalidate old 4-player-only artifacts - mark the old artifact format historical and require a family retraining run.
- Training across multiple counts may overweight or undertrain a configuration - use a deterministic count schedule and report per-count sample coverage.
- Random-opponent and policy outcomes may have high variance - require at least 20 distinct seeds, retain raw scores/differences, and use the agreed significance test.
- Odd-player win-rate conclusions may be seat-position sensitive - use reproducible seats, shared seeds, and report win rate for every count.
- A 20-round paired test may fail normality assumptions - retain raw paired differences and record the exact test; this is a benchmark signal, not a guarantee of game quality.
- Training and evaluation may be slow - keep unit and engine tests separate from full benchmark runs and expose low-timestep smoke testing.
- Concurrent CLI runs may collide - use a UUID default and exclusive create semantics for explicit run IDs.
- Failed models may be mistaken for promoted runtime assets - retain artifacts but report `experimental/failed`; add no runtime loader or promotion step.
- Library APIs or observation formats may drift - pin the existing training ecosystem dependencies and add import/model smoke tests.

## ADR candidates

- One family-specific artifact for variable player counts - significant reuse and model-compatibility decision; documented by this spec until repository ADR criteria require a separate ADR.
- Count-agnostic fixed observation format - significant model-contract decision; settle alongside implementation.
- Separate per-count benchmark pass/fail - settled by AC6-AC8; no separate ADR unless it becomes a broader project-wide benchmark standard.
- Paired statistical test - the existing test choice remains the baseline, with odd-player win rate as an additional gate; no ADR needed for this PBI.

## Technical out of scope

- Lobby, HTTP/API, UI, human-versus-AI, and runtime model loading.
- Difficulty tiers or multiple skill levels.
- Internet AI providers or external AI services.
- Player counts outside 3–8 or changes to existing game rules.
- Count-specific retraining or separate artifacts for 4/6/8 or 3/5/7.
- Automatic promotion of a successful or failed artifact.
- Post-training tuning of PBI 002 behavior.
- Data repair or deletion of prior model runs.

## Amendments

- 2026-12-25: Replaced the 2026-12-23 4-player-only implementation assumptions with the approved even/odd family design and 9 updated acceptance criteria.
- 2026-12-25: Implemented the even/odd family CLI, 3-8 player environments, per-count benchmark/report contracts, exclusive run directories, and count-agnostic fixed observations.
