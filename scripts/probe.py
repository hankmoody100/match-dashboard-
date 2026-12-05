"""Einmal-Abruf: Spielerwerte (xG, Tore, Minuten) der Top-5-Ligen von Understat."""
import json, re, codecs, requests
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
out = {}
for lg in ("EPL", "Bundesliga", "La_liga", "Serie_A", "Ligue_1"):
    try:
        r = requests.get(f"https://understat.com/league/{lg}", headers=UA, timeout=30)
        m = re.search(r"playersData\s*=\s*JSON\.parse\('(.+?)'\)", r.text)
        if not m:
            r2 = requests.get(f"https://understat.com/getLeagueData/{lg}/2026", headers={**UA, "X-Requested-With": "XMLHttpRequest", "Referer": f"https://understat.com/league/{lg}"}, timeout=30)
            players = r2.json().get("players", []) if r2.ok else []
        else:
            players = json.loads(codecs.decode(m.group(1), "unicode_escape"))
        out[lg] = [{k: p.get(k) for k in ("player_name", "team_title", "games", "time", "goals", "xG", "npxG", "shots", "position")} for p in players]
        print(lg, len(out[lg]), "Spieler", flush=True)
    except Exception as e:
        print(lg, "Fehler", e)
print("JSONSTART" + json.dumps(out, ensure_ascii=False) + "JSONENDE")
