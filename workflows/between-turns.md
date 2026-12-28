# Workflow: between turns

Load [captain-and-turns](../rules/captain-and-turns.md) and [availability](../rules/availability.md). Time matters, so be quick.

1. From the screenshot, add `"score": <Fantasy points>` to each finished player and the coach in the team file. Use the player's own points **before** captain doubling. Set `trades_left` to 0. Keep each `slot` and the `captain` as they are in the game.
2. Re-check news for everyone still to play. Update `evidence.csv` and run `score.py --round <N>`.
3. `py scripts/recommend.py <team>` for the best slots and captain from here, already validated.
4. If the captain has finished: `py scripts/turns.py captain --score <his score> --mean <central_n> --sd <dispersion>` for the best unplayed option.
5. Check each suggested swap against its break-even, the role gate and recent news. Skip swaps worth a fraction of a point on shaky evidence.
6. `py scripts/validate.py <team>`.

If the optimizer prints "ASSUMES…", check that the game allows that move.

## Answer
What to change, first. Then five starters, 6th, four bench, captain; scores protected and scores moved to 50%; break-even for each swap; captain verdict with the chance of beating the known score. If nothing should change, say just that.
