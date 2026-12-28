"""Walk-forward test of projection ideas against the season-average benchmark.

  py scripts/backtest.py            prediction-error tests (fast)
  py scripts/backtest.py --teams    also picks an optimal team each round with each model (slow)

Every prediction for round r uses rounds < r only. Fitted numbers are learned on the other
seasons and judged on the held-out one. --teams also saves state/backtest_results.md.
Known limits: only games actually played are scored, so availability risk is not tested;
expected minutes come from past minutes, not from news.
"""
import argparse
import sys

import numpy as np
import pandas as pd

from common import API, API_TO_CLUB, STATE, session

HIST = STATE / "history"
RNG = np.random.default_rng(7)


def games(seasons, refresh=False):
    f = HIST / "games.csv"
    if f.exists() and not refresh:
        g = pd.read_csv(f)
        if set(seasons) <= set(g.season) and g[g.season == max(seasons)].played.sum():
            return g
    s, recs = session(), []
    for y in seasons:
        for m in s.get(f"{API}E{y - 1}/games?limit=500", timeout=60).json()["data"]:
            h, a = m["local"], m["road"]
            recs.append(dict(season=y, round=m["round"], home=API_TO_CLUB.get(h["club"]["code"], h["club"]["code"]),
                             away=API_TO_CLUB.get(a["club"]["code"], a["club"]["code"]), played=m["played"],
                             home_score=h["score"], away_score=a["score"], phase=m["phaseType"]["code"]))
    g = pd.DataFrame(recs)
    g.to_csv(f, index=False)
    return g


def ratings(g, ridge=4.0):
    """Expected home margin for each game from ridge ratings on earlier rounds only."""
    out = []
    for season, d in g[g.played].groupby("season"):
        clubs = sorted(set(d.home) | set(d.away)); ix = {c: i for i, c in enumerate(clubs)}
        for r in sorted(d["round"].unique()):
            tr, te = d[d["round"] < r], d[d["round"] == r]
            if r < 4:
                continue
            X = np.zeros((len(tr), len(clubs) + 1)); X[:, -1] = 1
            for i, (h, a) in enumerate(zip(tr.home, tr.away)):
                X[i, ix[h]], X[i, ix[a]] = 1, -1
            y = (tr.home_score - tr.away_score).to_numpy(float)
            P = ridge * np.eye(len(clubs) + 1); P[-1, -1] = 0.01
            b = np.linalg.solve(X.T @ X + P, X.T @ y)
            for t in te.itertuples():
                out.append(dict(season=season, round=r, home=t.home, away=t.away,
                                exp_margin=b[ix[t.home]] - b[ix[t.away]] + b[-1],
                                home_only=y.mean(), margin=t.home_score - t.away_score))
    return pd.DataFrame(out)


def features(seasons):
    df = pd.concat([pd.read_csv(HIST / f"players_{y}.csv", encoding="utf-8-sig") for y in seasons])
    df = df[df.minutes.notna() & (df.minutes > 0) & df.fantasy.notna()].sort_values(["season", "player_id", "round"])
    df["price_before"] = df.price_after - df.price_change
    k = df.groupby(["season", "player_id"])
    df["n"] = k.cumcount()
    df["cum_f"] = k.fantasy.cumsum() - df.fantasy
    df["cum_m"] = k.minutes.cumsum() - df.minutes
    df["avg"] = df.cum_f / df.n.where(df.n > 0)
    df["min_avg"] = df.cum_m / df.n.where(df.n > 0)
    df["rate"] = df.cum_f / df.cum_m.where(df.cum_m > 0)
    for w in (2, 3, 5):
        df[f"l{w}"] = k.fantasy.transform(lambda s, w=w: s.shift().rolling(w, min_periods=w).mean())
        df[f"m{w}"] = k.minutes.transform(lambda s, w=w: s.shift().rolling(w, min_periods=min(w, 2)).mean())
    df["med5"] = k.fantasy.transform(lambda s: s.shift().rolling(5, min_periods=3).median())
    last = df.groupby(["season", "player_id"]).agg(p_avg=("fantasy", "mean"), p_n=("fantasy", "size")).reset_index()
    last["season"] += 1
    df = df.merge(last, on=["season", "player_id"], how="left")
    df.loc[df.p_n < 8, "p_avg"] = np.nan
    return df.reset_index(drop=True)


def matchup(df, K=40, basis="group"):
    """Opponent effect on this position: average of (score - own prior average), earlier rounds only."""
    d = df[(df.n >= 3) & (df.min_avg >= 10)].copy()
    d["res"] = d.fantasy - d.avg
    d["res"] -= d.groupby(["season", "round"]).res.transform("mean")
    per = d.groupby(["season", "opp", basis, "round"]).res.agg(["sum", "size"]).reset_index()
    per = per.sort_values("round")
    g = per.groupby(["season", "opp", basis])
    per["s"], per["c"] = g["sum"].cumsum(), g["size"].cumsum()
    left = df.reset_index()[["index", "season", "opp", basis, "round"]].sort_values("round")
    m = pd.merge_asof(left, per[["season", "opp", basis, "round", "s", "c"]].sort_values("round"), on="round",
                      by=["season", "opp", basis], allow_exact_matches=False).set_index("index")
    return (m.s / (m.c + K)).reindex(df.index).fillna(0)


def fit_predict(d, cols, base, test_season):
    """Fit residual = X b on other seasons, predict on the held-out one."""
    tr, te = d[d.season != test_season], d[d.season == test_season]
    X = tr[cols].to_numpy(float); y = (tr.fantasy - tr[base]).to_numpy(float)
    b = np.linalg.solve(X.T @ X + 1e-6 * np.eye(len(cols)), X.T @ y)
    return te[base] + te[cols].to_numpy(float) @ b, dict(zip(cols, [float(v) for v in b.round(3)]))


def compare(d, pred, bench):
    """MAE and RMSE gain over the benchmark with a round-clustered bootstrap interval on MSE gain."""
    e0, e1 = d.fantasy - d[bench], d.fantasy - d[pred]
    c = pd.DataFrame(dict(k=d.season * 100 + d["round"], g=e0 ** 2 - e1 ** 2)).groupby("k").g.agg(["sum", "size"])
    s, z = c["sum"].to_numpy(), c["size"].to_numpy()
    ix = RNG.integers(0, len(c), (2000, len(c)))
    lo, hi = np.percentile(s[ix].sum(1) / z[ix].sum(1), [2.5, 97.5])
    return dict(MAE=e1.abs().mean(), RMSE=np.sqrt((e1 ** 2).mean()),
                RMSE_gain_pct=100 * (1 - np.sqrt((e1 ** 2).mean() / (e0 ** 2).mean())),
                MSE_gain=(e0 ** 2 - e1 ** 2).mean(), low=lo, high=hi)


MIN_F = ["one", "dm5", "dm3", "dlast", "s_miss", "s_new", "s_back", "exp_margin"]
SECOND = "SECOND OPINION (adjusted + minutes estimate)"


def minutes_signals(df, g):
    """Recent minutes against the season average, and regulars missing or back at the same position."""
    x = pd.concat([g[["season", "round", "home", "away"]].rename(columns={"home": "opp", "away": "club"}).assign(home=0),
                   g[["season", "round", "home", "away"]].rename(columns={"away": "opp", "home": "club"}).assign(home=1)])
    df = df.drop(columns="club", errors="ignore").merge(x, on=["season", "round", "opp", "home"], how="left")
    df["last_m"] = df.groupby(["season", "player_id"]).minutes.shift()
    prev, val = {}, {}
    long = g[g.played].melt(["season", "round"], ["home", "away"], value_name="club").sort_values("round")
    for (s, c), q in long.groupby(["season", "club"]):
        rs = q["round"].tolist()
        prev.update({(s, c, b): a for a, b in zip(rs, rs[1:])})
    for (s, c), q in df.dropna(subset=["club"]).groupby(["season", "club"]):
        for r in q["round"].unique():
            past, pr = q[q["round"] < r], prev.get((s, c, r))
            if pr is None or past.empty:
                continue
            a = past.groupby("player_id").agg(m=("minutes", "mean"), n=("minutes", "size"), g=("group", "last"), last=("round", "max"))
            a = a[(a.m >= 15) & (a.n >= 3) & (a["last"] >= r - 12)]
            now, before = a.index.isin(q[q["round"] == r].player_id), a.index.isin(q[q["round"] == pr].player_id)
            for gr in "GFC":
                k = a.g == gr
                val[s, c, r, gr] = a.m[k & ~now].sum(), a.m[k & ~now & before].sum(), a.m[k & now & ~before].sum()
    v = np.array([val.get(k, (0, 0, 0)) for k in zip(df.season, df.club, df["round"], df.group)], float)
    df["dm5"], df["dm3"], df["dlast"] = df.m5 - df.min_avg, df.m3 - df.min_avg, df.last_m - df.min_avg
    for i, c in enumerate(("s_miss", "s_new", "s_back")):
        df[c] = df.min_avg / 25 * v[:, i]
    return df


def fit_minutes(tr):
    """Ridge fit of the change in minutes, then how much of the resulting points to believe."""
    X, y = tr[MIN_F].fillna(0).to_numpy(float), (tr.minutes - tr.min_avg).to_numpy(float)
    return np.linalg.solve(X.T @ X + 50 * np.eye(len(MIN_F)), X.T @ y)


def minutes_points(d, b):
    est = (d.min_avg + d[MIN_F].fillna(0).to_numpy(float) @ b).clip(0, 38)
    return est, d.rate * (est - d.min_avg)


def add_second_opinion(d, seasons, adj="ADJUSTED projection (as used)"):
    for y in seasons:
        te = d.season == y
        b = fit_minutes(d[~te])
        d.loc[te, "est_minutes"], d.loc[te, "mk"] = minutes_points(d[te], b)
        alone = d.loc[te, MIN_F].fillna(0).assign(s_miss=0, s_new=0, s_back=0)
        d.loc[te, "own_trend"] = alone.to_numpy(float) @ b
    for y in seasons:
        te = d.season == y; tr = d[~te]
        w = (tr.mk * (tr.fantasy - tr[adj])).sum() / (tr.mk ** 2).sum()
        d.loc[te, SECOND] = d.loc[te, adj] + w * d.loc[te, "mk"]
    b = fit_minutes(d)
    w = (d.mk * (d.fantasy - d[adj])).sum() / (d.mk ** 2).sum()
    return d, {**{k: round(float(v), 3) for k, v in zip(MIN_F, b)}, "weight": round(float(w), 3)}


USED = ["one", "d_l5", "mu_group", "exp_margin", "d_price"]


def adjusted(d, b, cap=2.0):
    env = (b["mu_group"] * d.mu_group + b["exp_margin"] * d.exp_margin).clip(-cap, cap)
    return d.avg + b["one"] + b["d_l5"] * d.d_l5 + b["d_price"] * d.d_price + env


def add_models(df, seasons):
    df["home_c"] = df.home - 0.5
    df["mu_group"], df["mu_pos"] = matchup(df, basis="group"), matchup(df, basis="pos")
    df["d_l5"], df["d_l3"] = df.l5 - df.avg, df.l3 - df.avg
    df["d_med5"] = df.med5 - df.avg
    df["d_min"] = df.rate * (df.m5 - df.min_avg)
    df["d_price"] = df.price_before - df.avg
    ok = (df.n >= 5) & df.l5.notna() & df.price_before.notna() & df.exp_margin.notna()
    d = df[ok].copy()
    d["one"] = 1.0
    specs = {
        "last 5 average only": None, "last 3 average only": None,
        "season rate x last-5 minutes": None,
        "+ recent minutes (fitted)": ["d_min"],
        "+ last-5 form (fitted)": ["d_l5"],
        "+ last-5 median (fitted)": ["d_med5"],
        "+ matchup, G/F/C (fitted)": ["mu_group"],
        "+ matchup, exact position (fitted)": ["mu_pos"],
        "+ venue (fitted)": ["home_c"],
        "+ expected team margin (fitted)": ["exp_margin"],
        "+ price (fitted)": ["one", "d_price"],
        "+ minutes, matchup, margin": ["d_min", "mu_group", "exp_margin"],
        "+ everything": ["one", "d_min", "d_l5", "mu_group", "exp_margin", "d_price"],
    }
    d["last 5 average only"], d["last 3 average only"] = d.l5, d.l3
    d["season rate x last-5 minutes"] = d.rate * d.m5
    coefs = {}
    for name, cols in specs.items():
        if cols is None:
            continue
        for y in seasons:
            p, b = fit_predict(d, cols, "avg", y)
            d.loc[p.index, name] = p
            coefs.setdefault(name, {})[y] = b
    # The exact adjustment score.py applies, including the cap on matchup + team margin.
    name = "ADJUSTED projection (as used)"
    for y in seasons:
        p, b = fit_predict(d, USED, "avg", y)
        te = d.loc[p.index]
        d.loc[p.index, name] = adjusted(te, b)
        coefs.setdefault(name, {})[y] = b
    return d, list(specs) + [name], coefs


def early(df, seasons):
    """Rounds 1-5: what is the best prior before a player has a season sample?"""
    d = df[(df["round"] <= 5) & df.price_before.notna()].copy()
    d["price_fit"], d["one"], d["zero"] = 0.0, 1.0, 0.0
    out = []
    for y in seasons:
        tr, te = d[d.season != y], d[d.season == y]
        b = np.polyfit(tr.price_before, tr.fantasy, 1)
        d.loc[te.index, "price_fit"] = np.polyval(b, te.price_before)
    d["prior"] = d.p_avg.where(d.p_avg.notna(), d.price_fit)
    for K in (0, 1, 2, 3, 5, 8):
        d[f"price prior worth {K} games"] = (d.cum_f + K * d.price_fit) / (d.n + K) if K else d.avg.fillna(d.price_fit)
    d["last season's average (else price)"] = d.prior
    d["average of price and last season, worth 5 games"] = (d.cum_f + 5 * (d.price_fit + d.prior) / 2) / (d.n + 5)
    b = "price prior worth 0 games"
    for m in [c for c in d if c.startswith(("price prior", "last season's", "average of"))]:
        out.append(dict(model=m.replace("price prior worth 0 games", "season average so far (price if none)"),
                        games=len(d), **compare(d, m, b)))
    return pd.DataFrame(out)


def streaks(d):
    """After a hot/cold run, how much of the gap from the season average persists next game?"""
    recs = []
    for w in (2, 3):
        x = d[(d.n >= 5 + w)].copy()
        base = (x.cum_f - w * x[f"l{w}"]) / (x.n - w)
        x = x[base >= 6]; base = base[x.index]
        ratio = x[f"l{w}"] / base
        for label, mask in (("hot >=140%", ratio >= 1.4), ("hot >=160%", ratio >= 1.6),
                            ("cold <=60%", ratio <= 0.6), ("cold <=40%", ratio <= 0.4)):
            q = x[mask]; gap = q[f"l{w}"] - base[q.index]; nxt = q.fantasy - base[q.index]
            recs.append(dict(run=f"last {w}, {label}", games=len(q), base=base[q.index].mean(),
                             recent=q[f"l{w}"].mean(), next=q.fantasy.mean(),
                             retained_pct=100 * (gap * nxt).sum() / (gap ** 2).sum()))
    return pd.DataFrame(recs)


def form_cases(d):
    """The Form Watch groups: what happened next, and how far off each projection was."""
    recs = []
    lab = pd.Series("", index=d.index); use = pd.Series(np.nan, index=d.index); rec = use.copy()
    for w in (2, 3):  # 3 is applied last, so it wins, as in score.form_watch
        usual = ((d.cum_f - w * d[f"l{w}"]) / (d.n - w)).where(d.n >= w + 5); r = d[f"l{w}"]
        for name, mask in (("HOT RUN", (usual >= 6) & ((r >= 1.8 * usual) | (r >= usual + 10))),
                           ("COLD DIP", (usual >= 13) & (r <= 0.55 * usual))):
            lab[mask], use[mask], rec[mask] = name, usual[mask], r[mask]
    adj = "ADJUSTED projection (as used)"
    for name in ("HOT RUN", "COLD DIP"):
        m = lab == name; q = d[m]; u, r = use[m], rec[m]
        recs.append(dict(case=name, games=len(q), usual=u.mean(), recent=r.mean(), next=q.fantasy.mean(),
                         pct_below_usual=100 * (q.fantasy < u).mean(), pct_at_least_recent=100 * (q.fantasy >= r).mean(),
                         miss_if_use_recent=(r - q.fantasy).mean(), miss_standard=(q.avg - q.fantasy).mean(),
                         miss_experimental=(q[adj] - q.fantasy).mean()))
    return pd.DataFrame(recs)


def card_results(d, games):
    """Next game by number of green minus red lights, players averaging 7+."""
    from score import points_allowed, scorecard
    g = games.assign(played=games.played.astype(bool))
    allowed = {k: points_allowed(g[g.season == k[0]], k[1]) for k in d[["season", "round"]].drop_duplicates().itertuples(index=False, name=None)}
    pa = pd.Series([allowed[s, r].get(o, np.nan) for s, r, o in zip(d.season, d["round"], d.opp)], index=d.index)
    q = d.join(scorecard(d.own_trend, d.s_new, d.mu_group, pa, d.exp_margin, d.home).card_net)
    q = q[q.avg >= 7].assign(change=lambda x: x.fantasy - x.avg, net=lambda x: x.card_net.clip(-4, 4))
    t = q.groupby("net").agg(games=("change", "size"), usual=("avg", "mean"), next_game=("fantasy", "mean"), change=("change", "mean")).reset_index()
    return t, {int(y): round(float(np.polyfit(z.net, z.change, 1)[0]), 2) for y, z in q.groupby("season")}


def pick_teams(df, d, models, budget=93.0):
    """Choose the best legal 10-player team each round with each model and score it on actual points."""
    from optimize import solve
    from common import RULES
    keep = RULES["roster"]["HC"]; RULES["roster"]["HC"] = 0
    res = []
    try:
        for (y, r), g in d.groupby(["season", "round"]):
            if len(g) < 120:
                continue
            for m in models:
                p = pd.DataFrame(dict(id=g.player_id, group=g.group, club=g.opp, cost=g.price_before, owned=False,
                                      proj=g[m], floor=0.0, can_buy=True, can_full=True, can_captain=True,
                                      known=False, actual=g.fantasy)).dropna(subset=["group"])
                t = solve(p, budget, 11)
                w = np.where(t.slot == "Bench", .5, 1) + (RULES["captain_multiplier"] - 1) * t.captain
                res.append(dict(season=y, round=r, model=m, pts=(t.actual * w).sum()))
    finally:
        RULES["roster"]["HC"] = keep
    return pd.DataFrame(res).pivot_table(index=["season", "round"], columns="model", values="pts")


def md(t, digits=2):
    t = t.round(digits)
    return "\n".join(["| " + " | ".join(t.columns) + " |", "|" + "---|" * len(t.columns)] +
                     ["| " + " | ".join(str(v) for v in r) + " |" for r in t.to_numpy()])


def main(teams):
    seasons = sorted(int(f.stem.split("_")[1]) for f in HIST.glob("players_*.csv"))
    df, g = features(seasons), games(seasons)
    r = ratings(g)
    h = r.rename(columns={"away": "opp"})[["season", "round", "opp", "home", "exp_margin"]].assign(is_home=1)
    a = r.assign(exp_margin=-r.exp_margin).rename(columns={"home": "opp", "away": "home"})
    a = a[["season", "round", "opp", "home", "exp_margin"]].assign(is_home=0)
    side = pd.concat([h, a]).rename(columns={"home": "club"})
    df = df.merge(side, left_on=["season", "round", "opp", "home"], right_on=["season", "round", "opp", "is_home"], how="left")
    df = minutes_signals(df, g)
    d, names, coefs = add_models(df, seasons)
    d, minutes_fit = add_second_opinion(d, seasons)
    names.append(SECOND)
    L = ["# Backtest results", "", f"Seasons {seasons}; {len(d):,} player-games with at least 5 earlier games. "
         "Fitted numbers are learned on the other seasons. Intervals are 95%, bootstrapped by round.", ""]
    t = pd.DataFrame([dict(model="season average (benchmark)", **compare(d, "avg", "avg"))] +
                     [dict(model=n, **compare(d, n, "avg")) for n in names])
    L += ["## Next-game prediction error", "", md(t), ""]
    L += [f"Average miss in minutes: season average {(d.minutes - d.min_avg).abs().mean():.2f}, "
          f"estimate {(d.minutes - d.est_minutes).abs().mean():.2f}.", ""]
    by = pd.DataFrame([dict(model=n, **{str(y): compare(q, n, "avg")["RMSE_gain_pct"] for y, q in d.groupby("season")})
                       for n in names])
    L += ["RMSE gain by held-out season (%):", "", md(by), "", "Fitted coefficients by held-out season:", ""]
    L += [f"- {k}: " + "; ".join(f"{y} {v}" for y, v in c.items()) for k, c in coefs.items()] + [""]
    _, b = fit_predict(d.assign(season=0), USED, "avg", 1)
    e5 = df[(df["round"] <= 5) & df.price_before.notna()]
    s1, s0 = np.polyfit(e5.price_before, e5.fantasy, 1)
    L += ["Fitted on all seasons (copy into model_params.json if you refit):", "",
          f"- adjustment: {b}", f"- minutes: {minutes_fit}",
          f"- price prior: intercept {s0:.2f}, slope {s1:.3f}", ""]
    L += ["## Rounds 1-5", "", md(early(df, seasons)), ""]
    L += ["## Hot and cold runs", "", "`retained_pct` is the share of the gap from the pre-run average that shows up next game.",
          "", md(streaks(df[df.n >= 5]), 1), ""]
    ct, slopes = card_results(d, g)
    L += ["## Scorecard", "", "Green minus red lights, players averaging 7+.", "", md(ct, 1), "", f"Points per extra green light, by season: {slopes}", ""]
    L += ["## Form Watch cases", "", "Average miss = projection minus actual points; positive means too optimistic.",
          "", md(form_cases(d), 1), ""]
    e, e0 = r.margin - r.exp_margin, r.margin - r.home_only
    L += ["## Game margins from ratings (coach fallback)", "",
          f"{len(r)} games. Ratings error SD {e.std():.1f}, MAE {e.abs().mean():.1f}; "
          f"home-advantage-only MAE {e0.abs().mean():.1f}. Average home edge {r.margin.mean():.1f}.", ""]
    if teams:
        d2 = d.rename(columns={"avg": "season average"})
        ms = ["season average", "last 5 average only", "+ matchup, G/F/C (fitted)", "+ expected team margin (fitted)",
              "+ price (fitted)", "ADJUSTED projection (as used)", SECOND]
        p = pick_teams(df, d2, ms)
        rows = []
        for m in ms:
            diff = (p[m] - p["season average"]).to_numpy()
            b = diff[RNG.integers(0, len(diff), (4000, len(diff)))].mean(1)
            rows.append(dict(model=m, rounds=len(p), points=p[m].mean(), vs_benchmark=diff.mean(),
                             low=np.percentile(b, 2.5), high=np.percentile(b, 97.5), rounds_better_pct=100 * (diff > 0).mean()))
        L += ["## Points from the best team picked each round", "",
              "Unlimited trades, 93 credits, no coach, players known to have played. Compare models, not absolute points.",
              "", md(pd.DataFrame(rows)), ""]
    text = "\n".join(L)
    if teams:  # the saved report always includes the team-selection test
        (STATE / "backtest_results.md").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--teams", action="store_true")
    main(ap.parse_args().teams)
