# Scorecard: is this a good week for him?

Five lights per player, set by `score.py` from what is known before the game. The **main projection** says how good he is; the **scorecard** says how good his week looks. It never changes a projection and never picks a trade by itself.

| Light | Green | Red | Green against red in past games |
|---|---|---|---|
| Minutes | his own trend points to 1.5+ above average | 1.5+ below | 2.3 points |
| Teammate out | a regular at his position newly out | - | 1.5 |
| Opponent defense | weak against his position, or allows 4+ points more than the league average | strong, or 4+ fewer | 1.3 |
| Venue | home | away | 1.3 |
| Team strength | better by 5+, home advantage taken out | weaker by 5+ | 0.9 |

## Every fact counts once
- Minutes leaves out teammate absences: those have their own light. If you enter researched minutes, they already include the absence, so the teammate light goes off.
- Team strength leaves out home advantage: venue has its own light.
- Position matchup and points allowed are two views of one defense, so they share a light. If they disagree, it is neutral.
- Several articles about one injury give one status. News and BasketNews don't add up either: the stricter one applies.
- The second opinion, scorecard and news partly use the same facts. They are **views, not votes**: never say "three signals agree" when all three come from one absence.

**Past results, players averaging 7+ (`backtest.py`):**

| Green minus red | Usual average | Next game |
|---|---|---|
| -3 | 11.3 | 9.4 |
| -1 | 12.0 | 11.1 |
| 0 | 12.2 | 11.7 |
| +1 | 12.2 | 12.5 |
| +2 | 12.2 | 12.9 |
| +3 | 12.3 | 13.6 |

It held in all three seasons. Most of it fades after the next game.

The columns in `scores.csv` are `card_green`, `card_red`, `card_net`, `card_text`.

## How to show it
**Name every light, never only the counts.** Write "3 green: weak opponent defense, stronger team, home; 1 red: minutes falling". A light that isn't mentioned is neutral. Do this for players in, players out, captain choices and the lineup.

## How to use it
| | Mostly green (+2 or more) | Mostly red (-2 or less) |
|---|---|---|
| **Good projection** | Strong buy or keep | Keep if owned; think twice before buying |
| **Weak projection** | Not enough by itself: don't buy | Sell first when a better player is affordable |

- Close call between two players, or between two captains: take the greener card.
- Don't turn it into a hard filter. "Only buy with at least as many greens as reds" did not improve past trades.
- An earlier version with six overlapping lights was allowed to pick the trades in a replay. It gained 3.7 points a round (likely range -0.4 to +7.2) but lost in one of three seasons, so it stays a guide. Retest after Round 23.
- Injury news you find changes the lights: enter it in `evidence.csv` and run again.
- Availability comes first. A green card never makes an Out or Unresolved player buyable.
