"""Refresh all data and build the files to use in chat apps.

  py scripts/build_packs.py               next round that hasn't started
  py scripts/build_packs.py 23            a specific round
  py scripts/build_packs.py --no-refresh  rebuild from the data already here

Output: packs/ChatGPT (zip + prompt) and packs/Copilot (two text files + prompt).
"""
import argparse
import json
import re
import zipfile

import pandas as pd

import fetch_data
import score
from common import API, ROOT, RULES, STATE, moved_games, round_dir, session
from recommend import round_notes

PACKS = ROOT / "packs"
RULE_ORDER = ["game-rules", "inputs-and-prices", "availability", "domestic", "projection", "scorecard", "matchup",
              "coaches", "captain-and-turns", "roster"]
LAST = "Never estimate what a script would have said."

CHATGPT = """My EuroLeague Fantasy team is in the screenshot. Tell me which trades to make for Round {n}.

1. Unzip the file. Read AGENT.md and workflows/chat-app.md and follow them.
2. Read my team, sell prices, cash and trades left from the screenshot and save them in state/teams/velotrome.json, with "round": {n}.
   Reading the trade screen: trades "0/4" means 0 used of 4, so 4 left. Credits "0/109.9" means 109.9 for the whole team: cash = that total minus the sum of the 11 prices (10 players and the coach).
3. Read the news section of the answer, then search the web for anything newer on my players and on anyone you suggest. If news changes a player's status or minutes, put it in evidence.csv and run again.
4. Run: python3 scripts/recommend.py velotrome --round {n}
   Don't run fetch_data.py; the data is already refreshed. If a script fails, show me the error. {last}
   Use Python to do this. If you can't run it, say so in your first line and stop. Don't work the trades out by hand.

START YOUR ANSWER WITH THE TRADES TO MAKE: who goes out, who comes in, prices, the purpose of each trade (main upgrade, pays for another trade, or minor), the scorecard and the hot or cold streak check for each. Name every green and red light (for example "3 green: home, stronger team, minutes rising; 1 red: strong opponent defense"), never just the counts. Then the script's Status line, captain, lineup and risks. No introduction.
If the script prints "Checks for this round", show all of them right after the trades and tell me what to do about each. CHECKLIST.txt explains them.

END YOUR ANSWER WITH:
- What you read from my screenshots: all 10 players, the coach, captain, cash and trades left. If you can't read something, say so. Never guess it.
- The players and coaches whose live prices I should send you.

If the screenshot doesn't show them: trades left = ____ , cash = ____
Keep or avoid (optional; use --keep and --avoid): ____
"""

SECOND = """Now do the same for my second team, VeloTrome Subs. It is in the new screenshots. Follow the same rules and use the same answer format.

1. Read the team, sell prices, cash and trades left from the new screenshots only. This team has its own cash and trades. Save it as state/teams/velotrome_subs.json, with "round": {n}. Don't change velotrome.json.
   Reading the trade screen: trades "0/4" means 0 used of 4, so 4 left. Credits "0/109.9" means 109.9 for the whole team: cash = that total minus the sum of the 11 prices (10 players and the coach).
2. Run: python3 scripts/recommend.py velotrome_subs --round {n} --other velotrome
   If the files are gone from this chat, say so and I will upload the zip again. Never estimate what the script would have said.
3. The script already keeps the two teams different. After the trades, show its section on shared players. If both teams would start with the same captain, give me its cheapest way to change that.

If the screenshots don't show them: trades left = ____ , cash = ____
"""

COPILOT = """My EuroLeague Fantasy team is in the screenshot. Tell me which trades to make for Round {n}.

Use the two attached files: 1-rules.txt is the method, 2-data-R{n:02d}.txt has the numbers. You can't run scripts, so follow "If you can't run Python". Don't change or invent any projection or price. Check every player at each position, and look up each player in the FORM WATCH list. Use the NEWS section to decide who to buy, keep or sell, then search the web for anything newer.
Reading the trade screen: trades "0/4" means 0 used of 4, so 4 left. Credits "0/109.9" means 109.9 for the whole team: cash = that total minus the sum of the 11 prices (10 players and the coach).

START YOUR ANSWER WITH A TABLE OF THE TRADES TO MAKE: player out (sell price), player in (buy price), projection of each, its purpose (main upgrade, pays for another trade, or minor and optional), credits left after the trade, the scorecard and the hot or cold streak check. Name every green and red light from the data file's scorecard column, never just the counts. Then captain, lineup and risks. No introduction.

END YOUR ANSWER WITH:
- What you read from my screenshots: all 10 players, the coach, captain, cash and trades left. If you can't read something, say so. Never guess it.
- The players and coaches whose live prices I should send you.

If the screenshot doesn't show them: trades left = ____ , cash = ____
Keep or avoid (optional): ____
"""


def pick_round(wanted):
    """Return (round, previous round finished?, games of earlier rounds moved to a later date) from the official schedule."""
    d = fetch_data.official(session(), f"{API}{RULES['api_season']}/games?limit=400")
    if d is None:
        raise SystemExit("The official schedule did not answer. Try again in a few minutes.")
    g = pd.DataFrame([dict(round=x["round"], played=x["played"], utc=x["utcDate"]) for x in d["data"]])
    return next_round(g, wanted)


def next_round(g, wanted=None):
    late = moved_games(g)
    started = g[~late].groupby("round").played.any()
    if not wanted and started.all():
        raise SystemExit("Every scheduled round has started. To prepare one anyway, give its number: py scripts\\build_packs.py 38")
    n = wanted or int(started[~started].index.min())
    before = g["round"] < n
    return n, bool(g[before & ~late].played.all()), int((before & late & ~g.played.astype(bool)).sum())


def refresh(n):
    print("1/4 Player game logs (a few minutes)...", flush=True)
    fetch_data.history([RULES["season"]])
    print("2/4 Official starters and minutes...", flush=True)
    fetch_data.boxscores()
    print("3/4 Prices, matchups, coaches and injuries...", flush=True)
    fetch_data.snapshot(n)


def check(n):
    snap = json.loads((round_dir(n) / "snapshot.json").read_text(encoding="utf-8"))
    if snap["sources"].get("domestic", "").startswith("FAILED"):
        print("NOTE: Eurobasket did not answer, so domestic games are missing this time. Everything else is complete.")
    if snap["sources"].get("news", "").startswith("FAILED"):
        print("NOTE: the news feeds did not answer. Search for late news by hand before trading.")
    bad = [k for k, v in snap["sources"].items() if v.startswith("FAILED") and k not in ("domestic", "news")]
    if bad:
        raise SystemExit(f"These sources failed, so no files were built: {bad}. Try again later.")
    return snap


def plain(md):
    return re.sub(r"\[([^\]]+)\]\((?!http)[^)]+\)", r"\1", md).replace("**", "").replace("`", "")


def data_text(n, snap):
    d = round_dir(n)
    s = pd.read_csv(d / "scores.csv", encoding="utf-8-sig")
    notes = [x.replace("**", "").split(" If they don't, run again")[0] for x in round_notes(n, pd.read_csv(d / "fixtures.csv"))]
    c = pd.read_csv(d / "coach_scores.csv", encoding="utf-8-sig")
    inj = pd.read_csv(d / "injuries.csv", encoding="utf-8-sig")
    va = {1.0: "home", 0.0: "away", 0.5: "neutral"}
    s["flags"] = s.defaults.fillna("").map(lambda t: "; ".join(
        f for f in t.split("; ") if f.startswith(("INJURY LIST", "HOT RUN", "COLD DIP", "ROLE", "missed", "minutes shifted", "rate", "extreme"))))
    s["venue"], s["next_venue"] = s.home.map(va), s.home_n1.map(va)
    cols = {"name": "player", "club": "club", "price": "price", "exp_minutes": "minutes", "est_minutes": "minutes_estimate", "central_n": "projection",
            "central_adj": "second_opinion", "floor_n": "floor", "ceiling_n": "ceiling", "score": "score",
            "opp": "opponent", "venue": "venue", "turn": "turn", "opp_n1": "next_opponent",
            "next_venue": "next_venue", "card_green": "green", "card_red": "red", "card_text": "scorecard", "domestic_note": "domestic", "central_n1": "next_projection", "flags": "flags"}
    ok = s[s.buy_eligible & s.price.gt(0) & s.central_n.ge(3)]
    out = [f"EUROLEAGUE FANTASY DATA, ROUND {n}",
           f"Taken {snap['taken_at']}. Games included through Round {snap['last_complete_round']}.",
           snap.get("price_note") or "Prices are BasketStories list prices.",
           "Prices are for searching only; the live game price decides. projection = expected Fantasy points at 100%.",
           "second_opinion = a cross-check using price, form, opponent, team strength and minutes_estimate. It never picks",
           "the trades. Being in these tables is not confirmation that a player is",
           "fit: check the injury list at the end and late news. Tables are comma-separated and sorted by projection.", "",
           "== CHECKS FOR THIS ROUND", *(notes or ["Nothing special."]), ""]
    for g, label in (("G", "GUARDS"), ("F", "FORWARDS"), ("C", "CENTERS")):
        t = ok[ok.group == g].sort_values("central_n", ascending=False)[list(cols)].rename(columns=cols)
        out += [f"== {label} ({len(t)})", t.round(1).to_csv(index=False, lineterminator="\n")]
    w = s[s.form_watch.fillna("").ne("") & s.price.gt(0) & s.availability.ne("Out")].sort_values(["form_watch", "run_usual"], ascending=[True, False])
    w = w[["form_watch", "name", "club", "price", "run_usual", "run_recent", "run_minutes_change", "central_n", "central_adj"]]
    out += ["== FORM WATCH (last 2-3 games against the average before them; most of the gap fades next game)",
            w.round(1).to_csv(index=False, lineterminator="\n")]
    c = c.assign(venue=c.home.map(va), next_venue=c.home_n1.map(va), win_pct=100 * c.p_win,
                 negative_pct=100 * c.p_negative, minus20_pct=100 * c.p_minus20)
    t = c[["club", "price", "opp", "venue", "turn", "margin", "expected", "win_pct", "negative_pct", "minus20_pct",
           "opp_n1", "next_venue", "expected_n1", "basis"]]
    out += ["== COACHES (expected = expected Fantasy points)", t.round(1).to_csv(index=False, lineterminator="\n")]
    b = s[~s.buy_eligible & s.price.gt(0)].sort_values("season_minutes", ascending=False)
    b = b.assign(availability=b.availability.where(~b.missed_two, "Missed his club's last two rounds"))
    b = b[["name", "club", "price", "availability", "availability_note", "central_n", "turn"]]
    out += ["== OUT, UNRESOLVED OR NOT PLAYING: do not buy", b.round(1).to_csv(index=False, lineterminator="\n")]
    if (d / "news.csv").exists():
        w = pd.read_csv(d / "news.csv", encoding="utf-8-sig")
        w = w[w.effect.isin(["Out", "Unresolved", "Good news"])].sort_values("published", ascending=False).drop_duplicates(["player_id", "effect"])
        out += ["== NEWS, LAST 7 DAYS (Out or Unresolved = don't buy; if owned, sell or check. A teammate out can mean more minutes)",
                w.assign(date=w.published.str[:10])[["club", "name", "group", "effect", "date", "source", "title"]].to_csv(index=False, lineterminator="\n")]
    x = inj[inj.source == "BasketNews"][["club", "player", "status", "applies", "comment"]]
    out += ["== FULL BASKETNEWS INJURY LIST", x.to_csv(index=False, lineterminator="\n")]
    return "\n".join(out)


def rules_text(n):
    names = RULE_ORDER + (["early-season"] if n <= RULES["early_season_last_round"] else [])
    parts = ["HOW TO ADVISE ON A EUROLEAGUE FANTASY TEAM",
             "You cannot run the scripts mentioned below. Where a rule names a script or a CSV file, use the data file instead.",
             (ROOT / "workflows" / "chat-app.md").read_text(encoding="utf-8")]
    parts += [(ROOT / "rules" / f"{x}.md").read_text(encoding="utf-8") for x in names]
    return "\n\n".join(plain(p) for p in parts)


def zip_folder(target):
    def skip(f):
        rel = f.relative_to(ROOT).parts
        # state/news.csv holds full article texts for matching; keep those on this computer.
        return (rel == ("state", "news.csv") or f.suffix in (".docx", ".pyc", ".zip") or rel[0] in ("packs", ".venv", ".git")
                or any(p in ("__pycache__", ".pytest_cache") for p in rel))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(ROOT.rglob("*")):
            if f.is_file() and not skip(f):
                z.write(f, "EuroLeague-Fantasy/" + f.relative_to(ROOT).as_posix())


def build(n, snap):
    # Overwrite in place: cloud-synced folders often refuse to be deleted and recreated.
    gpt, cop = PACKS / "ChatGPT", PACKS / "Copilot"
    gpt.mkdir(parents=True, exist_ok=True)
    cop.mkdir(parents=True, exist_ok=True)
    texts = {gpt / "PROMPT.txt": CHATGPT.format(n=n, last=LAST), cop / "PROMPT.txt": COPILOT.format(n=n), gpt / "PROMPT-SECOND-TEAM.txt": SECOND.format(n=n),
             cop / "1-rules.txt": rules_text(n), cop / f"2-data-R{n:02d}.txt": data_text(n, snap)}
    target = gpt / f"EuroLeague-Fantasy-R{n:02d}.zip"
    zip_folder(target)
    for f, text in texts.items():
        f.write_text(text, encoding="utf-8")
    for f in [*gpt.iterdir(), *cop.iterdir()]:
        if f not in texts and f != target:
            try:
                f.unlink()
            except OSError:
                print(f"NOTE: could not remove the old file {f.name}. Delete it yourself so you don't upload it.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("round", nargs="?", type=int)
    ap.add_argument("--no-refresh", action="store_true")
    a = ap.parse_args()
    n, finished, waiting = pick_round(a.round)
    print(f"Building for Round {n}")
    if not a.no_refresh:
        refresh(n)
    snap = check(n)
    print("4/4 Scoring and building the files...", flush=True)
    score.main(n)
    build(n, snap)
    print(f"\nDONE. Files for Round {n} are in: {PACKS}")
    if not finished:
        print(f"WARNING: an earlier round is not finished yet. Run this again after its last game for complete data.")
    if waiting:
        print(f"NOTE: {waiting} game{'s' if waiting > 1 else ''} of an earlier round moved to a later date. That is fine: don't wait for {'them' if waiting > 1 else 'it'}.")
