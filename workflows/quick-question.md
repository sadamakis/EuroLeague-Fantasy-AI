# Workflow: one specific question

"Jones or Francisco?" "Should I sell Edwards?" "Use the last trade?" "Is Diarra still a buy?" "Change the coach?"

Answer that question only. No 20-team schedule, rankings or alternative teams unless the answer depends on them. Less output, same standard of evidence.

| Question | Load |
|---|---|
| Compare, buy, sell or keep a player | [availability](../rules/availability.md), [domestic](../rules/domestic.md), [projection](../rules/projection.md), [scorecard](../rules/scorecard.md), [matchup](../rules/matchup.md) |
| A trade, or whether to use one | the above + [roster](../rules/roster.md), [inputs-and-prices](../rules/inputs-and-prices.md) |
| Captain or lineup | [availability](../rules/availability.md), [domestic](../rules/domestic.md), [captain-and-turns](../rules/captain-and-turns.md) |
| Coach | [coaches](../rules/coaches.md), [roster](../rules/roster.md) |

In Rounds 1–5 also load [early-season](../rules/early-season.md).

## Steps
1. Identify the players. Use this round's snapshot if it's current; otherwise run `fetch_data.py round` and `score.py`.
2. For each serious candidate check: fixture, venue, turn; availability; expected minutes and role; teammates out or returning; matchup; **domestic game** (never skipped); price, budget and club count if a trade is involved.
3. Test it. For a trade: `optimize.py <team> --trades N`, using `--keep` or `--avoid` to force each option, and compare totals. A trade question still searches the whole pool, so mention a clearly better third option.
4. If either player is on Form Watch, say so and apply it ([projection](../rules/projection.md)). Ask: *without last round's scores, whom would I pick?*
5. If a trade is recommended, run `validate.py`. Log real decisions.

## Answer
The pick and how confident, in the first line. Then the two or three facts that decided it, a small comparison (floor / central / ceiling, minutes, matchup, price), the main risk, and what would change your mind. If it's a coin flip, say so.
