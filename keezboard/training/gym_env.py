from __future__ import annotations

import random
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from keezboard import engine
from keezboard.training.aec_env import KeezAECEnv, ACTION_SIZE
from keezboard.training.guidelines import (
    DEFAULT_GUIDELINE_WEIGHTS,
    shaping_reward,
)


class KeezGymEnv(gym.Env):
    metadata = {"render_modes": ["ansi"]}

    def __init__(
        self,
        seed: int = 1000,
        team_seats: tuple[int, ...] = (0, 2),
        guideline_weights: dict[str, float] | None = None,
        player_count: int | None = None,
        model_family: str = "even",
        count_schedule: tuple[int, ...] | None = None,
    ):
        super().__init__()
        self.team_seats = team_seats
        if model_family not in ("even", "odd"):
            raise ValueError("model_family must be 'even' or 'odd'.")
        if player_count is None:
            player_count = 4 if model_family == "even" else 3
        if model_family == "even" and player_count not in (4, 6, 8):
            raise ValueError("even model player_count must be 4, 6, or 8.")
        if model_family == "odd" and player_count not in (3, 5, 7):
            raise ValueError("odd model player_count must be 3, 5, or 7.")
        if count_schedule is None:
            count_schedule = (
                (4, 6, 8) if model_family == "even" else (3, 5, 7)
            )
        self.model_family = model_family
        self.player_count = player_count
        self.count_schedule = tuple(count_schedule)
        self._count_index = 0
        self.guideline_weights = dict(
            DEFAULT_GUIDELINE_WEIGHTS
            if guideline_weights is None
            else guideline_weights
        )
        self._initial_seed = seed
        self._opponent_rng = random.Random(seed)
        self.aec = KeezAECEnv(
            seed=seed,
            team_seats=team_seats,
            player_count=player_count,
            model_family=model_family,
        )
        self.observation_space = self.aec.observation_space()
        self.action_space = spaces.Discrete(ACTION_SIZE)

    def reset(self, *, seed: int | None = None, options: dict[str, Any] | None = None):
        episode_seed_input = seed if seed is not None else self._initial_seed
        self._initial_seed = None
        super().reset(seed=episode_seed_input)
        episode_seed = int(self.np_random.integers(0, 2**32))
        self._opponent_rng = random.Random(episode_seed)
        if len(self.count_schedule) > 1:
            self.player_count = self.count_schedule[self._count_index]
            self._count_index = (self._count_index + 1) % len(self.count_schedule)
        self.aec.player_count = self.player_count
        if self.model_family == "even":
            half = self.player_count // 2
            self.team_seats = (0, half)
        else:
            self.team_seats = (0,)
        self.aec.team_seats = self.team_seats
        _, info = self.aec.reset(seed=episode_seed, options=options)
        self._advance_to_controlled_turn()
        return self.aec.observe(self.aec.agent_selection), info

    def step(self, action: int):
        if self.aec.state is None:
            raise RuntimeError("reset() must be called before step()")
        state = self.aec.state

        if state.status in ("finished", "stalled"):
            observation = self.aec.observe(self.aec.agent_selection)
            return observation, 0.0, True, state.status == "stalled", {}

        previous = self.aec._team_pawn_difference(self.team_seats)
        player = engine._player_at_seat(state, state.current_seat)
        actions = engine.legal_actions(state, player)
        guideline_reward = (
            shaping_reward(
                state,
                actions[action] if 0 <= action < len(actions) else actions[0],
                self.team_seats,
                self.guideline_weights,
            )
            if actions
            else 0.0
        )
        self.aec.step(action)
        self._advance_to_controlled_turn()
        reward = float(
            self.aec._team_pawn_difference(self.team_seats) - previous
            + guideline_reward
        )
        terminated = state.status == "finished"
        truncated = state.status == "stalled"
        observation = self.aec.observe(self.aec.agent_selection)
        return observation, reward, terminated, truncated, {}

    def _advance_to_controlled_turn(self) -> None:
        state = self.aec.state
        if state is None:
            raise RuntimeError("reset() must be called before advancing turns")
        while state.status == "playing" and state.current_seat not in self.team_seats:
            player = engine._player_at_seat(state, state.current_seat)
            actions = engine.legal_actions(state, player)
            if not actions:
                raise RuntimeError("No legal actions are available while the game is playing")
            engine.play_action(state, player, self._opponent_rng.choice(actions))
        self.aec._sync_to_current_seat()

    def _advance_to_team_turn(self) -> None:
        self._advance_to_controlled_turn()

    def action_masks(self) -> np.ndarray:
        return np.asarray(self.aec.action_mask(), dtype=np.int8)

    def render(self):
        return self.aec.render()

    def close(self):
        self.aec.close()
