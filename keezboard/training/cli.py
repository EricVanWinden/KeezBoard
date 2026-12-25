from __future__ import annotations

import argparse
import json
import tempfile
import uuid
from pathlib import Path
from typing import Any

from keezboard.training.benchmark import paired_benchmark
from keezboard.training.guidelines import DEFAULT_GUIDELINE_WEIGHTS


DEFAULT_SEEDS = list(range(1000, 1020))
DEFAULT_TUNING_SEEDS = list(range(2000, 2005))
TRIAL_16_HYPERPARAMETERS: dict[str, int | float] = {
    "learning_rate": 0.0000189820,
    "gamma": 0.9631069,
    "gae_lambda": 0.9094121,
    "ent_coef": 2.65480e-06,
    "clip_range": 0.2002111,
    "n_steps": 2048,
    "batch_size": 32,
}
TRIAL_16_GUIDELINE_WEIGHTS = {
    "team_progress": 0.00228266,
    "team_pawn_loss_penalty": 2.376811,
    "opponent_pawn_loss_reward": 0.2622260,
    "partner_block_penalty": 1.009098,
    "four_card_near_home_bonus": 0.208905,
    "keep_start_penalty": 0.091153,
}
GUIDELINE_WEIGHT_RANGES = {
    "team_progress": (0.001, 0.1, True),
    "team_pawn_loss_penalty": (1.0, 5.0, True),
    "opponent_pawn_loss_reward": (0.05, 1.0, True),
    "partner_block_penalty": (0.25, 2.0, True),
    "four_card_near_home_bonus": (0.05, 1.0, True),
    "keep_start_penalty": (0.05, 1.0, True),
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train and benchmark the Keez cooperative policy")
    parser.add_argument("--timesteps", type=int, default=1000)
    parser.add_argument("--output-path", type=Path, default=Path("model-assets"))
    parser.add_argument("--seed-list", nargs="+", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--evaluation-rounds", type=int, default=20)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--run-id", default=None)
    parser.add_argument(
        "--trial-16",
        action="store_true",
        help="Train with the recorded PPO parameters and guideline weights from Optuna trial 16.",
    )
    parser.add_argument(
        "--optuna-trials",
        type=int,
        default=0,
        help="Run this many TPE hyperparameter trials before final training (default: disabled).",
    )
    parser.add_argument(
        "--tuning-timesteps",
        type=int,
        default=None,
        help="Timesteps per trial; defaults to one fifth of --timesteps.",
    )
    parser.add_argument(
        "--tuning-seeds",
        nargs="+",
        type=int,
        default=DEFAULT_TUNING_SEEDS,
        help="Holdout seeds used to score Optuna trials.",
    )
    return parser


def train_policy(
    output_dir: Path,
    timesteps: int,
    hyperparameters: dict[str, int | float] | None = None,
    guideline_weights: dict[str, float] | None = None,
) -> Path:
    from sb3_contrib import MaskablePPO
    from keezboard.training.gym_env import KeezGymEnv

    policy_path = output_dir / "policy.zip"
    env = KeezGymEnv(seed=1000, guideline_weights=guideline_weights)
    try:
        model = MaskablePPO(
            "MlpPolicy",
            env,
            seed=1000,
            verbose=0,
            **(hyperparameters or {}),
        )
        model.learn(total_timesteps=timesteps)
        model.save(str(policy_path.with_suffix("")))
    finally:
        env.close()
    return policy_path


def load_policy(policy_path: Path):
    import numpy as np
    from sb3_contrib import MaskablePPO

    policy_model = MaskablePPO.load(str(policy_path.with_suffix("")))
    ranks = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")

    def policy(state: Any, actions: list[dict[str, Any]]) -> int:
        player = state.players[state.current_seat]
        pawns = [
            float(position)
            for state_player in state.players
            for position in state_player.pawns
        ]
        hand = [0.0] * 52
        for card in player.hand:
            hand[ranks.index(card["rank"])] += 1
        observation = pawns + hand + [
            float(state.deal_number),
            float(state.deal_in_cycle),
            float(state.hand_size),
            float(state.current_seat),
        ]
        if len(actions) > 256:
            raise ValueError(f"The game produced {len(actions)} legal actions; maximum is 256.")
        action_mask = np.zeros(256, dtype=np.int8)
        action_mask[:len(actions)] = 1
        action, _ = policy_model.predict(
            np.asarray(observation, dtype=np.float32),
            action_masks=action_mask,
            deterministic=True,
        )
        return int(action)

    return policy


def _suggest_hyperparameters(trial: Any) -> dict[str, int | float]:
    return {
        "learning_rate": trial.suggest_float("learning_rate", 1e-5, 3e-3, log=True),
        "gamma": trial.suggest_float("gamma", 0.90, 0.999),
        "gae_lambda": trial.suggest_float("gae_lambda", 0.80, 0.99),
        "ent_coef": trial.suggest_float("ent_coef", 1e-8, 0.05, log=True),
        "clip_range": trial.suggest_float("clip_range", 0.10, 0.30),
        "n_steps": trial.suggest_categorical("n_steps", [256, 512, 1024, 2048]),
        "batch_size": trial.suggest_categorical("batch_size", [32, 64, 128, 256]),
    }


def _suggest_guideline_weights(trial: Any) -> dict[str, float]:
    return {
        name: trial.suggest_float(
            f"guideline_{name}_weight",
            low,
            high,
            log=log,
        )
        for name, (low, high, log) in GUIDELINE_WEIGHT_RANGES.items()
    }


def _guideline_weights_from_params(params: dict[str, Any]) -> dict[str, float]:
    return {
        name: params[f"guideline_{name}_weight"]
        for name in GUIDELINE_WEIGHT_RANGES
    }


def optimize_hyperparameters(args: argparse.Namespace) -> dict[str, Any]:
    import optuna

    tuning_timesteps = args.tuning_timesteps or max(1, args.timesteps // 5)
    startup_trials = min(5, max(1, args.optuna_trials // 3))
    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(
            seed=1000,
            n_startup_trials=startup_trials,
        ),
    )

    def objective(trial: Any) -> float:
        hyperparameters = _suggest_hyperparameters(trial)
        guideline_weights = _suggest_guideline_weights(trial)
        with tempfile.TemporaryDirectory(prefix="keez-optuna-") as trial_dir:
            policy_path = train_policy(
                Path(trial_dir),
                tuning_timesteps,
                hyperparameters=hyperparameters,
                guideline_weights=guideline_weights,
            )
            result = paired_benchmark(
                args.tuning_seeds,
                load_policy(policy_path),
                alpha=args.alpha,
            )
        trial.set_user_attr("mean_difference", result["mean_difference"])
        return float(result["mean_difference"])

    study.optimize(objective, n_trials=args.optuna_trials)
    return {
        "enabled": True,
        "sampler": "TPESampler",
        "startup_trials": startup_trials,
        "objective": (
            "mean paired policy-minus-baseline score using team pawn difference "
            "with win bonus and opponent-win penalty"
        ),
        "tuning_timesteps": tuning_timesteps,
        "tuning_seed_list": list(args.tuning_seeds),
        "best_value": study.best_value,
        "best_params": {
            name: value
            for name, value in study.best_params.items()
            if not name.startswith("guideline_")
        },
        "best_guideline_weights": _guideline_weights_from_params(
            study.best_params
        ),
        "trials": [
            {
                "number": trial.number,
                "value": trial.value,
                "params": trial.params,
                "guideline_weights": _guideline_weights_from_params(
                    trial.params
                ),
                "state": trial.state.name,
            }
            for trial in study.trials
        ],
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    if args.optuna_trials < 0:
        raise ValueError("--optuna-trials must be zero or greater.")
    if args.trial_16 and args.optuna_trials:
        raise ValueError("--trial-16 cannot be combined with --optuna-trials.")
    if args.optuna_trials and args.tuning_timesteps is not None and args.tuning_timesteps <= 0:
        raise ValueError("--tuning-timesteps must be greater than zero.")

    run_id = args.run_id or uuid.uuid4().hex
    output_dir = args.output_path / run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    if args.trial_16:
        optimization = {
            "enabled": False,
            "source": "recorded_optuna_trial",
            "trial_number": 16,
            "best_value": 0.650,
            "recorded_score_metric": (
                "mean paired team pawn difference before the win/loss adjustment"
            ),
            "best_params": dict(TRIAL_16_HYPERPARAMETERS),
            "best_guideline_weights": dict(TRIAL_16_GUIDELINE_WEIGHTS),
        }
    elif args.optuna_trials:
        optimization = optimize_hyperparameters(args)
    else:
        optimization = {
            "enabled": False,
            "best_params": {},
            "best_guideline_weights": dict(DEFAULT_GUIDELINE_WEIGHTS),
        }
    hyperparameters = optimization["best_params"]
    guideline_weights = optimization["best_guideline_weights"]
    policy_path = train_policy(
        output_dir,
        args.timesteps,
        hyperparameters=hyperparameters,
        guideline_weights=guideline_weights,
    )
    policy = load_policy(policy_path)

    seeds = list(dict.fromkeys(args.seed_list))[: args.evaluation_rounds]
    benchmark = paired_benchmark(seeds, policy, alpha=args.alpha)
    benchmark.update(
        {
            "run_id": run_id,
            "timesteps": args.timesteps,
            "output_path": str(output_dir),
            "policy_artifact": str(policy_path),
            "hyperparameters": hyperparameters,
            "guideline_weights": guideline_weights,
            "optimization": optimization,
            "passed": benchmark["pass"],
            "experimental": benchmark["experimental"],
        }
    )
    events_path = output_dir / "benchmark-events.json"
    events_path.write_text(json.dumps(benchmark["events"], indent=2), encoding="utf-8")
    benchmark["events_path"] = str(events_path)
    report_path = output_dir / "benchmark-report.json"
    report = dict(benchmark)
    report.pop("events")
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return benchmark


def main() -> None:
    args = build_parser().parse_args()
    report = run(args)
    # report.pop("events")
    # print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
