# Sources: which to trust, and how to read them

## Order of authority
The user's **screenshot or live card** comes first for every field it shows ([inputs-and-prices](inputs-and-prices.md)). Then, by type of claim:

| Claim | First | Then | Never settles it |
|---|---|---|---|
| Fixtures, home/away, turn | Official EuroLeague (`fixtures.csv`) | BasketStories previews as a cross-check | Memory, partial lists |
| Live prices, Fantasy rules | The live game | Official Fantasy pages | Articles, last round's lists |
| Availability | Newest direct official club, coach, roster or EuroLeague statement | BasketNews, RotoWire, BasketStories, then Sportando and credible local reporters | Silence, or absence from a list |
| Recorded stats and minutes | Official game center | BasketStories, then RealGM or Livesport | Search snippets |
| Domestic games | Official league, cup or federation | Club, then Eurobasket, then RealGM or Livesport, then other reputable sources ([domestic](domestic.md)) | Missing rows on an aggregator |
| Opponent effect | BasketStories matchup tables | Hack a Stat; 3StepsBasket if it adds something | Betting totals alone |
| Coach margin | Consensus spread and de-vigged moneyline (e.g. OddsPortal) | `coach_scores.csv` ratings estimate, low confidence | Win probability alone |

Other analysts (BasketballSphere, Dunktest, Eurohoops, SKWeek, HedgeOut, EuroBallin') are for finding candidates and arguments to check. Never copy a ranking. If a well-known ranking disagrees with ours, say why.

## Using evidence
- Use the fewest sources that settle a claim. Sources are not votes: several articles repeating one report count once, so trace it to the original.
- Resolve conflicts by authority, closeness to the player or club, recency, directness, and relevance to the exact question. State conflicts; never overwrite silently.
- An official statement is not downgraded because a secondary source disagrees, unless the secondary one is clearly newer and the difference can be explained.
- Give local reporters more weight when they cover the club regularly, attended the session, name their source, report travel or roster facts directly, and have a good record. Give anonymous, copied or circular reports little.
- If a paid or blocked page can't be opened, don't infer its content from a headline. Use what is accessible, name the gap, and lower confidence if it could change the answer. Paid does not mean better.
- If removing a source would change neither the answer nor the confidence, don't present it as extra confirmation. Label facts that rest only on a fallback source.
- Cite factual claims.

## Is the page current?
`fetch_data.py round` does this for the main sources and writes the result to `snapshot.json`. For anything opened by hand:

1. Open the exact URL. Search snippets and cached copies are for discovery only.
2. Judge currency by the **data**: season, round, update marker, fixtures, player-club pairs. Not by URL age, article date or footer year.
3. Compare with the **last completed round**. Data through Round 18 is current while Round 19 is upcoming or in play.
4. If something looks old, check season, round, position, split, tab, filter and page controls before judging. The first view is often a default.
5. Report the exact limitation: *inaccessible*, *control could not be operated*, *field not shown*, *record not found after checking filters*, *state unresolved*, or *verified out of date*. Use the last only with the page's own marker as evidence.
6. Only then use a fallback source.

A static article must be from the current season (on or after 1 September 2026 for 2026–27).

**BasketStories (D7).** Compare its "Stats updated for … Week N" marker with the last completed round. `matchup_current: false` in `snapshot.json` means use the tables with lower confidence and say so. The page's six tables are Season (average, worst, best) then Last 5 (average, worst, best). Its content is for personal use: keep downloads local and unshared.

## Direct links
Handled by `fetch_data.py`: official fixtures API, BasketNews injury report, and these BasketStories pages: `el_players`, `el_teams_opponents` (Fantasy positions), `el_teams_opponents_real` (actual positions), `teams_fantasy_stats`, `injuries`.

Open by hand when needed, under `https://www.basketstories.net/datacenter/`:

| Page | Use |
|---|---|
| `el_teams_opponents_allstats.php` | Which stat drives a matchup. Turnovers, fouls and blocks-against can read the opposite way round |
| `players_fdr.php`, `teams_fdr.php` | Fixture difficulty: a summary and cross-check, not extra evidence |
| `teams_standings_extended.php`, `teams_margins.php` | Margin history for coaches |
| `undervalued_players.php`, `season_undervalued_players.php` | Finding candidates only, never a reason to buy |
| `player.php?competition=euroleague&player=ID&season=2027` | One player's game log |

RotoWire (`https://www.rotowire.com/euro/`) may block scripts. If so, open it in a browser; see [availability](availability.md).

## Where prices come from
BasketStories is the only source found (checked 24 December 2026) that lists this game's prices for every player. The official game opens on a welcome and sign-up flow, and we don't use a login. Dunkest is a different game with its own prices, so never mix them in. HedgeOut and EuroBallin' could not be opened. While BasketStories blanks its prices, `fetch_data.py` estimates them: on 24 December the estimates for 356 players missed by 0.06 credits on average, 97% within 0.1, largest miss 0.4.

## Limits set by the sites
- **RealGM:** its terms forbid automated reading. Open it by hand only.
- **Eurobasket:** schedules and results are collected for personal use. Box scores need a subscription, and the free player tables are scrambled, so never use them.
- If a site blocks access, asks to slow down or needs a login, stop. Use another source and say what is missing.

## Betting markets
Use for team win probability, margin and game environment only. A sharp line move is a prompt to look for injury news. Never use markets to infer a player's minutes, health, role or value. Don't count the same information twice.

## Outside projections and optimizers
Only a benchmark, and only after checking that prices, budget, roster, coach, captain, bench, turn and trade rules match the live game (CourtVector included). Don't average them in. A big disagreement means re-check minutes, role, injuries, matchup, schedule and price assumptions; it does not change the answer by itself.
