# What we agreed: summary of changes

As of 24 December 2026. Technical detail: [CHANGELOG](CHANGELOG.md). How to use it: [HOW-TO-USE](HOW-TO-USE.md).

## In use now

| # | Change | What it does for you | Picks the trades? |
|---|---|---|---|
| 1 | **One long prompt became an agent** | Short rule files and scripts replace the 37,700-word prompt. Your original is kept in `legacy/` | - |
| 2 | **Full search of all players and coaches** | Finds the best legal set of trades within your budget | **Yes**, on the main projection |
| 3 | **Main projection** | Season average minutes × points per minute | **Yes** |
| 3b | **Newcomers** (new) | Under 5 games, a player is also judged by his price, so one big night doesn't make him a star | **Yes** |
| 3c | **Players who aren't playing** (new) | Anyone who missed his club's last two rounds isn't bought without news that he is back | **Yes**, blocks buying |
| 4 | **Coach estimate** | Expected winning margin turned into coach points | **Yes**, for the coach |
| 5 | **Rounds 1–5 have their own rules** | Little history early on, so price and role count more | Early rounds only |
| 6 | **RotoWire is optional** | If it's blocked, confidence drops, but players aren't ruled out | - |
| 7 | **Form Watch** | Warns about hot streaks and slumps on anyone you buy, sell or keep | No, warning |
| 8 | **Second opinion** | A second prediction using price, form, opponent, team strength and **likely minutes**. Says *agrees* or *disagrees* | No, cross-check |
| 9 | **Scorecard** (new) | Five green or red lights: minutes, teammate out, opponent defense, home, team strength | No, guide |
| 9b | **Domestic games** (new) | Each club's last and next domestic game, and reports of who sat out. Player minutes still need a manual check | No, information |
| 9c | **News check** (new) | Reads Eurohoops, Sportando and BasketNews for all players and their teammates | **Yes**: blocks buying injured players and sells owned ones who are ruled out. Doubts and other news guide you |
| 10 | **Trades at the top of the answer** | Then status, captain, lineup, streaks and what to check | - |
| 10b | **Purpose of each trade** (new) | Main upgrade, pays for another trade, or minor. Shows a simpler plan when fewer trades do almost as well | No, explanation |
| 10c | **Second team** (new) | Keeps the two teams different: as few shared players as possible for at most 2 points, and a warning if the captains are the same | **Yes**, second team only |
| 10d | **Checks for this round** (new) | Points out moved games, unlimited trades, short breaks, the last round and when a retest is due. Steps in `CHECKLIST.txt` | A player in a moved game is never captain |
| 11 | **One double-click** | `Refresh and build.bat` updates everything and builds the ChatGPT and Copilot files with prompts | - |
| 12 | **Works on its own** | The folder runs anywhere and names no organization or person | - |

## How to read a trade

| Main projection | Second opinion | Scorecard | What to do |
|---|---|---|---|
| Better | Agrees | Mostly green | Strong trade |
| Better | Agrees | Mixed | Good trade |
| Better | Disagrees | Mostly red | Check the news; reasonable to skip |
| About equal | Either | One clearly greener | Take the greener player |

Prices, injuries and the live game always come first.

## Tested, and not used to pick trades
Season replay: 78 rounds, 20 starting teams per season, four trades a round, against today's method. The rule: gain in all three seasons, with a likely range above zero.

| Idea | Points a round | Result |
|---|---|---|
| Second opinion with likely minutes | +4.9 (−0.9 to +9.2) | Promising. Shown as second opinion |
| Scorecard | +3.7 (−0.4 to +7.2) | Promising; lost in one season. Shown as guide |
| Trade only when both projections agree | +2.4 (−1.6 to +4.9) | Not proven |
| Skip trades with a small gain | under +1 | No real effect |
| Betting odds for coaches, 16 rounds | −0.3 to +0.5 | No clear gain |
| Position matchup, players averaging 7+ | −2.1 (−5.1 to +1.2) | No gain |
| Opponent's points allowed | −0.7 (−3.7 to +2.2) | Real effect on PIR, no gain in trades |
| Choosing on the last 3 games | −10.2 (−18.6 to −3.4) | Harmful |
| Making no trades | −28.2 (−34.3 to −22.9) | Harmful |

For the captain, no idea was clearly better in both checks, so the main projection still chooses. Use the scorecard for close calls.

## Still open
1. **After Rounds 23 and 30:** retest the second opinion and the scorecard with `Retest.bat` ([CHECKLIST](CHECKLIST.txt)). On 24 December 2026, through Round 19, neither passed: second opinion +4.0 (−1.1 to +8.9), scorecard +4.0 (+0.3 to +7.6) but worse in 2025–26.
2. **Check in the game:** allowed starting-five shapes; whether a finished bench player can move to a 100% slot; whether the 6th player can be captain; starting budget 100 or 98.
3. **Not yet tried:** the ChatGPT and Copilot files inside the real apps.
4. **Before next season:** Round 1 isn't automated.
