from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from keezboard import engine
from keezboard.training.aec_env import KeezAECEnv
from keezboard.training.benchmark import paired_benchmark, run_round
from keezboard.training.cli import build_parser, run
from keezboard.training.guidelines import (
    DEFAULT_GUIDELINE_WEIGHTS,
    shaping_reward,
)
from keezboard.training.gym_env import KeezGymEnv


class TrainingTests(unittest.TestCase):
    def test_seeded_start_uses_the_5_4_4_deal_cycle(self) -> None:
        state = engine.new_room("Player 1")
        for number in range(2, 5):
            engine.add_player(state, f"Player {number}")

        engine.start_game(state, seed=1000)

        self.assertEqual(len(state.players), 4)
        self.assertEqual(state.deal_in_cycle, 1)
        self.assertEqual(state.hand_size, 5)

        first_deck = state.deck.copy()
        first_deal = state.deal_number
        engine._deal_next(state)
        self.assertEqual(state.deal_in_cycle, 2)
        self.assertEqual(state.hand_size, 4)
        engine._deal_next(state)
        self.assertEqual(state.deal_in_cycle, 3)
        self.assertEqual(state.hand_size, 4)
        self.assertNotEqual(first_deck, state.deck)
        self.assertNotEqual(first_deal, state.deal_number)

    def test_aec_environment_reset_and_legal_mask(self) -> None:
        env = KeezAECEnv(seed=1000)
        observation, info = env.reset(seed=1000)

        self.assertEqual(observation.shape, (72,))
        self.assertIn(env.agent_selection, env.possible_agents)
        self.assertEqual(sum(env.action_mask()), len(engine.legal_actions(
            env.state,
            engine._player_at_seat(env.state, env.state.current_seat),
        )))
        env.close()

    def test_gym_environment_observation_and_mask_follow_team_turns(self) -> None:
        env = KeezGymEnv(seed=1000, team_seats=(0, 2))
        observation, _ = env.reset(seed=1000)

        for _ in range(2):
            seat = env.aec.state.current_seat
            self.assertIn(seat, env.team_seats)
            self.assertEqual(
                sum(env.action_masks()),
                len(engine.legal_actions(
                    env.aec.state,
                    engine._player_at_seat(env.aec.state, seat),
                )),
            )
            self.assertEqual(
                observation.tolist(),
                env.aec.observe(f"player_{seat}").tolist(),
            )
            observation, _, terminated, truncated, _ = env.step(0)
            self.assertFalse(terminated or truncated)
        env.close()

    def test_gym_training_varies_reproducible_deals_and_uses_random_opponents(self) -> None:
        def dealt_cards(env):
            state = env.aec.state
            return (
                tuple(card["id"] for card in state.deck),
                tuple(
                    tuple(card["id"] for card in player.hand)
                    for player in state.players
                ),
            )

        env = KeezGymEnv(seed=1000)
        env.reset(seed=1000)
        first_deal = dealt_cards(env)
        env.reset()
        second_deal = dealt_cards(env)
        self.assertNotEqual(first_deal, second_deal)

        repeated_env = KeezGymEnv(seed=1000)
        repeated_env.reset(seed=1000)
        self.assertEqual(first_deal, dealt_cards(repeated_env))

        state = env.aec.state
        opponent = engine._player_at_seat(state, 1)
        opponent.hand = [{"id": "test-ace", "rank": "A", "suit": "hearts"}]
        state.current_seat = 1

        class LastAction:
            def __init__(self):
                self.actions = []

            def choice(self, actions):
                self.actions.append(actions)
                return actions[-1]

        chooser = LastAction()
        env._opponent_rng = chooser
        env._advance_to_team_turn()

        self.assertEqual(len(chooser.actions), 1)
        self.assertEqual(opponent.pawns[3], 0)
        env.close()
        repeated_env.close()

    def test_policy_and_baseline_benchmark_record_20_seeded_rounds(self) -> None:
        seeds = list(range(1000, 1020))
        result = paired_benchmark(
            seeds,
            policy=lambda state, actions: actions[0],
            alpha=0.05,
        )

        self.assertEqual(result["seed_list"], seeds)
        self.assertEqual(len(result["baseline_scores"]), 40)
        self.assertEqual(len(result["policy_scores"]), 40)
        self.assertEqual(len(result["paired_differences"]), 40)
        for score in result["baseline_scores"] + result["policy_scores"]:
            self.assertGreaterEqual(score, -8)
            self.assertLessEqual(score, 8)
        self.assertIn(result["status"], ("passed", "experimental/failed"))

    def test_guideline_reward_penalizes_discarding_a_teammate_pawn(self) -> None:
        state = engine.new_room("Player 1")
        for number in range(2, 5):
            engine.add_player(state, f"Player {number}")
        engine.start_game(state, seed=1000)
        state.players[0].pawns[0] = 5
        state.players[2].pawns[0] = 38
        state.players[0].hand = [{"id": "move", "rank": "2"}]
        action = {
            "card_id": "move",
            "type": "move",
            "moves": [{"player_id": state.players[0].id, "pawn": 0, "steps": 1}],
        }

        self.assertLess(shaping_reward(state, action, (0, 2)), 0)

    def test_guideline_reward_favors_four_from_start_to_unblock_partner(self) -> None:
        state = engine.new_room("Player 1")
        for number in range(2, 5):
            engine.add_player(state, f"Player {number}")
        engine.start_game(state, seed=1000)
        state.players[0].pawns[0] = 0
        state.players[2].pawns[0] = 10
        state.players[0].hand = [{"id": "four", "rank": "4"}]
        action = {
            "card_id": "four",
            "type": "move",
            "moves": [{"player_id": state.players[0].id, "pawn": 0, "steps": -4}],
        }

        self.assertGreater(shaping_reward(state, action, (0, 2)), 0.8)

    def test_guideline_weight_changes_opponent_discard_reward(self) -> None:
        state = engine.new_room("Player 1")
        for number in range(2, 5):
            engine.add_player(state, f"Player {number}")
        engine.start_game(state, seed=1000)
        state.players[0].pawns[0] = 5
        state.players[1].pawns[0] = 56
        state.players[0].hand = [{"id": "three", "rank": "3"}]
        action = {
            "card_id": "three",
            "type": "move",
            "moves": [{"player_id": state.players[0].id, "pawn": 0, "steps": 3}],
        }

        heavier_opponent_loss_reward = {
            **DEFAULT_GUIDELINE_WEIGHTS,
            "opponent_pawn_loss_reward": 1.0,
        }
        self.assertGreater(
            shaping_reward(state, action, (0, 2), heavier_opponent_loss_reward),
            shaping_reward(state, action, (0, 2)),
        )

    def test_cli_writes_policy_report_and_failed_models_remain_experimental(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            args = build_parser().parse_args([
                "--timesteps", "1",
                "--output-path", str(output),
                "--seed-list", "1000", "1001",
                "--evaluation-rounds", "2",
                "--run-id", "test-run",
            ])
            result = run(args)
            run_dir = output / "test-run"

            self.assertTrue((run_dir / "policy.zip").is_file())
            self.assertTrue((run_dir / "benchmark-report.json").is_file())
            self.assertEqual(result["run_id"], "test-run")
            report = json.loads((run_dir / "benchmark-report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["seed_list"], [1000, 1001])
            self.assertIn("baseline_scores", report)
            self.assertIn("policy_scores", report)
            self.assertIn("p_value", report)
            self.assertIn(report["status"], ("passed", "experimental/failed"))

    def test_optuna_trials_train_selected_parameters_and_record_search(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            args = build_parser().parse_args([
                "--timesteps", "20",
                "--output-path", directory,
                "--seed-list", "1000", "1001",
                "--evaluation-rounds", "2",
                "--optuna-trials", "2",
                "--tuning-seeds", "2000", "2001",
                "--run-id", "tuned-run",
            ])
            benchmark_result = {
                "seed_list": [1000, 1001],
                "pass": False,
                "experimental": True,
                "status": "experimental/failed",
                "mean_difference": 0.25,
            }

            def fake_train(
                output_dir,
                timesteps,
                hyperparameters=None,
                guideline_weights=None,
            ):
                return Path(output_dir) / "policy.zip"

            with (
                patch("keezboard.training.cli.train_policy", side_effect=fake_train) as train,
                patch("keezboard.training.cli.load_policy", return_value=lambda *_: 0),
                patch(
                    "keezboard.training.cli.paired_benchmark",
                    return_value=benchmark_result,
                ),
            ):
                report = run(args)

            optimization = report["optimization"]
            self.assertEqual(len(optimization["trials"]), 2)
            self.assertEqual(optimization["startup_trials"], 1)
            self.assertEqual(optimization["tuning_seed_list"], [2000, 2001])
            self.assertEqual(optimization["best_value"], 0.25)
            self.assertEqual(
                set(optimization["best_guideline_weights"]),
                set(DEFAULT_GUIDELINE_WEIGHTS),
            )
            self.assertEqual(
                set(optimization["trials"][0]["guideline_weights"]),
                set(DEFAULT_GUIDELINE_WEIGHTS),
            )
            self.assertEqual(train.call_count, 3)
            self.assertEqual(
                train.call_args.kwargs["hyperparameters"],
                optimization["best_params"],
            )
            self.assertEqual(
                train.call_args.kwargs["guideline_weights"],
                optimization["best_guideline_weights"],
            )
            persisted = json.loads(
                (Path(directory) / "tuned-run" / "benchmark-report.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(persisted["optimization"]["sampler"], "TPESampler")
            self.assertEqual(persisted["hyperparameters"], optimization["best_params"])
            self.assertEqual(
                persisted["guideline_weights"],
                optimization["best_guideline_weights"],
            )


if __name__ == "__main__":
    unittest.main()
