# Backtest results

Seasons [2025, 2026, 2027]; 13,976 player-games with at least 5 earlier games. Fitted numbers are learned on the other seasons. Intervals are 95%, bootstrapped by round.

## Next-game prediction error

| model | MAE | RMSE | RMSE_gain_pct | MSE_gain | low | high |
|---|---|---|---|---|---|---|
| season average (benchmark) | 6.01 | 7.73 | 0.0 | 0.0 | 0.0 | 0.0 |
| last 5 average only | 6.25 | 8.06 | -4.14 | -5.06 | -5.91 | -4.3 |
| last 3 average only | 6.54 | 8.45 | -9.26 | -11.6 | -12.75 | -10.52 |
| season rate x last-5 minutes | 6.02 | 7.76 | -0.27 | -0.32 | -0.6 | -0.04 |
| + recent minutes (fitted) | 6.01 | 7.73 | 0.07 | 0.09 | -0.01 | 0.18 |
| + last-5 form (fitted) | 6.01 | 7.72 | 0.18 | 0.22 | 0.1 | 0.33 |
| + last-5 median (fitted) | 6.01 | 7.73 | 0.07 | 0.09 | 0.01 | 0.16 |
| + matchup, G/F/C (fitted) | 6.01 | 7.73 | 0.09 | 0.11 | 0.02 | 0.21 |
| + matchup, exact position (fitted) | 6.01 | 7.73 | 0.05 | 0.06 | -0.04 | 0.15 |
| + venue (fitted) | 6.0 | 7.72 | 0.21 | 0.25 | 0.12 | 0.38 |
| + expected team margin (fitted) | 6.01 | 7.73 | 0.11 | 0.14 | 0.03 | 0.25 |
| + price (fitted) | 6.0 | 7.65 | 1.15 | 1.36 | 0.96 | 1.78 |
| + minutes, matchup, margin | 6.0 | 7.72 | 0.23 | 0.27 | 0.12 | 0.43 |
| + everything | 5.99 | 7.63 | 1.41 | 1.67 | 1.25 | 2.16 |
| ADJUSTED projection (as used) | 5.99 | 7.62 | 1.45 | 1.72 | 1.29 | 2.17 |
| SECOND OPINION (adjusted + minutes estimate) | 5.97 | 7.61 | 1.67 | 1.98 | 1.53 | 2.44 |

Average miss in minutes: season average 4.62, estimate 4.45.

RMSE gain by held-out season (%):

| model | 2025 | 2026 | 2027 |
|---|---|---|---|
| last 5 average only | -4.66 | -4.28 | -2.78 |
| last 3 average only | -9.31 | -9.57 | -8.4 |
| season rate x last-5 minutes | -0.62 | 0.1 | -0.54 |
| + recent minutes (fitted) | 0.0 | 0.19 | -0.1 |
| + last-5 form (fitted) | 0.15 | 0.23 | 0.1 |
| + last-5 median (fitted) | 0.08 | 0.12 | -0.06 |
| + matchup, G/F/C (fitted) | 0.05 | 0.06 | 0.26 |
| + matchup, exact position (fitted) | 0.03 | 0.01 | 0.19 |
| + venue (fitted) | 0.24 | 0.26 | 0.01 |
| + expected team margin (fitted) | 0.08 | 0.13 | 0.13 |
| + price (fitted) | 0.83 | 1.12 | 1.83 |
| + minutes, matchup, margin | 0.12 | 0.33 | 0.17 |
| + everything | 1.02 | 1.41 | 2.14 |
| ADJUSTED projection (as used) | 1.08 | 1.42 | 2.23 |
| SECOND OPINION (adjusted + minutes estimate) | 1.15 | 1.81 | 2.31 |

Fitted coefficients by held-out season:

- + recent minutes (fitted): 2025 {'d_min': 0.46}; 2026 {'d_min': 0.185}; 2027 {'d_min': 0.41}
- + last-5 form (fitted): 2025 {'d_l5': 0.179}; 2026 {'d_l5': 0.154}; 2027 {'d_l5': 0.171}
- + last-5 median (fitted): 2025 {'d_med5': 0.094}; 2026 {'d_med5': 0.064}; 2027 {'d_med5': 0.102}
- + matchup, G/F/C (fitted): 2025 {'mu_group': 0.588}; 2026 {'mu_group': 0.605}; 2027 {'mu_group': 0.437}
- + matchup, exact position (fitted): 2025 {'mu_pos': 0.51}; 2026 {'mu_pos': 0.572}; 2027 {'mu_pos': 0.32}
- + venue (fitted): 2025 {'home_c': 0.995}; 2026 {'home_c': 0.901}; 2027 {'home_c': 1.115}
- + expected team margin (fitted): 2025 {'exp_margin': 0.066}; 2026 {'exp_margin': 0.059}; 2027 {'exp_margin': 0.064}
- + price (fitted): 2025 {'one': 0.307, 'd_price': 0.52}; 2026 {'one': 0.154, 'd_price': 0.47}; 2027 {'one': 0.237, 'd_price': 0.451}
- + minutes, matchup, margin: 2025 {'d_min': 0.461, 'mu_group': 0.435, 'exp_margin': 0.049}; 2026 {'d_min': 0.18, 'mu_group': 0.514, 'exp_margin': 0.043}; 2027 {'d_min': 0.409, 'mu_group': 0.312, 'exp_margin': 0.055}
- + everything: 2025 {'one': 0.248, 'd_min': 0.337, 'd_l5': 0.073, 'mu_group': 0.373, 'exp_margin': 0.058, 'd_price': 0.517}; 2026 {'one': 0.15, 'd_min': -0.011, 'd_l5': 0.145, 'mu_group': 0.468, 'exp_margin': 0.049, 'd_price': 0.468}; 2027 {'one': 0.194, 'd_min': 0.282, 'd_l5': 0.076, 'mu_group': 0.259, 'exp_margin': 0.059, 'd_price': 0.444}
- ADJUSTED projection (as used): 2025 {'one': 0.277, 'd_l5': 0.152, 'mu_group': 0.373, 'exp_margin': 0.058, 'd_price': 0.513}; 2026 {'one': 0.149, 'd_l5': 0.143, 'mu_group': 0.468, 'exp_margin': 0.049, 'd_price': 0.468}; 2027 {'one': 0.212, 'd_l5': 0.145, 'mu_group': 0.258, 'exp_margin': 0.059, 'd_price': 0.441}

Fitted on all seasons (copy into model_params.json if you refit):

- adjustment: {'one': 0.215, 'd_l5': 0.146, 'mu_group': 0.356, 'exp_margin': 0.056, 'd_price': 0.47}
- minutes: {'one': -0.176, 'dm5': 0.177, 'dm3': 0.142, 'dlast': 0.122, 's_miss': 0.043, 's_new': 0.047, 's_back': -0.017, 'exp_margin': 0.004, 'weight': 0.785}
- price prior: intercept -2.98, slope 1.248

## Rounds 1-5

| model | games | MAE | RMSE | RMSE_gain_pct | MSE_gain | low | high |
|---|---|---|---|---|---|---|---|
| season average so far (price if none) | 3157 | 6.48 | 8.3 | 0.0 | 0.0 | 0.0 | 0.0 |
| price prior worth 1 games | 3157 | 6.07 | 7.71 | 7.18 | 9.55 | 5.16 | 14.54 |
| price prior worth 2 games | 3157 | 5.98 | 7.58 | 8.74 | 11.52 | 6.6 | 17.02 |
| price prior worth 3 games | 3157 | 5.96 | 7.53 | 9.24 | 12.15 | 6.81 | 18.02 |
| price prior worth 5 games | 3157 | 5.95 | 7.52 | 9.47 | 12.43 | 7.07 | 18.39 |
| price prior worth 8 games | 3157 | 5.96 | 7.52 | 9.38 | 12.32 | 7.06 | 18.31 |
| last season's average (else price) | 3157 | 6.17 | 7.76 | 6.46 | 8.62 | 3.23 | 14.8 |
| average of price and last season, worth 5 games | 3157 | 5.96 | 7.51 | 9.51 | 12.48 | 7.1 | 18.48 |

## Hot and cold runs

`retained_pct` is the share of the gap from the pre-run average that shows up next game.

| run | games | base | recent | next | retained_pct |
|---|---|---|---|---|---|
| last 2, hot >=140% | 2133 | 10.2 | 18.4 | 11.7 | 18.2 |
| last 2, hot >=160% | 1395 | 9.6 | 19.1 | 11.6 | 20.0 |
| last 2, cold <=60% | 2443 | 11.1 | 3.6 | 9.6 | 21.6 |
| last 2, cold <=40% | 1393 | 10.4 | 1.9 | 8.7 | 21.9 |
| last 3, hot >=140% | 1751 | 9.9 | 17.2 | 11.7 | 22.7 |
| last 3, hot >=160% | 1082 | 9.2 | 17.8 | 11.3 | 23.2 |
| last 3, cold <=60% | 1895 | 10.9 | 4.1 | 8.9 | 31.9 |
| last 3, cold <=40% | 930 | 10.3 | 2.3 | 7.8 | 33.6 |

## Scorecard

Green minus red lights, players averaging 7+.

| net | games | usual | next_game | change |
|---|---|---|---|---|
| -4.0 | 26.0 | 11.5 | 8.7 | -2.8 |
| -3.0 | 329.0 | 11.3 | 9.4 | -2.0 |
| -2.0 | 1105.0 | 12.2 | 10.2 | -2.0 |
| -1.0 | 1578.0 | 12.0 | 11.1 | -0.9 |
| 0.0 | 2132.0 | 12.2 | 11.7 | -0.5 |
| 1.0 | 1754.0 | 12.2 | 12.5 | 0.3 |
| 2.0 | 1199.0 | 12.2 | 12.9 | 0.7 |
| 3.0 | 480.0 | 12.3 | 13.6 | 1.3 |
| 4.0 | 70.0 | 11.6 | 15.0 | 3.4 |

Points per extra green light, by season: {2025: 0.68, 2026: 0.7, 2027: 0.44}

## Form Watch cases

Average miss = projection minus actual points; positive means too optimistic.

| case | games | usual | recent | next | pct_below_usual | pct_at_least_recent | miss_if_use_recent | miss_standard | miss_experimental |
|---|---|---|---|---|---|---|---|---|---|
| HOT RUN | 1154 | 9.7 | 19.6 | 11.8 | 43.4 | 18.6 | 7.9 | -0.4 | -0.1 |
| COLD DIP | 653 | 16.3 | 6.2 | 13.6 | 61.6 | 76.6 | -7.4 | 0.9 | -0.5 |

## Game margins from ratings (coach fallback)

830 games. Ratings error SD 12.1, MAE 9.6; home-advantage-only MAE 10.1. Average home edge 3.2.

## Points from the best team picked each round

Unlimited trades, 93 credits, no coach, players known to have played. Compare models, not absolute points.

| model | rounds | points | vs_benchmark | low | high | rounds_better_pct |
|---|---|---|---|---|---|---|
| season average | 74 | 125.35 | 0.0 | 0.0 | 0.0 | 0.0 |
| last 5 average only | 74 | 121.29 | -4.06 | -11.31 | 3.77 | 47.3 |
| + matchup, G/F/C (fitted) | 74 | 122.9 | -2.45 | -5.43 | 0.54 | 29.73 |
| + expected team margin (fitted) | 74 | 123.58 | -1.77 | -4.89 | 1.36 | 32.43 |
| + price (fitted) | 74 | 125.98 | 0.63 | -3.12 | 4.75 | 33.78 |
| ADJUSTED projection (as used) | 74 | 129.75 | 4.4 | -0.74 | 9.46 | 60.81 |
| SECOND OPINION (adjusted + minutes estimate) | 74 | 128.81 | 3.46 | -2.22 | 9.23 | 54.05 |
