from __future__ import annotations

from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from keezboard import engine
from keezboard.training.aec_env import KeezAECEnv, ACTION_SIZE


class KeezGymEnv(gym.Env):
    metadata = {"render_modes": ["ansi"]}

    def __init__(self, seed: int = 1000, team_seats: tuple[int, int] = (0, 2)):
        super().__init__()
        self.team_seats = team_seats
        self.seed_value = seed
        self.aec = KeezAECEnv(seed=seed, team_seats=team_seats)
        self.observation_space = self.aec.observation_space()
        self.action_space = spaces.Discrete(ACTION_SIZE)

    def reset(self, *, seed: int | None = None, options: dict[str, Any] | None = None):
        if seed is not None:
            self.seed_value = seed
        return self.aec.reset(seed=self.seed_value, options=options)

    def step(self, action: int):
        if self.aec.state is None:
            raise RuntimeError("reset() must be called before step()")
        state = self.aec.state
        while state.status == "playing" and state.current_seat not in self.team_seats:
            player = engine._player_at_seat(state, state.current_seat)
            actions = engine.legal_actions(state, player)
            if not actions:
                break
            engine.play_action(state, player, actions[0])

        if state.status in ("finished", "stalled"):
            observation = self.aec.observe(self.aec.agent_selection)
            return observation, 0.0, True, state.status == "stalled", {}

        previous = self.aec._combined_team_home(self.team_seats)
        self.aec.step(action)
        new_state = self.aec.state
        reward = float(self.aec._combined_team_home(self.team_seats) - previous)
        terminated = new_state.status == "finished"
        truncated = new_state.status == "stalled"
        observation = self.aec.observe(self.aec.agent_selection)
        return observation, reward, terminated, truncated, {}

    def action_masks(self) -> np.ndarray:
        return np.asarray(self.aec.action_mask(), dtype=np.int8)

    def render(self):
        return self.aec.render()

    def close(self):
        self.aec.close()
