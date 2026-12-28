"""Pull data. Usage:
  py scripts/fetch_data.py round                 snapshot everything for the next round
  py scripts/fetch_data.py history 2027          player game logs (slow, one page per player)
  py scripts/fetch_data.py boxscores             official starters and minutes (new games only)
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import re
import sys
import time

import pandas as pd
from bs4 import BeautifulSoup

from common import (API, API_TO_CLUB, BASKETNEWS, BS, RULES, STATE, cell_text, club_code, fold,
                    num, round_dir, session, moved_games)

POS_GROUP = {"PG": "G", "SG": "G", "SF": "F", "PF": "F", "C": "C"}


def soup(s, url, method="get", **kw):
    for attempt in range(3):
        try:
            r = s.request(method, url, timeout=40, **kw)
            r.raise_for_status()
            return BeautifulSoup(r.text, "lxml")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def rows(table):
    return [[cell_text(c) for c in tr.find_all(["td", "th"])] for tr in table.find_all("tr")]


# ---------- history ----------
def parse_player(page, pid, name, season):
    fan, box = page.find("table", id="fantasy_stats"), page.find("table", id="player_table")
    if fan is None:
        return []

    def games_only(table):
        # Read by header name: two-position players have an extra column, and the totals row
        # starts with a number too, so require a real "vs"/"at" game.
        head, *body = rows(table)
        return head, {int(r[0]): dict(zip(head, r)) for r in body
                      if len(r) == len(head) and r[0].isdigit() and r[1].startswith(("vs ", "at "))}

    head, fr = games_only(fan)
    br = games_only(box)[1] if box else {}
    labels = [h.replace("Vs", "").strip() for h in head if h.startswith("Vs")]
    out = []
    for rnd, r in fr.items():
        b = br.get(rnd, {})
        mm, _, ss = b.get("MP", "").partition(":")
        out.append(dict(
            season=season, player_id=pid, name=name, pos="/".join(labels),
            group=POS_GROUP.get(labels[0]) if labels else None,
            round=rnd, home=int(r["Game"].startswith("vs")), opp=club_code(r["Game"]) or r["Game"][3:],
            minutes=int(mm) + int(ss) / 60 if mm.isdigit() and ss.isdigit() else None,
            **{k: num(b.get(h), 0) if b else None for k, h in
               dict(pts="PTS", reb="TR", ast="AS", stl="STL", blk="BL", tov="TO", fouls_drawn="FR").items()},
            pir=num(r["Ranking"]), won=int(r["Result"] == "W"), fantasy=num(r["Score"]),
            price_after=num(r["Value"]), price_change=num(r["Change"]) if num(r["Value"]) is not None else None))
    return out


def history(seasons):
    s = session()
    for season in seasons:
        seed = soup(s, f"{BS}player.php?competition=euroleague&player=BS2235SV&season={season}")
        opts = {o["value"]: cell_text(o).replace(", ", " ") for o in seed.find("select", {"name": "player"}).find_all("option")
                if o.get("value", "").startswith("BS")}
        print(season, "players", len(opts), flush=True)
        recs, failed = [], []

        def one(item):
            pid, name = item
            time.sleep(0.4)
            return parse_player(
                soup(s, f"{BS}player.php?competition=euroleague&player={pid}&season={season}"), pid, name, season)

        with cf.ThreadPoolExecutor(3) as ex:
            futs = {ex.submit(one, it): it for it in opts.items()}
            for f in cf.as_completed(futs):
                try:
                    recs += f.result()
                except Exception as e:
                    failed.append((futs[f], str(e)[:100]))
        for item, _ in list(failed):  # one slower retry
            try:
                time.sleep(2)
                recs += one(item)
                failed = [f for f in failed if f[0] != item]
            except Exception:
                pass
        if failed:
            raise SystemExit(f"{len(failed)} player pages failed, so the saved game logs were left as they were. Try again later.")
        df = pd.DataFrame(recs).sort_values(["player_id", "round"])
        (STATE / "history").mkdir(parents=True, exist_ok=True)
        df.to_csv(STATE / "history" / f"players_{season}.csv", index=False, encoding="utf-8-sig")
        print(season, "rows", len(df), "players", df.player_id.nunique(), "failed", failed, flush=True)


def official(s, url):
    """Official API call that respects its rate limit."""
    for _ in range(4):
        r = s.get(url, timeout=60)
        if r.status_code == 429:
            wait = int(r.headers.get("Retry-After") or 60) + 2
            print(f"official API asks to wait {wait}s", flush=True)
            time.sleep(wait)
            continue
        if r.ok and r.text.lstrip().startswith("{"):
            return r.json()
        time.sleep(3)
    return None


def boxscores():
    """Official starters and minutes for the active season. Only downloads games not already saved."""
    s, f = session(), STATE / "history" / f"official_box_{RULES['season']}.csv"
    old = pd.read_csv(f, encoding="utf-8-sig") if f.exists() else pd.DataFrame(columns=["game"])
    have, recs, missing = set(old.game), [], []
    sched = official(s, f"{API}{RULES['api_season']}/games?limit=400")
    if sched is None:
        raise SystemExit("Official API did not answer. Try again later.")

    def save():
        df = pd.concat([old, pd.DataFrame(recs)], ignore_index=True)
        df.to_csv(f, index=False, encoding="utf-8-sig")
        return df

    for g in sched["data"]:
        if not g["played"] or g["gameCode"] in have:
            continue
        box = official(s, f"{API}{RULES['api_season']}/games/{g['gameCode']}/stats")
        if not box or not box.get("local"):
            missing.append(f"R{g['round']} game {g['gameCode']}")
            continue
        for side in ("local", "road"):
            for x in box[side]["players"]:
                st = x["stats"]
                recs.append(dict(game=g["gameCode"], round=g["round"], club=API_TO_CLUB[g[side]["club"]["code"]],
                                 official_name=x["player"]["person"]["name"], minutes=(st["timePlayed"] or 0) / 60,
                                 started=int(bool(st["startFive"])), pir=st["valuation"]))
        save()
        time.sleep(1.0)
    df = save()
    print("official box scores:", len(recs), "new rows,", df.game.nunique(), "games in total; missing:", missing or "none")


# ---------- round snapshot ----------
def fixtures(s):
    data = official(s, f"{API}{RULES['api_season']}/games?limit=400")
    if data is None:
        raise SystemExit("Official fixtures are unavailable, so no snapshot can be certified.")
    recs = []
    for g in data["data"]:
        recs.append(dict(round=g["round"], utc=g["utcDate"], local_date=g["localDate"][:10],
                         home=API_TO_CLUB[g["local"]["club"]["code"]],
                         away=API_TO_CLUB[g["road"]["club"]["code"]], played=g["played"],
                         home_score=g["local"]["score"], away_score=g["road"]["score"],
                         neutral=g["isNeutralVenue"], status=g["gameStatus"]))
    df = pd.DataFrame(recs).sort_values(["round", "utc"])
    df["moved"] = moved_games(df)
    days = df[~df.moved].groupby("round").local_date.transform(lambda d: d.rank(method="dense").astype(int))
    df["turn"] = ("T" + days.astype(str)).reindex(df.index).fillna("Moved")
    return df


def fantasy_players(s):
    out = {}
    for grp, label in (("G", "guard"), ("F", "forward"), ("C", "center"), (None, "utility")):
        page = soup(s, BS + "el_players.php", "post",
                    data={"stats": "season", "user_team": "all", "position": label})
        for tr in page.find("table", id="stats_table").find_all("tr"):
            tds, a = tr.find_all("td"), tr.find("a")
            if len(tds) < 7 or a is None:
                continue
            pid = re.search(r"player=(BS\w+)", a["href"]).group(1)
            vals = [cell_text(t) for t in tds]
            out.setdefault(pid, dict(player_id=pid, name=vals[0], club=vals[1], group=grp,
                                     list_price=num(vals[2]), last3=num(vals[3]), last5=num(vals[5]),
                                     season_avg=num(vals[6])))
        time.sleep(0.3)
    return pd.DataFrame(out.values())


def deviations(s):
    recs, marker = [], None
    names = ["season_avg", "season_worst", "season_best", "last5_avg", "last5_worst", "last5_best"]
    for basis, page in (("fantasy", "el_teams_opponents.php"), ("actual", "el_teams_opponents_real.php")):
        p = soup(s, BS + page)
        m = re.search(r"Stats updated for[^\n]*?Week\s*(\d+)", p.get_text(" "))
        marker = int(m.group(1)) if m else None
        for view, t in zip(names, p.find_all("table")):
            for r in rows(t):
                if len(r) == 7 and num(r[1]) is not None:
                    for pos, v in zip(("PG", "SG", "SF", "PF", "C"), r[2:]):
                        recs.append(dict(basis=basis, view=view, club=club_code(r[0]), games=num(r[1]),
                                         pos=pos, deviation=num(v)))
    return pd.DataFrame(recs), marker


def margins(s):
    # Column order: games, L21+, L11-20, L1-10, W1-10, W11-20, W21+. Greek names, so match by total.
    t = soup(s, BS + "teams_fantasy_stats.php").get_text("\n", strip=True).split("\n")
    recs, club = [], None
    for i, line in enumerate(t):
        if line.endswith("Fantasy Stats") and club_code(line):
            club = club_code(line)
        if club and line in ("All", "Last5", "Home", "Away"):
            v = t[i + 1:i + 12]
            if len(v) == 11 and re.fullmatch(r"\d+-\d+", v[1]):
                recs.append(dict(club=club, split=line, games=num(v[0]), record=v[1], margins=v[2],
                                 avg_for=num(v[3]), avg_against=num(v[4]), coach_avg=num(v[7]),
                                 opp_coach_avg=num(v[8]), coach_list_price=num(v[9]) if line == "All" and str(num(v[9])).replace(".", "").isdigit() else None))
    return pd.DataFrame(recs)


EUROBASKET = "https://www.eurobasket.com/Euroleague/basketball-Teams.aspx"


def parse_games(page, club):
    """Schedule rows from a Eurobasket team page. EuroLeague games and friendlies are left out."""
    out = []
    for tr in page.find_all("tr", class_="new_games_list"):
        td = [cell_text(x) for x in tr.find_all("td")]
        m = re.match(r"([A-Z][a-z]{2})\w*\.(\d{1,2}),(\d{4})", td[0]) if len(td) >= 6 else None
        if not m or re.search(r"euroleague|friend", td[1], re.I):
            continue
        score = re.fullmatch(r"(\d+)-(\d+)", td[5])
        out.append(dict(club=club, date=dt.datetime.strptime(" ".join(m.groups()), "%b %d %Y").date().isoformat(), competition=td[1],
                        game=td[4], score=td[5] if score else None, played=bool(score)))
    return out


def domestic(s):
    """Each club's domestic schedule and results (Copyright Eurobasket; personal, noncommercial use).

    Only the schedule is used. Player box scores need a subscription, and the free player tables on that
    site are deliberately scrambled, so they must never be read.
    """
    links = {a["href"] for a in soup(s, EUROBASKET).find_all("a", href=True) if re.search(r"/team/[^/]+/\d+/Games$", a["href"])}
    clubs = {club_code(re.search(r"/team/([^/]+)/", u).group(1).replace("-", " ")): u for u in sorted(links)}
    if None in clubs or len(clubs) != 20:
        raise ValueError(f"expected 20 clubs on Eurobasket, matched {len(clubs)}")
    recs = []
    for c, u in clubs.items():
        recs += parse_games(soup(s, u), c)
        time.sleep(2)
    return pd.DataFrame(recs).sort_values(["club", "date"])


def injuries(s):
    recs, club = [], None
    page = soup(s, BASKETNEWS)
    stamp = re.search(r"20\d\d-\d\d-\d\d \d\d:\d\d", page.get_text(" "))
    for r in rows(page.find("table")):
        if len(r) == 1 and r[0]:
            club = club_code(r[0])
            if club is None:
                # Never let a renamed club silently drop its injury list.
                raise ValueError(f"unrecognized club '{r[0]}' on BasketNews: add it to CLUBS in common.py")
        elif len(r) == 5 and r[1] != "Player":
            recs.append(dict(source="BasketNews", club=club, player=r[1], status=r[2], applies=r[3],
                             comment=r[4], updated=stamp.group(0) if stamp else None))
    bs = soup(s, BS + "injuries.php")
    for t in bs.find_all("table"):
        for r in rows(t)[1:]:
            if len(r) == 4:
                recs.append(dict(source="BasketStories", club=None, player=r[0], status=r[2] or "listed",
                                 applies=None, comment="", updated=r[3]))
    return pd.DataFrame(recs)


def next_price(price, score):
    """Usual price after a game, fitted on past changes (typical miss 0.07 credits)."""
    c = json.loads((STATE.parent / "scripts" / "model_params.json").read_text(encoding="utf-8-sig"))["price_rule"]
    return round(max(c["minimum"], price + c["score"] * score + c["price"] * price + c["intercept"]), 1)


def fill_prices(d):
    """BasketStories blanks its price column while it updates. Then use the last known prices, moved by the usual rule."""
    p = pd.read_csv(d / "players.csv", encoding="utf-8-sig")
    if p.list_price.notna().mean() > 0.5:
        return None
    for old in sorted(d.parent.glob(f"{RULES['season']}_R*"), reverse=True):
        f, snap = old / "players.csv", old / "snapshot.json"
        if old == d or not f.exists() or not snap.exists():
            continue
        q = pd.read_csv(f, encoding="utf-8-sig")
        if q.list_price.notna().mean() > 0.5:
            break
    else:
        raise ValueError("BasketStories shows no prices and there is no earlier price list")
    since = json.loads(snap.read_text(encoding="utf-8")).get("matchup_through_round") or 0
    h = pd.read_csv(STATE / "history" / f"players_{RULES['season']}.csv", encoding="utf-8-sig")
    h = h[(h["round"] > since) & (h.minutes > 0) & h.fantasy.notna()].sort_values("round")
    price = q.set_index("player_id").list_price.to_dict()
    for r in h.itertuples():
        if pd.notna(price.get(r.player_id)):
            price[r.player_id] = next_price(price[r.player_id], r.fantasy)
    p["list_price"] = p.player_id.map(price)
    p.to_csv(d / "players.csv", index=False, encoding="utf-8-sig")
    c, oc = pd.read_csv(d / "coaches.csv", encoding="utf-8-sig"), pd.read_csv(old / "coaches.csv", encoding="utf-8-sig")
    known = oc[oc.split == "All"].set_index("club").coach_list_price
    c["coach_list_price"] = c.club.map(known).where(c.split == "All")
    c.to_csv(d / "coaches.csv", index=False, encoding="utf-8-sig")
    return f"BasketStories shows no prices right now. Player prices are estimated from the Round {since} list plus the usual change; coach prices are from Round {since}"


def snapshot(rnd=None):
    s = session()
    log = dict(taken_at=dt.datetime.now().astimezone().isoformat(timespec="seconds"), sources={})
    fx = fixtures(s)
    log["sources"]["official_fixtures"] = "ok"
    if rnd is None:
        rnd = int(fx.loc[~fx.played, "round"].min())
    log["round"], done = rnd, fx[fx.played]
    complete = fx[~fx.moved].groupby("round").played.all()  # a postponed game must not hold the round open
    log["last_complete_round"] = int(complete[complete].index.max()) if complete.any() else 0
    d = round_dir(rnd)
    d.mkdir(parents=True, exist_ok=True)
    fx.to_csv(d / "fixtures.csv", index=False)

    def step(name, fn):
        try:
            df = fn()
            if df is None or df.empty:
                raise ValueError("page loaded but no rows were parsed")
            df.to_csv(d / f"{name}.csv", index=False, encoding="utf-8-sig")
            log["sources"][name] = f"ok ({len(df)} rows)"
        except Exception as e:
            log["sources"][name] = f"FAILED: {str(e)[:160]}"

    def dev():
        df, marker = deviations(s)
        log["matchup_through_round"] = marker
        log["matchup_current"] = marker is not None and marker >= log["last_complete_round"]
        return df

    step("players", lambda: fantasy_players(s))
    step("matchup", dev)
    step("coaches", lambda: margins(s))
    try:
        log["price_note"] = fill_prices(d)
        log["sources"]["prices"] = "ESTIMATED" if log["price_note"] else "ok"
    except Exception as e:
        log["sources"]["prices"] = f"FAILED: {str(e)[:160]}"
    step("injuries", lambda: injuries(s))
    step("domestic", lambda: domestic(s))
    try:
        import news
        box_f = STATE / "history" / f"official_box_{RULES['season']}.csv"
        found, feeds = news.collect(s, d, pd.read_csv(d / "players.csv", encoding="utf-8-sig"), fx,
                                    pd.read_csv(box_f, encoding="utf-8-sig") if box_f.exists() else None, rnd=rnd)
        log["sources"]["news"] = "ok (" + ", ".join(f"{k} {v} articles" for k, v in feeds.items()) + f"; {len(found)} player mentions)"
    except Exception as e:
        log["sources"]["news"] = f"FAILED: {str(e)[:160]}"
    try:
        r = s.get("https://www.rotowire.com/euro/", timeout=20)
        log["sources"]["rotowire"] = "reachable: open it in a browser and read it" if r.ok else f"BLOCKED ({r.status_code})"
    except Exception as e:
        log["sources"]["rotowire"] = f"BLOCKED ({type(e).__name__})"
    (d / "snapshot.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps(log, indent=2))
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["round", "history", "boxscores"])
    ap.add_argument("args", nargs="*", type=int)
    a = ap.parse_args()
    if a.mode == "round":
        snapshot(a.args[0] if a.args else None)
    elif a.mode == "boxscores":
        boxscores()
    else:
        history(a.args or [RULES["season"]])
