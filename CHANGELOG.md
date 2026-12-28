# Changelog

## v2.12.1 — 24 December 2026
Final check. Rounds 21 to 25 were simulated for both teams without a retest: all ran. Results are identical whether the retest is run, skipped or deleted. Fixed: a team file saved in an earlier round passed on its old trades and cash (4 trades in an unlimited round). They are now ignored, and the answer says so.

## v2.12 — 24 December 2026: special rounds and the retest
- **Checks for this round:** the answer points out moved games, unlimited trades, a short break, the last round and a due retest. All are found from the schedule and `game_rules.json`; no club is named in the code.
- **Moved games** (more than 3 days from the rest of their round) no longer hold up the next round's files, and their players are never captain. `--moved-zero` counts them as 0.
- **Retest.bat** replays the seasons and says whether the second opinion or scorecard passes. `trades_picked_by` is the switch.
- `--keep` and `--avoid` take names. The last round no longer stops with a schedule error.
- New [CHECKLIST.txt](CHECKLIST.txt).

## v2.11 — 24 December 2026: final check before use
- **Players who aren't playing are no longer bought.** The search had suggested Mantzoukas, last seen in Round 6. Evidence: [availability](rules/availability.md).
- **Two teams:** the second team's trades now share as few players with the first as possible, for at most 2 points. The script also says when both would start with the same captain, and the cheapest way to change it.
- **Trade screen:** the prompts explain that `0/4` means none used and how to work out cash.
- SUMMARY, README and the guides brought up to date.

## v2.10.1 — 24 December 2026
Fixed a crash in the news section when a player's club has no injury news. VeloTrome Subs added; its 11 prices on the game screen match BasketStories exactly.

## v2.10 — 24 December 2026: second team
`recommend.py <team2> --other <team1>` lists the players both teams would have and what sharing 4 or fewer would cost. It never changes the trades. New `PROMPT-SECOND-TEAM.txt`, and steps in START-HERE. [Sources](rules/sources.md) now says where prices come from and which sites were checked.

## v2.9 — 24 December 2026: few games no longer make a star
**Fixed a wrong recommendation.** The search suggested selling Moses Wright for Dain Dainja, who had played 2 games (1.0 and 39.6 points) and was projected at 20.3. The tested price blend for players with fewer than 5 games reached only the second opinion. It now also sets the main projection, which picks the trades. Evidence: [projection](rules/projection.md). The projection of players with 5 or more games is unchanged.

## v2.8.3 — 24 December 2026: fewer messages
`PROMPT.txt` now asks for the team it read and the live prices it needs, so these no longer take extra messages. The ChatGPT prompt also says to stop if the script can't run. The method is unchanged.

## v2.8.2 — 24 December 2026: guides
Added [APP-GUIDE](APP-GUIDE.md), with steps for each app, and a dated comparison of free and paid apps in [HOW-TO-USE](HOW-TO-USE.md#which-app-to-use). Free Gemini is no longer recommended. Nothing changed in the method or scripts.

## v2.8 — 23 December 2026: purpose of each trade
Every trade is labelled Main upgrade, Pays for another trade, or Minor and optional, and a simpler plan is shown when fewer trades come within 2 points. Display only: the search is unchanged.

## v2.7.1 — 23 December 2026
BasketStories blanks its prices while it updates after a round. Prices are then estimated from the last list plus the usual change for the player's score (typical miss 0.07 credits; checked against two prices EuroLeague published), and the report says so.

## v2.7 — 23 December 2026: every fact counts once
Audit requested by the user.
- **Websites:** no double counting. 69 clear news items about 35 players gave 35 verdicts. A test now protects this.
- **Scorecard, fixed:** minutes included teammate absences (overlap 0.30 with the teammate light, now 0); team strength included home advantage (0.49, now 0.03); position matchup and points allowed (0.39) now share one light. Six lights became five. Link with the next game's result: 0.124 before, 0.118 after, so almost nothing was lost.
- **Second opinion, fixed:** when researched minutes are entered, form and price are compared with the updated projection instead of the season average.
- The report now says that second opinion, scorecard and news partly share facts.

The main projection and the trade search do not use any of these.

## v2.6 — 23 December 2026: news changes decisions
The user asked for news to influence buying, keeping and selling. `news.py` reads three public RSS feeds. Clear absences and doubts make a player's status stricter; confirmed absences of teammates feed the minutes estimate and scorecard; everything else is shown to read. See [availability](rules/availability.md).

Fixed: an owned player who was Out still counted at half his projection on the bench, so the optimizer might not sell him. He now counts 0.

Checked by reading about 60 real matches. Two kinds of false alarm were found and fixed: another player's injury in the same sentence, and "ruled out for Round 18" read as still true. Not testable on past seasons.

## v2.5 — 23 December 2026: domestic games
Each club's last and next domestic game (Eurobasket schedule) and BasketNews remarks on who played or sat out at home are collected and shown in the answer. No projection or trade rule changed. Player minutes are not included: Eurobasket sells box scores and scrambles its free player tables, and RealGM forbids automated reading.

## v2.4.1 — 23 December 2026
When BasketStories is late with a finished round, `score.py` fills it from the official box scores and says so. Prices and matchup tables then still date from before that round. An "Out" for an earlier round now carries over only when the note says the absence will last; a coach's decision doesn't, and a short injury becomes Unresolved.

## v2.4 — 23 December 2026: scorecard
Six green or red lights per player, shown beside each trade, captain choice and lineup slot ([scorecard](rules/scorecard.md)). Agreed as a guide: **the main projection and the trade list do not change.** `backtest.py` uses the same code and reports next-game results by number of lights.

| Idea, season replay against today's method | Points a round | Likely range | Result |
|---|---|---|---|
| Scorecard picks the trades, equal votes | +3.7 | −0.4 to +7.2 | Lost in 2025–26; guide only |
| Scorecard added to the second opinion | −1.8 against second opinion alone | −4.9 to +1.3 | Not adopted |
| Buy only with at least as many greens as reds | −0.3 | −5.1 to +2.2 | Not adopted |
| Position matchup, players averaging 7+ | −2.1 | −5.1 to +1.2 | Not adopted |
| Opponent points allowed | −0.7 | −3.7 to +2.2 | One of the six lights only |
| Bigger matchup effect for 14+ players | −1.8 | −4.8 to +1.8 | Not adopted; the effect itself is real |

Captain tests were mixed: small gains with varied teams, none with the replay teams. The main projection still chooses.

## v2.3 — 23 December 2026: minutes estimate in the second opinion
The second opinion now also uses an estimate of next-game minutes: recent minutes, plus regulars out or back at the same position. The user asked for it as a cross-check only. **The main projection and the trade list do not change.**

Season replay, 78 rounds, 20 starting teams per season, four trades a round, against today's method. Rule set beforehand: gain in all three seasons and a likely range above zero.

| Idea | Points a round | Likely range | Result |
|---|---|---|---|
| Second opinion with minutes picks the trades | +4.9 | −0.9 to +9.2 | Not adopted for trades; shown as second opinion |
| Trade only when both projections agree | +2.4 | −1.6 to +4.9 | Not adopted |
| Skip trades gaining under 1–2 points | under +1 | includes zero | Not adopted |
| Closing betting odds for coaches, 16 rounds | −0.3 to +0.5 | includes zero | Not adopted |
| Pick on the last 3 games | −10.2 | −18.6 to −3.4 | Harmful |
| No trades at all | −28.2 | −34.3 to −22.9 | Harmful |

Retest after Round 23 with `backtest.py --teams`, then copy the fitted numbers it prints into `model_params.json`.

## v2.2 — 23 December 2026: trades first
`recommend.py` runs everything and prints the trades at the top with a streak check and a second opinion for each. Team files can use names and shirt codes from a screenshot; missing sell prices and cash are estimated and labelled. No projection changed.

## v2.1 — 23 December 2026: Form Watch
Added after the question "why do hot players flop once I buy them?" Flags hot runs and cold dips in `score.py`, `optimize.py` and the chat files. **No projection changed.**

Tested and **not** adopted, because neither beat the current experimental projection (error −1.45%):
- Splitting recent form into minutes and points per minute: no consistent gain on held-out seasons.
- Pulling every player toward a price-based level (worth 3–20 games): error −0.8% to −1.1%.

Also seen: hot-run players scored 0.9 more than others at the same price (likely range 0.3 to 1.5). Cold-dip players: +0.4 (−0.5 to +1.2), so no proven bargain.

## v2.0 — 23 December 2026: prompt v1.7 becomes an agent

The original v1.7 prompt is kept as a numbered text copy in [`reference/v1.7_numbered.txt`](reference/v1.7_numbered.txt); the line numbers below refer to it.

### Decisions: each can be reversed on its own

| # | v1.7 | Now | Why | To undo |
|---|---|---|---|---|
| **D1** | RotoWire mandatory; a failed check makes the player Unresolved | Try it; if blocked, confidence drops one level | It can be blocked, and then nobody could ever be bought or captained | [availability](rules/availability.md), checks 1–2 |
| **D2** | Captain multiplier not stated; win bonus not mentioned | Captain 2×, win bonus 10%, 6th 100%, bench 50% | Reproduces an official winning score of 280.85 exactly; bonus holds in all 19,663 player-games | `game_rules.json` |
| **D3** | No single formula for team points | One objective, maximized exactly | "Best team" was undefined | [game-rules](rules/game-rules.md) |
| **D4** | Matchup "high priority", yet it can't change the score that ranks players; one step says recalculate with it, another forbids that | Standard projection unchanged. An experimental one with a small, capped matchup effect sits beside it | Ends the contradiction. Backtest: promising, not proven | Set `adjustment` values to 0 in `model_params.json` |
| **D5** | "Extreme" matchup = beyond ±2.00 | Toughest or easiest 10% | ±2.00 flagged 36% of the season table | `score.py`, quantiles 0.10 / 0.90 |
| **D6** | At most 4 trades, always | 4 normally, coach included; unlimited in listed rounds | Official: unlimited in Round 19, next Round 23 | `game_rules.json` |
| **D7** | BasketStories is current "by definition" | Its week marker is checked against the last completed round | A real delay would have gone unnoticed | [sources](rules/sources.md) |
| **D8** | Captain chosen on a safe floor | Same, plus the best pair counting the option to switch | You see the first score before choosing, so upside in the first turn has value | Ignore the "Captain plan" line |
| **D9** | No market: words only | Ratings-based estimate, marked low confidence | The optimizer needs a number. Error 9.6 points a game, against 10.1 using home advantage alone | Enter `spread_n` for every coach |
| **D10** | 29-column ranking table; "integrated game-context score" shown but not allowed to affect anything | About 10 columns; the rest in `scores.csv`; that score dropped | It took up 10 columns without changing a decision; D4 replaces it | [full-round](workflows/full-round.md), report item 5 |
| **D11** | "Limited sample" undefined | Under 3 games: last season's rate if 5+ games, else position median | A script needs a number. Not tuned | `model_params.json` |
| **D12** | Rounds 1–5 rules spread over eight sections | One file, loaded only then, plus a price-based starting point | You confirmed these rules are needed. The price idea cut early-round error by 9.5% | [early-season](rules/early-season.md) |

### Where every rule went
*Kept* = same rule, shorter. *Merged* = said in several places, now once. *Script* = now enforced by code.

| v1.7 lines | Topic | Now in | How |
|---|---|---|---|
| 2–12 | Objective, dynamic pages | AGENT, sources | Kept |
| 13–29 | Dynamic page currency | sources | Merged with 740–960 |
| 30–41 | Whole-pool search | AGENT 4, roster | Merged with 350–375, 2430–2458, 2505–2514; script |
| 42–53, 185–250 | Prices, budget, reconciliation | inputs-and-prices | Merged with 2292–2303, 2892–2924; script |
| 54–184 | Screenshot, identity, live card | inputs-and-prices | Merged with 270–306 |
| 251–306 | Inputs, transcription | inputs-and-prices, team file | Kept |
| 307–349 | Scope adaptation | quick-question | Kept |
| 350–375 | No permission needed, priorities | AGENT, roster | Merged |
| 376–437 | Output order | full-round, report | Kept, shortened (D10) |
| 438–490 | Source list, box-score fields | sources, domestic | Kept |
| 482–490 | Season-opening articles | early-season | Moved. Dropped only "25 best team names" |
| 491–548 | BasketStories | sources, matchup | Changed (D7) |
| 549–613 | Official sources, availability, certification | sources, availability | Merged with 1761–1800, 2515–2710; changed (D1) |
| 614–739 | Analytics, markets, models, fallbacks | sources, projection | Merged with 1715–1760, 2945–2975 |
| 740–960 | Page checking, stated twice (10 steps, then 10 more) | sources, 6 steps | Merged; script for the main pages |
| 961–1059 | Domestic sources, currency list | domestic, sources | Merged with 1529–1714 |
| 1060–1109, 1141–1152 | 20-club schedule check | `score.py`, full-round report 4 | Script |
| 1110–1140 | Venue and game-context score | matchup | Kept, except the score itself (D4, D10) |
| 1153–1186 | Description against prediction, regression | projection | Kept |
| 1187–1258 | Evaluation order, domestic status | projection, matchup, domestic | Kept |
| 1259–1299, 1370–1378 | Forward-looking projection | projection | Kept |
| 1300–1369 | Hot and cold runs | projection; `streak` column | Kept; now measured |
| 1379–1528 | Player score | projection; `score.py` | Script; same formula and weights |
| 1529–1714 | Domestic evidence, congested weeks | domestic | Kept |
| 1761–1800 | Injury evidence, teammate effect | availability | Merged |
| 1801–1937 | Matchup gate | matchup | Kept; changed (D4, D5) |
| 1938–1970 | Rounds 1–5 | early-season | Kept, gathered in one place (D12) |
| 1971–2031 | Ranking table, categories | full-round, projection | Kept, shortened (D10) |
| 2032–2241 | Coaches | coaches; `coach_scores.csv` | Kept; script; D9 |
| 2242–2303 | Alternative teams | roster | Kept |
| 2304–2312 | Two teams | roster | Kept |
| 2313–2343 | Optimization priorities | roster, projection | Merged |
| 2344–2422 | Captain, between turns | captain-and-turns, between-turns | Kept; script; D8 |
| 2423–2477 | Club limit, marginal value | roster | Kept; script |
| 2478–2930 | 13-step search order | full-round (10 steps); `optimize.py` | Merged; script |
| 2931–2944 | Validation gate | review; `backtest.py` | Kept; script |
| 2976–2979 | Valančiūnas fixture correction | — | **Dropped**: fixtures now come from the official feed every time |
| 2980–2988 | Continue an earlier conversation | decision log | Replaced by saved files |
| 2989–3046 | Process against outcome | review | Kept |
| 3047–3311 | Final checklist, 265 lines | `validate.py`, tests, hard rules | Merged: each line repeated an earlier rule. Judgment items stay in their rule file |
| 3312–3326 | What changed | full-round, report 9 | Kept |
| 3327–end | Appendix A | below | Kept |
| throughout | "Strict v1.6" as the controlling version | "standard projection" | Renamed; same method |

### Tested, 23 December 2026
Full tables: [`state/backtest_results.md`](state/backtest_results.md). 13,976 player-games, three seasons, always judged on a season not used for fitting.

| Idea | Result | Status |
|---|---|---|
| Last 3 or last 5 average instead of the season | 9% and 4% worse | Rejected |
| Some weight on last-5 form | Error −0.2%, all three seasons | Inside the experimental projection |
| Opponent effect | Error −0.1%; team picks no better | Capped, inside the experimental projection |
| Price as extra information | Error −1.2%, all three seasons | Inside the experimental projection |
| All of these together | Error −1.5%; +4.4 points a round, range −0.7 to +9.8 | **Experimental** |
| Rounds 1–5: price worth about 5 games | Error −9.5% | Shown first in Rounds 1–5; team picks not tested |
| Automatic hot or cold adjustment | 18–34% of the gap persists | Not adopted; diagnostic only |

## Carried over from v1.7, Appendix A

**Adopted after Round 14 (all still in force):** no automatic ±2 rule · season baseline first · robust recent measures · shrink extremes · minutes and role before value · 100% role gate · separate bench value from 100% suitability · discount shooting spikes · verify who gains from an injury · portfolio downside controls · compare highest-projection and safer rosters · one combined matchup view · coach tail risk · floor-aware captain choice · walk-forward testing · dated inputs · show floor, central, ceiling, confidence and role risk · domestic evidence is diagnostic · final downside check.

**Still deferred, needs a passing backtest:** exact Season/Last 5 opponent weights · season/recent production weights · new score weights · minutes formula · minutes-stability penalty · opportunity and teammate coefficients · matchup shrinkage and class adjustments · home/away number · how close is "close" when preferring the safer roster · penalties for low floors, same club, same game or linked roles · captain weights · coach risk aversion · any other new number.
The experimental projection holds trial values for some of these. That is not adoption.
