# Workflow: full round, optimization or new team

Load: [game-rules](../rules/game-rules.md), [inputs-and-prices](../rules/inputs-and-prices.md), [sources](../rules/sources.md), [availability](../rules/availability.md), [domestic](../rules/domestic.md), [projection](../rules/projection.md), [scorecard](../rules/scorecard.md), [matchup](../rules/matchup.md), [coaches](../rules/coaches.md), [captain-and-turns](../rules/captain-and-turns.md), [roster](../rules/roster.md). Rounds 1–5: also [early-season](../rules/early-season.md).

## Steps
**1. Team.** Transcribe the screenshot, settle every identity, save `state/teams/<team>.json` (copy the format of `velotrome.json`; the script finds the ids; null = not visible; `trades_left` null = game rule). Check whether this is an unlimited-trade round. Read the last entries in the decision log.

**2. Data.** Refresh all three after each round (the history pull takes a few minutes):
```
py scripts/fetch_data.py history 2027
py scripts/fetch_data.py boxscores
py scripts/fetch_data.py round <N>
```
Read `snapshot.json`: every source `ok`, `matchup_current` true. Deal with anything that failed before going on.

**3. First pass.** `py scripts/score.py --round <N>`. It checks that all 20 clubs appear exactly once in both rounds and stops if not. Read the unmatched injury names and any "CLUB CONFLICT" note.

**4. Screen.** `py scripts/optimize.py <team> --top 5`, and again with `--adjusted`. Serious candidates = the user's named players, owned players whose status matters, everyone in these packages, plus the next best few at each position and the `undervalued` pages. Prefer too many here: a player's rank can rise once you research his role.

**5. Research** the serious candidates and coaches. Record in `evidence.csv`: availability with official evidence, expected minutes, domestic status, coach spreads, sources. For a coach, use id `HC_<club>`.

**6. Re-run** steps 3–4. If new names appear, research them too. Repeat until the best packages contain only researched players.

**7. Stress-test** the top packages ([roster](../rules/roster.md)), try `--risk 0.3` and `--max-club 2`, and apply the 100% and captain checks.

**8. Live prices.** Ask for screenshots of the incoming cards (one request, all names). Enter `live_price` and `price_seen_at`, then re-run `score.py` and `optimize.py`, because a price change can change the answer.

**9. Certify and write the answer.** `py scripts/recommend.py <team> --round <N>` runs scoring, the search, the streak check and validation, and prints the answer with trades first. Refresh availability just before lock. Final question: *is there any legal package with a clearly stronger case?* If so, go back.

**10. Log it** in [`state/decision-log.md`](../state/decision-log.md): recommendation, key assumptions, projections, prices, confidence, data time.

## Report, in this order
Items 1–2 come from `recommend.py`; keep its order. Add items 3–9 only for a full report. Always open with the trades.

1. **Recommended changes**: priority, position, out (price), in (price), credit effect, turn, reason. Then T1 captain and fallback, coach, cash left (only if certified), expected gain, main risk. Status: Certified or Provisional, and why.
2. **Final roster**: position, name, price, club, turn, slot, scoring %, captain (*). Then value, cash, trades used, T1/T2 count, assets per club.
3. **Why**: what drove it (injury, minutes, role, matchup, price, schedule); points, growth or risk; one-round or two-round; what fewer trades would give; where the experimental projection disagrees.
4. **Schedule**: home/home clubs with both opponents, the best guard, forward, center and coach for each, and whether the matchups are really good. Count of each home/away pattern (sums to 20). Full table on request.
5. **Shortlist**, centers → forwards → guards: rank, player (club), price, score, floor / central / ceiling, experimental central, minutes and role flags, matchup and venue, domestic note, verdict with main risk **(D10)**. All other columns stay in `scores.csv`.
6. **Coaches**: see [coaches](../rules/coaches.md).
7. **Three alternative teams**: see [roster](../rules/roster.md).
8. **Form Watch**: hot runs and cold dips among owned, suggested and popular players, with usual, recent, projection, likely cause and verdict. Then lists: value, upside, safe, avoid.
9. **What changed** since the last analysis: risers, fallers, new and dropped names, coaches, fixtures, injuries, roles, prices, and any reversed advice with the reason. If there's no earlier analysis, say so.
