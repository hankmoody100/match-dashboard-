"""Spielerwerte aus ESPN-Spielberichten: Tore, Schüsse, Schüsse aufs Tor, Fouls, Karten je Spieler und Spiel,
dazu Ecken, Fouls und Karten je Team. Grundlage der Rubrik „Spieler“ (Torschützen mit Lauf, Schüsse, Karten, Ecken).

Ablauf: Spielplan der Saison je Liga (eine Abfrage), dann Spielberichte noch nicht erfasster Spiele (höchstens
BUDGET je Lauf, neueste zuerst). Rohdaten: data/players_raw.json. Für die Seite: data/players.json (je Team die Spieler).
"""
import datetime as dt
import json
import time
from pathlib import Path

import requests

LEAGUES = {"eng.1": "Premier League", "ger.1": "Bundesliga", "esp.1": "La Liga", "ita.1": "Serie A", "fra.1": "Ligue 1",
           "aut.1": "Bundesliga (AUT)", "ned.1": "Eredivisie", "por.1": "Primeira Liga", "uefa.champions": "Champions League",
           "uefa.europa": "Europa League", "uefa.europa.conf": "Conference League"}
B = "https://site.api.espn.com/apis/site/v2/sports/soccer"
BUDGET = 160
DAY_BUDGET = 320
P_STATS = ("totalGoals", "totalShots", "shotsOnTarget", "foulsCommitted", "foulsSuffered", "yellowCards", "redCards", "goalAssists")
T_STATS = ("wonCorners", "foulsCommitted", "yellowCards", "totalShots", "shotsOnTarget")


def log(*a):
    print("[Spieler]", *a, flush=True)


def season_start(now):
    return dt.date(now.year if now.month >= 7 else now.year - 1, 7, 15)


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def parse_summary(j):
    teams = {}
    for t in (j.get("boxscore") or {}).get("teams", []):
        name = (t.get("team") or {}).get("displayName")
        st = {s.get("name"): _num(s.get("displayValue")) for s in t.get("statistics", [])}
        if name:
            teams[name] = [st.get(k, 0.0) for k in T_STATS]
    rows = []
    for ro in j.get("rosters", []) or []:
        tn = (ro.get("team") or {}).get("displayName", "")
        for p in ro.get("roster", []):
            st = {s.get("name"): _num(s.get("value")) for s in (p.get("stats") or [])}
            if not st.get("appearances") and not p.get("starter") and not p.get("subbedIn"):
                continue
            a = p.get("athlete") or {}
            rows.append([a.get("id"), a.get("displayName"), tn, (p.get("position") or {}).get("abbreviation", ""),
                         1 if p.get("starter") else 0, 1 if p.get("subbedIn") else 0, 1 if p.get("subbedOut") else 0]
                        + [int(st.get(k, 0)) for k in P_STATS])
    return teams, rows


def collect(data_dir, now):
    data_dir = Path(data_dir)
    raw_p = data_dir / "players_raw.json"
    try:
        raw = json.loads(raw_p.read_text(encoding="utf-8"))
    except Exception:
        raw = {"games": {}}
    games = raw["games"]
    scanned = raw.setdefault("scanned", {})
    todo, calls = [], 0
    days = []
    d = now.date()
    while d >= season_start(now):
        days.append(d)
        d -= dt.timedelta(days=1)
    for day in days:  # neueste Tage zuerst, abgeschlossene Tage nur einmal
        for lg in LEAGUES:
            key = f"{day:%Y%m%d}"
            done_l = scanned.setdefault(lg, [])
            if key in done_l or calls >= DAY_BUDGET:
                continue
            calls += 1
            try:
                j = requests.get(f"{B}/{lg}/scoreboard", params={"dates": key}, timeout=30).json()
            except Exception as e:
                log(f"{lg} {key}: {e}")
                continue
            open_games = False
            for ev in j.get("events", []):
                if ((ev.get("status") or {}).get("type") or {}).get("completed"):
                    if ev["id"] not in games:
                        todo.append((ev.get("date", ""), lg, ev["id"]))
                else:
                    open_games = True
            if day < now.date() - dt.timedelta(days=1) and not open_games:
                done_l.append(key)
    seen = {t[2] for t in todo}
    todo += [tuple(t) for t in raw.get("pending", []) if t[2] not in seen and t[2] not in games]
    todo.sort(reverse=True)
    done = 0
    for d, lg, eid in todo[:BUDGET]:
        try:
            j = requests.get(f"{B}/{lg}/summary", params={"event": eid}, timeout=30).json()
            teams, rows = parse_summary(j)
            if rows:
                games[eid] = {"d": d[:10], "lg": lg, "t": teams, "p": rows}
                done += 1
        except Exception as e:
            log(f"Spielbericht {eid}: {e}")
        time.sleep(0.1)
    raw["pending"] = [list(t) for t in todo[BUDGET:]]
    raw_p.write_text(json.dumps(raw, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"{done} neue Spielberichte, {len(games)} gesamt, {calls} Spieltage abgefragt, noch offen {len(raw['pending'])}")
    return raw


def build(data_dir, now, raw):
    """Je Team: Spieler mit Einsätzen, Startelf, Toren, Schüssen, Fouls, Karten und den letzten 5 Einsätzen."""
    teams, players = {}, {}
    for eid, g in sorted(raw["games"].items(), key=lambda kv: kv[1]["d"]):
        lg = g["lg"]
        names = list(g["t"].keys())
        for tn, st in g["t"].items():
            opp = [x for x in names if x != tn]
            T = teams.setdefault(tn, {"lgs": set(), "g": 0, "cf": 0.0, "ca": 0.0, "fo": 0.0, "yc": 0.0, "sh": 0.0, "goals": 0, "dates": []})
            T["lgs"].add(lg); T["g"] += 1; T["cf"] += st[0]; T["fo"] += st[1]; T["yc"] += st[2]; T["sh"] += st[3]; T["dates"].append(g["d"])
            if opp:
                T["ca"] += g["t"][opp[0]][0]
        for r in g["p"]:
            pid, name, tn = r[0], r[1], r[2]
            P = players.setdefault((tn, pid), {"n": name, "t": tn, "pos": r[3], "apps": 0, "st": 0, "sub": 0, "g": 0, "sh": 0, "sot": 0, "fc": 0, "fs": 0, "yc": 0, "rc": 0, "a": 0, "log": []})
            P["apps"] += 1; P["st"] += r[4]; P["sub"] += r[5]
            for k, v in zip(("g", "sh", "sot", "fc", "fs", "yc", "rc", "a"), r[7:]):
                P[k] += v
            P["log"].append([g["d"], r[4], r[7], r[8]])
            if tn in teams:
                teams[tn]["goals"] += r[7]
    out_t = {}
    for tn, T in teams.items():
        ps = [P for (t, _), P in players.items() if t == tn and P["apps"] >= 2]
        last5 = sorted(T["dates"])[-5:]
        rows = []
        for P in ps:
            app_dates = {x[0] for x in P["log"]}
            recent = sum(1 for d in last5 if d in app_dates)
            rows.append([P["n"], P["pos"], P["apps"], P["st"], P["sub"], P["g"], P["sh"], P["sot"], P["fc"], P["fs"], P["yc"], P["rc"], P["a"],
                         recent, [x[2] for x in P["log"][-5:]], [x[3] for x in P["log"][-5:]]])
        out_t[tn] = {"lgs": sorted(T["lgs"]), "g": T["g"], "cf": round(T["cf"] / T["g"], 2), "ca": round(T["ca"] / T["g"], 2),
                     "fo": round(T["fo"] / T["g"], 2), "yc": round(T["yc"] / T["g"], 2), "sh": round(T["sh"] / T["g"], 2), "goals": T["goals"],
                     "players": sorted(rows, key=lambda x: -(x[6] + 3 * x[5]))}
    data = {"t": now.isoformat(timespec="minutes"), "leagues": LEAGUES, "games": len(raw["games"]),
            "pcols": ["n", "pos", "apps", "st", "sub", "g", "sh", "sot", "fc", "fs", "yc", "rc", "a", "recent", "lg5", "ls5"], "teams": out_t}
    (Path(data_dir) / "players.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"{len(out_t)} Teams, {sum(len(v['players']) for v in out_t.values())} Spieler")
    return data


def run(data_dir, now):
    raw = collect(data_dir, now)
    return build(data_dir, now, raw)
