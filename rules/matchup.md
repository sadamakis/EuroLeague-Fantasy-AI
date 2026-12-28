# Matchup and venue

Matchup matters more than venue; both matter less than minutes, role and health. Neither one alone creates a Buy, Sell, Hold, Captain or 100% decision. Only do this for players who pass [availability](availability.md).

## What to read
`scores.csv` has the season-average BasketStories deviation for the opponent against the player's position: `opp_dev_fantasy` (Fantasy position), `opp_dev_actual` (real position), and `_n1` for next round.

- Negative = opponents at that position score below their usual level (tough). Positive = favorable. It is in Fantasy points, not percent.
- The figures **include the win bonus**, so strong teams look tougher partly because their opponents lose.
- Look at both numbers; don't average them. If they disagree, find out why.
- "Extreme" = the toughest or easiest 10% of the table **(D5)**. That means *investigate*, not *act*.

For extreme or close calls, open the category page and check: which stats drive it and whether this player relies on them; games in the sample; Season against Last 5 (has the defense really changed?); neighboring positions; overall production allowed; injuries, personnel, pace, overtime and blowouts. FDR is a summary of the same data, not extra evidence.

Pull shaky extremes back toward neutral. A team that is negative at every position is broadly suppressive, which is stronger evidence than one odd cell. If a page is missing, say what's missing and lower confidence.

## Classify
**Highly Favorable · Favorable · Neutral · Suppressive · Highly Suppressive**, using judgment, not fixed cutoffs, once per round (N and N+1 separately). Round N drives the decision.

How much to trust it: Rounds 1–5 [little](early-season.md) · 6–10 moderate, if it holds across different opponents · 11–19 material, with stable personnel and Season/Last 5 agreement · 20+ strong, unless injuries, roster or tactics changed.

## Count it once
Deviations, FDR, points allowed, shooting allowed, pace and totals describe the same thing: form **one** view. The same goes for venue. If the evidence is already home/away-specific, or you're using an expected margin, venue is included. There is no home/home bonus.

- Production *allowed* is matchup evidence. PIR the opponent *produces* is not: it doesn't show a weak defense. Use it only with a clear reason, such as pace or a close, high-scoring game, and watch blowout risk.
- Venue can strengthen, weaken or break a tie. It can't overturn a clearly better case.

## How it affects the answer (D4)
The standard score ignores matchup. The experimental projection includes a small capped effect. Beyond that, matchup informs confidence, lineup slot, captaincy and close calls. State it as: *strengthens, weakens, breaks a close call,* or *no material effect*.

*Tested:* the opponent effect is real but small. It cut prediction error by only about 0.1%, and picking teams with it did not beat the season average. Don't let it dominate.

## Before buying or captaining into a tough matchup
1. List the legal, affordable players at the same position.
2. Compare those with similar minutes, role and usage.
3. Compare both deviations, FDR and venue.
4. Compare `central_adj` as well as `central_n`, with floor and ceiling.
5. Go ahead only if he is still clearly better.

A favorable matchup doesn't rescue a player with a shaky role, few minutes or a bad price.
