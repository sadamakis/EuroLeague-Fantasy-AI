"""Exact roster optimizer (mixed-integer program over the complete pool).

  py scripts/optimize.py team1                 best package for every trade count, 0..max
  py scripts/optimize.py team1 --adjusted      use the experimental matchup-adjusted projection
  py scripts/optimize.py --budget 100          build a team from scratch
Options: --round N  --trades N  --top K  --keep ID,ID  --avoid ID,ID  --max-club N  --risk 0..1
Reads scores.csv and coach_scores.csv from the round folder (run score.py first).
"""
import argparse
import json
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

from common import RULES, STATE, club_code, fold, round_dir
from turns import captain_option

MULT = RULES["captain_multiplier"]


def solve(pool, capacity, max_new, max_club=None, risk=0.0, keep=(), avoid=(), cuts=(), shared=None):
    """Return the best roster as a DataFrame with a `slot` column, or None if infeasible.

    pool columns: id, group (G/F/C/HC), club, cost (sell value if owned, else buy price), owned,
    proj, floor, can_buy, can_full, can_captain, known (score already final this round).
    """
    p = pool.reset_index(drop=True)
    n = len(p)
    hc = (p.group == "HC").to_numpy()
    val = np.where(p.known, p.proj, (1 - risk) * p.proj + risk * p.floor).astype(float)
    # variables: x = owned, s = starter, m = sixth player, k = captain
    c = -np.concatenate([
        np.where(hc, val, RULES["bench_pct"] * val),
        (1 - RULES["bench_pct"] + 1e-6) * val,  # tie-break: better players start, so they can captain
        (1 - RULES["bench_pct"]) * val,
        (MULT - 1) * val,
    ])
    I, Z = np.eye(n), np.zeros((n, n))
    A, lo, hi = [], [], []

    def add(row, l, u):
        A.append(row); lo.append(l); hi.append(u)

    def vec(x=None, s=None, m=None, k=None):
        z = np.zeros(n)
        return np.concatenate([z if v is None else np.asarray(v, float) for v in (x, s, m, k)])

    for g, count in RULES["roster"].items():
        add(vec(x=p.group == g), count, count)
    add(vec(s=np.ones(n)), 5, 5)
    add(vec(m=np.ones(n)), 1, 1)
    add(vec(k=np.ones(n)), 1, 1)
    for g, (a, b) in RULES["starting_five"].items():
        add(vec(s=p.group == g), a, b)
    add(vec(x=p.cost), -np.inf, capacity + 1e-6)
    add(vec(x=~p.owned), -np.inf, max_new)
    if max_club:
        for club in p.club.unique():
            add(vec(x=p.club == club), -np.inf, max_club)
    if shared:  # (ids of another team, how many of them this team may have)
        add(vec(x=p.id.isin(shared[0])), -np.inf, shared[1])
    for cut in cuts:
        add(vec(x=p.id.isin(cut)), -np.inf, len(cut) - 1)
    blocks = [np.hstack([-I, I, I, Z]), np.hstack([Z, -I, Z, I])]  # s+m <= x, k <= s
    M = np.vstack([np.array(A), *blocks])
    L = np.concatenate([lo, np.full(2 * n, -np.inf)])
    U = np.concatenate([hi, np.zeros(2 * n)])

    allowed = (p.owned | p.can_buy) & ~p.id.isin(avoid)
    full = p.can_full & ~hc
    ub = np.concatenate([allowed, full, full, p.can_captain & ~hc]).astype(float)
    lb = np.zeros(4 * n)
    lb[:n] = p.id.isin(keep) & allowed
    r = milp(c, constraints=LinearConstraint(M, L, U), integrality=np.ones(4 * n),
             bounds=Bounds(lb, ub), options={"mip_rel_gap": 0})
    if r.x is None:
        return None
    x, s, m, k = np.round(r.x).astype(int).reshape(4, n)
    out = p[x == 1].copy()
    idx = out.index
    out["slot"] = np.select([hc[idx], s[idx] == 1, m[idx] == 1], ["Coach", "Starter", "6th"], "Bench")
    out["captain"] = k[idx] == 1
    return out


def team_points(team, col="proj"):
    pct = np.where(team.slot == "Bench", RULES["bench_pct"], 1.0) + (MULT - 1) * team.captain
    return float((team[col] * pct).sum())


def captain_plan(team, not_first=None):
    """Best first-turn captain plus later-turn fallback, valuing the option to switch."""
    e = team[(team.slot == "Starter") & team.can_captain & ~team.known]
    turns = sorted(e.turn.dropna().unique())
    if len(turns) < 2:
        return None
    first, later = e[(e.turn == turns[0]) & (e.name != not_first)], e[e.turn != turns[0]]
    best = max(product(first.itertuples(), later.itertuples()),
               key=lambda ab: captain_option(ab[0].proj, ab[0].sd, ab[1].proj), default=None)
    if best is None:
        return None
    a, b = best
    return dict(first=a.name, first_turn=a.turn, fallback=b.name, fallback_turn=b.turn,
                switch_if_below=round(b.proj, 1),
                expected_captain_score=round(captain_option(a.proj, a.sd, b.proj), 2))


def load_team(name, rnd=None):
    """Read a team file and fill in what a screenshot may not show.

    Each asset needs name, club and group (G/F/C/HC); `id` is looked up when missing. Missing sell
    prices use the list price, missing cash counts as 0; both are named in team["estimated"].
    """
    team = json.loads((STATE / "teams" / f"{name}.json").read_text(encoding="utf-8-sig"))
    team.setdefault("team", name)
    rnd = rnd or team.get("round")
    if rnd is None:
        raise SystemExit("Give --round, or set `round` in the team file.")
    if team.get("round") not in (None, rnd):  # trades and cash from another round must not carry over
        team["old_round"] = team["round"]
        for k in ("trades_left", "trades_used", "trades_allowed", "cash"):
            team.pop(k, None)
    team["round"] = rnd
    d = round_dir(rnd)
    p = pd.read_csv(d / "players.csv", encoding="utf-8-sig")
    co = pd.read_csv(d / "coaches.csv", encoding="utf-8-sig").query("split == 'All'").set_index("club").coach_list_price
    price, problems, team["estimated"] = p.set_index("player_id").list_price, [], []
    for a in team["assets"]:
        club = club_code(a.get("club", ""))
        if not a.get("id"):
            if a["group"] == "HC":
                a["id"] = f"HC_{club}" if club else None
            else:
                words = [w for w in fold(a["name"]).replace("-", " ").replace(".", " ").split() if len(w) > 1]
                hit = p[p.name.map(lambda x: all(w in fold(x).replace("-", " ").split() for w in words))]
                exact = hit[(hit.club == club) & (hit.group == a["group"])]
                a["id"] = exact.player_id.iloc[0] if len(exact) == 1 else None
                if a["id"]:
                    a["name"] = exact.name.iloc[0]
                else:
                    seen = [f"{r.name} ({r.club}, {r.group})" for r in hit.rename_axis(None).itertuples(index=False)]
                    problems.append(f"{a['name']} ({a.get('club')}, {a['group']}): possible matches {seen or 'none'}")
                    continue
            if not a["id"]:
                problems.append(f"{a['name']}: unknown club '{a.get('club')}'")
                continue
        a["club"] = club or a.get("club")
        if a.get("sell") is None:
            guess = co.get(a["id"][3:]) if a["id"].startswith("HC_") else price.get(a["id"])
            a["sell"] = 0.0 if guess is None or pd.isna(guess) else float(guess)
            team["estimated"].append(f"sell price of {a['name']}")
    if problems:
        raise SystemExit("These players could not be identified. Fix the name, club or position:\n  " + "\n  ".join(problems))
    if team.get("cash") is None:
        team["cash"] = 0.0
        team["estimated"].append("cash (counted as 0)")
    return team


def load_pool(rnd, team=None, adjusted=False):
    d = round_dir(rnd)
    s = pd.read_csv(d / "scores.csv", encoding="utf-8-sig")
    col = "central_adj" if adjusted else "central_n"
    pl = pd.DataFrame(dict(
        id=s.player_id, name=s.name, group=s.group, club=s.club, turn=s.turn, price=s.price,
        price_status=s.price_status, proj=s[col], floor=s.floor_n, sd=s.dispersion, n1=s.central_n1,
        score=s.score, availability=s.availability, defaults=s.defaults,
        can_buy=s.buy_eligible & s.price.gt(0), can_full=s.full_eligible, can_captain=s.captain_eligible,
        moved=s.moved_to.notna() if "moved_to" in s else False))
    c = pd.read_csv(d / "coach_scores.csv", encoding="utf-8-sig")
    co = pd.DataFrame(dict(
        id="HC_" + c.club, name="Coach " + c.club, group="HC", club=c.club, turn=c.turn, price=c.price,
        price_status=c.price_status, proj=c.expected, floor=c.expected + c.negative_part, sd=10.0,
        n1=c.expected_n1, score=np.nan, availability="Cleared", defaults=c.basis,
        can_buy=c.price.gt(0), can_full=False, can_captain=False,
        moved=c.moved_to.notna() if "moved_to" in c else False))
    p = pd.concat([pl, co], ignore_index=True)
    p["owned"], p["known"], p["cost"] = False, False, p.price
    for a in (team or {}).get("assets", []):
        hit = p.id == a["id"]
        if hit.sum() != 1:
            raise SystemExit(f"Owned asset not found in the pool: {a}. Fix the identity first.")
        p.loc[hit, ["owned", "cost"]] = [True, float(a["sell"])]
        if a.get("score") is not None:
            p.loc[hit, ["known", "proj", "floor", "sd"]] = [True, float(a["score"]), float(a["score"]), 0.0]
            was_full = a.get("slot") in ("Starter", "6th")
            p.loc[hit, "can_full"] = a["group"] != "HC" and (was_full or RULES["finished_bench_can_move_up"])
            p.loc[hit, "can_captain"] = bool(a.get("captain"))
    if (team or {}).get("moved_zero"):
        p.loc[p.moved & ~p.known, ["proj", "floor", "sd"]] = 0.0
        p.loc[p.moved, "can_buy"] = False
    # An owned player who is Out scores nothing this round, so keeping him must not look valuable.
    p.loc[p.owned & p.availability.eq("Out") & ~p.known, ["proj", "floor", "sd"]] = 0.0
    return p[p.owned | p.can_buy].fillna({"proj": 0, "floor": 0, "sd": 0, "n1": 0, "cost": 0})


def trade_limit(team, rnd):
    if team.get("trades_left") is not None:
        return max(0, min(11, int(team["trades_left"])))
    if team.get("trades_allowed") is not None:
        allowed = team["trades_allowed"]
    else:
        allowed = 11 if rnd in RULES["unlimited_trade_rounds"] else RULES["normal_trades_per_round"]
    return max(0, min(11, allowed - team.get("trades_used", 0)))


def describe(t, owned_ids):
    cols = ["slot", "group", "name", "club", "turn", "cost", "proj", "floor", "captain", "price_status"]
    order = {"Starter": 0, "6th": 1, "Bench": 2, "Coach": 3}
    t = t.assign(new=~t.id.isin(owned_ids), o=t.slot.map(order)).sort_values(["o", "proj"], ascending=[1, 0])
    return t[["new"] + cols].round(1).to_string(index=False)


def compare_adjusted(rnd, team, best, capacity, t, a, kw):
    """Show what the experimental projection would change."""
    pool = load_pool(rnd, team, adjusted=True)
    alt = solve(pool, capacity, t, a.max_club, **kw)
    std = pool[pool.id.isin(best.id)].merge(best[["id", "slot", "captain"]], on="id")
    plus, minus = sorted(set(alt.name) - set(best.name)), sorted(set(best.name) - set(alt.name))
    text = (f"Experimental projection: this roster {team_points(std):.2f}, its own best {team_points(alt):.2f}"
            + (f"  +{plus}  -{minus}" if plus else "  (same roster)"))
    print(text)
    return text


def run(a):
    team = load_team(a.team, a.round) if a.team else None
    rnd = a.round or (team or {}).get("round") or RULES.get("active_round")
    if rnd is None:
        raise SystemExit("Give --round, or set `round` in the team file.")
    if team:
        team["moved_zero"] = getattr(a, "moved_zero", False)
    pool = load_pool(rnd, team, a.adjusted)
    if team:
        capacity = sum(x["sell"] for x in team["assets"]) + team["cash"]
        limit = a.trades if a.trades is not None else trade_limit(team, rnd)
        ids = [x["id"] for x in team["assets"]]
        counts = range(0, limit + 1) if limit <= 4 else [0, 1, 2, 3, 4, limit]
    else:
        if a.budget is None:
            raise SystemExit("Give a team name or --budget.")
        capacity, limit, ids, counts = a.budget, 11, [], [11]
    kw = dict(risk=a.risk, keep=a.keep.split(",") if a.keep else (), avoid=a.avoid.split(",") if a.avoid else (),
              shared=getattr(a, "shared", None))
    results, prev, extra, points = [], None, [], []
    for t in counts:
        best = solve(pool, capacity, t, a.max_club, **kw)
        if best is None and t == 0 and kw["shared"]:  # today's team is the starting point even if it shares more
            best = solve(pool, capacity, t, a.max_club, **{**kw, "shared": None})
        if best is None:
            print(f"up to {t} trades: no legal roster"); continue
        pts, used = team_points(best), int((~best.id.isin(ids)).sum())
        gain = "" if prev is None else f"  (+{pts - prev:.2f} vs previous row)"
        print(f"up to {t:2d} trades: {pts:7.2f} expected points, uses {used}{gain}")
        prev = pts
        results.append((t, best))
        points.append((used, pts))
    if not results:
        raise SystemExit("Nothing feasible. Check budget, availability and prices.")
    t, best = results[-1]
    print(f"\nBest roster (capacity {capacity:.1f}, cost {best.cost.sum():.1f}, "
          f"cash left {capacity - best.cost.sum():.1f}, next-round player total {best.n1.sum():.1f})")
    print(describe(best, ids))
    if ids:
        out = pool[pool.id.isin(ids) & ~pool.id.isin(best.id)]
        print("OUT:", ", ".join(f"{r.name} ({r.cost:.1f})" for r in out.itertuples()) or "none")
    plan = captain_plan(best)
    print("Captain plan:", plan)
    for r in best[best.slot.isin(["Starter", "6th"]) & ~best.known].itertuples():
        risk = [f for f in str(r.defaults).split("; ") if f.startswith(("ROLE RISK", "missed", "minutes shifted", "rate"))]
        if risk:
            print(f"CHECK BEFORE 100%: {r.name}: {'; '.join(risk)}")
    was_bench = {x["id"] for x in (team or {}).get("assets", []) if x.get("score") is not None and x.get("slot") == "Bench"}
    moved = best[best.id.isin(was_bench) & (best.slot != "Bench")]
    if len(moved):
        print("ASSUMES the game lets a finished bench player move to 100%:", ", ".join(moved.name),
              "- if not, set finished_bench_can_move_up to false in game_rules.json and re-run")
    bought = pool[pool.id.isin(best.id) & ~pool.id.isin(ids)]
    sold = pool[pool.id.isin(ids) & ~pool.id.isin(best.id)] if ids else pool.iloc[:0]
    for tag, frame, text in (("HOT RUN", bought, "is on a hot run: buy only if the projection justifies it, not the streak"),
                             ("COLD DIP", sold, "is in a cold dip: check he isn't being sold at the bottom")):
        for r in frame[frame.defaults.astype(str).str.contains(tag)].itertuples():
            print(f"FORM WATCH: {r.name} {text}")
    if not a.adjusted:
        extra.append(compare_adjusted(rnd, team, best, capacity, t, a, kw))
    if a.max_club is None:
        capped = solve(pool, capacity, t, RULES["preferred_max_per_club"], **kw)
        cost = "not feasible" if capped is None else f"{team_points(best) - team_points(capped):.2f} points"
        extra.append(f"Cost of the preferred max {RULES['preferred_max_per_club']} per club: {cost}")
        print(extra[-1])
    cuts = [list(best.id)]
    for i in range(1, a.top):
        alt = solve(pool, capacity, t, a.max_club, cuts=cuts, **kw)
        if alt is None:
            break
        cuts.append(list(alt.id))
        diff_in = sorted(set(alt.name) - set(best.name)); diff_out = sorted(set(best.name) - set(alt.name))
        extra.append(f"Alternative {i + 1}: {team_points(alt):.2f}  +{diff_in}  -{diff_out}")
        print(extra[-1])
    unverified = best[~best.id.isin(ids) & (best.price_status != "Verified live")]
    if len(unverified):
        print("PROVISIONAL: live price needed for", ", ".join(unverified.name))
    tag = a.team or "scratch"
    pkg = dict(team=tag, round=rnd, capacity=capacity, adjusted=a.adjusted,
               expected_points=round(team_points(best), 2),
               captain=plan, captain_alternative=captain_plan(best, plan["first"]) if plan else None,
               roster=json.loads(best[["id", "name", "group", "club", "turn", "slot", "captain", "cost",
                                       "price_status", "availability"]].to_json(orient="records")))
    f = round_dir(rnd) / f"package_{tag}.json"
    f.write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Saved", f.name, "- now run validate.py")
    points = list({u: (u, v) for u, v in reversed(points)}.values())[::-1]
    return dict(best=best, plans=[(int((~b.id.isin(ids)).sum()), b) for _, b in results], pool=pool, ids=ids, capacity=capacity, limit=limit, points=points, plan=plan, pkg=pkg, extra=extra)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("team", nargs="?")
    ap.add_argument("--round", type=int)
    ap.add_argument("--budget", type=float)
    ap.add_argument("--trades", type=int)
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--keep"); ap.add_argument("--avoid")
    ap.add_argument("--max-club", type=int)
    ap.add_argument("--risk", type=float, default=0.0)
    ap.add_argument("--adjusted", action="store_true")
    run(ap.parse_args())
