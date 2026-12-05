import requests, json
B = "https://site.api.espn.com/apis/site/v2/sports/soccer/ger.1"
sb = requests.get(f"{B}/scoreboard", params={"dates": "20261129"}, timeout=30).json()
ev = [e for e in sb.get("events", []) if e["status"]["type"].get("completed")]
print("fertige Spiele", len(ev))
s = requests.get(f"{B}/summary", params={"event": ev[0]["id"]}, timeout=30).json()
print("Schlüssel", list(s.keys()))
ro = s.get("rosters", [])
print("rosters", len(ro))
if ro:
    p = ro[0]["roster"][0]
    print(json.dumps({k: p.get(k) for k in ("starter", "subbedIn", "subbedOut", "position", "athlete", "stats", "plays")}, ensure_ascii=False)[:1500])
bx = s.get("boxscore", {}).get("teams", [])
print("box team stats", [x.get("name") for x in (bx[0].get("statistics", []) if bx else [])][:30])
lb = requests.get(f"{B}/statistics", timeout=30)
print("Bestenliste", lb.status_code, lb.text[:300])
