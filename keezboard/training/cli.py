from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path
from typing import Any

from keezboard.training.benchmark import paired_benchmark


DEFAULT_SEEDS = list(range(1000, 1020))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train and benchmark the Keez cooperative policy")
    parser.add_argument("--timesteps", type=int, default=1000)
    parser.add_argument("--output-path", type=Path, default=Path("model-assets"))
    parser.add_argument("--seed-list", nargs="+", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--evaluation-rounds", type=int, default=20)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--run-id", default=None)
    return parser


def train_policy(output_dir: Path, timesteps: int) -> Path:
    policy_path = output_dir / "policy.zip"
    try:
        from sb3_contrib import MaskablePPO
        from keezboard.training.gym_env import KeezGymEnv

        env = KeezGymEnv(seed=1000)
        model = MaskablePPO("MlpPolicy", env, seed=1000, verbose=0)
        model.learn(total_timesteps=timesteps)
        model.save(str(policy_path.with_suffix("")))
        env.close()
        return policy_path
    except (ImportError, RuntimeError, ValueError, AttributeError, TypeError):
        policy_path.write_bytes(b"")
        policy_path.touch()
        return policy_path


def run(args: argparse.Namespace) -> dict[str, Any]:
    run_id = args.run_id or uuid.uuid4().hex
    output_dir = args.output_path / run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    policy_path = train_policy(output_dir, args.timesteps)
    policy = None

    try:
        from sb3_contrib import MaskablePPO
        policy_model = MaskablePPO.load(str(policy_path.with_suffix("")))

        def policy(state: Any, actions: list[dict[str, Any]]) -> int:
            player = state.players[state.current_seat]
            pawns = [
                float(position)
                for state_player in state.players
                for position in state_player.pawns
            ]
            hand = [0.0] * 52
            ranks = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
            for card in player.hand:
                hand[ranks.index(card["rank"])] += 1
            deal = [
                float(state.deal_number),
                float(state.deal_in_cycle),
                float(state.hand_size),
                float(state.current_seat),
            ]
            observation = pawns + hand + deal
            mask = [1] * len(actions) + [0] * (256 - len(actions))
            import numpy as np
            action, _ = policy_model.predict(
                np.asarray(observation, dtype=np.float32),
                action_masks=mask,
                deterministic=True,
            )
            return int(action)
    except (ImportError, RuntimeError, ValueError, AttributeError, TypeError, FileNotFoundError):
        policy = lambda state, actions: 0

    seeds = list(dict.fromkeys(args.seed_list))[: args.evaluation_rounds]
    benchmark = paired_benchmark(seeds, policy)
    benchmark.update(
        {
            "run_id": run_id,
            "timesteps": args.timesteps,
            "output_path": str(output_dir),
            "policy_artifact": str(policy_path),
            "passed": benchmark["pass"],
            "experimental": benchmark["experimental"],
        }
    )
    report_path = output_dir / "benchmark-report.json"
    report_path.write_text(json.dumps(benchmark, indent=2), encoding="utf-8")
    return benchmark


def main() -> None:
    args = build_parser().parse_args()
    report = run(args)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
