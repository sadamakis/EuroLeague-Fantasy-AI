# Workflow: inside a chat app (ChatGPT, Copilot)

For chats without internet access for scripts, or without Python at all. Everything else in the rules still applies.

## The answer, in this order
Start with the trades. No introduction, no summary of the method first.

1. **Trades to make**: OUT (sell price) -> IN (buy price), projection, second opinion, **scorecard** (name every green and red light, not just the counts) and **streak check** for every player in or out. If none are worth it, the first line says "Make no trades".
2. **Checks for this round**, if the script prints any (or the data file lists any): show them all and say what to do, using `CHECKLIST.txt`.
3. **Status**: Certified or Provisional, and what is still unconfirmed.
4. **Captain** and backup. 5. **Lineup**: five starters, 6th, four bench, coach.
6. **Streaks** among players being kept. 7. **Check before the lock**: injuries and shaky minutes.
8. Then anything else, briefly.

If research makes you disagree with a trade, change the evidence, run it again and show the new list. Don't print one list and argue for another.

## If you can run Python
1. **Don't run `fetch_data.py`.** The data is already in the folder. Read `snapshot.json` in the newest `state/rounds/` folder and tell the user when it was taken and through which round.
2. Use `python3` instead of `py`. Save the team from the screenshot to `state/teams/<team>.json`, in the format of `velotrome.json`: name, club code from the shirt, position, sell price, slot, and **the current `round`**. If the round is old, the script ignores the saved cash and trades. The script finds the ids. Use null for anything not visible.
3. Run **`python3 scripts/recommend.py <team> --round <N>`**. It scores, searches, checks streaks, validates and prints the answer in the right order. Between turns, first add each finished player's `score` and set `trades_left` to 0.
   Useful options: `--keep "Name, Name"`, `--avoid "Name, Coach OLY"`, `--moved-zero` (players in moved games score 0 this round), `--other <first team>` (second team).
4. Search the web only for what scripts can't know: late injury news, coach comments, domestic games, betting spreads. Put findings in `evidence.csv` and re-run.
5. **Use the news section.** Say for each player whether news supports buying, keeping or selling. Then look for anything newer.
6. **Keep the script's order and its Status line** in your answer. If a script failed, say so and show the error. Never estimate what it would have said.

## If you can't run Python
Use the data file's numbers as given. Do not recalculate projections.

1. List the user's 11 with sell price and projection from the table.
2. For each one, find the best players at the **same position** costing no more than his sell price + cash. Check the whole position list, not just famous names.
3. Gain of a swap: full gain in projection for a 100% slot, half for a bench slot. For a coach: the difference in expected points.
4. Rank the swaps, then try pairs where one sale pays for another purchase. Show the arithmetic for cash after every trade.
5. Set the lineup: the six highest reliable projections at 100%, the rest at 50%, the best eligible one as captain.
6. Check each player in the FORM WATCH list. HOT RUN: use his projection, never his recent average. COLD DIP: don't sell on the dip alone.
7. Read the scorecard columns. Use green and red lights to settle close calls, not to overrule a clearly better projection.
8. Label the result **"Provisional: worked out by hand, not by the optimizer."** Say that a better combination may exist.

## Always
- The user's screenshot beats the data file for prices, club, opponent and score.
- If the data is older than the last finished round, say so first.
- Files changed here are lost when the chat ends. Finish with a short **"Save for next time"** block: team, sell prices, cash, trades left, what was recommended and why.
