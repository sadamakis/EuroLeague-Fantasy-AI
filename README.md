# EuroLeague Fantasy: project status

**Using it for your team? Read [HOW-TO-USE](HOW-TO-USE.md), then the steps for your app in [APP-GUIDE](APP-GUIDE.md). What was agreed and tested: [SUMMARY](SUMMARY.md).** Agents start with [AGENT.md](AGENT.md). This page is for picking the project up again.

- **Ask:** turn the 37,700-word v1.7 prompt into an agent with rule files and scripts; fix its logic problems; test ideas on real data.
- **Status (24 Dec 2026):** built and working. First real use: VeloTrome, Round 19, between turns (see the [decision log](state/decision-log.md)).
- **Standalone:** everything needed is in this folder. Paths are relative, so it can live anywhere. Downloaded BasketStories data is for personal use: don't publish it.
- **Original prompt (previous version, not used any more):** the Word file is in `legacy/`; a text copy is in [`reference/v1.7_numbered.txt`](reference/v1.7_numbered.txt). What moved and why: [CHANGELOG](CHANGELOG.md).

## Use it
Say: *"Follow AGENT.md"*, attach a team screenshot, and ask.

## Chat apps
`Refresh and build.bat` runs `scripts/build_packs.py`: full refresh, scoring, then `packs/ChatGPT` (zip + prompt) and `packs/Copilot` (rules + data as text + prompt). It stops if a source fails. Not yet tried inside either app.

## The main command
`py scripts/recommend.py <team> --round <N>`: trades first, with a streak check, then status, captain and lineup. Reads names and club codes as the game shows them. New shirt codes go in `GAME_CODES` in `common.py`.

## Setup
Built on Python 3.14. Packages: `py -m pip install -r requirements.txt`. Tests: `py -m pytest scripts/tests -q`. Web calls use the computer's own certificate store (`truststore`). On Mac and Linux use `python3` instead of `py`.

## Data
| File | Content |
|---|---|
| `state/history/players_<year>.csv` | One row per player-game. 2027 = season 2026–27. Updated by every refresh |
| `state/history/official_box_2027.csv` | Official starters and minutes. Updated by every refresh |
| `state/rounds/2027_R20/` | One folder per round: snapshot, scores, answers and packages |
| `state/teams/example.json` | Invented team that shows the format |

## Traps already hit
- Eurobasket's free player tables are scrambled on purpose. Only its schedules and results are used.
- BasketStories player pages have a totals row that looks like a round, and an extra column for two-position players. Read by header name.
- BasketNews writes "Barça". An unknown club name now stops the injury step on purpose.
- The official API limits request speed; the script waits when told to.
- `list_price` is BasketStories' price after its last update. Good for searching, not for certifying.

## Open items
1. **Check in the game:** allowed starting-five shapes; whether a finished bench player can move to 100%; whether the 6th player can be captain (the scripts assume not); starting budget 100 or 98. All are in `scripts/game_rules.json` except the captain one.
2. **User's teams:** VeloTrome is saved without sell prices or cash, which were not visible. The trade screen shows trades and credits as used/allowed ("0/4", "0/109.9"), so the earlier "9/11" meant 9 used. VeloTrome Subs is loaded from its Round 20 trade screen, with real prices and 0 cash.
3. **RotoWire** and the [official rulebook](https://fantaking.gitbook.io/euroleague-fantasy-challenge-rules/) could not be opened where this was built. Try both; if the rulebook opens, use it to settle item 1.
4. **Unlimited-trade rounds** after 23 are unknown. Add them to `game_rules.json` when announced.
5. **Round 1 mode** isn't automated: `score.py` needs game logs. Needed by next September.
6. **Retest** after Rounds 23 and 30 with `Retest.bat` ([CHECKLIST](CHECKLIST.txt)). It decides whether the second opinion may pick the trades (`trades_picked_by` in `model_params.json`). Refit the numbers with `backtest.py` at the same time.
7. **New season:** update `game_rules.json` (season, API season, unlimited and retest rounds) and the club list in `common.py`.
