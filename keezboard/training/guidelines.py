from __future__ import annotations

import copy
from typing import Any

from keezboard import engine


def shaping_reward(
    state: engine.GameState,
    action: dict[str, Any],
    team_seats: tuple[int, int],
) -> float:
    simulated = copy.deepcopy(state)
    engine._apply_action(simulated, action)
    opponents = tuple(
        seat for seat in range(len(state.players)) if seat not in team_seats
    )
    track = engine._track_length(state)

    team_progress = _team_progress(simulated, team_seats, track) - _team_progress(
        state, team_seats, track
    )
    opponent_progress = _team_progress(simulated, opponents, track) - _team_progress(
        state, opponents, track
    )
    team_discards = _discarded_pawns(state, simulated, team_seats)
    opponent_discards = _discarded_pawns(state, simulated, opponents)

    reward = 0.01 * (team_progress - opponent_progress)
    reward -= team_discards
    reward += 0.25 * opponent_discards
    reward += 0.25 * (
        _partner_block_penalty(state, team_seats, opponents)
        - _partner_block_penalty(simulated, team_seats, opponents)
    )

    card = next(
        (
            card
            for player in state.players
            if player.seat in team_seats
            for card in player.hand
            if card["id"] == action["card_id"]
        ),
        None,
    )
    if card is not None and card["rank"] == "4":
        for move in action["moves"]:
            owner = engine._player_by_id(state, move["player_id"])
            if owner.seat in team_seats and owner.pawns[move["pawn"]] in (0, 1, 2):
                reward += 0.25

    for move in action["moves"]:
        owner = engine._player_by_id(state, move["player_id"])
        if owner.seat not in team_seats:
            continue
        active_before = sum(0 <= position < track for position in owner.pawns)
        if active_before > 1:
            updated_owner = engine._player_by_id(simulated, owner.id)
            if not any(position == 0 for position in updated_owner.pawns):
                reward -= 0.25

    return reward


def _team_progress(
    state: engine.GameState,
    seats: tuple[int, ...],
    track: int,
) -> int:
    return sum(
        max(0, min(position, track + 3))
        for seat in seats
        for position in engine._player_at_seat(state, seat).pawns
    )


def _discarded_pawns(
    before: engine.GameState,
    after: engine.GameState,
    seats: tuple[int, ...],
) -> int:
    return sum(
        position >= 0 and updated == -1
        for seat in seats
        for position, updated in zip(
            engine._player_at_seat(before, seat).pawns,
            engine._player_at_seat(after, seat).pawns,
        )
    )


def _partner_block_penalty(
    state: engine.GameState,
    team_seats: tuple[int, int],
    opponent_seats: tuple[int, ...],
) -> int:
    track = engine._track_length(state)
    team_blockers = tuple(
        player.seat
        for player in state.players
        if player.seat in team_seats and 0 in player.pawns
    )
    partner = (team_seats[0] + len(state.players) // 2) % len(state.players)
    partner_blocked = _blocked_by_starts(state, (partner,), team_blockers, track)
    opponents_blocked = _blocked_by_starts(
        state, opponent_seats, team_blockers, track
    )
    return partner_blocked if opponents_blocked == 0 else 0


def _blocked_by_starts(
    state: engine.GameState,
    seats: tuple[int, ...],
    blocker_seats: tuple[int, ...],
    track: int,
) -> int:
    blocked = 0
    for seat in seats:
        player = engine._player_at_seat(state, seat)
        for position in player.pawns:
            if not 0 <= position < track:
                continue
            if any(
                position
                < (blocker_seat * 16 - seat * 16) % track
                for blocker_seat in blocker_seats
            ):
                blocked += 1
    return blocked
