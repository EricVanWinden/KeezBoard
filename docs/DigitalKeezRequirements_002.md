# Digital Keez Requirements 002

## Title

Add AI player

## Problem

Hosts who want to play KeezBoard may have fewer than three human participants available. The host currently has to fill every seat with a human player, so a private room cannot be started or completed when human participation is limited. This PBI adds AI-controlled seats so the host can invite AI players into the lobby and play a normal 3–8 player game under the existing rules.

## Out of scope

- Adding or changing AI players after the game has started.
- Using AI to replace a disconnected human player.
- AI chat or messaging.
- AI difficulty selection or multiple AI skill levels.
- Changing the existing minimum or maximum total player count of 3–8.
- Internet play outside the home network, phone support, multiple simultaneous games, or user accounts.

No external AI provider, hosting mechanism, or account model is assumed. Those implementation choices remain open for the implementation-spec step and must not change the observable lobby or gameplay behavior described here.

## Open questions

- None.

## Background

- Existing requirements: [DigitalKeezRequirements_001.md](DigitalKeezRequirements_001.md)
- Existing implementation reference: [DigitalKeezImplementationSpec_001.md](DigitalKeezImplementationSpec_001.md)
- Game rules baseline: [KeezBoardRulesEnglish.md](KeezBoardRulesEnglish.md)
- This is a hobby project and no Azure DevOps work item is used.
- External AI service and account approaches are intentionally left open for `/spec` to evaluate.

## Acceptance criteria

- AC1: Given a host is in the lobby of a valid room, when the host chooses to invite an AI player, then the AI is added as a player seat with an automatic unique name in the form `AI 1`, `AI 2`, and so on.
- AC2: Given the lobby has fewer than eight seats filled, when the host invites AI players, then the host may fill as many of the remaining seats as needed while keeping the total player count from 3 through 8.
- AC3: Given the host is in the lobby, when the host chooses to remove an invited AI player before the game starts, then that AI seat is removed and the remaining seat order is updated consistently.
- AC4: Given a game is started, when the host or another authorized lobby action tries to invite or remove AI, then the action is unavailable and no seat changes occur.
- AC5: Given the lobby is ready and the total player count is 3–8, when the host starts the game, then AI and human players participate according to the existing seat order and pairing rules.
- AC6: Given an AI player's turn begins, when that turn contains one or more legal moves, then the AI completes a legal move immediately, without an artificial waiting delay, using the server's strongest move evaluation under the existing game rules.
- AC7: Given an AI player has no legal move, when that player's turn begins, then the existing no-legal-move behavior discards the AI player's remaining hand and the turn advances as it does for a normal player.
- AC8: Given an AI player acts or cannot move, when the action is complete, then all connected players receive the same board updates and normal game notifications as for an equivalent human player action.
- AC9: Given the lobby contains AI players, when the game is displayed to human users, then AI card hands remain private and are not displayed to the human players.
- AC10: Given the server restarts during a game containing AI players, when the saved game is restored, then the AI players are restored in their existing seats and resume turns automatically without any new invitation or account.
- AC11: Given an AI player is in the lobby or game, when a human player disconnects, then the AI does not replace or take over the disconnected human's seat.
- AC12: Given a room has all seats filled by the host and AI players, when the game meets the existing 3–8 player rule, then the host may start and play the game without a requirement for additional human players.

## Discussion summary

- Product Owner: Eric Van Winden
- Review date: 2026-12-23
- Acceptance criteria: 12
- Open questions: 0
