from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from keezboard import engine
from keezboard.training.aec_env import KeezAECEnv
from keezboard.training.benchmark import benchmark_score, paired_benchmark, run_round
from keezboard.training.cli import build_parser, main, run
from keezboard.training.guidelines import (
    DEFAULT_GUIDELINE_WEIGHTS,
    shaping_reward,
)
from keezboard.training.gym_env import KeezGymEnv


class TrainingTests(unittest.TestCase):
    def test_cli_requires_even_or_odd_model(self) -> None:
        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args([])
        even_args = parser.parse_args(["--model", "even"])
        odd_args = parser.parse_args(["--model", "odd"])
        self.assertEqual(even_args.model, "even")
        self.assertEqual(odd_args.model, "odd")
        with self.assertRaises(SystemExit):
            parser.parse_args(["--model", "invalid"])

    def test_parameterized_environment_supports_all_player_counts(self) -> None:
        for player_count in (3, 4, 5, 6, 7, 8):
            family = "even" if player_count in (4, 6, 8) else "odd"
            env = KeezAECEnv(
                seed=1000,
                player_count=player_count,
                model_family=family,
            )
            observation, _ = env.reset(seed=1000)
            self.assertEqual(len(env.possible_agents), player_count)
            self.assertEqual(observation.shape, (89,))
            self.assertEqual(len(env.state.players), player_count)
            self.assertEqual(env.state.hand_size, 5)
            env.close()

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

        self.assertEqual(observation.shape, (89,))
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
        policy_events = result["events"]["policy_by_orientation"]["0-2"]
        self.assertEqual(len(policy_events), len(seeds))
        self.assertEqual(policy_events[0]["seed"], seeds[0])
        self.assertTrue(policy_events[0]["notices"])
        self.assertEqual(result["notice_limit"], 1000)
        self.assertEqual(result["win_bonus"], 4)
        self.assertEqual(result["loss_penalty"], 4)
        self.assertEqual(result["score_range"], [-12, 12])
        for score in result["baseline_scores"] + result["policy_scores"]:
            self.assertGreaterEqual(score, -12)
            self.assertLessEqual(score, 12)
        self.assertIn(result["status"], ("passed", "experimental/failed"))

    def test_benchmark_supports_even_and_odd_player_families(self) -> None:
        seeds = list(range(1000, 1020))
        for player_count in (4, 6, 8):
            result = paired_benchmark(
                seeds,
                policy=lambda state, actions: actions[0],
                player_count=player_count,
                model_family="even",
            )
            self.assertEqual(result["player_count"], player_count)
            self.assertEqual(result["seed_coverage"], 20)
            self.assertEqual(result["coverage_pass"], True)
        for player_count in (3, 5, 7):
            result = paired_benchmark(
                seeds,
                policy=lambda state, actions: actions[0],
                player_count=player_count,
                model_family="odd",
            )
            self.assertEqual(result["player_count"], player_count)
            self.assertEqual(result["score"], "individual_pawns_in_home")
            self.assertIn("baseline_win_rate", result)
            self.assertIn("policy_win_rate", result)

    def test_benchmark_score_adds_win_bonus_and_opponent_win_penalty(self) -> None:
        state = engine.new_room("Player 1")
        for number in range(2, 5):
            engine.add_player(state, f"Player {number}")
        track = engine._track_length(state)

        def set_home_counts(team_home: int, opponent_home: int) -> None:
            counts = [team_home, opponent_home]
            for seats, count in zip(((0, 2), (1, 3)), counts):
                for seat in seats:
                    player = engine._player_at_seat(state, seat)
                    pawns_home = min(count, 4)
                    player.pawns = [track] * pawns_home + [-1] * (4 - pawns_home)
                    count -= pawns_home

        set_home_counts(8, 1)
        state.winner_player_ids = [state.players[0].id, state.players[2].id]
        win_against_one = benchmark_score(state, (0, 2))

        set_home_counts(8, 7)
        win_against_seven = benchmark_score(state, (0, 2))
        self.assertEqual(win_against_one, 11)
        self.assertEqual(win_against_seven, 5)
        self.assertGreater(win_against_one, win_against_seven)

        set_home_counts(7, 8)
        state.winner_player_ids = [state.players[1].id, state.players[3].id]
        self.assertEqual(benchmark_score(state, (0, 2)), -5)

        state.winner_player_ids.clear()
        self.assertEqual(benchmark_score(state, (0, 2)), -1)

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
                "--model", "even",
                "--timesteps", "1",
                "--output-path", str(output),
                "--seed-list", "1000", "1001",
                "--evaluation-rounds", "2",
                "--run-id", "test-run",
            ])
            result = run(args)
            run_dir = output / "test-run"
            events_path = run_dir / "benchmark-events.json"

            self.assertTrue((run_dir / "policy.zip").is_file())
            self.assertTrue((run_dir / "benchmark-report.json").is_file())
            self.assertTrue(events_path.is_file())
            self.assertEqual(result["run_id"], "test-run")
            report = json.loads((run_dir / "benchmark-report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["seed_list"], [1000, 1001])
            self.assertEqual(report["events_path"], str(events_path))
            self.assertNotIn("events", report)
            events = json.loads(events_path.read_text(encoding="utf-8"))
            self.assertTrue(events["policy_by_orientation"]["0-2"][0]["notices"])
            self.assertIn("baseline_scores", report)
            self.assertIn("policy_scores", report)
            self.assertIn("p_value", report)
            self.assertIn(report["status"], ("passed", "experimental/failed"))

    def test_cli_prints_summary_without_game_messages(self) -> None:
        args = build_parser().parse_args(["--model", "even"])
        report = {
            "run_id": "test-run",
            "events_path": "benchmark-events.json",
            "events": {
                "policy_by_orientation": {
                    "0-2": [{"notices": ["Example player move."]}],
                },
            },
        }
        with (
            patch("keezboard.training.cli.build_parser") as parser,
            patch("keezboard.training.cli.run", return_value=report),
            patch("sys.stdout", new_callable=io.StringIO) as stdout,
        ):
            parser.return_value.parse_args.return_value = args
            main()

        self.assertIn("test-run", stdout.getvalue())
        self.assertIn("benchmark-events.json", stdout.getvalue())
        self.assertNotIn("Example player move.", stdout.getvalue())

    def test_cli_can_train_with_recorded_trial_16_settings_without_optuna(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            args = build_parser().parse_args([
                "--model", "even",
                "--trial-16",
                "--timesteps", "1",
                "--output-path", directory,
                "--seed-list", "1000",
                "--evaluation-rounds", "1",
                "--run-id", "trial-16",
            ])
            benchmark_result = {
                "pass": False,
                "experimental": True,
                "status": "experimental/failed",
                "events": {
                    "baseline_by_orientation": {},
                    "policy_by_orientation": {},
                },
            }
            expected_hyperparameters = {
                "learning_rate": 0.0000189820,
                "gamma": 0.9631069,
                "gae_lambda": 0.9094121,
                "ent_coef": 2.65480e-06,
                "clip_range": 0.2002111,
                "n_steps": 2048,
                "batch_size": 32,
            }
            expected_guideline_weights = {
                "team_progress": 0.00228266,
                "team_pawn_loss_penalty": 2.376811,
                "opponent_pawn_loss_reward": 0.2622260,
                "partner_block_penalty": 1.009098,
                "four_card_near_home_bonus": 0.208905,
                "keep_start_penalty": 0.091153,
            }

            with (
                patch(
                    "keezboard.training.cli.train_policy",
                    return_value=Path(directory) / "trial-16" / "policy.zip",
                ) as train,
                patch("keezboard.training.cli.load_policy", return_value=lambda *_: 0),
                patch(
                    "keezboard.training.cli.paired_benchmark",
                    return_value=benchmark_result,
                ),
            ):
                report = run(args)

            train.assert_called_once_with(
                Path(directory) / "trial-16",
                1,
                hyperparameters=expected_hyperparameters,
                guideline_weights=expected_guideline_weights,
            )
            self.assertEqual(report["hyperparameters"], expected_hyperparameters)
            self.assertEqual(report["guideline_weights"], expected_guideline_weights)
            self.assertEqual(report["optimization"]["trial_number"], 16)
            self.assertEqual(report["optimization"]["best_value"], 0.650)
            self.assertFalse(report["optimization"]["enabled"])

            conflicting_args = build_parser().parse_args([
                "--model", "even",
                "--trial-16",
                "--optuna-trials", "1",
            ])
            with self.assertRaisesRegex(ValueError, "cannot be combined"):
                run(conflicting_args)

    def test_optuna_trials_train_selected_parameters_and_record_search(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            args = build_parser().parse_args([
                "--model", "even",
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
                "events": {
                    "baseline_by_orientation": {},
                    "policy_by_orientation": {},
                },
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
