# Policy Guidelines

## Must avoid
- Do not move a pawn that discards a pawn from you or your team mate.  
- Do not leave a partner's pawn blocked unless also opponent pawns are blocked.  

## Prefer
- If you can bring a pawn to a home position, do it. Try to get the pawn as far as possible into the home. This makes it easier for the next pawn to enter your home.
- If you can discard a pawn of an opponent, do it. It will lower the number of pawns of the opponents that reach their home.  
- If you have multiple pawns on the board, keeping one on your own starting position can block normal movement. It cannot be passed or captured by normal moves or targeted by an opponent's Jack, but you may swap it with your own Jack. An Ace or King entering that square sends it back to waiting. Pawns on someone else's starting position are not protected by that square.
- If you have a 4 card and you have a pawn at position 0, 1 or 2 use the 4 card for that pawn. It will bring the pawn to a position very close to home.  
- If you have a J card, use it to bring your own pawn closer to home. Swap with a teammate pawn that will bring also that pawn closer to his home, or with an opponents pawn that brings that pawn further away from their home.

## Training reward weights

Optuna tunes these shaping weights together with PPO hyperparameters. The
team-pawn-loss penalty is constrained to at least `1.0` so search cannot remove
the penalty for discarding a teammate's pawn. These reward weights guide
training; the engine's legal-action rules remain authoritative.

| Reward term | Default | Optuna range |
|---|---:|---:|
| Team progress (including reducing opponent progress) | 0.01 | 0.001-0.1 |
| Team pawn loss penalty | 1.0 | 1.0-5.0 |
| Opponent pawn loss reward | 0.25 | 0.05-1.0 |
| Partner blocking penalty | 0.25 | 0.25-2.0 |
| Four-card near-home bonus | 0.25 | 0.05-1.0 |
| Keep-a-pawn-on-start penalty | 0.25 | 0.05-1.0 |

Progress and pawn-loss terms also score Jack swaps according to their resulting
team/opponent positions.
