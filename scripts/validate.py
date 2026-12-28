"""Pass/fail check of a package before it is published.

  py scripts/validate.py team1            checks package_team1.json in the round folder
  py scripts/validate.py scratch --round 20

FAIL: do not publish. PROVISIONAL: publish only with that label and no final cash figure.
"""
import argparse
import json
from collections import Counter

import pandas as pd

from common import RULES, STATE, round_dir

DOMESTIC = ("Checked — qualifying domestic game found", "Checked — no qualifying recent domestic game occurred",
            "Checked — domestic data inaccessible after reasonable source attempts")


def cents(x):
    return round(float(x) * 100)


def validate(pkg, scores, team=None, evidence=None, trades_allowed=None):
    """Return a list of (level, message). Level is PASS, WARN, PROVISIONAL or FAIL."""
    out = []

    def check(ok, good, bad, level="FAIL"):
        out.append(("PASS", good) if ok else (level, bad))

    r = pkg["roster"]
    ids = [x["id"] for x in r]
    owned = {a["id"]: a for a in (team or {}).get("assets", [])}
    known = {i for i, a in owned.items() if a.get("score") is not None}
    s = scores.set_index("player_id")
    ev = evidence.set_index("player_id") if evidence is not None and len(evidence) else pd.DataFrame()

    count = Counter(x["group"] for x in r)
    check(dict(count) == RULES["roster"], "4 guards, 4 forwards, 2 centers, 1 coach", f"Wrong roster shape: {dict(count)}")
    check(len(set(ids)) == len(ids), "No duplicates", "The same asset appears twice")

    slot = Counter(x["slot"] for x in r)
    check(slot == {"Starter": 5, "6th": 1, "Bench": 4, "Coach": 1}, "5 starters, 6th player, 4 bench, coach",
          f"Wrong slots: {dict(slot)}")
    five = Counter(x["group"] for x in r if x["slot"] == "Starter")
    ok = all(a <= five.get(g, 0) <= b for g, (a, b) in RULES["starting_five"].items())
    check(ok, "Starting five fits the allowed shape", f"Starting five not allowed: {dict(five)}")
    caps = [x for x in r if x.get("captain")]
    check(len(caps) == 1 and caps[0]["slot"] == "Starter", "One captain, in the starting five",
          f"Captain problem: {[c['name'] for c in caps]}")

    wrong = [x["name"] for x in r if x["group"] != "HC" and
             (x["id"] not in s.index or s.club[x["id"]] != x["club"] or s.group[x["id"]] != x["group"])]
    check(not wrong, "Every player matches the pool on id, club and position", f"Identity mismatch: {wrong}")

    screened, no_domestic = [], []
    for x in r:
        if x["group"] == "HC" or x["id"] not in s.index or x["id"] in known:
            continue
        a, new = s.availability[x["id"]], x["id"] not in owned
        if a == "Out":
            check(False, "", f"{x['name']} is Out" + ("" if new else ": Sell, or label 'trade-slot constrained' / 'execution blocked'"),
                  "FAIL" if new or x["slot"] != "Bench" else "WARN")
        elif a == "Unresolved":
            hard = new or x.get("captain") or x["slot"] == "6th"
            check(False, "", f"{x['name']} is Unresolved in slot {x['slot']}", "FAIL" if hard else "WARN")
        elif a != "Cleared":
            screened.append(x["name"])
        d = ev.domestic_status.get(x["id"]) if "domestic_status" in ev else None
        if not (isinstance(d, str) and d.startswith(DOMESTIC)):
            no_domestic.append(x["name"])
    check(not screened, "Every player's availability was confirmed",
          f"Availability only screened, record Cleared with a source: {screened}", "PROVISIONAL")
    check(not no_domestic, "Domestic check recorded for every player",
          f"Domestic check not recorded: {no_domestic}", "PROVISIONAL")

    new = [x for x in r if x["id"] not in owned]
    unverified = [x["name"] for x in new if x["price_status"] != "Verified live"]
    check(not unverified, "All incoming prices verified live",
          f"Live incoming price confirmation required: {unverified}", "PROVISIONAL")

    if team:
        check(not team.get("estimated"), "Sell prices and cash were read from the game",
              f"Not visible, so estimated: {team.get('estimated')}", "PROVISIONAL")
        used = len(new)
        check(trades_allowed is None or used <= trades_allowed, f"{used} trades used of {trades_allowed}",
              f"{used} trades exceed the {trades_allowed} left")
        gone = [a for i, a in owned.items() if i not in ids]
        check(not (known and used), "No trades after the round has started", "Trades proposed after games were played")
        sell_total = sum(cents(a["sell"]) for a in owned.values())
        cash0, out_sell = cents(team["cash"]), sum(cents(a["sell"]) for a in gone)
        incoming = sum(cents(x["cost"]) for x in new)
        cash1 = cash0 + out_sell - incoming
        cash2 = sell_total + cash0 - ((sell_total - out_sell) + incoming)
        listed = sum(cents(x["cost"]) for x in r)
        check(cash1 >= 0, f"Cash left {cash1 / 100:.2f}", f"Over budget by {-cash1 / 100:.2f}")
        check(cash1 == cash2 and listed + cash1 == sell_total + cash0, "Both budget methods agree",
              f"Budget methods disagree: {cash1 / 100:.2f}, {cash2 / 100:.2f}, roster {listed / 100:.2f}")
    else:
        total = sum(cents(x["cost"]) for x in r)
        check(total <= cents(pkg["capacity"]), f"Cost {total / 100:.2f} within {pkg['capacity']:.2f}",
              f"Over budget: {total / 100:.2f} > {pkg['capacity']:.2f}")

    turns = Counter(x["turn"] for x in r if x["group"] != "HC")
    starters = {x["turn"] for x in r if x["slot"] == "Starter"}
    check(len(starters) > 1, f"Captain cover in more than one turn {dict(turns)}",
          f"All starters play in one turn, so there is no captain fallback {dict(turns)}", "WARN")
    clubs = {c: n for c, n in Counter(x["club"] for x in r).items() if n > RULES["preferred_max_per_club"]}
    check(not clubs, "Club concentration within the preferred limit", f"More than 2 from one club, justify it: {clubs}", "WARN")
    return out


def verdict(results):
    levels = {l for l, _ in results}
    return "FAIL" if "FAIL" in levels else "PROVISIONAL" if "PROVISIONAL" in levels else "CERTIFIED"


if __name__ == "__main__":
    from optimize import load_team, trade_limit
    ap = argparse.ArgumentParser()
    ap.add_argument("package"); ap.add_argument("--round", type=int)
    a = ap.parse_args()
    tf = STATE / "teams" / f"{a.package}.json"
    team = load_team(a.package, a.round) if tf.exists() else None
    rnd = a.round or (team or {}).get("round")
    if rnd is None:
        raise SystemExit("Give --round.")
    d = round_dir(rnd)
    pkg = json.loads((d / f"package_{a.package}.json").read_text(encoding="utf-8"))
    ev = pd.read_csv(d / "evidence.csv", encoding="utf-8-sig") if (d / "evidence.csv").exists() else None
    res = validate(pkg, pd.read_csv(d / "scores.csv", encoding="utf-8-sig"), team, ev,
                   trade_limit(team, rnd) if team else None)
    for level, msg in res:
        print(f"{level:12} {msg}")
    print("\nRESULT:", verdict(res))
