# PBI 002: Add AI player

Status: Implemented 2026-12-25. Historical, may be outdated; ADRs and code are authoritative.

- Work item: Hobby project; no Azure Boards item or URL.
- Requirements source: [DigitalKeezRequirements_002.md](DigitalKeezRequirements_002.md), developer-confirmed current and authoritative 2026-12-25. No Boards item is used.
- Historical specs: [DigitalKeezImplementationSpec_001.md](DigitalKeezImplementationSpec_001.md) (game runtime) and [DigitalKeezImplementationSpec_003.md](DigitalKeezImplementationSpec_003.md) (training/model contract).

## Acceptance criteria

1. AC1: Given a host is in the lobby of a valid room, when the host chooses to invite an AI player, then the AI is added as a player seat with an automatic unique name in the form `AI 1`, `AI 2`, and so on.
2. AC2: Given the lobby has fewer than eight seats filled, when the host invites AI players, then the host may fill as many of the remaining seats as needed while keeping the total player count from 3 through 8.
3. AC3: Given the host is in the lobby, when the host chooses to remove an invited AI player before the game starts, then that AI seat is removed and the remaining seat order is updated consistently.
4. AC4: Given a game is started, when the host or another authorized lobby action tries to invite or remove AI, then the action is unavailable and no seat changes occur.
5. AC5: Given the lobby is ready and the total player count is 3–8, when the host starts the game, then AI and human players participate according to the existing seat order and pairing rules.
6. AC6: Given an AI player's turn begins, when that turn contains one or more legal moves, then the AI completes a legal move immediately, without an artificial waiting delay, using the server's strongest move evaluation under the existing game rules.
7. AC7: Given an AI player has no legal move, when that player's turn begins, then the existing no-legal-move behavior discards the AI player's remaining hand and the turn advances as it does for a normal player.
8. AC8: Given an AI player acts or cannot move, when the action is complete, then all connected players receive the same board updates and normal game notifications as for an equivalent human player action.
9. AC9: Given the lobby contains AI players, when the game is displayed to human users, then AI card hands remain private and are not displayed to the human players.
10. AC10: Given the server restarts during a game containing AI players, when the saved game is restored, then the AI players are restored in their existing seats and resume turns automatically without any new invitation or account.
11. AC11: Given an AI player is in the lobby or game, when a human player disconnects, then the AI does not replace or take over the disconnected human's seat.
12. AC12: Given a room has all seats filled by the host and AI players, when the game meets the existing 3–8 player rule, then the host may start and play the game without a requirement for additional human players.

## Solution sketch

Represent AI seats explicitly in the existing `Player`/`GameState` model, add host-authorized lobby operations to add/remove them, and expose those operations in the lobby UI. At runtime, select `keezboard/models/odd_policy.zip` for 3/5/7 seats and `keezboard/models/even_policy.zip` for 4/6/8 seats. A server-side inference adapter builds the same fixed 89-feature observation used by the training environment, masks the 256-action space to the engine's legal-action list, and applies the deterministic selected action through `engine.play_action`. After start, human moves, and state restoration, an automatic turn runner processes consecutive AI turns until the next human turn or a terminal state; existing engine rules, persistence, private hands, and notifications remain authoritative.

## Implementation decisions

1. Persist an `is_ai` player flag defaulting to false - old saved player JSON remains readable without a database migration.
2. Use host-token-authorized add/remove endpoints available only in the lobby - align with existing host management and avoid new authorization rules.
3. Name AI seats with the lowest currently unused positive ordinal (`AI 1`, `AI 2`, ...) and compact seat indices on removal while preserving the remaining relative order - meets uniqueness and stable seating.
4. Use the odd/even archives at package-relative paths `keezboard/models/odd_policy.zip` and `keezboard/models/even_policy.zip` - parity selects the archive for all supported counts in that family; the older `keezboard/model/policy.zip` is not selected.
5. Preserve the trained 89-value observation contract: 32 pawn positions (pad unused seats with -1), 52 rank-count slots, then deal number, deal-in-cycle, hand size, current seat, and player count. Use the model's 256-action mask with the engine's ordered legal actions and deterministic inference.
6. Use the selected experimental archives without requiring a passing benchmark - per developer direction; do not claim benchmark success or silently substitute another policy. Load and validate both archives at server startup and fail startup with a clear error if either is missing or incompatible.
7. Run all AI actions serially with existing game mutations under the room mutation lock - prevents overlapping human/AI moves and preserves engine turn order.
8. Never treat a disconnected human as AI - auto-run only players explicitly marked AI; a disconnected human continues to use the existing reconnect-wait behavior.

## Seams

| Seam | Kind | Existing or new | Notes |
|---|---|---|---|
| `Player`, seat operations, `public_state`, `to_dict`/`from_dict` | Engine module interface | Existing, extended | AI type, add/remove rules, public AI marker, backward-compatible persistence, and private hands. |
| AI policy loader/inference adapter | Runtime module interface | New | Loads the parity archive; encodes the 89-value observation; uses legal-action masking and deterministic prediction. Keep inference separate from the training CLI. |
| Room API and FastAPI lifespan | HTTP endpoint/lifecycle | Existing, extended | Host-only lobby add/remove; invoke the AI runner after start, human moves, and restoration. |
| Lobby and turn display | Browser UI | Existing, extended | Host add/remove controls, AI labels, current-turn status; no AI hand rendering. |
| `StateStore` SQLite JSON payload | Persistence contract | Existing, extended compatibly | Persist AI marker and restore pending AI turns; no schema migration. |

## AC verification mapping

| AC | Interface/document | Check |
|---|---|---|
| AC1 | Engine add-AI + host API + lobby | Verify generated names are unique and added seats are AI-controlled. |
| AC2 | Add-AI endpoint + start validation | Fill available seats to eight; verify further add is rejected and valid 3–8 starts remain allowed. |
| AC3 | Remove-AI endpoint + seat operations | Remove an AI in lobby; verify only that AI is removed and human relative order is preserved with compact seat numbers. |
| AC4 | API and engine guard | Attempt add/remove after start; verify rejection and unchanged seat membership/order. |
| AC5 | Start and AI runner | Exercise odd/even counts with mixed seats; verify existing turn order, partnership, and legal engine actions. |
| AC6 | Inference adapter + automatic turn runner | Smoke-load both actual archives across 3–8 counts; verify each selected index maps to an engine legal action and no timer/delay is introduced. |
| AC7 | Existing `_seek_turn` behavior | Unit test an AI with no legal action; verify hand discard, notice, and next-turn advancement match a human. |
| AC8 | Persistence/broadcast path | Verify AI action/no-move notices and board state are saved and broadcast consistently to connected players. |
| AC9 | `public_state` + browser rendering | Verify AI hand/card IDs never appear in any human's public state or rendered lobby/game view. |
| AC10 | `StateStore` + app lifespan | Round-trip an AI game through SQLite; restart with an AI to act and verify it resumes without invitation, account, or duplicate seat. |
| AC11 | AI runner + disconnect behavior | Disconnect a human while an AI is present; verify the human seat remains human and waits for reconnect. |
| AC12 | Lobby/start/AI runner | Start 3–8-seat rooms containing only the host and AI seats; verify no additional-human requirement and automatic AI play. |

## Contracts and data

Add `is_ai: bool = False` to persisted player state; the existing dataclass default makes legacy JSON without the field load as human. Add an `is_ai` public player property but never include an AI hand or AI credentials in public state. Add host-token-protected lobby-only HTTP operations to add and remove AI seats. The two model files are runtime package assets; observation shape is 89 and action-mask length is 256. No database schema migration or external service is introduced.

## Risks and mitigations

- Both models are experimental, so play quality is not assured - honor the explicit decision to use them; rely on legal-action masks and the engine for rule correctness, and document their experimental status without implying benchmark success.
- A model file or dependency can be missing/incompatible - validate both archives at startup and fail explicitly rather than starting an AI-capable server with a silent fallback.
- Observation or action ordering can drift from training - share/reuse the observation encoder and verify the 89-feature contract and legal indices against real seeded states for every supported count.
- Multiple AI turns or simultaneous requests can race - serialize AI and human mutations and persist each committed action before broadcasting.
- Startup restoration can leave an AI turn idle - run the automatic turn runner on restored state before accepting play.
- AI seats could leak cards or appear disconnected - mark AI seats in public state, never expose their hands, and exclude them from human reconnect waiting.

## ADR candidates

None. The parity-selected policies and runtime inference contract are local feature decisions; no repository ADR convention or cross-cutting architecture decision was found.

## Technical out of scope

- Retraining, tuning, benchmark promotion, or changing either supplied policy's weights.
- Third-party AI services, accounts, AI chat, difficulty levels, or replacing disconnected humans.
- Adding/removing/reordering AI seats after the game starts.
- Changes to game rules, player-count limits, board layouts, or simultaneous-room/network scope.

## Amendments

- 2026-12-25: Approved by the PO and implemented. Added persisted `is_ai` seats, host lobby add/remove endpoints and controls, parity archive startup validation, serial AI turn inference, and restart restoration support.
