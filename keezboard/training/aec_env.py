from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np

try:
    from pettingzoo import AECEnv
    from pettingzoo.utils.agent_selector import AgentSelector
except ImportError:
    AECEnv = object
    AgentSelector = None

from keezboard import engine


ACTION_SIZE = 256
RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")


class KeezAECEnv(AECEnv):
    metadata = {"render_modes": ["ansi"], "name": "keez_v1"}

    def __init__(
        self,
        seed: int | None = None,
        team_seats: tuple[int, ...] = (0, 2),
        player_count: int = 4,
        model_family: str = "even",
    ):
        super().__init__()
        self.initial_seed = seed
        self.team_seats = team_seats
        if not 3 <= player_count <= 8:
            raise ValueError("player_count must be between 3 and 8.")
        if model_family not in ("even", "odd"):
            raise ValueError("model_family must be 'even' or 'odd'.")
        self.player_count = player_count
        self.model_family = model_family
        self.possible_agents = [f"player_{seat}" for seat in range(player_count)]
        self.agents = list(self.possible_agents)
        self.state: engine.GameState | None = None
        self._cumulative_rewards = {agent: 0.0 for agent in self.agents}
        self._rewards = {agent: 0.0 for agent in self.agents}
        self._terminations = {agent: False for agent in self.agents}
        self._truncations = {agent: False for agent in self.agents}
        self._infos = {agent: {} for agent in self.agents}
        self._agent_selector = None
        self.agent_selection = self.agents[0]

    @lru_cache(maxsize=None)
    def observation_space(self, agent: str | None = None):
        try:
            import gymnasium as gym
            return gym.spaces.Box(
                low=-1,
                high=256,
                shape=(32 + 52 + 5,),
                dtype=np.float32,
            )
        except ImportError:
            return None

    @lru_cache(maxsize=None)
    def action_space(self, agent: str | None = None):
        try:
            import gymnasium as gym
            return gym.spaces.Discrete(ACTION_SIZE)
        except ImportError:
            return None

    def reset(self, seed: int | None = None, options: dict[str, Any] | None = None):
        if seed is not None:
            self.initial_seed = seed
        state = engine.new_room("Player 1")
        for number in range(2, self.player_count + 1):
            engine.add_player(state, f"Player {number}")
        engine.start_game(state, seed=self.initial_seed)
        self.state = state
        self.agents = list(self.possible_agents)
        self._cumulative_rewards = {agent: 0.0 for agent in self.agents}
        self._rewards = {agent: 0.0 for agent in self.agents}
        self._terminations = {agent: False for agent in self.agents}
        self._truncations = {agent: False for agent in self.agents}
        self._infos = {agent: {} for agent in self.agents}
        if AgentSelector is not None:
            self._agent_selector = AgentSelector(self.agents)
        self._sync_to_current_seat()
        return self.observe(self.agent_selection), self._infos.copy()

    def observe(self, agent: str):
        if self.state is None:
            return np.zeros(89, dtype=np.float32)
        seat = int(agent.rsplit("_", 1)[1])
        player = engine._player_at_seat(self.state, seat)
        pawns = [
            pawn
            for state_player in self.state.players
            for pawn in state_player.pawns
        ]
        pawns.extend([-1.0] * (32 - len(pawns)))
        pawns_array = np.asarray(pawns, dtype=np.float32)
        hand = np.zeros(52, dtype=np.float32)
        for card in player.hand:
            rank_index = RANKS.index(card["rank"])
            hand[rank_index] += 1
        deal = np.asarray(
            [
                float(self.state.deal_number),
                float(self.state.deal_in_cycle),
                float(self.state.hand_size),
                float(self.state.current_seat),
                float(len(self.state.players)),
            ],
            dtype=np.float32,
        )
        return np.concatenate((pawns_array, hand, deal)).astype(np.float32)

    def observation_for_agent(self, agent: str):
        return self.observe(agent)

    def action_mask(self, agent: str | None = None) -> list[int]:
        if self.state is None:
            return [0] * ACTION_SIZE
        agent = agent or self.agent_selection
        seat = int(agent.rsplit("_", 1)[1])
        player = engine._player_at_seat(self.state, seat)
        actions = engine.legal_actions(self.state, player)
        mask = [0] * ACTION_SIZE
        for index in range(min(len(actions), ACTION_SIZE)):
            mask[index] = 1
        return mask

    @property
    def rewards(self):
        return self._rewards

    @property
    def terminations(self):
        return self._terminations

    @property
    def truncations(self):
        return self._truncations

    @property
    def infos(self):
        return self._infos

    @property
    def cumulative_rewards(self):
        return self._cumulative_rewards

    def last(self, observe: bool = True):
        agent = self.agent_selection
        return (
            self.observe(agent) if observe else None,
            self._rewards[agent],
            self._terminations[agent],
            self._truncations[agent],
            self._infos[agent],
        )

    def step(self, action: int):
        if self.state is None:
            raise RuntimeError("reset() must be called before step()")
        agent = self.agent_selection
        seat = int(agent.rsplit("_", 1)[1])
        player = engine._player_at_seat(self.state, seat)
        actions = engine.legal_actions(self.state, player)
        previous_team_score = self._team_pawn_difference(self.team_seats)
        if action < 0 or action >= len(actions):
            action = 0
        if actions:
            engine.play_action(self.state, player, actions[action])

        for key in self._rewards:
            self._rewards[key] = 0.0
        team_score = self._team_pawn_difference(self.team_seats)
        for seat_value in self.team_seats:
            self._rewards[f"player_{seat_value}"] = float(team_score - previous_team_score)
        self._sync_to_current_seat()

        terminated = self.state.status == "finished"
        stalled = self.state.status == "stalled"
        for key in self._terminations:
            self._terminations[key] = terminated
        for key in self._truncations:
            self._truncations[key] = stalled

        for key in self.agents:
            self._cumulative_rewards[key] += self._rewards[key]

    def render(self):
        if self.state is None:
            return ""
        return "\n".join(
            f"{player.name}: {player.pawns}"
            for player in self.state.players
        )

    def close(self):
        return None

    def _sync_to_current_seat(self) -> None:
        if self.state is None:
            return
        if self.state.status in ("finished", "stalled"):
            self.agent_selection = f"player_{self.state.current_seat}"
            return
        seat = self.state.current_seat
        self.agent_selection = f"player_{seat}"
        if self._agent_selector is not None:
            self._agent_selector.reinit(list(self.agents))

    def _combined_team_home(self, seats: tuple[int, int]) -> int:
        if self.state is None:
            return 0
        track = engine._track_length(self.state)
        return sum(
            sum(position >= track for position in player.pawns)
            for seat in seats
            for player in [engine._player_at_seat(self.state, seat)]
        )

    def _team_pawn_difference(self, seats: tuple[int, int]) -> int:
        if self.state is None:
            return 0
        opponent_seats = tuple(
            seat for seat in range(len(self.state.players)) if seat not in seats
        )
        return (
            self._combined_team_home(seats)
            - self._combined_team_home(opponent_seats)
        )
