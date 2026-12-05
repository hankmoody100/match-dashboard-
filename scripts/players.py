"""Spielerwerte der Top-5-Ligen (Understat): Tore, xG, Schüsse, Minuten, Gelbe Karten, dazu die letzten Spiele
der torgefährlichsten Spieler (für „Lauf“: Tore in den letzten 5 Spielen, Serie mit Tor).
Saisonwerte alle 12 Stunden, Spielerverläufe für bis zu 160 Spieler einmal täglich. Ergebnis: data/players.json
"""
import codecs
import datetime as dt
import json
import re
import time
from pathlib import Path

import requests

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
LEAGUES = {"EPL": "E0", "Bundesliga": "D1", "La_liga": "SP1", "Serie_A": "I1", "Ligue_1": "F1"}
KEEP = ("id", "player_name", "team_title", "games", "time", "goals", "xG", "npxG", "npg", "shots", "assists", "xA", "key_passes",
        "yellow_cards", "red_cards", "position")
LOG_BUDGET = 160


def log(*a):
    print("[Spieler]", *a, flush=True)


def _xhr(path, referer):
    r = requests.get(f"https://understat.com/{path}", headers={**UA, "X-Requested-With": "XMLHttpRequest", "Referer": referer}, timeout=30)
    t = r.text.strip()
    return r.json() if r.ok and t[:1] in "{[" else None


def _page(url, var):
    r = requests.get(url, headers=UA, timeout=30)
    m = re.search(var + r"\s*=\s*JSON\.parse\('(.+?)'\)", r.text)
    return json.loads(codecs.decode(m.group(1), "unicode_escape")) if m else None


def season_year(now):
    return now.year if now.month >= 7 else now.year - 1


def fetch_players(lg, year):
    url = f"https://understat.com/league/{lg}/{year}"
    try:
        j = _xhr(f"getLeagueData/{lg}/{year}", url)
        if j and j.get("players"):
            return j["players"]
    except Exception as e:
        log(f"{lg} Schnittstelle: {e}")
    try:
        return _page(url, "playersData") or []
    except Exception as e:
        log(f"{lg} Seite: {e}")
        return []


def fetch_matches(pid):
    url = f"https://understat.com/player/{pid}"
    try:
        j = _xhr(f"getPlayerData/{pid}", url)
        if j and j.get("matches"):
            return j["matches"]
    except Exception:
        pass
    try:
        return _page(url, "matchesData") or []
    except Exception:
        return []


def run(data_dir, now, hours_since, force=False):
    path = Path(data_dir) / "players.json"
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        old = {}
    if not force and hours_since(old.get("t")) < 12:
        return old
    year = season_year(now)
    out = {"t": now.isoformat(timespec="minutes"), "season": year, "leagues": {}, "form": old.get("form", {})}
    for lg, code in LEAGUES.items():
        ps = fetch_players(lg, year)
        rows = []
        for p in ps:
            rows.append({k: p.get(k) for k in KEEP})
        out["leagues"][code] = rows
        log(f"{lg}: {len(rows)} Spieler")
        time.sleep(0.6)
    # Verlauf der torgefährlichsten Spieler (einmal täglich)
    if force or hours_since(old.get("form_t")) >= 20:
        cands = []
        for code, rows in out["leagues"].items():
            for p in rows:
                try:
                    t = float(p.get("time") or 0); xg = float(p.get("npxG") or 0) + float(p.get("xG") or 0) * 0
                except ValueError:
                    continue
                if t >= 270:
                    cands.append((xg / t * 90, p["id"]))
        cands.sort(reverse=True)
        form, n = {}, 0
        for _, pid in cands[:LOG_BUDGET]:
            ms = fetch_matches(pid)
            n += 1
            ms = sorted([m for m in ms if str(m.get("season")) == str(year)], key=lambda m: m.get("date", ""))[-8:]
            if ms:
                form[pid] = [[m.get("date", "")[:10], int(m.get("goals") or 0), round(float(m.get("xG") or 0), 2), int(m.get("shots") or 0),
                              int(m.get("time") or 0), int(m.get("yellow") or 0)] for m in ms]
            time.sleep(0.25)
        if form:
            out["form"], out["form_t"] = form, now.isoformat(timespec="minutes")
        log(f"Verläufe: {len(form)} von {n} Spielern")
    else:
        out["form_t"] = old.get("form_t")
    if any(out["leagues"].values()):
        path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out
