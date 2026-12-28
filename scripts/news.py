"""News check: read three public RSS feeds and decide what clearly affects a player.

  py scripts/news.py            fetch now and print what was found for the newest round folder

Effects, deliberately cautious:
  Out         clearly stated absence: cannot be bought, counts 0 if owned, counts as a missing teammate
  Unresolved  injury doubt, or reported to have left: cannot be bought, captain or play 6th
  Good news   back or available: shown only
  Mention     shown only
News older than the player's last game is ignored, and evidence.csv always has the final word.
"""
import datetime as dt
import re
import sys
import time

import pandas as pd

from common import STATE, club_code, fold

FEEDS = [("Eurohoops", "https://www.eurohoops.net/en/euroleague/feed/", 5), ("Sportando", "https://sportando.basketball/en/feed/", 6),
         ("BasketNews", "https://basketnews.com/rss", 1)]
STORE = STATE / "news.csv"
DAYS = 7

LENGTH = r"(?:at least |around |about |up to )?\w+(?:(?: to |-)\w+)? (?:days|weeks?|months?)"
LASTING = re.compile(rf"season-ending|for the (?:rest of the )?season|for {LENGTH}|extended period|indefinitely|surgery|\btorn\b|ruptur|suspended|achilles|\bacl\b")
OUT = re.compile(rf"ruled out|season-ending|out for (?:the (?:rest of the )?season|an extended period|{LENGTH})|sidelined? (?:him )?for {LENGTH}"
                 r"|will miss|(?:is|be|been|was) sidelined|(?:underwent|undergo|undergoes|needs|requires?) (?:\w+ ){0,3}surgery|\b(?:torn|ruptured?|tore)\b|\bsuspended\b|out indefinitely")
LEFT = re.compile(r"part(?:ed|s|ing)? (?:\w+ )?ways|(?:left|leaves|leaving|departs?|departed) (?:the )?(?:club|team|side)|(?:has been |was )?released by|terminated|contract termination|mutual (?:consent|agreement)")
DOUBT = re.compile(r"\binjur(?:y|ed)\b|\binjures\b|\bsidelines?d?\b|concussion|stretcher|hospital|questionable|doubtful|game-time decision|\bsprain|\bstrain|fractur|\billness|tested positive|hamstring|\bmri\b|medical (?:tests|exam)|discomfort|limped")
GOOD = re.compile(r"return(?:s|ed|ing)? (?:to (?:action|training|practice|the (?:court|lineup|floor))|from (?:injury|his|an? ))|\bcleared\b|back in (?:action|training|the lineup)|listed as available|\bavailable for\b|recovered|made his (?:season )?debut|is expected to play|will be available")
PAST = re.compile(r"since (?:his|the|an?) |after (?:his|the|an?|recovering|missing)|earlier this season|last season|previous(?:ly)?|had been")


def words(text):
    return re.sub(r"[^a-z0-9]+", " ", fold(text).replace("'", "").replace("\u2019", "")).strip()


def name_forms(pool_name):
    """'Horton Tucker Talen' -> ('talen horton tucker', 'horton tucker talen')."""
    t = [w for w in words(pool_name).split() if w not in ("jr", "ii", "iii", "iv")]
    return tuple({" ".join([t[-1], *t[:-1]]), " ".join(t)}) if len(t) > 1 else ()


def fetch(s):
    from bs4 import BeautifulSoup
    recs, status = [], {}
    for source, url, pages in FEEDS:
        n = 0
        for page in range(1, pages + 1):
            try:
                r = s.get(url, params={"paged": page} if page > 1 else None, timeout=30)
                items = BeautifulSoup(r.content, "xml").find_all("item") if r.ok else []
            except Exception:
                items = []
            if not items:
                break
            for i in items:
                body = i.find("encoded") or i.find("description")
                text = BeautifulSoup(f"<div>{body.text if body else ''}</div>", "lxml").get_text(" ", strip=True)
                recs.append(dict(source=source, published=pd.to_datetime(i.pubDate.text.strip(), utc=True).isoformat(), title=i.title.text.strip(),
                                 link=i.link.text.strip(), tags="|".join(c.text for c in i.find_all("category")), body=re.sub(r"\s+", " ", text)))
                n += 1
            time.sleep(1)
        status[source] = n
    if not recs:
        raise ValueError("no news feed answered")
    return pd.DataFrame(recs), status


def effect_of(text, title=False, rnd=None):
    """What one sentence or headline says about the only player it names."""
    t = fold(text)
    good = GOOD.search(t) and not re.search(r"\bnot\b.{0,14}\bavailable|yet to return|unavailable", t)
    if good and not OUT.search(t):
        return "Good news"
    if OUT.search(t) and (LASTING.search(t) or not PAST.search(t)):
        # "Ruled out for Round 18" says nothing certain about a later round.
        games = [int(x) for x in re.findall(r"(?:rounds? |through |and )(\d{1,2})\b", t)]
        return "Unresolved" if rnd and games and max(games) < rnd and not LASTING.search(t) else "Out"
    if LEFT.search(t):
        return "Unresolved"
    if DOUBT.search(t) and (title or not PAST.search(t)):
        return "Unresolved"
    return "Mention"


def surname(pool_name):
    t = [w for w in words(pool_name).split() if w not in ("jr", "ii", "iii", "iv")]
    return " ".join(t[:-1])


def match(news, players, last_game, now, rnd=None):
    """One row per article and player it is about."""
    last = {r.player_id: surname(r.name) for r in players.itertuples()}
    common = pd.Series(last).value_counts()
    only = {i: s for i, s in last.items() if common[s] == 1 and len(s) >= 5}
    forms = {r.player_id: name_forms(r.name) for r in players.itertuples()}
    info = players.set_index("player_id")
    rank = {"Out": 3, "Unresolved": 2, "Good news": 1, "Mention": 0}
    out = []
    for a in news.itertuples():
        when = pd.Timestamp(a.published)
        if when < now - pd.Timedelta(days=DAYS):
            continue
        whole = f" {words(a.title)} {words(a.tags)} {words(a.body)} "
        here = [i for i, f in forms.items() if any(f" {x} " in whole for x in f)]
        if not here:
            continue
        parts = [(a.title, True)] + [(x, False) for x in re.split(r"(?<=[.!?])[\u201d\"]?\s+", str(a.body)) if len(x) < 400]
        best = {i: ("Mention", a.title) for i in here}
        for text, title in parts:
            w = f" {words(text)} "
            named = {i for i in here if any(f" {x} " in w for x in forms[i])} | {i for i, x in only.items() if f" {x} " in w}
            named = [i for i in named if i in here] if len(named) == 1 else []
            if not named:
                continue  # none, or two players in one sentence: it is unclear who the news is about
            e = effect_of(text, title, rnd)
            if rank[e] > rank[best[named[0]][0]]:
                best[named[0]] = (e, text)
        for i, (e, text) in best.items():
            stale = i in last_game and when < last_game[i]
            out.append(dict(player_id=i, name=info.name[i], club=info.club[i], group=info.group[i], effect="Before his last game" if stale and e in ("Out", "Unresolved") else e,
                            source=a.source, published=a.published, title=a.title, link=a.link, says=text[:220]))
    return pd.DataFrame(out, columns=["player_id", "name", "club", "group", "effect", "source", "published", "title", "link", "says"])


def decide(found):
    """Latest clear statement per player wins; a newer 'good news' cancels an older doubt."""
    if found.empty:
        return {}, {}
    clear = found[found.effect.isin(["Out", "Unresolved", "Good news"])].sort_values("published")
    status, why = {}, {}
    for i, g in clear.groupby("player_id"):
        x = g.iloc[-1]
        same_day = g[pd.to_datetime(g.published) >= pd.Timestamp(x.published) - pd.Timedelta(hours=36)]
        if x.effect != "Good news":
            x = same_day[same_day.effect == "Out"].iloc[-1] if (same_day.effect == "Out").any() else x
            status[i], why[i] = x.effect, f"NEWS {x.published[:10]}, {x.source}: {x.title}"
    return status, why


def last_games(players, box, fx):
    """When each player last appeared, from official box scores (start time plus one hour)."""
    from score import names_match
    start = {}
    for g in fx.itertuples():
        start[g.round, g.home] = start[g.round, g.away] = pd.Timestamp(g.utc) + pd.Timedelta(hours=1)
    b = box[box.minutes > 0].sort_values("round").drop_duplicates(["club", "official_name"], keep="last")
    out = {}
    for c, q in b.groupby("club"):
        squad = players[players.club == c]
        for x in q.itertuples():
            same = lambda pool: [p.player_id for p in pool.itertuples() if names_match(x.official_name.replace(",", " "), p.name)]
            hit = same(squad) or same(players)
            if len(hit) == 1:
                out[hit[0]] = max(out.get(hit[0], pd.Timestamp("2000-01-01", tz="UTC")), start[int(x.round), c])
    return out


def collect(s, d, players, fx, box, now=None, rnd=None):
    """Fetch, merge with earlier runs, match to players and write news.csv in the round folder."""
    now = now or pd.Timestamp.now(tz="UTC")
    new, status = fetch(s)
    old = pd.read_csv(STORE, encoding="utf-8-sig") if STORE.exists() else new.iloc[:0]
    allnews = pd.concat([new, old], ignore_index=True).drop_duplicates("link")
    allnews = allnews[pd.to_datetime(allnews.published, utc=True) >= now - pd.Timedelta(days=30)].fillna("")
    allnews.to_csv(STORE, index=False, encoding="utf-8-sig")
    found = match(allnews, players.dropna(subset=["club"]), last_games(players, box, fx) if box is not None else {}, now, rnd)
    found.to_csv(d / "news.csv", index=False, encoding="utf-8-sig")
    return found, status


if __name__ == "__main__":
    from common import RULES, session
    d = max((STATE / "rounds").glob(f"{RULES['season']}_R*"))
    p = pd.read_csv(d / "players.csv", encoding="utf-8-sig")
    b = pd.read_csv(STATE / "history" / f"official_box_{RULES['season']}.csv", encoding="utf-8-sig")
    f, st = collect(session(), d, p, pd.read_csv(d / "fixtures.csv"), b, rnd=int(d.name.split("_R")[1]))
    sys.stdout.reconfigure(encoding="utf-8")
    print(d.name, st, "matches:", f.effect.value_counts().to_dict())
    for r in f[~f.effect.isin(["Mention"])].sort_values(["effect", "name"]).itertuples():
        print(f"{r.effect:22} {r.name} ({r.club}) {r.published[:16]} {r.source}: {r.title}\n{'':25}{r.says}")
