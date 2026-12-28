# Workflow: review a decision, or change the method

## Was it a good decision?
Judge the **decision** by what was knowable before the game, and the **outcome** separately. One result proves nothing either way.

1. Open the decision log and that round's folder (data as it stood then). Use only that information. Later injuries, prices, opponent tables and domestic games are off limits, but domestic games already played at the time count.
2. Answer separately:
   - *Knowing only what was available, would I decide the same again?* Consider minutes, role, usage, injuries, teammates, matchup, price, alternatives, budget.
   - *Did the game reveal something that should change the forecast?* Consider minutes, role, usage, shots, health, limits, coach trust, rivals, tactics.
3. Classify: good or weak process × good or poor outcome.
4. Normal variance: change nothing. A wrong assumption: update the forecast and say which one.
5. For the next round, run the normal domestic check again.

Earlier conclusions stand only if current evidence still supports them. Memory is not evidence.

## Changing a weight, threshold or formula
One good or bad round is never a reason. A change stays **Experimental** until it:
1. beats the season-average benchmark on seasons it wasn't fitted on;
2. does so repeatedly, across rounds and seasons, not in one stretch;
3. leads to better **legal teams**, not just smaller prediction errors;
4. uses only information available before each lock, with dated inputs.

Reject added complexity that doesn't pass.

```
py scripts/backtest.py            prediction tests
py scripts/backtest.py --teams    also builds the best team each round (about 90 seconds) and saves the report
```
Add the idea to `add_models()`, run it, and record the result in [CHANGELOG](../CHANGELOG.md) whether it passes or fails. Judge by the 95% range: if it includes zero, it hasn't passed. Trying many ideas makes a lucky winner more likely, so be stricter as the list grows.

**Does the second opinion or scorecard deserve to pick the trades?** `Retest.bat` (`py scripts/retest.py`) replays every season with real prices and writes `state/retest_result.txt`. The rule is fixed in advance: better in every season, and the likely range above zero. If the second opinion passes, set `trades_picked_by` to `second_opinion` in `scripts/model_params.json`. Don't soften the rule after seeing the result.

**Re-run both after Rounds 23, 30 and 38**, then refit `model_params.json` if the numbers moved. The backtest can't test injury research, expected-minutes calls or BasketStories' own tables, because past versions of those weren't saved. Every round folder kept from now on makes that possible later, so don't delete them.
