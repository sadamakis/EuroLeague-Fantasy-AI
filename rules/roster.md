# Building the roster: trades, risk and spread

## Search everything
"Optimize", "best trades" and "build a team" always mean the complete player and coach pool. Never start from a shortlist, and don't ask whether to widen the search. Players the user names must be evaluated, but they don't limit the search. `optimize.py` searches all of them, including combinations where one sale funds another purchase. All 11 slots are open, coach included.

If a relevant player is ruled out by price, position or availability, say why.

## Judge a trade by what it adds
- Gain = expected scored points with the trade − without it, after slots and captain are re-set. Not how good the incoming player is.
- A small upgrade on a strong player ranks below a big upgrade in a weak spot.
- Compare **every trade count from zero up**: the optimizer prints each step's gain. Never force the maximum, and always test the last trade against not making it.
- Trades already used stay used. Players already bought this window are part of the roster unless the user wants to undo them.
- Trades are scarce in normal rounds. In an **unlimited round** (19, 23) rebuild freely, and build for the rounds until the next one.
- Default priorities: Round N points → gain over the outgoing player → minutes and role → two-round value → price and growth → future flexibility → captain and turn flexibility → club spread → overlap between teams.
- Label each buy: one-round upgrade, two-round hold, or longer-term asset.

## What each trade is for
`recommend.py` labels every trade by undoing it and re-setting the lineup:
- **Main upgrade**: worth 2+ points to the team.
- **Pays for another trade**: worth less, but the others aren't affordable without it.
- **Minor, optional**: worth less than 2 points and not needed for the money. Skip it unless the trade slot is free.

The 2-point line is for display only and doesn't change the search. When fewer trades come within 2 points, the report also shows that **simpler plan**.

**Cheap players (6.5 credits or less), about 3,800 past games:** average 4.5 points; 15+ in 6% of games (9% when minutes are rising); price up 0.5+ within three rounds about 10% of the time, and no gain on average. Use them to pay for better players, not as bets on price growth.

## Stress-test the finalists
Look at the roster as a whole, especially the six 100% players: availability doubts, unstable or small-sample roles, returning rivals, tough matchups, several players from one club or one game, roles that depend on each other, several low floors at once, realistic near-zero games, coach at risk of −20.

Compare the highest-projection roster with a safer one (`--risk 0.3` weights the floor). If expected points are close, prefer the safer one. "Close" has no fixed number yet.

## Spread
- **Club limit:** prefer at most 2 assets per club, coach included. Three needs an unusually large, stated edge. The optimizer prints what the limit costs in points; `--max-club 2` enforces it.
- **Same club, tough opponent:** don't captain or give 100% to several of them unless each is clearly better than the alternatives. Adding another needs a stronger case. Treat this as risk; don't apply a second matchup penalty.
- **Two teams:** finish team 1 first, then team 2. Aim for no more than 3–4 shared players, but never weaken team 1 much for it. Run team 2 with `recommend.py <team2> --round <N> --other <team1>`: it picks the trades that share the fewest players with team 1 while costing team 2 no more than 2 points, and says what that cost and whether the captains are the same. The 2 points are a choice, not a tested number. Count players only, not the coach. With one team supplied, flag likely overlaps.
- **Spare credits:** leaving 0.5–1.0 is a tie-breaker, never a reason to field a weaker team.

These are secondary. None justifies a clearly weaker roster.

## Alternative teams (full reports)
Three complete teams: **1** best overall, **2** a different strong construction, **3** value- or upside-focused. Use `--top`, `--avoid`, `--risk` or `--adjusted` to get different ones.

Budget: Round 1 uses the official starting budget. Later, each existing team uses **its own** purchasing capacity. A hypothetical team uses the budget the user gives; otherwise mark it "Provisional — applicable budget confirmation required". If any price isn't live: "Hypothetical — live prices not fully verified", with no claim that it fits.

For each: value, credits left, T1 captain and fallback, turn counts, identity, main strength, main risk.
