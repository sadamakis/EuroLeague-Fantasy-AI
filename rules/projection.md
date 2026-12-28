# Projection and Fantasy Player Score

`score.py` does the arithmetic. Your job is the evidence behind **expected minutes and role**, entered in `evidence.csv`.

## Principles
- Forecast from the drivers, not the last score: minutes, role, usage, ball-handling, shots, free throws, rebounds, assists, steals and blocks, fouls drawn, turnovers, coach trust, teammates. The season-long EuroLeague level is the baseline.
- Recent scores are clues to whether something **changed**. A bad game with normal minutes and usage changes nothing, and with a lower price may be a buying chance. A 25 in 18 minutes on hot shooting, freak steals or absent teammates is not the new level.
- Nobody is "due". Regression means heading back to his normal level, not overshooting to compensate.
- Only a **persistent** change moves the forecast. Put it into expected minutes first.
- Recency check for every comparison: *if I didn't know last round's scores, whom would I pick?*
- Weigh in this order: minutes and role security → health and teammates → season baseline → usage → coach trust → multi-category work → matchup → venue → price → recent results.
- T1/T2 and the two-round schedule never beat a real difference in player quality. A strong away/away player can rank above a weaker home/home one.

*Tested on 13,976 player-games:* using only the last 5 games is 4% worse than the season average, and only the last 3 is 9% worse.

## Expected minutes
Default is the season average. Override `exp_minutes_n` (and `_n1`) when there's evidence of a new role, a rival out or returning, or an injury limit (cap at the stated limit). One or two games is not a role change. Look at anyone flagged "minutes shifted". Keep the reasoning in `note`.

## Standard score (0–100)
| Part | Weight | From |
|---|---|---|
| Round N central | 50% | expected minutes × season points per minute, scaled 0–35 |
| Floor | 10% | central − 0.8 × dispersion, scaled 0–25 |
| Ceiling | 10% | central + 1.2 × dispersion, scaled 0–45 |
| Round N+1 central | 15% | same method for the next game |
| Role security | 10% | 60% minutes stability + 40% rotation status |
| Value | 5% | points per credit against the median at his position |

- Dispersion = expected minutes × spread of points per minute over the last 10 games of 10+ minutes.
- Rotation status: 100 started 4+ of the last 5; 75 played 10+ minutes in 4+; 50 in 2–3; 25 appeared; 0 none. The script knows official starts but not who *closes* games.
- Under 3 games this season, the rate comes from last season (5+ games), else the position median **(D11)**. Missing parts default to 50 and are listed in `defaults`. Weights are never re-spread.
- **Under 5 games this season, all season long,** the projection is blended with what the price implies, worth 5 games. One big night must not make a newcomer look like a star. *Tested on 1,062 such player-games after Round 5, over three seasons:* error 9.6% lower (likely range 6.7 to 12.1), better in every season. Newcomers averaging 18.1 scored 9.6 next game; the blend said 10.6.
- Bands: 85+ elite, 75+ strong, 65+ viable, 55+ situational, below that weak. They are labels, not decisions. The weights are inherited, not proven optimal.
- Ties: higher central, floor, role security, lower live price, next-round central, name.

**Always show floor, central, ceiling, confidence, expected minutes and role flags beside the score.** A high score must not hide shaky minutes. The score compares players; the optimizer uses expected points. Don't compare it with coach points.

If the next round's fixture is unknown, the script stops: no final score.

## Second opinion, also called the experimental projection (D4)
`central_adj` sits beside `central_n` and never replaces it silently. It adds, per game:

| Column | What | Size |
|---|---|---|
| `adj_price` | Price holds information the season average misses | 0.47 × (price − average) + 0.2 |
| `adj_form` | Part of the last-5 gap | 0.15 × (last 5 − average) |
| `adj_minutes` | Minutes estimate: recent minutes and regulars out or back at his position (`est_minutes`). Skipped when `exp_minutes_n` is filled in | 0.79 × rate × (estimate − season average) |
| `adj_matchup` | Opponent effect and expected team margin (venue is inside the margin) | capped at ±2 points |

It cuts prediction error (RMSE) by 1.7%, in all three seasons tested. Teams picked with it scored 3.5 more points a round, but the likely range is −2.2 to +9.2, so it isn't proven. In a season replay with four trades a round it gained about 5 (−0.9 to +9.2). It therefore **never picks the trades**; it only agrees or disagrees with them. Report when it changes the answer. Details: [backtest](../state/backtest_results.md).

## Hot and cold runs
The `streak` column flags the last 2 or 3 games when each is ≥140 / 150 / 160% or ≤60 / 50 / 40% of the average before the run. Also check the run's average. For a very low baseline (under 6), judge by absolute difference.

A flag means **review**: minutes, starting or closing role, usage, injuries and returns, opponent, venue, efficiency. An extreme flag must be reviewed before captaincy or a 100% slot. By itself it neither qualifies nor rules out a player, and there's no automatic penalty or bonus.

*Measured:* after a hot run about 18–23% of the gap survives into the next game; after a cold run about 22–34%. Most of it fades.

### Form Watch: act on it like this
`score.py` lists players whose last 2–3 games sit far from their level before that. It is a warning, never a change to the projection.

| | Hot run (usual 6+, now 1.8× or +10) | Cold dip (usual 13+, now 55% or less) |
|---|---|---|
| Past cases | 1,154 | 653 |
| Usual → recent → **next game** | 9.7 → 19.6 → **11.8** | 16.3 → 6.2 → **13.6** |
| Matched or beat the recent form | 19% | 77% |
| Finished below his usual level | 43% | 62% |
| **Do** | Compare him with others at his price **using the projection**. Buy only if he still wins | Don't sell on the dip alone. Hold or buy if minutes and role are intact and the projection is good for the price |
| **Don't** | Pay for the streak | Expect a big game because he is "due" |

Then ask why: a new role or an injured teammate (may last), or hot shooting, steals, free throws (won't). More minutes alone did **not** make past hot runs last. Using the recent average as the forecast was 8 points too high for hot players and 7 too low for cold ones; the standard projection missed by under 1 on average.

Players with 2–3 games have no established baseline: use earlier professional evidence, wider ranges, and stronger proof of role before captaincy or 100%.

## Advanced stats
Use only with a clear path to Fantasy points: minutes, possessions, shots, free throws, creation, rebounds, stocks, turnovers, pace, lineups. Plus/minus, net rating, RAPM, on/off, WOWY, lineup samples and shooting streaks never move a player on their own. State the sample size and the mechanism; treat small samples as ideas to check. Team efficiency is not an individual forecast.

## Player labels (for reports)
Best value · high upside · safe · attractive price · bounce-back (poor score, role intact) · unsustainable (say whether a lasting role change supports it) · avoid (with the reason).
Verdict: elite, strong, value, high-upside, safe, situational, hold, sell (with constraint), do not buy, avoid.
