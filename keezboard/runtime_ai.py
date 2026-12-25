from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from keezboard import engine
from keezboard.training.cli import load_policy

Policy = Callable[[engine.GameState, list[dict[str, Any]]], int]


def load_policies(model_dir: str | Path | None = None) -> dict[str, Policy]:
    directory = Path(model_dir) if model_dir is not None else Path(__file__).parent / "models"
    policies: dict[str, Policy] = {}
    for family in ("odd", "even"):
        archive = directory / f"{family}_policy.zip"
        if not archive.is_file():
            raise RuntimeError(
                f"Missing required AI policy archive: {archive}. "
                "Both odd_policy.zip and even_policy.zip must be present."
            )
        try:
            policies[family] = load_policy(archive, family)
        except Exception as error:
            raise RuntimeError(
                f"Incompatible or unreadable AI policy archive: {archive}: {error}"
            ) from error
    return policies


def policy_for_state(
    policies: dict[str, Policy],
    state: engine.GameState,
) -> Policy:
    family = "even" if len(state.players) % 2 == 0 else "odd"
    return policies[family]
