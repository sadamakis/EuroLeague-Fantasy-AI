# Screenshots, player identity, prices and budget

## Reading a screenshot
Treat it as the team to optimize unless told otherwise. Before any research, transcribe every row from the image alone: displayed name, club, position, sell value, next opponent, turn, slot (starter, 6th, bench), captain. Also: coach, cash, total value, trades used and left, round.

- **The trade screen shows used/allowed.** Trades `0/4` = none used, 4 left. Credits `0/109.9` = 109.9 for the whole team; cash = that total minus the sum of the 11 prices. *(Seen once, on 24 December 2026, with no cash left. If the numbers don't add up, ask.)*
- Name any field that is unreadable or cut off. Never fill it from a web result.
- The screenshot beats articles, price lists and cached pages for every field it shows, unless it is demonstrably older or was misread. If a web source disagrees, say so, use the screenshot, and check whether the web source is about another player, club, season or round.
- Save the result to `state/teams/<team>.json` (format: `state/teams/example.json`).

## Identity: settle it before research
Match on **full name + current club**. Position, jersey number, price, opponent, turn and slot break ties; they don't replace name and club. Look the player up in the round's `players.csv` and use the `player_id` from then on.

- Never identify by surname alone, by search ranking, or by "the numbers look right". If two players could fit (Omari or Wendell Moore), compare them explicitly.
- An outside record counts only if name, club, season and competition all match.
- If still unclear: **"Unresolved — screenshot clarification required"**, name the field, and make no recommendation involving that player.
- If a mix-up is found, discard everything imported for the wrong player and rebuild each number and conclusion that used it, even if the conclusion still looks reasonable.

## Four money terms
| Term | Meaning |
|---|---|
| Sell-value total | Sum of displayed sell values, players and coach |
| Cash | Unspent credits, shown separately |
| Purchasing capacity | Sell-value total + cash. Never call this "roster value" |
| Live buy price | What the incoming player costs in the game now |

A buy price is not the same as someone else's sell value or last round's price.

## Price status (each incoming player or coach gets one)
1. **Verified live**: seen in the current game or on a live card for this trade window. A live card also verifies the other fields it shows. Record round and time.
2. **Screening estimate**: BasketStories list price, article, or prior-round list. Fine for searching, never for certifying.
3. **Unverified**: no price found.

If any incoming price is not *Verified live*, the package is **"Provisional — live incoming price confirmation required"**: name the player, state no final cash figure, and prefer a fully verified alternative if one exists. Don't back out a single price from a balance.

## Budget check
`validate.py` runs both methods, and they must agree to the game's displayed precision:

- cash left = starting cash + outgoing sell values − incoming live prices, and it must be ≥ 0
- (kept sell values + incoming live prices) + cash left = original sell total + starting cash

Affordability is per slot: outgoing sell value + cash, with multi-trade combinations handled by the optimizer. Re-check live prices immediately before publishing.

If the user reports a different balance after trading, the game is right. Correct the earlier figure, and don't pin the difference on one player unless that price can be seen.
