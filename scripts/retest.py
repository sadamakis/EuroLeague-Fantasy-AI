"""Should the second opinion or the scorecard start picking the trades?

  py scripts/retest.py            20 starting teams a season (several minutes)
  py scripts/retest.py --teams 5  quick look, not for a decision

Replays every season round by round with real prices and results. Each idea starts from the same teams as today's
method and makes up to 4 trades a round. Everything fitted is learned on the other seasons. No coach. For every idea
alike, players who didn't play are known in advance, as if from an injury list.
Writes state/retest_result.txt.
"""
import argparse
import datetime as dt
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

import backtest as B
from common import STATE

NAMES = {"main": "Main projection (today)", "second": "Second opinion", "card": "Scorecard"}


def solve(p, capacity, trades):
    """Small roster search without a coach. p: group, cost, owned, v. Returns rows (owned, starter, sixth, captain)."""
    n, v, own = len(p), p.v.to_numpy(float), p.owned.to_numpy(bool)
    G, I, Z, o = {g: (p.group == g).to_numpy(float) for g in "GFC"}, np.eye(n), np.zeros((n, n)), np.zeros(n)
    c = -np.concatenate([.5 * v, (.5 + 1e-6) * v, .5 * v, v])
    A = [np.r_[G[g], o, o, o] for g in "GFC"] + [np.r_[o, o + 1, o, o], np.r_[o, o, o + 1, o], np.r_[o, o, o, o + 1],
         *[np.r_[o, G[g], o, o] for g in "GFC"], np.r_[p.cost.to_numpy(float), o, o, o], np.r_[(~own).astype(float), o, o, o]]
    lo = [4, 4, 2, 5, 1, 1, 1, 1, 0, -np.inf, -np.inf]
    hi = [4, 4, 2, 5, 1, 1, 4, 4, 2, capacity + 1e-6, trades]
    M = np.vstack([np.array(A), np.hstack([-I, I, I, Z]), np.hstack([Z, -I, Z, I])])
    r = milp(c, constraints=LinearConstraint(M, np.r_[lo, np.full(2 * n, -np.inf)], np.r_[hi, np.zeros(2 * n)]),
             integrality=np.ones(4 * n), bounds=Bounds(0, 1), options={"mip_rel_gap": 1e-4, "time_limit": 20})
    return None if r.x is None else np.round(r.x).astype(int).reshape(4, n)


def features(seasons):
    from score import points_allowed, scorecard
    df, g = B.features(seasons), B.games(seasons, refresh=True)
    r = B.ratings(g)
    side = pd.concat([r.rename(columns={"away": "opp"}).assign(home=1),
                      r.assign(exp_margin=-r.exp_margin).drop(columns="away").rename(columns={"home": "opp"}).assign(home=0)])
    df = df.merge(side[["season", "round", "opp", "home", "exp_margin"]], on=["season", "round", "opp", "home"], how="left")
    df = B.minutes_signals(df, g)
    d, _, _ = B.add_models(df, seasons)
    d, _ = B.add_second_opinion(d, seasons)
    d = d.rename(columns={B.SECOND: "second"}).assign(main=lambda x: x.avg)
    g["played"] = g.played.astype(bool)
    allowed = {k: points_allowed(g[g.season == k[0]], k[1]) for k in d[["season", "round"]].drop_duplicates().itertuples(index=False, name=None)}
    pa = pd.Series([allowed[s, r].get(o, np.nan) for s, r, o in zip(d.season, d["round"], d.opp)], index=d.index)
    net = scorecard(d.own_trend, d.s_new, d.mu_group, pa, d.exp_margin, d.home).card_net * (d.avg >= 7)
    for y in seasons:  # points per green light, learned on the other seasons
        tr, te = (d.season != y) & (d.avg >= 7), d.season == y
        d.loc[te, "card"] = d.main[te] + net[te] * np.polyfit(net[tr], (d.fantasy - d.main)[tr], 1)[0]
    return df, d


def replay(job):
    season, start, pick, full, d = job
    rounds = sorted(d["round"].unique())
    first = min(r for r in rounds if r >= 7 and (d["round"] == r).sum() > 120)
    q = d[(d["round"] == first) & d.price_before.gt(0)].reset_index(drop=True)
    noise = np.random.default_rng(1000 * season + start).normal(0, 4, len(q))
    x = solve(pd.DataFrame(dict(group=q.group, cost=q.price_before, owned=False, v=q.main + noise)), 93, 10)[0] == 1
    team, cash, out = dict(zip(q.player_id[x], zip(q.group[x], q.price_before[x]))), 93 - q.price_before[x].sum(), []
    for r in [r for r in rounds if r >= first]:
        q = d[(d["round"] == r) & d.price_before.gt(0)]
        if len(q) < 60:
            continue
        now = full[full["round"] == r].set_index("player_id")
        last = full[full["round"] < r].groupby("player_id").price_after.last()
        rows = [dict(id=t.player_id, group=t.group, cost=t.price_before, owned=t.player_id in team, v=getattr(t, pick), got=t.fantasy) for t in q.itertuples()]
        seen = {t["id"] for t in rows}
        for i, (g, c) in team.items():
            if i not in seen:  # owned but not playing, or too little history
                on = i in now.index
                rows.append(dict(id=i, group=g, cost=now.price_before.get(i) if on else last.get(i, c), owned=True,
                                 v=now["avg"].get(i) if on else 0.0, got=now.fantasy.get(i) if on else 0.0))
        p = pd.DataFrame(rows)
        p["v"], p["got"] = p.v.fillna(0), p.got.fillna(0)
        p["cost"] = p.cost.fillna(p.id.map(lambda i: team.get(i, (None, 4.0))[1]))
        capacity = cash + p.cost[p.owned].sum()
        z = solve(p, capacity, 4)
        if z is None:
            continue
        own, s, m, k = z
        out.append((season, start, r, pick, float((p.got * (.5 * own + .5 * s + .5 * m + k)).sum())))
        sel = p[own == 1]
        cash, team = capacity - sel.cost.sum(), dict(zip(sel.id, zip(sel.group, sel.cost)))
    return out


def judge(gain):
    """gain: Series indexed by (season, round). Passes if better in every season and the likely range is above zero."""
    by, rng = gain.groupby("season").mean(), np.random.default_rng(1)
    blocks = [q.to_numpy()[i:i + 4] for _, q in gain.groupby("season") for i in range(0, len(q), 4)]
    means = [np.concatenate([blocks[i] for i in rng.integers(0, len(blocks), len(blocks))]).mean() for _ in range(4000)]
    low, high = np.percentile(means, [2.5, 97.5])
    return gain.mean(), low, high, by, bool((by > 0).all() and low > 0)


def report(res, teams):
    t = res.groupby(["season", "round", "pick"]).pts.mean().unstack()
    L = ["RETEST RESULT", f"{dt.date.today():%d %B %Y}. Seasons {', '.join(f'{y - 1}-{y % 100}' for y in sorted(res.season.unique()))}, "
         f"latest round {int(res[res.season == res.season.max()]['round'].max())}, {len(t)} rounds, {teams} starting teams a season.", "",
         "Rule set in advance: better in every season, and the likely range entirely above zero.", ""]
    passed = []
    for k in ("second", "card"):
        m, lo, hi, by, ok = judge(t[k] - t["main"])
        passed += [k] * ok
        L.append(f"{NAMES[k]}: {m:+.1f} points a round (likely range {lo:+.1f} to {hi:+.1f}). By season: "
                 + ", ".join(f"{y - 1}-{y % 100} {v:+.1f}" for y, v in by.items()) + f". {'PASSED' if ok else 'NOT PASSED'}")
    L += ["", "WHAT TO DO", ""]
    if teams < 20:
        L.append("This was a quick look with few teams. Run Retest.bat without options before you decide.")
    elif not passed:
        L.append("Nothing. Keep the main projection. Test again after the next retest round.")
    if teams >= 20 and "second" in passed:
        L += ["The second opinion may now pick the trades. In scripts\\model_params.json change",
              '   "trades_picked_by": "main"', "to", '   "trades_picked_by": "second_opinion"', "Save the file, then run Refresh and build.bat as usual. To go back, change it to main again."]
    if teams >= 20 and "card" in passed:
        L.append("The scorecard passed too, but there is no switch for it. Use it more firmly in close calls." if "second" in passed else
                 "The scorecard passed. There is no switch for it: use it more firmly in close calls, or ask your AI assistant to build it in and test it.")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--teams", type=int, default=20)
    a = ap.parse_args()
    seasons = sorted(int(f.stem.split("_")[1]) for f in (STATE / "history").glob("players_*.csv"))
    print("1/2 Preparing past seasons...", flush=True)
    full, d = features(seasons)
    d = d[["season", "round", "player_id", "group", "price_before", "fantasy", *NAMES]].dropna(subset=["group"])
    full = full[["season", "round", "player_id", "price_before", "price_after", "fantasy", "avg"]]
    jobs = [(y, s, k, full[full.season == y], d[d.season == y]) for y in seasons for s in range(a.teams) for k in NAMES]
    print(f"2/2 Replaying {len(jobs)} seasons. This takes several minutes...", flush=True)
    rows = []
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        for i, x in enumerate(ex.map(replay, jobs), 1):
            rows += x
            if i % max(1, len(jobs) // 10) == 0:
                print(f"   {100 * i // len(jobs)}%", flush=True)
    text = report(pd.DataFrame(rows, columns=["season", "start", "round", "pick", "pts"]), a.teams)
    (STATE / "retest_result.txt").write_text(text, encoding="utf-8")
    print("\n" + text + "\nSaved in state\\retest_result.txt")
