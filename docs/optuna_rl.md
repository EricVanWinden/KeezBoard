# Optuna and RL improvement notes

## Current observation

The `optuna-guidelines-25k-20trial` run selected trial 16 with a tuning score
of `0.65`, but the final benchmark reported:

| Metric | Result |
|---|---:|
| Mean baseline team score | 0.0 |
| Mean policy team score | -0.25 |
| Mean paired difference | -0.25 |
| Test statistic | -0.4776 |
| One-sided p-value | 0.6822 |
| Alpha | 0.05 |
| Result | Experimental/failed |

This shows that the best observed tuning score did not predict improvement on
the final evaluation seeds. One run is not enough to establish a statistical
correlation between Optuna scores and held-out results; compare results across
multiple runs before drawing that conclusion.

### Input settings

The run used this command:

```powershell
python -m keezboard.training.cli --timesteps 25000 --optuna-trials 20 --tuning-timesteps 25000 --tuning-seeds 2000 2001 2002 2003 2004 2005 2006 2007 2008 2009 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 --seed-list 1000 1001 1002 1003 1004 1005 1006 1007 1008 1009 1010 1011 1012 1013 1014 1015 1016 1017 1018 1019 --evaluation-rounds 20 --alpha 0.05 --output-path model-assets --run-id optuna-guidelines-25k-20trial
```

## Twenty-trial search results

The following values are transcribed from the supplied Optuna output. The
objective value is the mean paired policy-minus-baseline team pawn difference
on the tuning seeds. Trial 16 had the highest observed value (`0.65`); this is
not the final held-out benchmark score.

### Trial scores and PPO parameters

| Trial | Score | Learning rate | Gamma | GAE lambda | Entropy coefficient | Clip range | Steps | Batch |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.225 | 0.0004159304 | 0.9113857 | 0.9805537 | 1.69897e-05 | 0.2744949 | 1024 | 32 |
| 1 | -0.300 | 0.0001069234 | 0.9028692 | 0.9865852 | 1.88462e-06 | 0.2413374 | 1024 | 256 |
| 2 | -0.275 | 0.001540284 | 0.9179197 | 0.8821748 | 1.32294e-08 | 0.2382876 | 2048 | 256 |
| 3 | 0.600 | 0.0000219151 | 0.9211408 | 0.8253407 | 1.44230e-06 | 0.1467774 | 512 | 64 |
| 4 | -0.475 | 0.0009732251 | 0.9533231 | 0.9754651 | 2.59846e-08 | 0.1735167 | 256 | 32 |
| 5 | -0.275 | 0.0000105404 | 0.9948406 | 0.8004513 | 0.00344482 | 0.1022734 | 512 | 64 |
| 6 | 0.075 | 0.0000110446 | 0.9563394 | 0.8019667 | 0.0278365 | 0.1114103 | 512 | 128 |
| 7 | -0.175 | 0.0000765790 | 0.9981721 | 0.8930119 | 9.36229e-05 | 0.1703129 | 512 | 64 |
| 8 | 0.275 | 0.0000775225 | 0.9448597 | 0.8751564 | 4.10549e-07 | 0.1767284 | 256 | 64 |
| 9 | -0.025 | 0.0002777839 | 0.9732246 | 0.9267392 | 0.000524629 | 0.2980656 | 2048 | 128 |
| 10 | -0.400 | 0.0000273555 | 0.9298196 | 0.8421652 | 7.08842e-07 | 0.1390205 | 512 | 64 |
| 11 | 0.350 | 0.0000540878 | 0.9342934 | 0.8443289 | 4.35253e-07 | 0.1877144 | 256 | 64 |
| 12 | -0.425 | 0.0000307358 | 0.9336731 | 0.8389968 | 6.69786e-06 | 0.2070428 | 256 | 64 |
| 13 | -0.150 | 0.0000273363 | 0.9270967 | 0.8490268 | 1.14719e-07 | 0.1391550 | 256 | 64 |
| 14 | 0.225 | 0.0001745439 | 0.9413200 | 0.8243521 | 2.38454e-05 | 0.2093754 | 512 | 64 |
| 15 | -0.250 | 0.0000463286 | 0.9188926 | 0.8614560 | 1.07158e-07 | 0.1438127 | 256 | 64 |
| **16** | **0.650** | **0.0000189820** | **0.9631069** | **0.9094121** | **2.65480e-06** | **0.2002111** | **2048** | **32** |
| 17 | -0.125 | 0.0000179376 | 0.9738331 | 0.9182593 | 0.000101690 | 0.2355186 | 2048 | 32 |
| 18 | -0.050 | 0.0000155282 | 0.9770832 | 0.9336244 | 4.91464e-06 | 0.1530347 | 2048 | 32 |
| 19 | 0.025 | 0.0000308173 | 0.9620953 | 0.9535503 | 9.68180e-05 | 0.2058792 | 2048 | 32 |

### Trial guideline weights

| Trial | Team progress | Team pawn loss penalty | Opponent pawn loss reward | Partner block penalty | Four-card near-home bonus | Keep-start penalty |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.00231480 | 3.309114 | 0.0615883 | 1.575720 | 0.867739 | 0.813609 |
| 1 | 0.00104916 | 1.127491 | 0.1040495 | 0.329857 | 0.404568 | 0.164834 |
| 2 | 0.00417305 | 2.996632 | 0.0935195 | 0.736528 | 0.272482 | 0.187474 |
| 3 | 0.00429179 | 1.932917 | 0.3916458 | 1.076767 | 0.190321 | 0.176125 |
| 4 | 0.00746422 | 3.612395 | 0.1259562 | 0.910386 | 0.186623 | 0.771315 |
| 5 | 0.08222364 | 1.371910 | 0.8481566 | 0.258522 | 0.070846 | 0.057681 |
| 6 | 0.02111383 | 1.923891 | 0.9841194 | 1.964227 | 0.070840 | 0.298930 |
| 7 | 0.02012860 | 4.924829 | 0.3368103 | 0.499451 | 0.156477 | 0.064072 |
| 8 | 0.08093828 | 1.897534 | 0.3386083 | 1.148739 | 0.704484 | 0.404615 |
| 9 | 0.01552346 | 2.117699 | 0.2643176 | 0.573611 | 0.051498 | 0.102236 |
| 10 | 0.00104086 | 1.480277 | 0.5529083 | 0.406020 | 0.125485 | 0.424939 |
| 11 | 0.08477138 | 2.110948 | 0.2797513 | 1.122672 | 0.925789 | 0.395942 |
| 12 | 0.04487211 | 2.516187 | 0.2012160 | 1.230333 | 0.476897 | 0.210860 |
| 13 | 0.01092453 | 1.629149 | 0.5086394 | 0.861971 | 0.371339 | 0.126148 |
| 14 | 0.04001248 | 2.480347 | 0.1744852 | 1.248011 | 0.616407 | 0.473980 |
| 15 | 0.00429861 | 1.139259 | 0.4880055 | 0.736340 | 0.998798 | 0.277875 |
| **16** | **0.00228266** | **2.376811** | **0.2622260** | **1.009098** | **0.208905** | **0.091153** |
| 17 | 0.00242332 | 4.101944 | 0.1665681 | 1.468819 | 0.229598 | 0.087335 |
| 18 | 0.00193510 | 2.699237 | 0.6741567 | 0.932381 | 0.115157 | 0.079822 |
| 19 | 0.00471880 | 1.696168 | 0.4290443 | 0.616701 | 0.283121 | 0.131689 |

### Current benchmark score

The current benchmark adds 4 points when the evaluated team wins and subtracts
4 when the opposing team wins, on top of the team pawn difference. A stalled
game receives no win/loss adjustment. For example, an 8–1 win scores 11, while
an 8–7 win scores 5. The score range is -12 to 12.

The trial scores above, including trial 16's 0.650, were measured before this
win/loss adjustment and are not directly comparable to scores from new runs.
Use `--trial-16` to train with trial 16's recorded parameters and weights
without running another Optuna search.

## Relevant implementation

- [Training and Optuna search](../keezboard/training/cli.py): each trial trains
  PPO with sampled hyperparameters and guideline weights, then the best
  settings are used for a fresh final training run.
- [Benchmark evaluation](../keezboard/training/benchmark.py): compares policy
  and random legal-move baseline in both paired seating orientations.
- [Training environment](../keezboard/training/gym_env.py): uses reproducibly
  varied deals and random legal opponent moves.
- [Guideline reward shaping](../keezboard/training/guidelines.py): defines the
  reward terms tuned by Optuna.

Tuning and final evaluation use different seed sets. This prevents directly
reusing tuning rounds for the final pass/fail decision, but it also means a
candidate can score well on tuning seeds and generalize poorly.

## Potential causes

1. **Noisy trial objective.** Each candidate is trained and scored once.
   Optuna may select a candidate that benefited from favorable training or
   evaluation randomness.
2. **Generalization and selection effects.** Selecting the top result from many
   trials favors unusually high observed scores. That score can regress on
   unseen seeds.
3. **State-dependent action indices.** The policy selects an index into the
   current legal-action list. The meaning of an index can change from state to
   state, which may make it difficult for PPO to learn durable action
   preferences.
4. **Shaping versus objective.** Guideline weights affect training reward, but
   benchmark performance is measured by team pawn difference. Improving the
   shaped reward does not guarantee improvement in the benchmark metric.

## Recommended next experiments

1. **Measure trial variability before expanding the search.** Re-run the
   leading candidates with several independent training seeds and multiple
   validation seed sets. Record per-seed scores, mean, median, and spread.
2. **Select candidates robustly.** Compare candidates by aggregated validation
   results, not their single best score. Keep a separate final seed set that is
   not used to select hyperparameters or guideline weights.
3. **Log comparable results.** For every candidate, record training seed,
   tuning seed coverage, training timesteps, sampled PPO parameters, guideline
   weights, per-seed scores, and aggregate score in a durable study/report.
   Use these trial records to measure whether tuning scores predict held-out
   scores across candidates.
4. **Investigate action representation separately.** Determine whether a
   state-dependent legal-action index is limiting learning. Any action-space
   or policy-interface change affects model compatibility and should be
   evaluated as a separate design change.
5. **Keep the benchmark authoritative.** A positive tuning score is a search
   signal, not a promotion decision. Preserve the final seeded benchmark and
   its statistical pass/fail result.

## Compute and compatibility notes

Multi-seed candidate evaluation costs more than a single trial, but gives a
more reliable estimate than simply increasing the number of trials on the same
noisy objective. Avoid changing the final evaluation seed set based on results;
doing so turns the holdout into tuning data. Existing model artifacts are
experimental and should not be overwritten when testing new training or action
representations.
