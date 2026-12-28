"""Run from the main folder: py -m pytest scripts/tests -q"""
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import optimize as opt
from common import RULES, club_code
from fetch_data import parse_player
from score import auto_availability, check_schedule, form_watch, names_match
from turns import captain_option, captain_switch, coach_buckets, swap_breakeven
from validate import validate, verdict


def make_pool(n_per=(6, 6, 4, 3), seed=0):
    rng, recs = np.random.default_rng(seed), []
    for g, n in zip(("G", "F", "C", "HC"), n_per):
        for i in range(n):
            recs.append(dict(id=f"{g}{i}", name=f"{g}{i}", group=g, club=f"K{rng.integers(0, 12)}",
                             turn=f"T{rng.integers(1, 3)}", cost=round(rng.uniform(4, 16), 1), owned=False,
                             proj=round(rng.uniform(4, 24), 2), floor=2.0, sd=8.0, n1=10.0, can_buy=True,
                             can_full=g != "HC", can_captain=g != "HC", known=False, price_status="Verified live"))
    return pd.DataFrame(recs)


def brute(pool, capacity, max_new):
    """Check every legal roster, assigning slots the obvious way."""
    by = {g: pool[pool.group == g].index for g in "GFC"}
    best = -1e9
    P, C, O = pool.proj.to_numpy(), pool.cost.to_numpy(), pool.owned.to_numpy()
    for g in combinations(by["G"], 4):
        for f in combinations(by["F"], 4):
            for c in combinations(by["C"], 2):
                ten = np.array(g + f + c)
                for h in pool[pool.group == "HC"].index:
                    ids = np.append(ten, h)
                    if C[ids].sum() > capacity + 1e-6 or (~O[ids]).sum() > max_new:
                        continue
                    six = np.sort(P[ten])[::-1]
                    # With these shapes, the top six always contain a legal five including the best player.
                    best = max(best, P[h] + .5 * P[ten].sum() + .5 * six[:6].sum() + six[0])
    return best


def test_optimizer_matches_brute_force_with_trades_and_budget():
    pool = make_pool((5, 5, 3, 2), seed=3)
    own = ["G0", "G1", "G2", "G3", "F0", "F1", "F2", "F3", "C0", "C1", "HC0"]
    pool["owned"] = pool.id.isin(own)
    capacity = pool[pool.owned].cost.sum() + 3
    for trades in (0, 1, 2, 4):
        t = opt.solve(pool, capacity, trades)
        assert opt.team_points(t) == pytest.approx(brute(pool, capacity, trades), abs=1e-6)
        assert t.cost.sum() <= capacity + 1e-6 and (~t.owned).sum() <= trades


def test_known_scores_keep_captain_choice_legal():
    pool = make_pool((4, 4, 2, 1), seed=5)
    pool["owned"] = True
    star = pool.index[pool.id == "G0"][0]
    pool.loc[star, ["proj", "known", "can_captain"]] = [40.0, True, False]
    t = opt.solve(pool, 1000, 0)
    row = t[t.id == "G0"].iloc[0]
    assert row.slot != "Bench" and not row.captain


def test_winning_team_reproduces_official_score():
    t = pd.DataFrame(dict(proj=[39.6, 30.8, 36.3, 37.4, 30, 22, 5.5, 15.4, 14, 15.4, 20],
                          slot=["Starter"] * 5 + ["6th"] + ["Bench"] * 4 + ["Coach"],
                          captain=[True] + [False] * 10))
    assert opt.team_points(t) == pytest.approx(280.85)


def test_breakeven_and_captain_switch():
    s = 16
    b = swap_breakeven(s)
    assert s + .5 * b == .5 * s + b
    assert captain_switch(12, 21, 9)["verdict"] == "Switch clearly"
    assert captain_switch(30, 21, 9)["verdict"] == "Keep clearly"
    assert captain_switch(21, 21, 9)["verdict"] == "True 50/50 decision"


def test_captain_option_matches_simulation():
    a = np.random.default_rng(1).normal(20, 9, 400_000)
    assert captain_option(20, 9, 18) == pytest.approx(np.maximum(a, 18).mean(), abs=.05)


def test_coach_buckets():
    r = coach_buckets(0, 12)
    assert sum(r["probabilities"].values()) == pytest.approx(1)
    assert r["p_win"] == pytest.approx(.5)
    assert coach_buckets(10, 12)["expected"] > coach_buckets(3, 12)["expected"]
    # 20 belongs to 11-20, 21 to the top bucket
    assert coach_buckets(20, .01)["probabilities"]["win_11_20"] == pytest.approx(1)
    assert coach_buckets(21, .01)["probabilities"]["win_21_plus"] == pytest.approx(1)


PAGE = """<table id="player_table"><tr><th>Round</th><th>Game</th><th>MP</th><th>PTS</th><th>TR</th></tr>
<tr><td>2</td><td>vs Partizan Belgrade</td><td>29:12</td><td>29</td><td>4</td></tr>
<tr><td>2</td><td>TOTALS</td><td>442:09</td><td>315</td><td>96</td></tr></table>
<table id="fantasy_stats"><tr><th>Round</th><th>Game</th><th>Vs PG</th>{x}<th>Ranking</th><th>Result</th>
<th>Score</th><th>Average</th><th>Value</th><th>Change</th></tr>
<tr><td>2</td><td>vs Partizan Belgrade</td><td>-0.68</td>{y}<td>33</td><td>W</td><td>36.3</td><td>15</td>
<td>13.7</td><td>+0.9</td></tr></table>"""


@pytest.mark.parametrize("x,y,pos", [("", "", "PG"), ("<th>Vs SG</th>", "<td>+1.81</td>", "PG/SG")])
def test_parser_handles_totals_row_and_two_positions(x, y, pos):
    r, = parse_player(BeautifulSoup(PAGE.format(x=x, y=y), "lxml"), "BS1", "A B", 2026)
    assert (r["pir"], r["fantasy"], r["price_after"], r["pos"], r["opp"]) == (33, 36.3, 13.7, pos, "PAR")
    assert r["minutes"] == pytest.approx(29.2)


def test_names_and_clubs():
    assert names_match("D. Karutasu", "Karutasu Darius")
    assert names_match("HORTON TUCKER, TALEN".replace(",", ""), "Horton Tucker Talen")
    assert not names_match("Omari Moore", "Moore Wendell")
    assert club_code("LDLC ASVEL Villeurbanne") == "ASV" and club_code("Maccabi Rapyd Tel Aviv") == "MAC"
    assert club_code("Hapoel IBI Tel Aviv") == "HTA" and club_code("Bar\u00e7a") == "FCB"


def test_auto_availability_separates_health_from_role():
    p = pd.DataFrame(dict(player_id=["1", "2", "3"], name=["Aa Bb", "Cc Dd", "Ee Ff"], club="PAR"))
    inj = pd.DataFrame(dict(source="BasketNews", club="PAR", player=["Bb Aa", "Dd Cc", "Ff Ee"],
                            status=["Out", "Doubtful", "Doubtful"],
                            comment=["knee", "DNP in Rounds 1-18 (coach's decision)", "ankle injury"]))
    s, _, un = auto_availability(p, inj)
    assert s == {"1": "Out", "2": "Not listed as injured", "3": "Unresolved"} and not un


def test_nickname_and_transfer_still_matched():
    p = pd.DataFrame(dict(player_id=["1", "2"], name=["Reuvers Nathan", "Baldwin Kamar"], club=["VAL", "BAY"]))
    inj = pd.DataFrame(dict(source="BasketNews", club=["VAL", "MAC"], player=["Nate Reuvers", "Kamar Baldwin"],
                            status=["Out", "Game-time"], comment=["", ""]))
    s, why, un = auto_availability(p, inj)
    assert s == {"1": "Out", "2": "Unresolved"} and "CLUB CONFLICT" in why["2"] and not un


@pytest.mark.parametrize("status,want", [("Ready", "Listed, available"), ("Expected", "Listed, available"),
                                         ("Questionable", "Unresolved"), ("Game-time", "Unresolved")])
def test_status_labels(status, want):
    p = pd.DataFrame(dict(player_id=["1"], name=["Bacon Dwayne"], club=["DUB"]))
    inj = pd.DataFrame(dict(source=["BasketNews"], club=["DUB"], player=["Dwayne Bacon"], status=[status], comment=["injury"]))
    assert auto_availability(p, inj)[0] == {"1": want}


def test_team_is_read_from_screenshot_names(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(opt, "STATE", tmp_path); monkeypatch.setattr(opt, "round_dir", lambda r: tmp_path)
    (tmp_path / "teams").mkdir()
    pd.DataFrame(dict(player_id=["BS1", "BS2", "BS3"], name=["Jones Chris", "Jones Carlik", "Jones Tyrique"], club=["CZT", "PAR", "OLY"],
                      group=["G", "G", "C"], list_price=[13.7, 16.4, 11.1])).to_csv(tmp_path / "players.csv", index=False)
    pd.DataFrame(dict(club=["CZT"], split=["All"], coach_list_price=[7.1])).to_csv(tmp_path / "coaches.csv", index=False)
    f = tmp_path / "teams" / "t.json"
    a = [dict(name="Jones", club="CZV", group="G"), dict(name="Navarro", club="CZV", group="HC", sell=7.0)]
    f.write_text(json.dumps(dict(round=20, assets=a)))
    t = opt.load_team("t")
    assert [x["id"] for x in t["assets"]] == ["BS1", "HC_CZT"] and [x["sell"] for x in t["assets"]] == [13.7, 7.0]
    assert t["cash"] == 0 and len(t["estimated"]) == 2
    a[0]["club"] = "MIL"
    f.write_text(json.dumps(dict(round=20, assets=a)))
    with pytest.raises(SystemExit, match="Jones Chris"):
        opt.load_team("t")


def test_minutes_estimate_uses_recent_minutes_and_missing_teammates():
    from score import estimate_minutes
    ids = ["A", "B", "C"]  # A and B are guards at one club; C is a forward there
    hist = pd.DataFrame([dict(player_id=i, round=r, minutes=(30 if i == "A" and r > 5 else 24)) for i in ids for r in range(1, 11)])
    k = hist.groupby("player_id")
    p = pd.DataFrame(dict(club="X", group=["G", "G", "F"], games=10, availability="Cleared", exp_team_margin=0.0,
                          season_minutes=k.minutes.mean(), last_round_played=10), index=ids)
    fx = pd.DataFrame([dict(round=r, home="X", away="Y", played=r < 11) for r in range(1, 12)])
    base, _, own0 = estimate_minutes(p, k, fx, 11)
    assert 27 < base["A"] < 30 and base["C"] == pytest.approx(24, abs=.5)
    p.loc["B", "availability"] = "Out"
    out, newly, own1 = estimate_minutes(p, k, fx, 11)
    assert own1["A"] == pytest.approx(own0["A"])  # the teammate has his own light
    assert newly["A"] == 24 and newly["C"] == 0
    assert out["A"] > base["A"] + 1.5 and out["C"] == pytest.approx(base["C"])


def test_scorecard_lights():
    from score import card_text, points_allowed, scorecard
    s = lambda *v: pd.Series(v, dtype=float)
    c = scorecard(s(2, -2, 0), s(24, 0, 0), s(2, -2, 0), s(6, -6, np.nan), s(9, -9, 1), s(1, 0, .5))
    assert c.card_net.tolist() == [5, -4, 0] and c.card_green.tolist() == [5, 0, 0]  # weak defense counts once
    home_only = scorecard(s(0), s(0), s(0), s(0), s(5), s(1))
    assert home_only.margin[0] == 0 and home_only.venue[0] == 1  # favored only because of home advantage
    mixed = scorecard(s(0), s(0), s(2), s(-6), s(0), s(.5))
    assert mixed.defence[0] == 0
    assert card_text(c.iloc[0]).startswith("5 green: minutes rising, teammate out") and card_text(c.iloc[2]) == ""
    assert card_text(c.iloc[1]).startswith("4 red: minutes falling") and "away" in card_text(c.iloc[1])
    g = pd.DataFrame([dict(round=r, home="A", away="B", home_score=100, away_score=80, played=r < 6) for r in range(1, 8)])
    assert points_allowed(g, 9) == {"A": -10, "B": 10} and points_allowed(g, 3) == {}


def test_late_round_is_filled_from_official_box():
    from score import fill_from_official
    hist = pd.DataFrame(dict(player_id=["1"], name=["Wright Moses"], pos=["C"], group=["C"], round=[18], minutes=[30.0], fantasy=[23.1]))
    pl = pd.DataFrame(dict(player_id=["1", "2"], name=["Wright Moses", "Hifi Nadir"], club=["MIL", "PRS"], group=["C", "G"]))
    box = pd.DataFrame(dict(round=[19, 19], club=["MIL", "PRS"], official_name=["WRIGHT, MOSES", "HIFI, NADIR"], minutes=[30.2, 25.0], pir=[26, 10]))
    fx = pd.DataFrame(dict(round=[19], home=["MIL"], away=["PRS"], home_score=[103], away_score=[94], played=[True]))
    h, new, miss = fill_from_official(hist, pl, box, fx, 20)
    assert new == [19] and not miss and h[h["round"] == 19].fantasy.tolist() == [28.6, 10.0] and h.iloc[1].opp == "PRS"
    assert fill_from_official(hist, pl, box, fx.assign(played=False), 20)[1] == []


@pytest.mark.parametrize("applies,comment,want", [
    ("Round 19", "Not included in 12-man roster (coach's decision)", "Not listed as injured"), ("Round 19", "DNP in Round 18 (toe injury)", "Unresolved"),
    ("Round 19", "Underwent surgery, out indefinitely", "Out"), ("Round 20", "Not included (coach's decision)", "Out")])
def test_out_for_an_earlier_round(applies, comment, want):
    p = pd.DataFrame(dict(player_id=["1"], name=["Brissett Oshae"], club=["MAC"]))
    inj = pd.DataFrame(dict(source=["BasketNews"], club=["MAC"], player=["O'Shae Brissett"], status=["Out"], applies=[applies], comment=[comment]))
    assert auto_availability(p, inj, 20)[0] == {"1": want}


def test_domestic_schedule_and_notes():
    from fetch_data import parse_games
    from score import domestic_notes
    row = "<tr class='new_games_list'><td>{}</td><td>{}</td><td>RS</td><td>-</td><td>{}</td><td>{}</td></tr>"
    html = "<table>" + row.format("Dec.20,2026 Dec.20,26", "Italy", "Venezia - Milano", "85-90") + row.format("Dec.23,2026", "Euroleague", "Milano - Paris", "103-94") \
        + row.format("Dec.27,2026", "Italy", "Milano - Roma", "History") + "</table>"
    g = parse_games(BeautifulSoup(html, "lxml"), "MIL")
    assert [(x["date"], x["played"]) for x in g] == [("2026-12-20", True), ("2026-12-27", False)]
    p = pd.DataFrame(dict(player_id=["1", "2"], name=["Wright Moses", "Ricci Giampaolo"], club="MIL"))
    inj = pd.DataFrame(dict(source=["BasketNews"], club=["MIL"], player=["Moses Wright"], comment=["Fine. DNP in the domestic league (12.20)"]))
    fx = pd.DataFrame(dict(round=[20], home=["VIR"], away=["MIL"], local_date=["2026-12-30"]))
    n = domestic_notes(p, pd.DataFrame(g), inj, fx, 20, pd.Timestamp("2026-12-23"))
    assert "last 20 Dec" in n[0] and "3 days before Round 20" in n[0] and "Reported: DNP in the domestic league" in n[0] and "Reported" not in n[1]


@pytest.mark.parametrize("text,want", [
    ("Leandro Bolmaro suffered a concussion in the game vs Paris", "Unresolved"), ("Devin Booker is out for three to four weeks", "Out"),
    ("Nigel Hayes-Davis was ruled out for Round 18", "Unresolved"), ("Jared Butler left the club on Monday", "Unresolved"),
    ("Alec Peters returned to action in Round 17", "Good news"), ("Semi Ojeleye was not be available for Round 17", "Mention"),
    ("Derek Willis returned to Belgrade", "Mention"), ("Mike James suffered an Achilles injury that will sideline him for seven to nine months", "Out")])
def test_news_wording(text, want):
    from news import effect_of
    assert effect_of(text, rnd=20) == want


def test_news_is_about_the_right_player_and_time():
    from news import decide, match
    p = pd.DataFrame(dict(player_id=["1", "2"], name=["Wright Moses", "Bolmaro Leandro"], club="MIL", group=["C", "G"]))
    now = pd.Timestamp("2026-12-24", tz="UTC")
    n = pd.DataFrame(dict(source="X", published=["2026-12-23T21:00:00+00:00"] * 2, tags="", link=["a", "b"],
                          title=["Milan win again", "Leandro Bolmaro suffered a concussion"],
                          body=["Milan won despite Bolmaro injury with Moses Wright in form.", "Moses Wright scored 26."]))
    f = match(n, p, {}, now, 20)
    assert decide(f)[0] == {"2": "Unresolved"}  # "despite Bolmaro injury" must not hurt Wright
    played = match(n, p, {"2": pd.Timestamp("2026-12-23T22:00:00", tz="UTC")}, now, 20)
    assert decide(played)[0] == {}
    back = pd.concat([n, n.iloc[[1]].assign(published="2026-12-23T23:00:00+00:00", link="c", title="Leandro Bolmaro returned to training")])
    assert decide(match(back, p, {}, now, 20))[0] == {}


def test_owned_player_who_is_out_gets_sold(tmp_path, monkeypatch):
    monkeypatch.setattr(opt, "round_dir", lambda r: tmp_path)
    p = make_pool((6, 6, 4, 2), seed=4)
    s = p[p.group != "HC"].assign(player_id=lambda x: x.id, price=lambda x: x.cost, central_n=lambda x: x.proj, central_adj=lambda x: x.proj, floor_n=2.0, dispersion=8.0,
                                  central_n1=10.0, score=50.0, availability="Cleared", defaults="", buy_eligible=True, full_eligible=True, captain_eligible=True)
    own = ["G0", "G1", "G2", "G3", "F0", "F1", "F2", "F3", "C0", "C1"]
    s.loc[s.player_id == "G0", ["central_n", "availability", "buy_eligible", "full_eligible", "captain_eligible"]] = [30.0, "Out", False, False, False]
    s.to_csv(tmp_path / "scores.csv", index=False)
    pd.DataFrame(dict(club=["K1", "K2"], turn="T1", price=5.0, price_status="Verified live", expected=8.0, negative_part=-1.0, expected_n1=5.0, basis="x")).to_csv(tmp_path / "coach_scores.csv", index=False)
    cost = dict(zip(s.player_id, s.price))
    team = dict(cash=0, assets=[dict(id=i, group=i[0], sell=cost[i]) for i in own] + [dict(id="HC_K1", group="HC", sell=5.0)])
    pool = opt.load_pool(20, team)
    assert pool.proj[pool.id == "G0"].iloc[0] == 0
    best = opt.solve(pool, sum(a["sell"] for a in team["assets"]) + 5, 1)
    assert "G0" not in set(best.id)


def test_many_articles_give_one_verdict():
    from news import decide
    f = pd.DataFrame([dict(player_id="1", effect="Unresolved", source=x, published=f"2026-12-23T2{i}:00:00+00:00", title="same injury") for i, x in enumerate("ABC")])
    status, why = decide(f)
    assert status == {"1": "Unresolved"} and len(why) == 1


def test_blank_prices_are_estimated(tmp_path, monkeypatch):
    import json
    import fetch_data as fd
    assert fd.next_price(12.5, 29.7) == 13.1 and fd.next_price(7.9, 23.1) == 8.5  # published by EuroLeague, 23 Dec 2026
    monkeypatch.setattr(fd, "STATE", tmp_path / "state")
    (tmp_path / "scripts").mkdir(); (tmp_path / "state" / "history").mkdir(parents=True)
    (tmp_path / "scripts" / "model_params.json").write_text((Path(fd.__file__).parent / "model_params.json").read_text(encoding="utf-8"), encoding="utf-8")
    s = RULES["season"]
    pd.DataFrame(dict(player_id=["1"], round=[19], minutes=[25.0], fantasy=[29.7])).to_csv(tmp_path / "state" / "history" / f"players_{s}.csv", index=False)
    old, new = (tmp_path / "state" / "rounds" / f"{s}_R{r}" for r in (19, 20))
    for d, price, coach in ((old, 12.5, 7.1), (new, None, None)):
        d.mkdir(parents=True)
        pd.DataFrame(dict(player_id=["1", "2"], list_price=[price, price])).to_csv(d / "players.csv", index=False)
        pd.DataFrame(dict(club=["CZT"], split=["All"], coach_list_price=[coach])).to_csv(d / "coaches.csv", index=False)
    (old / "snapshot.json").write_text(json.dumps(dict(matchup_through_round=18)))
    assert "estimated" in fd.fill_prices(new)
    assert pd.read_csv(new / "players.csv").list_price.tolist() == [13.1, 12.5]  # the second did not play
    assert pd.read_csv(new / "coaches.csv").coach_list_price.tolist() == [7.1] and fd.fill_prices(new) is None


def test_trade_labels():
    import recommend as rec
    slots = dict(can_buy=True, can_full=True, can_captain=True, known=False, floor=2.0, price_status="x", club="K")
    rows = [("G", 20), ("G", 18), ("G", 16), ("G", 4), ("F", 15), ("F", 14), ("F", 5), ("F", 3), ("C", 12), ("C", 6)]
    p = pd.DataFrame([dict(id=f"p{i}", name=f"p{i}", group=g, proj=float(x), cost=5.0, owned=False, **slots) for i, (g, x) in enumerate(rows)]
                     + [dict(id="hc", name="hc", group="HC", proj=8.0, cost=5.0, owned=False, **{**slots, "can_full": False, "can_captain": False})])
    old = [dict(id="star_out", group="G", proj=10.0, cost=5.0), dict(id="bench_out", group="F", proj=2.0, cost=5.0), dict(id="rich_out", group="F", proj=6.0, cost=12.0)]
    pool = pd.concat([p, pd.DataFrame([dict(name=x["id"], owned=True, **{**slots, **x}) for x in old])], ignore_index=True)
    best = opt.solve(p, 1000, 11)
    row = lambda i: pool[pool.id == i].iloc[0].to_dict()
    assert rec.label(row("star_out"), row("p0"), best, pool, 0)[0] == "Main upgrade"
    assert rec.label(row("bench_out"), row("p7"), best, pool, 0)[0] == "Minor, optional"
    assert rec.label(row("rich_out"), row("p6"), best, pool, 0)[0] == "Pays for another trade"


def test_form_watch():
    hot = form_watch([10] * 8 + [24, 22, 26], [20] * 8 + [25] * 3)
    assert hot[0] == "HOT RUN" and hot[1:] == pytest.approx((10, 24, 5))
    assert form_watch([20] * 8 + [8, 8], [25] * 10)[0] == "COLD DIP"
    assert form_watch([20] * 8 + [18, 25, 21], [25] * 11)[0] == ""
    assert form_watch([3, 4, 24, 25], [20] * 4)[0] == ""  # no established level yet


def test_schedule_check_stops_on_missing_club():
    clubs = [f"K{i}" for i in range(20)]
    fx = pd.DataFrame([dict(round=r, home=clubs[i], away=clubs[i + 1], turn="T1", neutral=False)
                       for r in (1, 2) for i in range(0, 20, 2)])
    assert check_schedule(fx, 1).path.eq("Home/Home").sum() == 10
    with pytest.raises(SystemExit):
        check_schedule(fx.iloc[1:], 1)


def package(price_status="Verified live"):
    pool = make_pool((4, 4, 2, 1), seed=2)
    pool["club"] = [f"K{i}" for i in range(11)]
    pool["turn"] = ["T1", "T2"] * 5 + ["T1"]
    pool["owned"] = pool.id != "G0"
    pool.loc[pool.id == "G0", "price_status"] = price_status
    t = opt.solve(pool, 1000, 1)
    scores = pool[pool.group != "HC"].rename(columns={"id": "player_id"}).assign(availability="Cleared")
    ev = pd.DataFrame(dict(player_id=scores.player_id, domestic_status="Checked — no qualifying recent domestic game occurred"))
    cost = dict(zip(pool.id, pool.cost))
    assets = [dict(id=i, group=g, sell=cost[i]) for i, g in zip(pool.id, pool.group) if i != "G0"]
    assets.append(dict(id="GX", group="G", sell=cost["G0"]))
    team = dict(cash=0.0, assets=assets)
    return dict(roster=t.to_dict("records"), capacity=1000), scores, team, ev


def test_validator_certifies_clean_package():
    pkg, s, team, ev = package()
    res = validate(pkg, s, team, ev, 4)
    assert verdict(res) == "CERTIFIED", res


def test_validator_blocks_or_downgrades():
    pkg, s, team, ev = package("Screening estimate")
    assert verdict(validate(pkg, s, team, ev, 4)) == "PROVISIONAL"
    pkg, s, team, ev = package()
    assert verdict(validate(pkg, s, team, None, 4)) == "PROVISIONAL"
    assert verdict(validate(pkg, s, team, ev, 0)) == "FAIL"
    over = dict(team, cash=-0.1)
    assert verdict(validate(pkg, s, over, ev, 4)) == "FAIL"
    for status in ("Out", "Unresolved"):
        bad = s.assign(availability=np.where(s.player_id == "G0", status, "Cleared"))
        assert verdict(validate(pkg, bad, team, ev, 4)) == "FAIL"
    cap = next(x for x in pkg["roster"] if x["captain"]); cap["captain"] = False
    next(x for x in pkg["roster"] if x["slot"] == "Bench")["captain"] = True
    assert verdict(validate(pkg, s, team, ev, 4)) == "FAIL"


def test_rules_file_is_complete():
    assert RULES["captain_multiplier"] == 2 and sum(RULES["roster"].values()) == 11


def test_two_games_do_not_make_a_star():
    from score import blend_with_price
    s = lambda *x: pd.Series(x, dtype=float)
    # 20.3 average after 2 games at a price of 9.4, and the same average after 4 games at a price of 18.
    cheap, star = blend_with_price(s(20.3, 20.3), s(2, 4), s(9.4, 18.0), s(20, 25), s(20, 25))
    assert 11 < cheap < 13 and star > 19
    assert blend_with_price(s(10), s(2), s(9.4), s(10), s(20))[0] < blend_with_price(s(20), s(2), s(9.4), s(20), s(20))[0]


def test_shared_players_are_counted_and_can_be_limited():
    import recommend as rec
    rows = [dict(id=f"{g}{i}", name=f"{g}{i}", group=g, club=f"C{i}", cost=5.0, proj=20.0 - i, floor=5.0, sd=5.0, owned=i < n,
                 can_buy=True, can_full=g != "HC", can_captain=g != "HC", known=False, turn="T1")
            for g, n in RULES["roster"].items() for i in range(n + 3)]
    pool = pd.DataFrame(rows)
    ids = list(pool[pool.owned].id)
    res = dict(pool=pool, capacity=100.0, limit=11, ids=ids, best=opt.solve(pool, 100.0, 11))
    first_team = [i for i in ids if not i.startswith("HC")]
    loss = lambda k: opt.team_points(res["best"]) - opt.team_points(opt.solve(pool, 100.0, 11, shared=(first_team, k)))
    k = rec.fewest_shared(res, first_team)
    assert loss(k) <= rec.BIG < loss(k - 1)
    text = " ".join(rec.shared_lines(res, "Team 1", first_team))
    assert "10 of 10" in text and "Sharing 9 would cost another" in text
    alt = opt.solve(pool, 100.0, 11, shared=(first_team, 4))
    assert alt.id.isin(first_team).sum() == 4
    text = " ".join(rec.shared_lines({**res, "best": alt}, "Team 1", first_team, free=res["best"]))
    assert "already keep the teams different" in text and "share 10 players" in text
    assert "isn't possible" in " ".join(rec.shared_lines({**res, "limit": 0}, "Team 1", first_team))


def test_news_works_when_a_club_has_no_injury_news():
    import recommend as rec
    p = pd.DataFrame([dict(id="A", group="G", known=False)])
    s = {"A": dict(name="Doe John", club="PAR", group="G", central_n=10.0, news_effect=None)}
    news = pd.DataFrame([dict(player_id="Z", club="OLY", name="Other", group="G", effect="Mention", published="2026-12-24", title="x", link="", source="S", says="")])
    assert rec.news_lines(dict(best=p, pool=p, ids=["A"]), s, news, 20) == []


def test_same_first_captain_is_reported_with_the_cheapest_change():
    import recommend as rec
    k = lambda first, best, alt, pts: dict(captain=dict(first=first, fallback="F", expected_captain_score=best),
                                           captain_alternative=dict(first=alt, fallback="F2", expected_captain_score=pts))
    a, b = k("Maledon", 27.5, "Tubelis", 24.7), k("Maledon", 27.8, "Jones", 26.4)
    text = rec.same_captain(a, b, "Team 1")[0]
    assert "in Team 1, start with Jones" in text and "1.4" in text
    assert rec.same_captain(a, k("Jones", 27.8, "X", 1.0), "Team 1") == [] == rec.same_captain({}, b, "Team 1")


def test_captain_plan_can_exclude_a_first_captain():
    t = pd.DataFrame([dict(name=n, slot="Starter", can_captain=True, known=False, turn=u, proj=p, sd=6.0)
                      for n, u, p in (("A", "T1", 23), ("B", "T1", 21), ("C", "T2", 24))])
    assert opt.captain_plan(t)["first"] == "A" and opt.captain_plan(t, "A")["first"] == "B"


def fixtures_with_a_moved_game():
    """Rounds 1 to 3 a week apart; one Round 2 game is played after Round 3."""
    day = {1: "2027-01-05", 2: "2027-01-12", 3: "2027-01-19"}
    rows = [dict(round=r, utc=f"{d}T18:00:00Z", local_date=d, home=f"H{i}", away=f"A{i}", played=r < 3) for r, d in day.items() for i in range(4)]
    rows[4].update(utc="2027-01-26T18:00:00Z", local_date="2027-01-26", played=False)
    return pd.DataFrame(rows)


def test_a_moved_game_does_not_hold_up_the_next_round():
    from build_packs import next_round
    from common import moved_games
    fx = fixtures_with_a_moved_game()
    assert list(fx[moved_games(fx)].home) == ["H0"]
    assert next_round(fx) == (3, True, 1)
    early = fx.assign(played=False)
    early.loc[4, ["utc", "played"]] = ["2027-01-02T18:00:00Z", True]  # brought forward and already played
    assert next_round(early)[0] == 1


def test_round_notes_name_what_is_special(monkeypatch):
    import recommend as rec
    fx = fixtures_with_a_moved_game()
    monkeypatch.setitem(RULES, "unlimited_trade_rounds", [2]); monkeypatch.setitem(RULES, "retest_after_rounds", [2])
    text = " ".join(rec.round_notes(2, fx, 4))
    assert "Unlimited trades" in text and "used only 4" in text and "H0 - A0 is on 2027-01-26" in text and "retest" not in text.lower()
    text = " ".join(rec.round_notes(3, fx))
    assert "Last round" in text and "retest is due" in text and "Moved" not in text and "Short break" not in text
    assert rec.round_notes(1, fx) == []


def test_names_for_keep_and_avoid():
    import recommend as rec
    pool = pd.DataFrame(dict(id=["1", "2", "HC_OLY"], name=["Jones Carlik", "Jones Chris", "Coach OLY"]))
    assert rec.find_ids("carlik jones, Coach OLY", pool) == "1,HC_OLY" and rec.find_ids(None, pool) is None
    with pytest.raises(SystemExit):
        rec.find_ids("Jones", pool)


def test_retest_needs_every_season_and_a_clear_range():
    from retest import judge
    ix = pd.MultiIndex.from_product([[2025, 2026, 2027], range(7, 31)], names=["season", "round"])
    rng = np.random.default_rng(0)
    assert judge(pd.Series(5 + rng.normal(0, 5, len(ix)), ix))[4]
    assert not judge(pd.Series(rng.normal(0.2, 15, len(ix)), ix))[4]
    one_bad = pd.Series(8.0, ix); one_bad.loc[2026] = -1.0
    assert not judge(one_bad)[4]


def test_trades_and_cash_from_an_older_round_are_ignored(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(opt, "STATE", tmp_path); monkeypatch.setattr(opt, "round_dir", lambda r: tmp_path)
    monkeypatch.setitem(RULES, "unlimited_trade_rounds", [23])
    (tmp_path / "teams").mkdir()
    (tmp_path / "teams/x.json").write_text(json.dumps(dict(round=20, cash=3.0, trades_left=4, assets=[])))
    pd.DataFrame(dict(player_id=["a"], name=["A"], club=["PAR"], group=["G"], list_price=[5.0])).to_csv(tmp_path / "players.csv")
    pd.DataFrame(dict(split=["All"], club=["PAR"], coach_list_price=[5.0])).to_csv(tmp_path / "coaches.csv")
    old, now = opt.load_team("x", 23), opt.load_team("x", 20)
    assert opt.trade_limit(old, 23) == 11 and old["cash"] == 0 and old["old_round"] == 20
    assert opt.trade_limit(now, 20) == 4 and now["cash"] == 3.0 and "old_round" not in now
