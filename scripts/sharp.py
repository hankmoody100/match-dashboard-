"""Marktquoten: Pinnacle (schärfster Buchmacher, öffentliche Gast-Schnittstelle) und DraftKings über ESPN.

Pinnacle liefert zugleich einen weltweiten Spielplan für Fußball, Tennis, Basketball, Eishockey, Handball und NFL.
Gespeichert wird je Spiel: Sieg-Quoten (1/X/2 bzw. Heim/Gast), Hauptlinie Über/Unter und Handicap (Dezimalquoten).
Alle 30 Minuten, nur Lesezugriff, wenige Abfragen je Lauf.
"""
import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

import requests

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "application/json"}
PIN = "https://guest.api.arcadia.pinnacle.com/0.1"
SPORTS = {29: "soccer", 33: "tennis", 4: "basketball", 19: "ice-hockey", 18: "handball", 15: "american-football"}
ESPN = [("soccer", s) for s in ("eng.1", "eng.2", "ger.1", "ger.2", "esp.1", "ita.1", "fra.1", "ned.1", "por.1", "aut.1", "sco.1", "bel.1", "tur.1",
                                "usa.1", "mex.1", "bra.1", "arg.1", "uefa.champions", "uefa.europa", "uefa.europa.conf", "eng.fa", "ger.dfb_pokal",
                                "esp.copa_del_rey", "ita.coppa_italia", "fifa.friendly", "uefa.nations")] + \
       [("basketball", "nba"), ("hockey", "nhl"), ("football", "nfl"), ("football", "college-football"), ("basketball", "mens-college-basketball")]
EVERY_MIN = 30
YOUTH = re.compile(r"\b(U\d{2}|Women|Reserves|Youth|Junior|Juniors|Amateur)\b", re.I)


def log(*a):
    print("[Markt]", *a, flush=True)


def dec(am):
    if am is None:
        return None
    am = float(am)
    return round(1 + (am / 100 if am > 0 else 100 / -am), 3)


def toks(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return [t for t in re.sub(r"[^a-z0-9 ]", " ", s).split() if len(t) > 2 and t not in ("fc", "sc", "afc", "cf", "club", "the", "real", "united", "city", "sv", "fk")]


def pinnacle():
    out = []
    for sid, sport in SPORTS.items():
        try:
            r1 = requests.get(f"{PIN}/sports/{sid}/matchups?withSpecials=false", headers=UA, timeout=40)
            r2 = requests.get(f"{PIN}/sports/{sid}/markets/straight?primaryOnly=false", headers=UA, timeout=60)
            mu, mk = r1.json(), r2.json()
            if not isinstance(mk, list):            # Rückfall: nur Hauptmärkte
                r2 = requests.get(f"{PIN}/sports/{sid}/markets/straight?primaryOnly=true", headers=UA, timeout=60)
                mk = r2.json()
        except Exception as e:
            log(f"Pinnacle {sport}: {e}")
            continue
        if not isinstance(mu, list) or not isinstance(mk, list):
            log(f"Pinnacle {sport}: unerwartete Antwort (Status {r1.status_code}/{r2.status_code}): {str(mu if not isinstance(mu, list) else mk)[:160]}")
            continue
        prices = {}
        for m in mk:
            if not isinstance(m, dict) or m.get("period") != 0 or m.get("isAlternate"):
                continue
            prices.setdefault(m["matchupId"], []).append(m)
        n = 0
        for x in mu:
            if not isinstance(x, dict) or x.get("type") != "matchup" or x.get("parentId") or x.get("isLive"):
                continue
            ps = {p.get("alignment"): p.get("name") for p in x.get("participants", [])}
            if not ps.get("home") or not ps.get("away"):
                continue
            lg = x.get("league") or {}
            e = {"sport": sport, "id": x["id"], "start": x["startTime"].replace("Z", "+00:00"), "league": lg.get("name", ""), "group": lg.get("group", ""),
                 "h": ps["home"], "a": ps["away"], "youth": bool(YOUTH.search(lg.get("name", "") + " " + ps["home"] + " " + ps["away"]))}
            for m in prices.get(x["id"], []):
                pr = {p["designation"]: p for p in (m.get("prices") or []) if isinstance(p, dict) and "designation" in p}
                if m["type"] == "moneyline":
                    e["ml"] = [dec((pr.get("home") or {}).get("price")), dec((pr.get("draw") or {}).get("price")), dec((pr.get("away") or {}).get("price"))]
                elif m["type"] == "total" and "over" in pr:
                    e["tot"] = [pr["over"].get("points"), dec(pr["over"].get("price")), dec((pr.get("under") or {}).get("price"))]
                elif m["type"] == "spread" and "home" in pr:
                    e["sp"] = [pr["home"].get("points"), dec(pr["home"].get("price")), dec((pr.get("away") or {}).get("price"))]
            if "ml" in e or "tot" in e:
                out.append(e); n += 1
        log(f"Pinnacle {sport}: {n} Spiele mit Quoten")
    return out


def espn_dk(now):
    out = []
    evs = []
    for sp, lg in ESPN:
        for i in range(2):                          # ESPN schickt Quoten nur bei Abfrage einzelner Tage mit
            d = (now + dt.timedelta(days=i)).strftime("%Y%m%d")
            try:
                j = requests.get(f"https://site.api.espn.com/apis/site/v2/sports/{sp}/{lg}/scoreboard", params={"dates": d, "limit": 300}, timeout=30).json()
                evs += [(lg, ev) for ev in j.get("events", [])]
            except Exception as e:
                log(f"ESPN {lg} {d}: {e}")
    for lg, ev in evs:
        if True:
            c = (ev.get("competitions") or [{}])[0]
            od = (c.get("odds") or [None])[0]
            if not isinstance(od, dict):
                continue
            tm = {t.get("homeAway"): t for t in c.get("competitors", [])}
            if "home" not in tm or "away" not in tm:
                continue
            g = lambda k: od.get(k) if isinstance(od.get(k), dict) else {}
            ml = lambda side: g(f"{side}TeamOdds").get("moneyLine")
            draw = g("drawOdds").get("moneyLine")
            prov = od.get("provider") if isinstance(od.get("provider"), dict) else {}
            out.append({"lg": lg, "start": ev.get("date", "").replace("Z", ":00+00:00") if len(ev.get("date", "")) == 17 else ev.get("date", ""),
                        "h": tm["home"]["team"].get("displayName", ""), "a": tm["away"]["team"].get("displayName", ""),
                        "ml": [dec(ml("home")), dec(draw), dec(ml("away"))], "ou": od.get("overUnder"), "sp": od.get("spread"),
                        "prov": prov.get("name", "DraftKings")})
    log(f"ESPN/DraftKings: {len(out)} Spiele mit Quoten")
    return out


def run(data_dir, now, hours_since):
    path = Path(data_dir) / "sharp.json"
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        old = {}
    if hours_since(old.get("t")) * 60 < EVERY_MIN:
        return old
    pin = pinnacle()
    dk = espn_dk(now)
    data = {"t": now.isoformat(timespec="minutes"), "pin": pin or old.get("pin", []), "dk": dk or old.get("dk", [])}
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return data


def novig(ml):
    """Faire Wahrscheinlichkeiten (Marge herausgerechnet) aus Dezimalquoten."""
    v = [1 / x if x else 0 for x in ml]
    s = sum(v)
    return [x / s for x in v] if s else None


class Index:
    """Schnelle Zuordnung Spiel -> Marktquote über Datum und Namensbestandteile."""
    def __init__(self, events):
        self.by_day = {}
        for e in events:
            d = e["start"][:10]
            self.by_day.setdefault(d, []).append((set(toks(e["h"])), set(toks(e["a"])), e))

    def find(self, start, h, a):
        th, ta = set(toks(h)), set(toks(a))
        if not th or not ta:
            return None, False
        try:
            d0 = dt.date.fromisoformat(start[:10])
        except ValueError:
            return None, False
        try:
            t0 = dt.datetime.fromisoformat(start.replace("Z", "+00:00"))
        except ValueError:
            t0 = None
        best = None
        for d in (d0, d0 - dt.timedelta(days=1), d0 + dt.timedelta(days=1)):
            for xh, xa, e in self.by_day.get(d.isoformat(), []):
                hit = (False if th & xh and ta & xa else True if th & xa and ta & xh else None)
                if hit is None:
                    continue
                try:
                    gap = abs((dt.datetime.fromisoformat(e["start"].replace("Z", "+00:00")) - t0).total_seconds()) / 3600 if t0 else 0
                except (ValueError, TypeError):
                    gap = 0
                if gap <= 14 and (best is None or gap < best[0]):
                    best = (gap, e, hit)
        return (best[1], best[2]) if best else (None, False)


def _pois_over(lam, line):
    import math
    k, p, c = 0, math.exp(-lam), 0.0
    while k <= int(line):
        c += p; k += 1; p *= lam / k
    return 1 - c


def fit_goals(p1, p2, line=None, pover=None):
    """Erwartete Tore (Heim, Gast) aus fairen Marktwahrscheinlichkeiten: Gesamt aus Über/Unter, Aufteilung aus Sieg Heim minus Sieg Gast."""
    import math
    T = 2.6
    if line is not None and pover:
        lo, hi = 0.3, 8.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if _pois_over(mid, line) < pover else (lo, mid)
        T = (lo + hi) / 2
    target = p1 - p2

    def diff(s):
        lh, la = T * s, T * (1 - s)
        a = [math.exp(-lh) * lh ** k / math.factorial(k) for k in range(12)]
        b = [math.exp(-la) * la ** k / math.factorial(k) for k in range(12)]
        w = sum(a[i] * b[j] for i in range(12) for j in range(12) if i > j)
        l = sum(a[i] * b[j] for i in range(12) for j in range(12) if i < j)
        return w - l
    lo, hi = 0.05, 0.95
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if diff(mid) < target else (lo, mid)
    s = (lo + hi) / 2
    return T * s, T * (1 - s)


def market_soccer(e, flip=False):
    """Erwartete Tore und Quoten-Zeile aus einem Pinnacle-Fußballspiel (aus Sicht des Board-Heimteams)."""
    ml = e.get("ml")
    if not ml or not ml[0] or not ml[2]:
        return None
    nv = novig(ml if ml[1] else [ml[0], ml[2]])
    p1, p2 = (nv[0], nv[-1])
    tot = e.get("tot")
    pover = novig([tot[1], tot[2]])[0] if tot and tot[1] and tot[2] else None
    lh, la = fit_goals(p1, p2, tot[0] if tot else None, pover)
    row = [ml[0], ml[1], ml[2], tot[0] if tot else None, tot[1] if tot else None, tot[2] if tot else None]
    if flip:
        lh, la = la, lh
        row = [ml[2], ml[1], ml[0]] + row[3:]
    return lh, la, row
