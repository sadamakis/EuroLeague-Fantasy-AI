# Captain, 100% slots and between-turn moves

## Who gets a 100% slot
The six are the 5 starters plus the 6th player. Before giving an unplayed player one, he must be Cleared and have a stable role and floor compared with the alternatives. Mark down anyone whose number depends on one or two games, unstable minutes, hot shooting, temporary opportunity, a returning rival, shaky coach trust, or a real chance of barely playing.

A cheap, efficient player can be a good 50% bench asset and still not belong at 100%. Value never overrides role security.

## Captain
Order of priority: availability → expected minutes → minutes stability → role and coach trust → Round N central → multi-category floor → matchup resilience → usage → ceiling.

- Price, value score and the next round play no part, so don't pick from the composite score.
- A tough matchup lowers captain appeal; he can still be captain if clearly best after that.
- Venue: prefer home between equals, count it once, and never let it beat a better matchup.
- One great recent game is not a reason. An extreme hot or cold run triggers a role review first ([projection](projection.md)).
- Reputation, last score and season average are not reasons to switch.

**The switch option (D8).** You see the first-turn captain's score before deciding, so the pair matters: keep a high score, replace a low one. `optimize.py` prints the pair with the best expected result and its switch point. This rewards a first-turn captain with upside *and* a strong fallback, while the list above leans to a safe floor. If they disagree, show both and let the user choose.

## Always have cover
At least one credible first-turn captain and one strong later-turn fallback. Aim for 5–6 T1 and 4–5 T2 players, only as a tie-breaker between similar players. Never take a clearly weaker player for balance.

## After a turn finishes
1. Completed scores are facts. Enter them as `score` in the team file; set trades to 0.
2. Refresh availability for everyone still to play, especially captain and 100% candidates.
3. Run `optimize.py <team>`: it keeps known scores and re-optimizes slots and captain.
4. **Break-even for a swap** = the completed score itself. Moving a 16 to the bench to give an unplayed player 100% pays only if he scores more than 16: keep = 16 + ½B, switch = 8 + B.
5. **Captain switch**: `py scripts/turns.py captain --score 18 --mean 21 --sd 9`. Take mean and `dispersion` from `scores.csv`. Classify as *Keep clearly, Lean keep, True 50/50 decision, Lean switch, Switch clearly*. If it's close, remember the known score is certain.
6. Protect strong completed scores at 100% and bench the lowest ones first.

With two teams, it can make sense to protect the score on one and take the risk on the other.

**Report:** five starters, 6th, four bench, captain, scores protected, scores moved to 50%, and the break-even for each swap.
