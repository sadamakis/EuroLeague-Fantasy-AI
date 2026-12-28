# Rounds 1–5: different rules

**Load this file only in Rounds 1–5.** Players don't have enough EuroLeague history yet, so the normal weights would trust tiny samples. These rules override the others where they differ.

## What counts more, and less
| More | Less |
|---|---|
| Projected role and expected minutes (high) | Current-season PIR averages (low) |
| Injuries (high) | Opponent splits by position (low) |
| Coach trust and rotation stability (high) | Efficiency on small samples (low) |
| Preseason usage (high) | On/off, lineup, RAPM and defensive rankings |
| Domestic minutes, role, usage, health | One or two huge or terrible games |
| Opponent quality (moderate, with caution) | |
| Venue (modest) | |

## Use price and last season as the starting point
The game's opening prices are a forecast. *Tested on 3,157 player-games in Rounds 1–5 over three seasons:* blending the season so far with a price-based expectation worth about **5 games** cut prediction error by 9.5% compared with the season average alone, more than any other idea tested. Last season's average also helps (6.5%), but adds little once price is used.

`score.py` applies this to the main projection (`central_n`) and the second opinion for anyone with fewer than 5 games. For new signings with no EuroLeague history, price matters most.

## Domestic lookback is wider
Check the most recent official domestic game **within 14 days even if it came before** the last EuroLeague game. Favor minutes, role, usage, rotation and health over PIR. Don't let one game dominate. See [domestic](domestic.md).

## Matchups
Pull extreme values strongly toward neutral. They can still count when several signals agree: neighboring positions, overall production allowed, personnel, the stat that drives it. A value like −7.5 after four games, negative across positions, is a real early warning, but shrink it. It never decides a transaction alone.

## Captain and 100% slots
Players with 2–3 games need stronger proof of role. Prefer known roles with stable minutes.

## Round 1 only
- Use the official starting budget: 100 credits per the official page. Confirm it in the game (v1.7 mentioned 98).
- Read the official season-opening articles: Fantasy Tips for guards and forwards, Most-Bought Players, Bargains Under 8 Credits, Priciest Newcomers, and Buy, Wait or Pass on the 10 Priciest Players.
- There is no game log yet, so `score.py` can't run. Build from price, last season's logs, role and preseason. **Not automated yet**: see open items in the [README](../README.md).

## Leaving early-season mode
From Round 6, stop using this file. Players with fewer than 5 games keep the price blend automatically.
