# Head coaches

A coach is scored on the **margin**, so a high win probability is not the same as a high score. Compare coaches on expected points, then on what the money could do elsewhere.

## Method
1. **Margin.** Use the current consensus spread; check it against the de-vigged moneyline. Put it in `evidence.csv` as `spread_n` on a row with id `HC_<club>` (positive = expected to win by that much). Record source and time.
2. **Buckets.** `score.py` turns the margin into the six bucket probabilities (they sum to 100%), expected points, chance of a negative score, chance of −20, expected negative part, and average loss when negative. Try one spread with `py scripts/turns.py coach --spread 6.5`.
3. **Challenge it.** Use BasketStories: what opposing coaches average against this opponent, margin history, last 5, home/away. This tests the estimate; it is not a bonus on top.
   - On that page "Opponent Fantasy Points" means points earned by opposing *coaches*, not player PIR.
   - A home favorite facing a team that often loses big deserves extra attention.
4. **Venue.** It's already in the spread. Never add it again. Without a market, home/away is a modest tie-breaker.

**No market available?** `coach_scores.csv` falls back to a ratings estimate from this season's margins, marked "low confidence" **(D9)**. State that basis whenever you use it. For the next round without markets, describe the outlook in words and don't quote exact probabilities as if they were market-based.

The assumed margin spread (standard deviation) is in `model_params.json`. Mention it when it matters; don't show false precision.

## Choosing
- Round N expected points come first. Next round is secondary. A home/home coach does not automatically beat a better Round N coach.
- Favorites: how likely are 11–20 and 21+ wins, not just a win? Underdogs: report −5, −10 and −20 chances, not just "might lose".
- **Whole-roster test.** A coach upgrade is worth it only if its gain beats the best player upgrade the same credits and trade would buy. `optimize.py` decides this jointly. Don't pick the highest isolated coach.
- Compare: keep the current coach, best value coach, best premium coach, and packages without a coach change.
- Coaches can be judged over a longer horizon than players.
- **Before spending a trade on a coach**, have all bucket figures, a live price and the opportunity cost for the incoming coach, the current coach and the best affordable alternative.

## Show
Coach, club, live price, opponent and venue this round and next, spread and its time, win chance, expected points, chance of negative, chance of −20, cost versus the best value coach, verdict. Leave the full bucket table in `coach_scores.csv` unless asked.

Use markets for teams only, never to infer player minutes, health or value. A sharp line move means look for news.
