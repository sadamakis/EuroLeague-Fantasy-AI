"""Shared helpers: web session, paths, names, game rules."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
RULES = json.loads((Path(__file__).parent / "game_rules.json").read_text(encoding="utf-8-sig"))
BS = "https://www.basketstories.net/datacenter/"
API = "https://api-live.euroleague.net/v2/competitions/E/seasons/"
BASKETNEWS = "https://basketnews.com/news-212393-euroleague-injury-report-updated.html"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "Chrome/126.0 Safari/537.36")

# official API code: (BasketStories code, names used across sources)
CLUBS = {
    "BAR": ("FCB", ["Barcelona", "Barca"]),
    "PAR": ("PAR", ["Partizan"]),
    "OLY": ("OLY", ["Olympiacos"]),
    "PAM": ("VAL", ["Valencia"]),
    "BES": ("BES", ["Besiktas"]),
    "VIR": ("VIR", ["Virtus", "Bologna"]),
    "DUB": ("DUB", ["Dubai"]),
    "ASV": ("ASV", ["ASVEL", "Villeurbanne"]),
    "PRS": ("PRS", ["Paris"]),
    "MUN": ("BAY", ["Bayern"]),
    "PAN": ("PAO", ["Panathinaikos"]),
    "MAD": ("RMB", ["Real Madrid"]),
    "TEL": ("MAC", ["Maccabi"]),
    "BAS": ("BKN", ["Baskonia"]),
    "RED": ("CZT", ["Crvena", "Zvezda", "Red Star"]),
    "MIL": ("MIL", ["Milan"]),
    "IST": ("EFS", ["Efes"]),
    "HTA": ("HTA", ["Hapoel"]),
    "ZAL": ("ZAL", ["Zalgiris"]),
    "ULK": ("FNB", ["Fenerbahce"]),
}
API_TO_CLUB = {k: v[0] for k, v in CLUBS.items()}


# Codes the Fantasy game prints on shirts, where they differ from ours. Add more as they are seen.
GAME_CODES = {"FBT": "FNB", "CZV": "CZT", "KBA": "BKN", "PBB": "PRS", "VBC": "VAL"}


def fold(text):
    """Lower-case and strip accents, for name matching."""
    text = unicodedata.normalize("NFKD", str(text))
    return "".join(c for c in text if not unicodedata.combining(c)).lower().strip()


def club_code(name):
    """Map any source's club name or code to the BasketStories code, or None."""
    raw = str(name).strip()
    raw = GAME_CODES.get(raw.upper(), raw)
    if raw in {v[0] for v in CLUBS.values()}:
        return raw
    low = fold(raw)
    for bs, names in CLUBS.values():
        if any(fold(n) in low for n in names):
            return bs
    return None


def moved_games(fx):
    """True for games played more than 3 days away from the rest of their round (postponed or brought forward)."""
    import pandas as pd
    t = pd.to_datetime(fx["utc"], utc=True)
    days = (t - t.min()).dt.total_seconds() / 86400
    return (days - days.groupby(fx["round"]).transform("median")).abs() > 3


def session():
    # Use the operating system's certificate store; never verify=False.
    import truststore
    truststore.inject_into_ssl()
    import requests
    s = requests.Session()
    s.headers["User-Agent"] = UA
    return s


def cell_text(node):
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True))


def num(text, default=None):
    try:
        return float(str(text).replace("+", "").replace("%", "").replace(",", ".").strip())
    except ValueError:
        return default


def round_dir(rnd, season=None):
    return STATE / "rounds" / f"{season or RULES['season']}_R{int(rnd):02d}"
