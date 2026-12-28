"""Between-turn maths: lineup break-evens, captain switches, and coach expected points.

  py scripts/turns.py breakeven --played-score 16
  py scripts/turns.py captain --score 18 --mean 21 --sd 9
  py scripts/turns.py coach --spread 6.5 [--sd 12.5]      spread = expected winning margin
"""
import argparse
from math import erf, exp, pi, sqrt

from common import RULES


def cdf(z):
    return 0.5 * (1 + erf(z / sqrt(2)))


def pdf(z):
    return exp(-z * z / 2) / sqrt(2 * pi)


def swap_breakeven(played_score):
    """Score an unplayed 50% player must beat to justify taking a 100% slot from a completed score.

    keep = S + 0.5B, switch = 0.5S + B, so the break-even is B = S.
    """
    return played_score


def captain_switch(score, mean, sd):
    """Compare a known captain score with an unplayed alternative (gain per extra multiple)."""
    p = 1 - cdf((score - mean) / sd)
    z = (mean - score) / sd
    upside = (mean - score) * cdf(z) + sd * pdf(z)
    downside = upside - (mean - score)
    gap = mean - score
    if abs(gap) < 0.05 * sd:
        verdict = "True 50/50 decision"
    elif gap > 0:
        verdict = "Switch clearly" if gap > 0.35 * sd else "Lean switch"
    else:
        verdict = "Keep clearly" if -gap > 0.35 * sd else "Lean keep"
    return dict(p_beats=p, expected_gain=gap, avg_upside=upside, avg_downside=downside, verdict=verdict)


def captain_option(mean_first, sd_first, mean_later):
    """Expected captain score when you see the first result, then may switch to a later player."""
    if sd_first <= 0:
        return max(mean_first, mean_later)
    z = (mean_later - mean_first) / sd_first
    return mean_later * cdf(z) + mean_first * (1 - cdf(z)) + sd_first * pdf(z)


def coach_buckets(margin, sd):
    """Probabilities for the six official margin buckets. Games cannot be tied."""
    def between(lo, hi):
        return cdf((hi - margin) / sd) - cdf((lo - margin) / sd)
    p = {
        "win_21_plus": 1 - cdf((20.5 - margin) / sd),
        "win_11_20": between(10.5, 20.5),
        "win_1_10_or_ot": between(0, 10.5),
        "loss_1_10_or_ot": between(-10.5, 0),
        "loss_11_20": between(-20.5, -10.5),
        "loss_21_plus": cdf((-20.5 - margin) / sd),
    }
    pts = RULES["coach_points"]
    ev = sum(p[k] * pts[k] for k in pts)
    neg = {k: p[k] for k in p if k.startswith("loss")}
    p_neg = sum(neg.values())
    neg_part = sum(neg[k] * pts[k] for k in neg)
    return dict(probabilities=p, expected=ev, p_win=1 - p_neg, p_negative=p_neg,
                p_minus20=p["loss_21_plus"], positive_part=ev - neg_part, negative_part=neg_part,
                shortfall=neg_part / p_neg if p_neg else 0.0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("breakeven"); a.add_argument("--played-score", type=float, required=True)
    a = sub.add_parser("captain")
    for f in ("--score", "--mean", "--sd"):
        a.add_argument(f, type=float, required=True)
    a = sub.add_parser("coach"); a.add_argument("--spread", type=float, required=True)
    a.add_argument("--sd", type=float, default=RULES.get("coach_margin_sd", 12.5))
    n = ap.parse_args()
    if n.cmd == "breakeven":
        print(f"The unplayed player must score more than {swap_breakeven(n.played_score):.1f}")
    elif n.cmd == "captain":
        for k, v in captain_switch(n.score, n.mean, n.sd).items():
            print(f"{k:15} {v if isinstance(v, str) else round(v, 2)}")
    else:
        r = coach_buckets(n.spread, n.sd)
        for k, v in r.pop("probabilities").items():
            print(f"{k:18} {v:6.1%}")
        for k, v in r.items():
            print(f"{k:18} {v:6.2f}")
