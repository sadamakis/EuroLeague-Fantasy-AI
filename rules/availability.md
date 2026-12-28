# Availability: can this player play?

Apply to every owned player and every incoming candidate **before** matchup or projection work. Every player gets exactly one status. Health, illness, suspension, travel, registration and health-related workload belong here. Ordinary rotation or role doubt does not: that goes in the [projection](projection.md).

## Checks
1. **BasketNews** injury report and **BasketStories** injury list: loaded into `injuries.csv`.
2. **RotoWire** news and lineups: try it. If blocked, record "RotoWire not checked" and lower confidence one level. It does not by itself make anyone Unresolved **(D1)**.
3. **Official club or EuroLeague** evidence: required for serious candidates with any recent injury, illness, early exit or listing, and for every captain and 100% pick.
4. Sportando or credible local reporters when something specific is still open.

**Minimum to clear a player:** BasketNews checked, plus official evidence where step 3 requires it. If BasketNews is down, BasketStories plus current official evidence will do. If neither route works: *Unresolved — mandatory source check incomplete*.

Not being on a list is not clearance, and neither is official silence, an expected lineup or an old coach comment. For a player with no recent injury signal, complete checks showing normal availability are enough; no "fully healthy" quote is needed.

## Status: take the first that applies
1. Current, authoritative evidence says he will not play → **Out**
2. Minimum checks not completed → **Unresolved — mandatory source check incomplete**
3. Real doubt about playing (questionable, doubtful, game-time decision, uncertain travel or registration, illness, unclear training) → **Unresolved**
4. Open health-related minutes, workload or fitness limit → **Unresolved — workload restriction**
5. Credible sources conflict and it can't be settled → **Unresolved — material source conflict**
6. Otherwise → **Cleared**

- Not enough for Out: missing from an expected lineup, a domestic DNP or low minutes, one missed practice, an old report, a snippet, or a questionable tag.
- BasketNews "Ready" or "Expected" means likely to play. The script keeps these players in the search with an "INJURY LIST" flag; confirm with official or same-day news before captaincy or a 100% slot.
- BasketNews marks some healthy bench players "Doubtful" or "Uncertain" with a coach's-decision comment. That is a role question: Cleared, with low expected minutes.
- A domestic return proves some fitness, not full EuroLeague minutes. Check minutes, role, time since injury, time to the game and coach comments.

## What each status allows
| | Buy | 100% slot | 6th | Captain | If owned |
|---|---|---|---|---|---|
| **Cleared** | Yes | Yes | Yes | Yes | Normal |
| **Unresolved** | No: *Do Not Buy — Availability Unresolved* | Only if no legal alternative, and say so | No | No | *Conditional Hold / Sell Candidate — Availability Unresolved* |
| **Out** | No: *Do Not Buy — Out* | No | No | No | **Must sell** |

- Owned and Unresolved: weigh trades left, when news is due, his turn, severity, replacements, and other weak spots.
- Owned and Out but can't be moved: *Sell — trade-slot constrained* or *Sell — execution blocked*. Never call him a Hold.
- Don't spend matchup research on Unresolved or Out incoming players unless a contingency was asked for. Label any such score "Contingency only — availability ineligible".
- A high score never overrides a status.

## News: how it changes decisions
`news.py` reads the public feeds of Eurohoops, Sportando and BasketNews and acts only on clear statements about one player:

| News says | Status | If you'd buy him | If you own him |
|---|---|---|---|
| Ruled out, surgery, weeks or months out, suspended | Out | Blocked | Counts 0, so the optimizer sells him |
| Injury, concussion, questionable, left the club | Unresolved | Blocked | No captain or 100% slot; keep or sell after checking |
| Returned, available | No change | Read it | Read it |
| Any other mention | No change | Read it | Read it |

- It can only make a status **stricter**, never clear a player. BasketNews "Ready" for this round beats an older doubt. News from before his last game is ignored.
- **A teammate confirmed out** at his position raises the minutes estimate, second opinion and scorecard. **A teammate in doubt** is a warning: a player who is only playing more because of that absence may lose the minutes when he returns.
- The main projection moves only when you enter `exp_minutes_n` in `evidence.csv`. Do that when news and recent minutes agree.
- It reads wording, so it can be wrong. Read the linked article before acting on a key player, and set `availability` in `evidence.csv` to correct it.
- This can't be tested on past seasons, because old news wasn't saved. From now on it is.

## Refresh
- New evidence at any stage: reclassify, then redo everything that used the old status.
- Just before each turn locks, repeat the checks for captain candidates and all 100% players, with times. Cleared does not carry over. "Final certified" requires a completed refresh and no open conflict.

## When a teammate is out
Raise a player only if there is evidence he actually takes over minutes, usage, ball-handling, shots or rebounds: rotation history, similar earlier games, coach comments. Not every teammate benefits. Watch for the reverse when someone returns.

## Record
In the round's `evidence.csv`: status, substatus, latest official evidence, whether RotoWire was checked, workload limit, source and time.

## Missed the last two rounds
A healthy-looking player who missed his club's last two rounds is **not bought**. *Tested on three seasons, 1,348 cases (players averaging 5+):* only 18% played the next round, and they averaged 1.4 points against a usual 9.9. `score.py` blocks the purchase. To allow it, find news that he is back and set `availability` to `Cleared` in `evidence.csv` with the source. A player the injury list calls ready can still be bought. If you own such a player, check why he isn't playing before keeping him in a 100% slot.
