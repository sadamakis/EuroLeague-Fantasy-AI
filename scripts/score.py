"""Score every player and coach for a round.

  py scripts/score.py [--round N]

Writes scores.csv and coach_scores.csv in the round folder, plus an evidence.csv template the first
time. Put research findings in evidence.csv (availability, expected minutes, live price, domestic
status, spread for coaches) and run this again: those values override the defaults.
"""
import argparse
import json
import re

import numpy as np
import pandas as pd

from common import RULES, STATE, fold, moved_games, round_dir
from turns import coach_buckets

PARAMS = json.loads((STATE.parent / "scripts" / "model_params.json").read_text(encoding="utf-8-sig"))
EVIDENCE = ["player_id", "name", "availability", "substatus", "exp_minutes_n", "exp_minutes_n1",
            "live_price", "price_seen_at", "spread_n", "spread_n1", "rotowire_checked",
            "domestic_status", "domestic_effect", "official_evidence", "note", "source"]


def clip(x, a, b):
    return x.clip(a, b) if hasattr(x, "clip") else min(max(x, a), b)


def norm(x, a, b):
    return 100 * clip((x - a) / (b - a), 0, 1)


def names_match(a, b):
    """True when two spellings of a name agree: every full word shared, initials allowed."""
    a, b = (str(x).replace("'", "").replace("\u2019", "") for x in (a, b))
    ta = [t for t in fold(a).replace(".", " ").replace("-", " ").split() if t not in ("jr", "ii", "iii", "iv")]
    tb = [t for t in fold(b).replace(".", " ").replace("-", " ").split() if t not in ("jr", "ii", "iii", "iv")]
    if len(ta) > len(tb):
        ta, tb = tb, ta
    left = list(tb)
    full = 0
    for t in ta:
        hit = next((u for u in left if u == t or (min(len(t), len(u)) == 1 and t[0] == u[0])), None)
        if hit is None:
            return False
        full += len(t) > 1 and hit == t
        left.remove(hit)
    return full >= 1


LONG_TERM = ("indefinit", "surgery", "month", "week", "season", "acl", "achilles", "until", "suspend", "parted", "deregister", "not included in official",
             "fracture", "torn")


def out_status(applies, comment, role_only, rnd):
    """An "Out" from an earlier round only carries over when the comment says it will last."""
    m = re.search(r"round\s*(\d+)", fold(applies))
    if rnd is None or m is None or int(m.group(1)) >= rnd or any(w in comment for w in LONG_TERM):
        return "Out"
    return "Not listed as injured" if role_only else "Unresolved"


def auto_availability(players, inj, rnd=None):
    """First-pass status from BasketNews. Research in evidence.csv has the final word."""
    status, why, unmatched = {}, {}, []
    surname = lambda n: fold(n).replace("-", " ").split()
    bn = inj[inj.source == "BasketNews"]
    for r in bn.itertuples():
        squad = players[players.club == r.club] if isinstance(r.club, str) else players
        hit = [p for p in squad.itertuples() if names_match(r.player, p.name)]
        if not hit and isinstance(r.club, str):
            # Nate/Nathan, Gabriel/Iffe: accept a surname that is unique within that club.
            hit = [p for p in squad.itertuples() if surname(r.player)[-1] in surname(p.name)]
        moved = ""
        if not hit:
            hit = [p for p in players.itertuples() if names_match(r.player, p.name)]
            moved = f"CLUB CONFLICT, BasketNews says {r.club}. "
        if len(hit) != 1:
            unmatched.append(f"{r.player} ({r.club}, {r.status})")
            continue
        text, comment = fold(r.status), fold(r.comment)
        role_only = "coach's decision" in comment.replace("\u2019", "'") and not any(
            w in comment for w in ("injur", "ill", "pain", "surgery", "knee", "ankle", "muscle", "rehab", "toe", "hamstring", "contusion"))
        if text.startswith("out"):
            s = out_status(getattr(r, "applies", ""), comment, role_only, rnd)
        elif text.startswith(("available", "probable", "active", "ready", "expected")):
            s = "Listed, available"
        elif "coach's decision" in comment.replace("’", "'") and not any(
                w in comment for w in ("injur", "ill", "pain", "surgery", "knee", "ankle", "muscle", "rehab")):
            s = "Not listed as injured"
        else:
            s = "Unresolved"
        status[hit[0].player_id], why[hit[0].player_id] = s, f"{moved}[{getattr(r, 'applies', '')}] {r.status}: {r.comment}"[:170]
    return status, why, unmatched


def blend_with_price(central, games, price, minutes, usual_minutes):
    """Projection for a player with few games: his own level plus a price-based level worth 5 games."""
    c = PARAMS["price_prior"]
    role = clip((minutes / usual_minutes).fillna(1), 0, 1.25)
    return clip((games * central + c["worth_games"] * role * (c["intercept"] + c["slope"] * price)) / (games + c["worth_games"]), 0, 50)


def form_watch(points, minutes):
    """Spot a hot run or a cold dip: last 3 (else last 2) games against the average before them.

    Returns (label, usual, recent, minutes change). Diagnostic only: it never changes a projection.
    """
    f, m = np.asarray(points, float), np.asarray(minutes, float)
    for w in (3, 2):
        if len(f) < w + 5:
            continue
        usual, recent, dm = f[:-w].mean(), f[-w:].mean(), m[-w:].mean() - m[:-w].mean()
        if usual >= 6 and (recent >= 1.8 * usual or recent >= usual + 10):
            return "HOT RUN", usual, recent, dm
        if usual >= 13 and recent <= 0.55 * usual:
            return "COLD DIP", usual, recent, dm
    return "", np.nan, np.nan, np.nan


def show_watch(p):
    w = p[p.form_watch.ne("") & p.price.gt(0) & p.availability.ne("Out")]
    for label, advice in (("HOT RUN", "HOT RUNS: don't pay for the streak. In past cases about 1 in 5 matched it next game"),
                          ("COLD DIP", "COLD DIPS: don't panic-sell. In past cases about 3 in 4 beat the dip next game, but most stayed below usual")):
        t = w[w.form_watch == label].sort_values("run_usual", ascending=False)
        print(f"\n{advice}")
        cols = ["name", "club", "price", "run_usual", "run_recent", "run_minutes_change", "central_n", "central_adj", "availability"]
        print(t[cols].round(1).to_string(index=False) if len(t) else "none this round")


def domestic_notes(p, games, inj, fx, rnd, today):
    """One line per player: his club's last and next domestic game, and any BasketNews note about him."""
    day = lambda x: pd.Timestamp(x).strftime("%d %b").lstrip("0")
    when, said = {}, {}
    for g in fx[fx["round"] == rnd].itertuples():
        when[g.home] = when[g.away] = pd.Timestamp(g.local_date)
    for r in inj[inj.source == "BasketNews"].itertuples():
        m = re.search(r"[^.]*\b(?:domestic|doemstic|doemsic)\b[^.(]*(?:\((\d+)\.(\d+)\))?", str(r.comment), re.I)
        if m:
            hit = [x for x in p[p.club == r.club].itertuples() if names_match(r.player, x.name)]
            if len(hit) == 1:
                said[hit[0].player_id] = m.group(0).strip()
    club = {}
    for c, g in games.assign(d=pd.to_datetime(games.date)).groupby("club"):
        parts = []
        last = g[g.played & (g.d <= today) & (g.d >= today - pd.Timedelta(days=14))].tail(1)
        for x in last.itertuples():
            parts.append(f"last {day(x.d)}: {x.game} {x.score} ({x.competition})")
        for x in g[~g.played & (g.d >= today) & (g.d <= when.get(c, today))].itertuples():
            n = (when[c] - x.d).days
            parts.append(f"next {day(x.d)}: {x.game}, {n} day{'s' if n != 1 else ''} before Round {rnd}")
        club[c] = "; ".join(parts) or "no domestic game in the last 14 days or before this round"
    return pd.Series([club.get(c, "") + (f". Reported: {said[i]}" if i in said else "") for i, c in zip(p.player_id, p.club)], index=p.index)


def schedule(fx, rnd):
    f = fx[fx["round"] == rnd]
    h = f.rename(columns={"home": "club", "away": "opp"}).assign(home=1.0)
    a = f.rename(columns={"away": "club", "home": "opp"}).assign(home=0.0)
    s = pd.concat([h, a])[["club", "opp", "home", "turn", "neutral"]]
    s.loc[s.neutral.astype(bool), "home"] = 0.5
    return s.drop(columns="neutral")


def check_schedule(fx, rnd):
    """Every club appears exactly once in this round and the next; returns the H/A table."""
    a, b = schedule(fx, rnd), schedule(fx, rnd + 1)
    m = a.merge(b, on="club", how="outer", suffixes=("", "_n1"))
    if len(m) != 20 or m.isna().any().any() or m.club.duplicated().any():
        raise SystemExit(f"Schedule check failed for rounds {rnd}-{rnd + 1}: {len(m)} club rows. Fix before scoring.")
    names = {1: "Home", 0: "Away", 0.5: "Neutral"}
    m["path"] = m.home.map(names) + "/" + m.home_n1.map(names)
    return m


def expected_margins(fx, upto, rounds, ridge=4.0):
    """Ratings-based home margins for the coach fallback and the experimental adjustment."""
    d = fx[fx.played & (fx["round"] < upto)]
    clubs = sorted(set(fx.home) | set(fx.away)); ix = {c: i for i, c in enumerate(clubs)}
    X = np.zeros((len(d), len(clubs) + 1)); X[:, -1] = 1
    for i, (h, a) in enumerate(zip(d.home, d.away)):
        X[i, ix[h]], X[i, ix[a]] = 1, -1
    P = ridge * np.eye(len(clubs) + 1); P[-1, -1] = 0.01
    b = np.linalg.solve(X.T @ X + P, X.T @ (d.home_score - d.away_score).to_numpy(float))
    out = {}
    for g in fx[fx["round"].isin(rounds)].itertuples():
        m = b[ix[g.home]] - b[ix[g.away]] + (0 if g.neutral else b[-1])
        out[g.round, g.home], out[g.round, g.away] = m, -m
    return out


def opponent_effects(h, rnd):
    """Average of (score - own season average so far) by opponent and position group, shrunk to zero."""
    d = h[h["round"] < rnd].sort_values(["player_id", "round"]).copy()
    k = d.groupby("player_id")
    n = k.cumcount()
    d["res"] = d.fantasy - (k.fantasy.cumsum() - d.fantasy) / n.where(n > 0)
    d["m"] = (k.minutes.cumsum() - d.minutes) / n.where(n > 0)
    d = d[(n >= 3) & (d.m >= 10)].copy()
    d["res"] -= d.groupby("round").res.transform("mean")
    g = d.groupby(["opp", "group"]).res.agg(["sum", "size"])
    return (g["sum"] / (g["size"] + PARAMS["matchup_shrink_games"])).to_dict()


LIGHTS = {  # column: (green text, red text)
    "minutes": ("minutes rising", "minutes falling"), "teammate": ("teammate out", ""),
    "defence": ("weak opponent defense", "strong opponent defense"),
    "margin": ("stronger team", "weaker team"), "venue": ("home", "away")}


def points_allowed(games, rnd):
    """Each club's average points allowed before `rnd`, minus the league average (4+ games)."""
    g = games[games.played & (games["round"] < rnd)]
    t = pd.concat([g[["home", "away_score"]].set_axis(["club", "pa"], axis=1), g[["away", "home_score"]].set_axis(["club", "pa"], axis=1)])
    a = t.groupby("club").pa.agg(["mean", "size"])
    return (a["mean"].where(a["size"] >= 4) - t.pa.mean()).dropna().to_dict()


def scorecard(minutes_change, newly_out, matchup, allowed, margin, home):
    """Five lights per player: 1 green, -1 red, 0 neutral. Used live and in the backtest.

    Each fact counts once: `minutes_change` must leave out teammate absences (they have their own light),
    home advantage is taken out of team strength, and both views of the defense share one light.
    """
    c = PARAMS["scorecard"]
    band = lambda x, lo, hi: (x >= hi).astype(int) - (x <= lo).astype(int)
    d = pd.DataFrame(dict(
        minutes=band(minutes_change.fillna(0), -c["minutes"], c["minutes"]), teammate=(newly_out.fillna(0) > 0).astype(int),
        defence=np.sign(band(matchup.fillna(0), c["matchup_low"], c["matchup_high"])
                        + band(allowed.fillna(0), -c["points_allowed"], c["points_allowed"])).astype(int),
        margin=band(margin.fillna(0) - (2 * home.fillna(0.5) - 1) * c["home_edge"], -c["margin"], c["margin"]), venue=np.sign(home.fillna(0.5) - 0.5).astype(int)))
    names = list(LIGHTS)
    d["card_green"], d["card_red"] = (d[names] == 1).sum(axis=1), (d[names] == -1).sum(axis=1)
    d["card_net"] = d.card_green - d.card_red
    return d


def card_text(row):
    good = [LIGHTS[c][0] for c in LIGHTS if row[c] == 1]
    bad = [LIGHTS[c][1] for c in LIGHTS if row[c] == -1]
    return "; ".join(filter(None, [f"{len(good)} green: " + ", ".join(good) if good else "", f"{len(bad)} red: " + ", ".join(bad) if bad else ""]))


def estimate_minutes(p, k, fx, rnd):
    """Minutes estimate for the second opinion: recent minutes plus missing or returning teammates.

    Same formula as backtest.minutes_signals; "missing" here means listed Out for this round.
    """
    c, avg = PARAMS["minutes"], p.season_minutes
    tail = lambda w, need: k.minutes.apply(lambda s: s.tail(w).mean() if len(s) >= need else np.nan).reindex(p.index)
    last_club = {}
    for g in fx[fx.played & (fx["round"] < rnd)].sort_values("round").itertuples():
        last_club[g.home] = last_club[g.away] = g.round
    reg = (avg >= 15) & (p.games >= 3) & (p.last_round_played >= rnd - 12)
    out = p.availability.eq("Out")
    before = p.last_round_played == p.club.map(last_club)
    total = lambda mask: p.season_minutes.where(reg & mask, 0).groupby([p.club, p.group]).transform("sum")
    share = avg / 25
    own = (c["one"] + c["dm5"] * (tail(5, 2) - avg).fillna(0) + c["dm3"] * (tail(3, 2) - avg).fillna(0)
           + c["dlast"] * (tail(1, 1) - avg).fillna(0) + c["exp_margin"] * p.exp_team_margin)
    mates = share * (c["s_miss"] * total(out) + c["s_new"] * total(out & before) + c["s_back"] * total(~out & ~before))
    return (avg + own + mates).clip(0, 38), total(out & before), own


def fill_from_official(hist, players, box, fx, rnd):
    """Add finished rounds that BasketStories hasn't posted yet, from the official box scores.

    Fantasy points = PIR, plus 10% of its size when the team won. Returns (history, rounds added, unmatched names).
    """
    new = sorted(set(box["round"].astype(int)) - set(hist["round"])) if box is not None else []
    on_time = fx[~moved_games(fx)] if "utc" in fx else fx
    new = [r for r in new if r < rnd and on_time[on_time["round"] == r].played.all()]
    last = hist.groupby("player_id")[["pos", "group"]].last()
    rows, missed = [], []
    for r in new:
        side = {}
        for g in fx[fx["round"] == r].itertuples():
            side[g.home], side[g.away] = (g.away, 1, g.home_score > g.away_score), (g.home, 0, g.away_score > g.home_score)
        for x in box[(box["round"] == r) & (box.minutes > 0)].itertuples():
            hit = [p for p in players[players.club == x.club].itertuples() if names_match(x.official_name.replace(",", " "), p.name)]
            if len(hit) != 1:
                missed.append(f"{x.official_name} ({x.club})")
                continue
            i, (opp, home, won) = hit[0].player_id, side[x.club]
            known = i in last.index
            rows.append(dict(season=RULES["season"], player_id=i, name=hit[0].name, pos=last.pos[i] if known else np.nan,
                             group=last.group[i] if known else hit[0].group, round=r, home=home, opp=opp, minutes=x.minutes, pir=x.pir,
                             won=int(won), fantasy=round(x.pir + 0.1 * abs(x.pir) * won, 2)))
    return (pd.concat([hist, pd.DataFrame(rows)], ignore_index=True) if rows else hist), new, missed


def score_players(rnd):
    d = round_dir(rnd)
    snap = json.loads((d / "snapshot.json").read_text(encoding="utf-8"))
    p = pd.read_csv(d / "players.csv", encoding="utf-8-sig").dropna(subset=["club"])
    fx = pd.read_csv(d / "fixtures.csv")
    if rnd == fx["round"].max():  # last round: there is no next one, so it stands in for itself
        fx = pd.concat([fx, fx[fx["round"] == rnd].assign(round=rnd + 1, played=False)], ignore_index=True)
    p = p.merge(check_schedule(fx, rnd), on="club", how="left")
    late = fx[(fx["round"] == rnd) & moved_games(fx)]
    p["moved_to"] = p.club.map({c: g.local_date for g in late.itertuples() for c in (g.home, g.away)})
    hist = pd.read_csv(STATE / "history" / f"players_{RULES['season']}.csv", encoding="utf-8-sig")
    box_f = STATE / "history" / f"official_box_{RULES['season']}.csv"
    box = pd.read_csv(box_f, encoding="utf-8-sig") if box_f.exists() else None
    hist, filled, missed = fill_from_official(hist, p, box, fx, rnd)
    if filled:
        print(f"Round(s) {filled} taken from official box scores: BasketStories has not posted them yet, so its prices and "
              f"matchup tables are from before them. Names not matched: {missed or 'none'}")
    hist = hist[(hist["round"] < rnd) & hist.fantasy.notna() & (hist.minutes > 0)].sort_values(["player_id", "round"])
    if hist["round"].max() < snap["last_complete_round"] and hist["round"].max() < rnd - 1:
        raise SystemExit(f"Game logs stop at round {hist['round'].max()}. Run: fetch_data.py history {RULES['season']}")
    prev_f = STATE / "history" / f"players_{RULES['season'] - 1}.csv"
    prev = pd.read_csv(prev_f, encoding="utf-8-sig") if prev_f.exists() else hist.iloc[:0]
    prev = prev[prev.minutes > 0].groupby("player_id").agg(f=("fantasy", "sum"), m=("minutes", "sum"), g=("round", "size"))

    ev_f = d / "evidence.csv"
    if not ev_f.exists():
        pd.DataFrame(columns=EVIDENCE).to_csv(ev_f, index=False, encoding="utf-8-sig")
    ev = pd.read_csv(ev_f, encoding="utf-8-sig", dtype={"player_id": str}).reindex(columns=EVIDENCE)
    ev = ev.dropna(subset=["player_id"])
    if ev.player_id.duplicated().any():
        raise SystemExit(f"evidence.csv has duplicate rows: {ev.player_id[ev.player_id.duplicated()].tolist()}")
    ev = ev.set_index("player_id")
    for c in ("exp_minutes_n", "exp_minutes_n1", "live_price", "spread_n", "spread_n1"):
        ev[c] = pd.to_numeric(ev[c], errors="raise").astype(float)
    unknown = [i for i in ev.index if i not in set(p.player_id) and not i.startswith("HC_")]
    if unknown:
        raise SystemExit(f"evidence.csv has ids that are not in players.csv: {unknown}")
    p = p.set_index("player_id")

    inj_f = d / "injuries.csv"
    if inj_f.exists():
        auto, why, unmatched = auto_availability(p.reset_index(), pd.read_csv(inj_f, encoding="utf-8-sig"), rnd)
    else:
        auto, why, unmatched = {}, {}, ["injuries.csv missing"]
    p["availability"] = pd.Series(auto).reindex(p.index).fillna("Not listed as injured")
    note_listed = p.availability.eq("Listed, available")
    p["availability_note"] = pd.Series(why, dtype=object).reindex(p.index)
    # --- news: only ever makes a status stricter; evidence.csv below has the final word ---
    news_f = d / "news.csv"
    found = pd.read_csv(news_f, encoding="utf-8-sig") if news_f.exists() else pd.DataFrame()
    p["news_effect"] = ""
    if len(found):
        from news import decide
        strict = {"Out": 2, "Unresolved": 1}
        status, why_news = decide(found)
        for i, st in status.items():
            fit_now = p.availability.get(i) == "Listed, available" and f"[Round {rnd}]" in str(p.availability_note.get(i))
            if i in p.index and strict[st] > strict.get(p.availability[i], 0) and not (fit_now and st == "Unresolved"):
                p.loc[i, ["availability", "availability_note", "news_effect"]] = [st, why_news[i], st]
    p["availability"] = ev.availability.reindex(p.index).fillna(p.availability)
    if not inj_f.exists():
        p.loc[~p.index.isin(ev.index[ev.availability.notna()]), "availability"] = "Unresolved"
    allowed = {"Cleared", "Unresolved", "Out", "Not listed as injured", "Listed, available"}
    if bad := set(p.availability) - allowed:
        raise SystemExit(f"Unknown availability values: {bad}. Use Cleared, Unresolved or Out.")
    ok = ~p.availability.isin(["Unresolved", "Out"])

    k = hist.groupby("player_id")
    p["games"] = k.size().reindex(p.index).fillna(0).astype(int)
    p["season_minutes"] = k.minutes.mean().reindex(p.index)
    p["recent_minutes"] = k.minutes.apply(lambda s: s.tail(5).median()).reindex(p.index)
    p["recent_median"] = k.fantasy.apply(lambda s: s.tail(5).median()).reindex(p.index)
    p["last5_avg"] = k.fantasy.apply(lambda s: s.tail(5).mean()).reindex(p.index)
    p["pos"] = k.pos.last().reindex(p.index)
    p["last_round_played"] = k["round"].max().reindex(p.index)
    p["price"] = ev.live_price.reindex(p.index).fillna(p.list_price)
    p["price_status"] = np.where(ev.live_price.reindex(p.index).notna(), "Verified live",
                                 np.where(p.list_price.gt(0), "Screening estimate", "Unverified"))
    flags = pd.Series([[] for _ in p.index], index=p.index)

    def note(mask, text):
        for i in p.index[mask.fillna(False)]:
            flags[i].append(text)

    note(note_listed, "INJURY LIST: expected to play, confirm")

    # --- base rate (7A-1 A) ---
    season_rate = (k.fantasy.sum() / k.minutes.sum()).reindex(p.index)
    prev_rate = (prev.f / prev.m).reindex(p.index).where((prev.g >= 5).reindex(p.index).eq(True))
    med_rate = p.group.map(season_rate.groupby(p.group).median())
    small = p.games < PARAMS["min_games_for_season_rate"]
    rate = season_rate.where(~small, prev_rate.fillna(season_rate).fillna(med_rate))
    note(small & prev_rate.notna(), "rate: last season"); note(small & prev_rate.isna(), "rate: thin or position median")
    p["base_rate"] = rate

    # --- minutes ---
    last_c = snap["last_complete_round"]
    team_rounds = {c: sorted(fx[fx.played & (fx["round"] < rnd) & ((fx.home == c) | (fx.away == c))]["round"])[-5:]
                   for c in p.club.unique()}
    base_min = p.season_minutes.fillna(0)
    p["exp_minutes"] = clip(ev.exp_minutes_n.reindex(p.index).fillna(base_min), 0, 40)
    p["exp_minutes_n1"] = clip(ev.exp_minutes_n1.reindex(p.index).fillna(p.exp_minutes), 0, 40)
    note(ev.exp_minutes_n.reindex(p.index).isna(), "minutes: season average")
    note((p.recent_minutes - p.season_minutes).abs() >= 5, "minutes shifted: check role")

    p["central_n"] = clip(p.exp_minutes * p.base_rate, 0, 50)
    p["central_n1"] = clip(p.exp_minutes_n1 * p.base_rate, 0, 50)
    # Under 5 games one big night can make anyone look like a star, so blend with what the price implies.
    thin = p.games < PARAMS["min_games_for_adjustment"]
    for c, m in (("central_n", p.exp_minutes), ("central_n1", p.exp_minutes_n1)):
        p[c] = blend_with_price(p[c], p.games, p.price, m, p.season_minutes).where(thin & (m > 0) & (p.price > 0), p[c])
    note(thin & p.price.gt(0), "projection: few games, blended with price")

    # --- spread of outcomes ---
    q = hist[hist.minutes >= 10].assign(r=lambda x: x.fantasy / x.minutes)
    sd = q.groupby("player_id").r.apply(lambda s: s.tail(10).std() if len(s.tail(10)) >= 3 else np.nan).reindex(p.index)
    note(sd.isna(), "spread: position median")
    sd = sd.fillna(p.group.map(sd.groupby(p.group).median()))
    p["dispersion"] = p.exp_minutes * sd
    p["floor_n"] = clip(p.central_n - 0.80 * p.dispersion, 0, 50)
    p["ceiling_n"] = clip(p.central_n + 1.20 * p.dispersion, 0, 50)

    # --- role security ---
    m5 = q.groupby("player_id").minutes.apply(lambda s: s.tail(5))
    cv = m5.groupby(level=0).agg(lambda s: s.std() / s.mean() if len(s) >= 2 else np.nan).reindex(p.index)
    note(cv.isna(), "stability: default 50")
    p["minutes_stability"] = (100 * (1 - clip(cv, 0, 0.5) / 0.5)).fillna(50)
    started = {}
    if box is None:
        note(pd.Series(True, index=p.index), "starts: unknown")
    played = {i: g.set_index("round").minutes for i, g in hist.groupby("player_id")}
    status = {}
    for i, r in p.iterrows():
        rs = team_rounds[r.club]
        mins = played.get(i, pd.Series(dtype=float)).reindex(rs)
        ge10, any_ = int((mins >= 10).sum()), int((mins > 0).sum())
        st = 0
        if box is not None:
            b = box[(box.club == r.club) & box["round"].isin(rs) & (box.started == 1)]
            st = int(sum(names_match(r["name"], x) for x in b.official_name))
        started[i] = st
        status[i] = 100 if st >= 4 else 75 if ge10 >= 4 else 50 if ge10 >= 2 else 25 if any_ else 0
    p["starts_last5"], p["rotation_status"] = pd.Series(started), pd.Series(status)
    p["role_security"] = 0.6 * p.minutes_stability + 0.4 * p.rotation_status
    note(p.rotation_status <= 25, "ROLE RISK: rarely playing")
    note(p.minutes_stability < 50, "ROLE RISK: unstable minutes")
    note(p.games.between(1, 4), "ROLE RISK: small sample")
    note(p.last_round_played < last_c - 1, "missed recent games: check why")

    # --- value ---
    vr = (p.central_n / p.price).where(p.price > 0)
    med = vr[ok].groupby(p.group[ok]).median()
    ratio = vr / p.group.map(med).where(lambda x: x > 0)
    p["value_score"] = norm(ratio, 0.6, 1.4).fillna(50)
    note(ratio.isna(), "value: default 50")

    parts = {"central": norm(p.central_n, 0, 35), "floor": norm(p.floor_n, 0, 25), "ceiling": norm(p.ceiling_n, 0, 45),
             "next": norm(p.central_n1, 0, 35), "role": p.role_security, "value": p.value_score}
    weights = dict(central=.50, floor=.10, ceiling=.10, next=.15, role=.10, value=.05)
    for name, x in parts.items():
        note(x.isna(), f"{name}: default 50")
        parts[name] = x.fillna(50)
    p["score"] = sum(weights[n] * parts[n] for n in weights)
    for c in ("central_n", "central_n1", "floor_n", "ceiling_n", "dispersion"):
        p[c] = p[c].fillna(0)

    # --- hot and cold runs (diagnostic only) ---
    def run(s):
        s = list(s)
        for w in (3, 2):
            if len(s) >= w + 5:
                base = np.mean(s[:-w])
                if base >= 6:
                    x = np.array(s[-w:]) / base
                    for lim, lab in ((1.6, "extreme hot"), (1.5, "strong hot"), (1.4, "moderate hot")):
                        if (x >= lim).all():
                            return f"{lab} ({w})"
                    for lim, lab in ((.4, "extreme cold"), (.5, "strong cold"), (.6, "moderate cold")):
                        if (x <= lim).all():
                            return f"{lab} ({w})"
        return ""
    p["streak"] = k.fantasy.apply(run).reindex(p.index).fillna("")
    fw = {i: form_watch(g.fantasy, g.minutes) for i, g in hist.groupby("player_id")}
    for j, c in enumerate(("form_watch", "run_usual", "run_recent", "run_minutes_change")):
        p[c] = pd.Series({i: v[j] for i, v in fw.items()}).reindex(p.index)
    p["form_watch"] = p.form_watch.fillna("")
    note(p.form_watch.eq("HOT RUN"), "HOT RUN: check minutes before buying")
    note(p.form_watch.eq("COLD DIP"), "COLD DIP: check minutes before selling")

    # --- matchup evidence ---
    mu_f = d / "matchup.csv"
    if mu_f.exists():
        mu = pd.read_csv(mu_f)
        mu = mu[mu["view"] == "season_avg"]
        for basis in ("fantasy", "actual"):
            t = mu[mu.basis == basis]
            vals = t.set_index(["club", "pos"]).deviation
            lo, hi = t.deviation.quantile([0.10, 0.90])
            main = p.pos.fillna("").str.split("/").str[0]
            p[f"opp_dev_{basis}"] = [vals.get((o, x), np.nan) for o, x in zip(p.opp, main)]
            p[f"opp_dev_{basis}_n1"] = [vals.get((o, x), np.nan) for o, x in zip(p.opp_n1, main)]
            note((p[f"opp_dev_{basis}"] <= lo) | (p[f"opp_dev_{basis}"] >= hi), f"extreme matchup ({basis})")
        if not snap.get("matchup_current"):
            note(pd.Series(True, index=p.index), "matchup data behind")

    # --- experimental projection, always beside the standard one ---
    eff, mar, c = opponent_effects(hist, rnd), expected_margins(fx, rnd, [rnd, rnd + 1]), PARAMS["adjustment"]
    raw_mu = pd.Series([eff.get((o, g), 0.0) for o, g in zip(p.opp, p.group)], index=p.index)
    margin = pd.Series([mar[rnd, x] for x in p.club], index=p.index)
    p["exp_team_margin"] = margin
    cap = PARAMS["matchup_cap_points"]
    # Gaps are measured from the season average the model was fitted on, then scaled to expected minutes.
    season_avg = k.fantasy.mean().reindex(p.index)
    role = clip((p.exp_minutes / p.season_minutes).fillna(1), 0, 1.25)
    p["adj_matchup"] = role * clip(c["matchup"] * raw_mu + c["team_margin"] * margin, -cap, cap)
    # Minutes entered from research are already in central_n, so form and price are compared with that
    # updated level. Comparing with the season average would count the same change twice.
    researched = ev.exp_minutes_n.reindex(p.index).notna()
    level, by_role = season_avg.where(~researched, p.central_n), role.where(~researched, 1.0)
    p["adj_form"] = (by_role * c["last5_form"] * (p.last5_avg - level)).where(~thin, 0).fillna(0)
    p["adj_price"] = (by_role * (c["price_intercept"] + c["price_gap"] * (p.price - level))).where(~thin, 0).fillna(0)
    # A researched minutes figure in evidence.csv already covers this, so the estimate is skipped there.
    p["est_minutes"], newly_out, own_trend = estimate_minutes(p, k, fx, rnd)
    p["adj_minutes"] = (PARAMS["minutes"]["weight"] * p.base_rate * (p.est_minutes - p.season_minutes)).where(
        ~thin & ev.exp_minutes_n.reindex(p.index).isna(), 0).fillna(0)
    full = p.central_n + p.adj_matchup + p.adj_form + p.adj_price + p.adj_minutes
    p["central_adj"] = clip(full.where(~thin, p.central_n + p.adj_matchup), 0, 50)
    p.loc[p.exp_minutes == 0, "central_adj"] = 0

    # --- scorecard: is this a good week for him? A guide only, it never changes a number ---
    # Researched minutes already include any missing teammate, so his own light is switched off then.
    trend = (p.exp_minutes - p.season_minutes).where(researched, own_trend)
    card = scorecard(trend.where(~thin), newly_out.where(~researched, 0), raw_mu, p.opp.map(points_allowed(fx, rnd)), margin, p.home)
    p["card_text"] = card.apply(card_text, axis=1)
    for col in ("card_green", "card_red", "card_net"):
        p[col] = card[col]

    p["score_status"] = np.where(~ok, "Contingency only: availability ineligible",
                                 np.where(p.price_status == "Verified live", "Final", "Provisional: live price needed"))
    # Players who missed two rounds in a row seldom play the third, so don't buy one without news that he is back.
    club_last_two = {c: sorted(fx[fx.played & (fx["round"] < rnd) & ((fx.home == c) | (fx.away == c))]["round"])[-2:] for c in p.club.unique()}
    p["missed_two"] = (p.last_round_played < p.club.map(lambda c: min(club_last_two[c], default=0))) & p.availability.eq("Not listed as injured")
    p["buy_eligible"] = ok & ~p.missed_two
    p["full_eligible"] = ok
    p["captain_eligible"] = ok & p.moved_to.isna()  # unclear how the game scores a moved match, so don't double it
    dom_f = d / "domestic.csv"
    p["domestic_note"] = domestic_notes(p.reset_index(), pd.read_csv(dom_f, encoding="utf-8-sig"), pd.read_csv(inj_f, encoding="utf-8-sig"), fx, rnd,
                                        pd.Timestamp(snap["taken_at"][:10])).to_numpy() if dom_f.exists() and inj_f.exists() else ""
    p["domestic_status"] = ev.domestic_status.reindex(p.index)
    p["defaults"] = flags.map("; ".join)
    p = p.reset_index().sort_values("score", ascending=False)
    p.round(3).to_csv(d / "scores.csv", index=False, encoding="utf-8-sig")
    return p, ev, mar, unmatched, snap


def score_coaches(rnd, ev, mar, p):
    d = round_dir(rnd)
    co = pd.read_csv(d / "coaches.csv", encoding="utf-8-sig")
    al = co[co.split == "All"].set_index("club")
    sch = p.drop_duplicates("club").set_index("club")
    recs = []
    for club, r in al.iterrows():
        e = ev.loc["HC_" + club] if "HC_" + club in ev.index else pd.Series(dtype=object)
        mk = pd.notna(e.get("spread_n")); m = float(e["spread_n"]) if mk else mar[rnd, club]
        mk1 = pd.notna(e.get("spread_n1")); m1 = float(e["spread_n1"]) if mk1 else mar[rnd + 1, club]
        b, b1 = coach_buckets(m, PARAMS["margin_sd"]), coach_buckets(m1, PARAMS["margin_sd"])
        live = pd.notna(e.get("live_price"))
        recs.append(dict(
            club=club, opp=sch.opp[club], home=sch.home[club], turn=sch.turn[club], moved_to=sch.moved_to[club],
            opp_n1=sch.opp_n1[club], home_n1=sch.home_n1[club],
            price=float(e["live_price"]) if live else r.coach_list_price,
            price_status="Verified live" if live else "Screening estimate",
            basis="market spread" if mk else "ratings estimate, low confidence", margin=m,
            **{"p_" + n: v for n, v in b["probabilities"].items()},
            expected=b["expected"], p_win=b["p_win"], p_negative=b["p_negative"], p_minus20=b["p_minus20"],
            positive_part=b["positive_part"], negative_part=b["negative_part"], shortfall=b["shortfall"],
            expected_n1=b1["expected"], basis_n1="market spread" if mk1 else "ratings estimate, low confidence",
            season_coach_avg=r.coach_avg, opp_gives_coaches=al.opp_coach_avg.get(sch.opp[club])))
    c = pd.DataFrame(recs).sort_values("expected", ascending=False)
    c.round(4).to_csv(d / "coach_scores.csv", index=False, encoding="utf-8-sig")
    return c


def main(rnd):
    if rnd is None:
        rnd = max(int(x.name.split("_R")[1]) for x in (STATE / "rounds").glob(f"{RULES['season']}_R*"))
    p, ev, mar, unmatched, snap = score_players(rnd)
    c = score_coaches(rnd, ev, mar, p)
    print(f"Round {rnd}: {len(p)} players, {len(c)} coaches. Snapshot {snap['taken_at']}")
    print("Schedule check passed: " + ", ".join(f"{k} {v}" for k, v in p.drop_duplicates("club").path.value_counts().items()))
    print("Availability:", p.availability.value_counts().to_dict())
    if unmatched:
        print("Injury-list names not matched to a Fantasy player:", "; ".join(unmatched))
    cols = ["name", "club", "price", "score", "central_n", "central_adj", "floor_n", "ceiling_n", "role_security", "opp", "home", "turn", "streak"]
    for g in ("C", "F", "G"):
        print(f"\nTop {g}"); print(p[(p.group == g) & p.buy_eligible][cols].head(8).round(1).to_string(index=False))
    show_watch(p)
    print("\nTop coaches"); print(c[["club", "price", "opp", "home", "turn", "margin", "expected", "p_negative", "p_minus20", "expected_n1", "basis"]].head(6).round(2).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int)
    main(ap.parse_args().round)
