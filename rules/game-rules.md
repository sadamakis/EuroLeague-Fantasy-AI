# Game rules

The scripts read these from [`scripts/game_rules.json`](../scripts/game_rules.json). If the live game disagrees, the live game wins: update the JSON, note it in the changelog, and re-run.

| Rule | Value | Evidence |
|---|---|---|
| Roster | 4 guards, 4 forwards, 2 centers, 1 head coach | v1.7 |
| Scoring | 5 starters 100%, **6th player 100%**, 4 bench 50% | Reproduced below |
| Captain | **2×** | Reproduced below |
| Win bonus | A player's score is PIR + 10% of its size when his team wins | Holds in every one of 19,663 player-games, 2024–25 to Round 18 of 2026–27 |
| Trades | **4 per round**, and a coach change uses one | Official, 27 Feb 2026 |
| Unlimited trades | Round 19 (third time this season), next **Round 23** | Official, 21 Dec 2026 |
| Captain change | Allowed between turns if the new captain hasn't played yet | Message in the game app |
| Turns | T1, T2, T3 = first, second, third match day of the round | Official fixtures |
| Finished bench player moved up to 100% | Assumed allowed | **Not confirmed.** Switch: `finished_bench_can_move_up` |
| Starting budget | 100 credits | Official Fantasy page. v1.7 mentioned 98: confirm in the game before a from-scratch build |
| Starting-five shape | 1–4 guards, 1–4 forwards, 0–2 centers | **Not confirmed.** Check the [official rulebook](https://fantaking.gitbook.io/euroleague-fantasy-challenge-rules/) or the game, then edit the JSON |

**Proof of the scoring rules.** The Round 29 winner of 2025–26 officially scored 280.85: captain Francisco 39.6 × 2, Wright 30.8, Horton-Tucker 36.3, Bryant 37.4, Hayes-Davis 30, 6th Dozier 22, bench 50.3 × ½, coach +20. That sums to exactly 280.85.

## Coach points
| Result | Points | | Result | Points |
|---|---|---|---|---|
| Win by 21+ | +25 | | Lose by 1–10, or in overtime | −5 |
| Win by 11–20 | +20 | | Lose by 11–20 | −10 |
| Win by 1–10, or in overtime | +10 | | Lose by 21+ | −20 |

Exactly 20 belongs to 11–20. Re-verify at the start of each season. If an official summary and the live game differ, follow the live game and explain briefly.

## The one objective
Expected team points =
Σ (100% slots) projection + ½ Σ (bench) projection + 1 × captain projection (the extra copy) + expected coach points.

`optimize.py` maximizes exactly this, subject to roster, budget, trades and availability. Everything else (next round, price growth, turn balance, club spread, overlap between teams) is a tie-breaker or a risk check. See [roster](roster.md).
