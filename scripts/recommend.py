"""The whole recommendation in one command, trades first.

  py scripts/recommend.py velotrome --round 20
  py scripts/recommend.py velotrome --round 20 --keep "Name, Name" --avoid "Name, Coach OLY"
  py scripts/recommend.py velotrome --round 20 --moved-zero    if moved games don't count for this round
  py scripts/recommend.py velotrome_subs --round 20 --other velotrome    second team: keep it different from the first

Scores the round, searches every legal package, checks hot and cold runs, validates, and prints the
answer in the order the user wants it. Also saved as answer_<team>.md in the round folder.
"""
import argparse
import contextlib
import io
import json
import sys

import pandas as pd

import optimize as opt
import score
from common import RULES, fold, moved_games, round_dir
from score import PARAMS
from validate import validate, verdict

BIG = 2.0  # points a round: display only, it never changes which trades are picked
LABELS = ("Main upgrade", "Pays for another trade", "Minor, optional")
ORDER = {"Starter": 0, "6th": 1, "Bench": 2, "Coach": 3}


def round_notes(rnd, fx, limit=None, zero=False):
    """What is special about this round, found from the schedule and the rules. General: no team is named in the code."""
    L, late = [], moved_games(fx)
    if rnd in RULES["unlimited_trade_rounds"]:
        L.append("**Unlimited trades.** Check that the trade screen shows more than 4. Build a team that also suits the next rounds, because the limit returns."
                 + ("" if limit is None or limit > 4 else f" **This run used only {limit} trades: correct trades_left and run it again.**"))
    for g in fx[(fx["round"] == rnd) & late].itertuples():
        L.append(f"**Moved game:** {g.home} - {g.away} is on {g.local_date}, not with the rest of Round {rnd}. Players and coaches of both clubs "
                 + ("count as 0 points here and aren't bought." if zero else
                    "are counted as usual, but none is made captain. Check in the game whether they score in this round. If they don't, run again with `--moved-zero`."))
    now, before = fx[(fx["round"] == rnd) & ~late], fx[(fx["round"] == rnd - 1) & ~late]
    if len(now) and len(before):
        gap = pd.to_datetime(now.utc, utc=True).min() - pd.to_datetime(before.utc, utc=True).max()
        if gap < pd.Timedelta(hours=36):
            L.append("**Short break since the last round.** Prices and stats on the websites may not be updated yet, so check every price in the game.")
    if rnd == fx["round"].max():
        L.append("**Last round of the regular season.** There is no next round, so price growth no longer matters. The playoffs may use other rules.")
    if any(rnd == r + 1 for r in RULES["retest_after_rounds"]):
        L.append("**Optional: a retest is due.** Nothing changes if you skip it. To do it, double-click `Retest.bat` on your computer. Steps: CHECKLIST.txt.")
    return L


def find_ids(names, pool):
    """Turn 'Jones Carlik, Coach OLY' into ids. Stops if a name fits nobody or several people."""
    ids = []
    for name in filter(None, (x.strip() for x in (names or "").split(","))):
        words = fold(name).replace("-", " ").split()
        hit = pool[pool.name.map(lambda n: all(w in fold(n).replace("-", " ").split() for w in words))]
        if len(hit) != 1:
            raise SystemExit(f"'{name}' fits {', '.join(hit.name) or 'nobody'}. Use the full name, or 'Coach' and the club code.")
        ids.append(hit.id.iloc[0])
    return ",".join(ids) or None


def streak(r):
    """Short streak text for a player row from scores.csv, or ''."""
    if not isinstance(r.get("form_watch"), str) or not r["form_watch"]:
        return ""
    return f"{r['form_watch']}: usual {r['run_usual']:.1f}, recent {r['run_recent']:.1f}"


def card(r):
    return f"{int(r['card_green'])} green, {int(r['card_red'])} red" if r and pd.notna(r.get("card_green")) else "-"


def lights(r):
    """Every light by name, e.g. '2 green: home, stronger team; 1 red: minutes falling'."""
    if not r or pd.isna(r.get("card_green")):
        return "-"
    return r["card_text"] if isinstance(r["card_text"], str) and r["card_text"] else "all lights neutral"


def week(r):
    c = PARAMS["scorecard"]
    return "good week" if r["card_net"] >= c["good_week"] else "bad week" if r["card_net"] <= c["bad_week"] else "average week"


def unconfirmed(checks, team):
    """The open checks in a few short lines instead of long name lists."""
    names = lambda m: m.split("[", 1)[1].rstrip("]").replace("'", "") if "[" in m else m
    lines = []
    if team.get("old_round"):
        lines.append(f"**The saved team is from Round {team['old_round']}.** Its cash and trades were ignored. Read the new screenshot, "
                     f"save the team with \"round\": {team['round']}, and run this again.")
    for level, m in checks:
        if level == "FAIL":
            lines.append(f"PROBLEM: {m}")
        elif level != "PROVISIONAL":
            continue
        elif m.startswith("Availability only"):
            lines.append(f"Injury news still to confirm: {names(m)}")
        elif m.startswith("Domestic"):
            lines.append(f"Domestic minutes not confirmed for {names(m).count(',') + 1} players (club games are listed below)")
        elif m.startswith("Live incoming"):
            lines.append(f"Live prices needed: {names(m)}")
        elif m.startswith("Not visible"):
            sells = sum(x.startswith("sell") for x in team["estimated"])
            cash = any(x.startswith("cash") for x in team["estimated"])
            lines.append("Not visible in the screenshot, so estimated: "
                         + " and ".join(filter(None, [f"{sells} sell prices" if sells else "", "cash (counted as 0)" if cash else ""])))
        else:
            lines.append(m)
    return lines


MEANING = {"Out": "confirmed out", "Unresolved": "in doubt", "Good news": "good news", "Mention": "in the news", "Before his last game": "older news; he has played since"}


def meaning(r):
    from news import LEFT
    return "reported to have left the club" if r.effect == "Unresolved" and LEFT.search(fold(r.says)) else MEANING[r.effect]


def news_lines(res, s, news, rnd):
    """News about players in the decision and their teammates, plus anyone removed because of news."""
    if news is None or news.empty:
        return []
    best, pool, ids = res["best"], res["pool"], res["ids"]
    n = news.assign(when=pd.to_datetime(news.published)).sort_values("when", ascending=False)
    say = lambda r: f"{meaning(r)}: [{str(r.title)[:110]}]({r.link}) ({r.source}, {r.when:%d %b})"
    role = {**{i: "sell" for i in ids if i not in set(best.id)}, **{r.id: "keep" if r.id in ids else "buy" for r in best.itertuples()}}
    L = []
    for i, what in sorted(role.items(), key=lambda t: ("buy", "sell", "keep").index(t[1])):
        r = s.get(i)
        if not r or pool.known[pool.id == i].any():
            continue
        last = str(r["name"]).rsplit(" ", 1)[0].lower()
        own = n[(n.player_id == i) & (n.effect.isin(["Out", "Unresolved", "Good news"]) | n.title.str.lower().str.contains(last, regex=False))].drop_duplicates("effect").head(2)
        mates = n[(n.club == r["club"]) & (n.player_id != i) & n.effect.isin(["Out", "Unresolved"])].drop_duplicates("player_id")
        mates = mates[mates.player_id.map(lambda j: (s.get(j, {}).get("season_minutes") or 0) >= 12).astype(bool)]
        # The injury list may already confirm what an article only suggests.
        mates = mates.assign(effect=["Out" if s[j]["availability"] == "Out" and meaning(m) == "in doubt" else m.effect for j, m in zip(mates.player_id, mates.itertuples())])
        mates = mates.assign(same=mates.group == r["group"]).sort_values(["same", "when"], ascending=False).head(3)
        text = [say(x) for x in own.itertuples()]
        if len(mates):
            text.append("teammates: " + "; ".join(f"{x.name} ({x.group}) {meaning(x)}, {x.source} {x.when:%d %b}" for x in mates.itertuples()))
            rivals = [x for x in mates.itertuples() if x.same]
            if rivals and any(meaning(x) == "in doubt" for x in rivals):
                text.append({"buy": "**careful: his minutes may drop when a teammate at his position returns**",
                             "sell": "he may get more minutes while they are out", "keep": "he may get more minutes while they are out"}[what])
            elif rivals:
                text.append({"buy": "supports buying: more minutes available at his position", "sell": "check before selling: more minutes available at his position",
                             "keep": "supports keeping: more minutes available at his position"}[what])
        if text:
            L.append(f"- **{r['name']}** ({what}): " + " | ".join(text))
    cut = [r for r in s.values() if isinstance(r.get("news_effect"), str) and r["news_effect"] and r["central_n"] >= 8]
    if cut:
        L += ["", "Taken out of the search because of news: " + "; ".join(
            f"{r['name']} ({r['availability_note'].split(': ', 1)[-1][:80]})" for r in sorted(cut, key=lambda r: -r["central_n"])[:8])]
    return L


def pair_trades(out, new):
    """Pair each sale with a purchase at the same position, most important first."""
    rows = []
    for g in RULES["roster"]:
        o = out[out.group == g].sort_values("proj").to_dict("records")
        i = new[new.group == g].sort_values("proj", ascending=False).to_dict("records")
        rows += list(zip(o, i))
    return sorted(rows, key=lambda t: t[1]["proj"] - t[0]["proj"], reverse=True)


def label(a, b, best, pool, cash_left):
    """What one trade is for: undo it, re-set the lineup, and see what is lost."""
    ids = (set(best.id) - {b["id"]}) | {a["id"]}
    back = opt.solve(pool[pool.id.isin(ids)].assign(owned=True, cost=0.0), 1, 0)
    if back is None:  # the owned player can't be fielded, for example because he is Out
        return LABELS[0], b["proj"]
    worth = opt.team_points(best) - opt.team_points(back)
    if worth >= BIG:
        return LABELS[0], worth
    return LABELS[1 if a["cost"] - b["cost"] > cash_left + 1e-6 else 2], worth


def simpler_plan(res):
    """The fewest trades that come within BIG points of the full plan, if that is fewer."""
    pts = [(n, opt.team_points(b), b) for n, b in res["plans"]]
    n, top, _ = pts[-1]
    for k, p, b in pts:
        if k < n and top - p < BIG:
            own = res["pool"][res["pool"].id.isin(res["ids"])]
            swaps = pair_trades(own[~own.id.isin(b.id)], b[~b.id.isin(res["ids"])])
            return k, p - pts[0][1], top - p, swaps
    return None


def same_captain(mine, theirs, other):
    """If both teams start with the same captain, the cheapest way to change one of them."""
    if not mine.get("captain") or not theirs.get("captain") or mine["captain"]["first"] != theirs["captain"]["first"]:
        return []
    ways = []
    for where, k in (("this team", mine), (other, theirs)):
        alt = k.get("captain_alternative")
        if alt:
            ways.append((k["captain"]["expected_captain_score"] - alt["expected_captain_score"], where, alt))
    text = f"Both teams would start with **{mine['captain']['first']}** as captain."
    if ways:
        cost, where, alt = min(ways, key=lambda w: w[0])
        text += f" Cheapest way to make them different: in {where}, start with {alt['first']}, then {alt['fallback']} (about {cost:.1f} points less)."
    return [text]


def fewest_shared(res, ids):
    """The fewest players shared with the other team that costs at most BIG points, or None if nothing improves."""
    best = res["best"]
    for k in range(int(best.id.isin(ids).sum())):
        alt = opt.solve(res["pool"], res["capacity"], res["limit"], shared=(list(ids), k))
        if alt is not None and opt.team_points(best) - opt.team_points(alt) <= BIG:
            return k
    return None


def shared_lines(res, other, ids, theirs=None, free=None):
    """What both teams would have. `free` is the best plan without looking at the other team."""
    best = res["best"]
    both = best[best.id.isin(ids)]
    L = [f"{len(both)} of 10 players are also in {other}: {', '.join(both.name) or 'none'}."]
    if free is not None and free.id.isin(ids).sum() > len(both):
        L.append(f"The trades above already keep the teams different. The best plan without that would score {opt.team_points(free) - opt.team_points(best):.1f} more, but share {int(free.id.isin(ids).sum())} players.")
    if len(both):
        alt = opt.solve(res["pool"], res["capacity"], res["limit"], shared=(list(ids), len(both) - 1))
        L.append(f"Sharing {len(both) - 1} would cost another {opt.team_points(best) - opt.team_points(alt):.1f} points." if alt is not None
                 else "Sharing fewer isn't possible with the trades and money available.")
    return L + same_captain(res.get("pkg", {}), theirs or {}, other)


def answer(rnd, team, res, scores, checks, adj, news=None, price_note=None, other=None, special=(), second_picks=False):
    """`adj` maps id -> experimental projection, used only as a second opinion."""
    best, pool, ids = res["best"], res["pool"], res["ids"]
    s = scores.set_index("player_id").to_dict("index")
    tag = lambda i: streak(s.get(i, {}))
    out, new = pool[pool.id.isin(ids) & ~pool.id.isin(best.id)], best[~best.id.isin(ids)]
    status = verdict(checks)
    L = [f"# Round {rnd}: {team.get('team', 'your team')}", ""]

    cross = "Main projection (cross-check)" if second_picks else "Second opinion"
    pairs = pair_trades(out, new)
    left = res["capacity"] - best.cost.sum()
    kind = {b["id"]: label(a, b, best, pool, left) for a, b in pairs}
    pairs.sort(key=lambda t: (LABELS.index(kind[t[1]["id"]][0]), -kind[t[1]["id"]][1]))
    if pairs:
        gain = res["points"][-1][1] - res["points"][0][1]
        L += [f"## Trades to make ({len(pairs)}): +{gain:.1f} expected points", "",
              f"| # | Purpose | OUT (sell) | IN (buy) | Projection | {cross} | Scorecard | Streak and minutes check |", "|---|---|---|---|---|---|---|---|"]
        for n, (a, b) in enumerate(pairs, 1):
            notes = [f"IN {tag(b['id'])}. Picked on projection, not on form" if tag(b["id"]) else "",
                     f"OUT {tag(a['id'])}" if tag(a["id"]) else ""]
            second = "same model" if a["group"] == "HC" else (
                f"{adj[a['id']]:.1f} -> {adj[b['id']]:.1f} " + ("agrees" if adj[b["id"]] > adj[a["id"]] else "**disagrees**"))
            cards = "-" if a["group"] == "HC" else f"{card(s.get(a['id']))} -> **{card(s.get(b['id']))}**"
            for side, z in (("OUT", a), ("IN", b)):
                r = s.get(z["id"], {})
                if r.get("adj_minutes") and abs(r["est_minutes"] - r["season_minutes"]) >= 2:
                    notes.append(f"{side} minutes: average {r['season_minutes']:.0f}, estimate {r['est_minutes']:.0f}")
            what, worth = kind[b["id"]]
            L.append(f"| {n} | **{what}** ({worth:+.1f}) | {a['name']} ({a['cost']:.1f}) | **{b['name']}** ({b['cost']:.1f}) | "
                     f"{a['proj']:.1f} -> {b['proj']:.1f} | {second} | {cards} | {'; '.join(x for x in notes if x) or 'No streak'} |")
        steps = [f"{t} trade{'s' if t != 1 else ''} {p - res['points'][0][1]:+.1f}" for t, p in res["points"][1:]]
        L += ["", "Purpose shows the points your team would lose if that trade were undone. *Pays for another trade*: without it, the others are not affordable.",
              "", "Gain by number of trades: " + ", ".join(steps) + "."]
        easy = simpler_plan(res)
        if easy:
            k, g, lost, swaps = easy
            L += ["", f"**Simpler plan: {k} trade{'s' if k != 1 else ''}, +{g:.1f} points** (only {lost:.1f} less): "
                  + "; ".join(f"{a['name']} -> {b['name']}" for a, b in swaps) + "."]
        L += ["", "**Scorecards explained**"]
        for n, (a, b) in enumerate(pairs, 1):
            for side, z in (("IN", b), ("OUT", a)):
                if z["id"] in s:
                    L.append(f"- {n}. {side} **{z['name']}** ({week(s[z['id']])}): {lights(s[z['id']])}")
    else:
        L += ["## Trades to make: none", "", "No legal trade improves the expected score." if res["limit"] else
              "No trades are available now, so this is about the lineup and captain only."]
    if special:
        L += ["", "## Checks for this round", "", *[f"- {x}" for x in special]]
    if other:
        L += ["", f"## Players shared with {other[0]}", "", *shared_lines(res, *other)]
    found = news_lines(res, s, news, rnd)
    if found:
        L += ["", "## News that affects these decisions", "", *found]
    gone = [r for r in s.values() if r.get("missed_two") is True and r["central_n"] >= 7]
    if gone:
        L += ["", "Not suggested, because they missed their club's last two rounds: "
              + ", ".join(r["name"] for r in sorted(gone, key=lambda r: -r["central_n"])) + "."]
    if pairs:
        L += ["", "*The second opinion, scorecard and news partly use the same facts. If all three mention an injured teammate, that is one reason, not three.*"]
    L += ["", f"**Status: {status}**"]
    L += [f"- {m}" for m in unconfirmed(checks, team)]
    if price_note:
        L.append(f"- {price_note}")
    if not team["estimated"]:
        L.append(f"- Cash left: {res['capacity'] - best.cost.sum():.1f}" + (" (once the live prices are confirmed)" if status != "CERTIFIED" else ""))

    cap, plan = best[best.captain].iloc[0], res["plan"]
    L += ["", "## Captain", ""]
    if plan:
        L.append(f"**{plan['first']}** in {plan['first_turn']}. If he scores below about {plan['switch_if_below']}, "
                 f"switch to **{plan['fallback']}** in {plan['fallback_turn']}.")
    else:
        L.append(f"**{cap['name']}**" + (f", already on {cap['proj']:.1f}" if cap["known"] else ""))

    ids_cap = [i for n in ([plan["first"], plan["fallback"]] if plan else [cap["name"]]) for i in best.id[best.name == n]]
    L += [f"- {s[i]['name']}, {week(s[i])}: {lights(s[i])}" for i in ids_cap if i in s and not best.known[best.id == i].iloc[0]]

    L += ["", "## Lineup", "", "| Slot | Player | Club | Turn | Points | Scorecard | Note |", "|---|---|---|---|---|---|---|"]
    now = {a["id"]: a.get("slot") for a in team["assets"]}
    b = best.assign(o=best.slot.map(ORDER)).sort_values(["o", "proj"], ascending=[True, False])
    for r in b.to_dict("records"):
        role = {plan["first"]: "CAPTAIN first", plan["fallback"]: "backup captain"} if plan else {cap["name"]: "CAPTAIN"}
        note = [role.get(r["name"], ""), "NEW" if r["id"] not in ids else "",
                f"move from {now[r['id']]}" if now.get(r["id"]) and now[r["id"]] != r["slot"] else "",
                "final score" if r["known"] else ""]
        L.append(f"| {r['slot']} | {r['name']} | {r['club']} | {r['turn']} | {r['proj']:.1f} | {'-' if r['known'] else lights(s.get(r['id']))} | {', '.join(x for x in note if x)} |")

    kept = [r for r in b.to_dict("records") if r["id"] in ids and not r["known"] and tag(r["id"])]
    if kept:
        L += ["", "## Streaks among players you keep", ""]
        for r in kept:
            hot = tag(r["id"]).startswith("HOT")
            L.append(f"- {r['name']}: {tag(r['id'])}, projection {r['proj']:.1f}. "
                     + ("Expect most of the streak to fade." if hot else "Kept on his projection: don't sell on the dip alone."))
    risky = [f"{r['name']} ({f})" for r in b.to_dict("records") if r["slot"] in ("Starter", "6th") and not r["known"]
             for f in str(r["defaults"]).split("; ") if f.startswith(("ROLE RISK", "missed", "minutes shifted", "INJURY LIST"))]
    if risky:
        L += ["", "## Check before the lock", "", *[f"- {x}" for x in risky]]
    seen, dom = set(), []
    for r in [*new.to_dict("records"), *b.to_dict("records")]:
        t = s.get(r["id"], {}).get("domestic_note")
        if isinstance(t, str) and t and r["slot"] != "Coach" and not r["known"] and r["id"] not in seen and (r["slot"] != "Bench" or r["id"] not in ids):
            seen.add(r["id"]); dom.append(f"- {r['name']}: {t}")
    if dom:
        L += ["", "## Domestic games", "", *dom]
    if res["extra"]:
        L += ["", "## Second opinion", "", *[f"- {x}" for x in res["extra"]]]
    return "\n".join(L) + "\n"


def other_team(name, rnd):
    """(name, player ids, package) of the user's other team: after its recommended trades if it was run for this round."""
    team = opt.load_team(name, rnd)
    f = round_dir(rnd) / f"package_{name}.json"
    pkg = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return team["team"], [r["id"] for r in pkg.get("roster", team["assets"]) if r["group"] != "HC"], pkg


def main(name, rnd=None, other=None, keep=None, avoid=None, moved_zero=False):
    team = opt.load_team(name, rnd)
    rnd = rnd or team["round"]
    second = PARAMS.get("trades_picked_by", "main") == "second_opinion"
    with contextlib.redirect_stdout(io.StringIO()):
        score.main(rnd)
        pool = opt.load_pool(rnd, team)
        args = dict(team=name, round=rnd, budget=None, trades=None, top=3, keep=find_ids(keep, pool), avoid=find_ids(avoid, pool),
                    max_club=None, risk=0.0, adjusted=second, moved_zero=moved_zero)
        res = opt.run(argparse.Namespace(**args))
        if other:
            other = other_team(other, rnd)
            free, k = res["best"], fewest_shared(res, other[1])
            if k is not None:
                res = opt.run(argparse.Namespace(**args, shared=(other[1], k)))
            other = (*other, free)
    d = round_dir(rnd)
    scores = pd.read_csv(d / "scores.csv", encoding="utf-8-sig")
    checks = validate(res["pkg"], scores, team, pd.read_csv(d / "evidence.csv", encoding="utf-8-sig"), res["limit"])
    team["moved_zero"] = moved_zero
    adj = opt.load_pool(rnd, team, adjusted=not second).set_index("id").proj.to_dict()
    special = round_notes(rnd, pd.read_csv(d / "fixtures.csv"), res["limit"], moved_zero)
    news = pd.read_csv(d / "news.csv", encoding="utf-8-sig") if (d / "news.csv").exists() else None
    price_note = json.loads((d / "snapshot.json").read_text(encoding="utf-8")).get("price_note")
    text = answer(rnd, team, res, scores, checks, adj, news, price_note, other, special, second)
    (d / f"answer_{name}.md").write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("team")
    ap.add_argument("--round", type=int)
    ap.add_argument("--other", help="your other team: share as few players with it as possible for at most 2 points")
    ap.add_argument("--keep", help="names to keep or buy, separated by commas")
    ap.add_argument("--avoid", help="names not to have, separated by commas")
    ap.add_argument("--moved-zero", action="store_true", help="players in moved games score 0 this round")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(main(a.team, a.round, a.other, a.keep, a.avoid, a.moved_zero))
