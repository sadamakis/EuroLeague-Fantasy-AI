# Domestic games: what they tell us

A domestic game is evidence about **minutes, role and health**, not a forecast of EuroLeague points. Never blend domestic PIR into EuroLeague numbers.

## When it's required
For every **serious candidate**: a player the user named or compared; an owned player whose status could change the decision; anyone still competitive after screening; anyone in a shortlist, package or final alternative. Being in the wider pool doesn't count.

Find the club's **current** competitions first (don't assume last season's), then check whether an official domestic game took place:
- after the player's last EuroLeague game and before the next one: always
- in the last 14 days, even if before his last EuroLeague game: in Rounds 1–5, or after a club change, injury return, role change or major teammate change

This applies to quick questions too. Newer EuroLeague evidence can outweigh it, but the check still happens. If no game qualifies, record that and stop.

## Status (exactly one, in `evidence.csv`)
- `Checked — qualifying domestic game found`, plus effect: *Changes the decision*, *Changes ranking or confidence only*, or *No material decision effect*
- `Checked — no qualifying recent domestic game occurred`
- `Checked — domestic data inaccessible after reasonable source attempts`: list what was tried, what is unknown and whether it could matter; lower confidence

No final buy, sell, hold, captain, comparison or ranking is published while a serious candidate has no status.

## What to collect
Date, competition, opponent, home/away, roster status, started or not, minutes, box score, PIR, teammate absences, source. For a DNP, give the reason only if a source does: injury, illness, rest, coach's decision, not registered, did not travel, or unknown.

Weight in this order: minutes and rotation → starting and coach trust → usage and ball-handling → injury or rest signals → shots and multi-category work → schedule → PIR → points.

## Reading it
- **High PIR** means something with strong minutes, usage and a stable role. Discount hot shooting, weak opponents, garbage time, absent teammates, or freak steals and blocks.
- **Low PIR** means little if minutes, usage and shots were normal. It matters with fewer minutes, a lost start, less ball-handling, a returning teammate or an injury.
- **Low minutes**: separate rest, blowout, foul trouble and injury care from a real demotion before changing anything.
- Both competitions pointing the same way raises confidence. If they conflict, find out why (rest, foreign-player limits, tactics, rotation depth); don't average.

## Congested weeks (two EuroLeague games, or similar)
For an established player, first ask whether a quiet domestic game was planned rest. Signs: a double week ahead; stable EuroLeague role; no injury report; the club or coach said so; several regulars rested; an easy game; registration limits; he has done this before. Not all are needed.

If rest is reasonably supported, give the domestic numbers little weight and leave the projection alone. Don't raise it for "freshness" either. Ten domestic minutes don't mean ten EuroLeague minutes.

Rest does not excuse: reported injury or minutes limit, falling EuroLeague minutes over several games, a lost starting or closing role, a returning rival, coach comments about a smaller role, or being left out while comparable teammates played.

Add one label: *Workload management likely — low predictive weight*, *possible — reduced predictive weight*, *Rest explanation unsupported — normal weight*, or *Injury or structural role concern — potentially decision-changing*.

## What the scripts already collect
`domestic.csv` and the `domestic_note` column hold each club's last domestic game (14 days) and the next one before this round, from Eurobasket's schedule, plus any BasketNews remark such as "DNP in the domestic league". Use it to see who may be tired or rested, and which box score to look for.

It does **not** contain player minutes, so it doesn't complete the domestic check by itself:
- Eurobasket box scores need a subscription. Don't try to get around it.
- Eurobasket's free player tables are **scrambled on purpose** (garbled names, impossible numbers). Never read or quote them.
- RealGM's terms forbid automated reading. Look there only by hand.
- For minutes, open the official league, federation or club page for the players who matter, or ask the user.

## Source notes
Order: official league or federation → club → Eurobasket → RealGM or Livesport → other. Label evidence officially verified, cross-checked, secondary only, or unverified. Eurobasket may show scores from the selected team's side, so confirm the result and venue. A missing row, a "History" label or a dead page is missing data, not a DNP. Start at `https://www.eurobasket.com/Euroleague/basketball-Teams.aspx`.
