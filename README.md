# KeezBoard

## Run Digital Keez

The host runs the game server on a PC. Players use a PC or tablet browser on the
same home network. The host takes the first seat and can reorder seats before
starting.

```powershell
python -m pip install -r requirements.txt
python -m uvicorn keezboard.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000` on the host. Create a room and share the displayed
LAN invite link or room code. If other devices cannot connect, allow Python
through the host PC's private-network firewall. The host's game state is saved
to `keezboard.sqlite3` in the server's working directory and restored after a
restart.

In the lobby, the host can invite AI seats as `AI 1`, `AI 2`, and so on, or
remove them before starting. AI seats participate in normal 3–8 player play,
with separate odd/even runtime policies under `keezboard/models/`.

Display names must be unique within the room. Each claimed seat has a reusable
player-specific LAN URL that reconnects to the same seat. The host can stop the
room at any time; the old room code and player URLs are then invalid and the next
room receives a different code.

The server supports one active room and uses display names rather than accounts.
Outside-network play, multiple simultaneous games, and phone-sized screens are
not supported. See [DigitalKeezImplementationSpec.md](docs/DigitalKeezImplementationSpec.md)
for the approved requirements and [KeezBoardRulesEnglish.md](docs/KeezBoardRulesEnglish.md)
for the source rules. If three consecutive deals have no legal moves, the game
stalls and the host can create a new room.

## Train a Keez policy

The PBI 003 training package is separate from runtime gameplay code:

```powershell
python -m keezboard.training.cli --model even --timesteps 1000 --output-path model-assets
```

Training writes `policy.zip`, `benchmark-report.json`, and
`benchmark-events.json` under `model-assets/<run-id>/`; the CLI prints the
summary while keeping game messages in the events file. Use `--seed-list` to
provide evaluation seeds,
`--evaluation-rounds` to limit 20-seed coverage, `--alpha` for the benchmark
threshold, and `--run-id` for a stable directory name. To tune PPO and policy
guideline reward weights, add `--optuna-trials 20` or more; each trial trains
for one fifth of the requested timesteps by default and is scored on separate
seeds `2000-2004`. `--tuning-timesteps` and `--tuning-seeds` customize trial
cost and coverage. The selected PPO parameters, guideline weights, and trial
results are included in the final benchmark report. See
[policy_guidelines.md](docs/policy_guidelines.md) for the tuned reward terms.
Training episodes use reproducible varied deals and random legal opponent
moves, matching the benchmark conditions more closely.
