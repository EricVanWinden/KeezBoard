from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from keezboard import engine
from keezboard.training.aec_env import KeezAECEnv
from keezboard.training.benchmark import paired_benchmark, run_round
from keezboard.training.cli import build_parser, run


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
        self.assertIn(result["status"], ("passed", "experimental/failed"))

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


if __name__ == "__main__":
    unittest.main()
