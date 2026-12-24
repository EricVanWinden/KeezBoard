from __future__ import annotations

import random
from statistics import NormalDist
from typing import Any, Callable

from keezboard import engine


Policy = Callable[[Any, list[dict[str, Any]]], dict[str, Any] | int]
WIN_BONUS = 4
LOSS_PENALTY = 4


def _new_evaluation_state(
    seed: int,
    notice_limit: int = engine.DEFAULT_NOTICE_LIMIT,
) -> engine.GameState:
    state = engine.new_room("Player 1", notice_limit=notice_limit)
    for number in range(2, 5):
        engine.add_player(state, f"Player {number}")
    engine.start_game(state, seed=seed)
    return state


def combined_pawns_in_home(state: engine.GameState, seats: tuple[int, int]) -> int:
    track = engine._track_length(state)
    return sum(
        sum(position >= track for position in engine._player_at_seat(state, seat).pawns)
        for seat in seats
    )


def team_pawn_difference(state: engine.GameState, seats: tuple[int, int]) -> int:
    team_home = combined_pawns_in_home(state, seats)
    opponent_seats = tuple(
        seat for seat in range(len(state.players)) if seat not in seats
    )
    opponent_home = combined_pawns_in_home(state, opponent_seats)
    return team_home - opponent_home


def benchmark_score(state: engine.GameState, seats: tuple[int, int]) -> int:
    score = team_pawn_difference(state, seats)
    if state.winner_player_ids:
        winning_seats = {
            player.seat
            for player in state.players
            if player.id in state.winner_player_ids
        }
        score += WIN_BONUS if winning_seats.issubset(seats) else -LOSS_PENALTY
    return score


def run_round(
    seed: int,
    policy_seats: tuple[int, int],
    policy: Policy | None = None,
    rng: random.Random | None = None,
    notice_limit: int = engine.DEFAULT_NOTICE_LIMIT,
) -> int:
    state = _new_evaluation_state(seed, notice_limit)
    return _play_round(state, policy_seats, policy, rng, seed)[0]


def _play_round(
    state: engine.GameState,
    policy_seats: tuple[int, int],
    policy: Policy | None,
    rng: random.Random | None,
    seed: int,
) -> tuple[int, list[str]]:
    move_rng = rng or random.Random(seed)
    while state.status == "playing":
        player = engine._player_at_seat(state, state.current_seat)
        actions = engine.legal_actions(state, player)
        if not actions:
            break
        if player.seat in policy_seats and policy is not None:
            choice = policy(state, actions)
            if isinstance(choice, int):
                action = actions[choice] if 0 <= choice < len(actions) else actions[0]
            else:
                action = choice if choice in actions else actions[0]
        else:
            action = move_rng.choice(actions)
        engine.play_action(state, player, action)
    return benchmark_score(state, policy_seats), list(state.notices)


def benchmark_random(seeds: list[int], policy_seats: tuple[int, int] = (0, 2)):
    return [
        run_round(seed, policy_seats, policy=None, rng=random.Random(seed))
        for seed in seeds
    ]


def benchmark_policy(
    seeds: list[int],
    policy: Policy,
    orientations: list[tuple[int, int]] | None = None,
):
    orientations = orientations or [(0, 2), (1, 3)]
    policy_scores: list[int] = []
    for seat_pair in orientations:
        policy_scores.extend(
            run_round(seed, seat_pair, policy=policy, rng=random.Random(seed))
            for seed in seeds
        )
    return policy_scores


def paired_benchmark(
    seeds: list[int],
    policy: Policy,
    alpha: float = 0.05,
    notice_limit: int = engine.DEFAULT_NOTICE_LIMIT,
) -> dict[str, Any]:
    orientations = [(0, 2), (1, 3)]
    baseline_by_orientation: dict[str, list[int]] = {}
    policy_by_orientation: dict[str, list[int]] = {}
    baseline_events: dict[str, list[dict[str, Any]]] = {}
    policy_events: dict[str, list[dict[str, Any]]] = {}
    for seats in orientations:
        orientation = f"{seats[0]}-{seats[1]}"
        baseline_rounds = [
            _play_round(
                _new_evaluation_state(seed, notice_limit),
                seats,
                None,
                random.Random(seed),
                seed,
            )
            for seed in seeds
        ]
        policy_rounds = [
            _play_round(
                _new_evaluation_state(seed, notice_limit),
                seats,
                policy,
                random.Random(seed),
                seed,
            )
            for seed in seeds
        ]
        baseline_by_orientation[orientation] = [score for score, _ in baseline_rounds]
        policy_by_orientation[orientation] = [score for score, _ in policy_rounds]
        baseline_events[orientation] = [
            {"seed": seed, "notices": notices}
            for seed, (_, notices) in zip(seeds, baseline_rounds)
        ]
        policy_events[orientation] = [
            {"seed": seed, "notices": notices}
            for seed, (_, notices) in zip(seeds, policy_rounds)
        ]

    baseline_scores = [
        score
        for seats in orientations
        for score in baseline_by_orientation[f"{seats[0]}-{seats[1]}"]
    ]
    policy_scores = [
        score
        for seats in orientations
        for score in policy_by_orientation[f"{seats[0]}-{seats[1]}"]
    ]
    differences = [policy - baseline for policy, baseline in zip(policy_scores, baseline_scores)]
    mean_difference = sum(differences) / len(differences)

    try:
        from scipy.stats import ttest_rel
        statistic, p_value = ttest_rel(policy_scores, baseline_scores, alternative="greater")
        statistic = float(statistic)
        p_value = float(p_value)
    except (ImportError, ValueError):
        variance = sum((difference - mean_difference) ** 2 for difference in differences)
        variance = variance / max(len(differences) - 1, 1)
        standard_error = (variance / len(differences)) ** 0.5
        statistic = mean_difference / standard_error if standard_error else float("inf")
        z = statistic
        p_value = 0.5 * (1 - NormalDist().cdf(z)) if z >= 0 else 0.5 * (1 + NormalDist().cdf(z))

    return {
        "seed_list": list(seeds),
        "orientations": orientations,
        "score": "team_pawn_difference_with_outcome_adjustment",
        "score_description": (
            "evaluated team pawns in home minus opponent team pawns in home, "
            f"plus {WIN_BONUS} for a team win or minus {LOSS_PENALTY} for an opponent win; "
            "stalled games receive no win/loss adjustment"
        ),
        "score_range": [-12, 12],
        "win_bonus": WIN_BONUS,
        "loss_penalty": LOSS_PENALTY,
        "baseline_scores": baseline_scores,
        "policy_scores": policy_scores,
        "baseline_by_orientation": baseline_by_orientation,
        "policy_by_orientation": policy_by_orientation,
        "events": {
            "baseline_by_orientation": baseline_events,
            "policy_by_orientation": policy_events,
        },
        "notice_limit": notice_limit,
        "paired_differences": differences,
        "mean_baseline": sum(baseline_scores) / len(baseline_scores),
        "mean_policy": sum(policy_scores) / len(policy_scores),
        "mean_difference": mean_difference,
        "statistic": statistic,
        "p_value": p_value,
        "alpha": alpha,
        "pass": bool(p_value < alpha),
        "experimental": bool(p_value >= alpha),
        "status": "passed" if p_value < alpha else "experimental/failed",
    }
