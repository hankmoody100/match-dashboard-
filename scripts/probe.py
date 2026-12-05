import requests
B="https://site.api.espn.com/apis/site/v2/sports/soccer"
for p in [{"dates":"20250715-20251205","limit":1000},{"dates":"20251101-20251205"},{"dates":"20261101-20261205","limit":500},{"dates":"20261128"}]:
    try:
        r=requests.get(f"{B}/ger.1/scoreboard",params=p,timeout=40); j=r.json()
        ev=j.get("events",[]); print(p, r.status_code, len(ev), [ (e.get("date"), e["status"]["type"].get("completed")) for e in ev[:2]], list(j.keys())[:6])
    except Exception as e: print(p, e)
r=requests.get(f"{B}/ger.1/scoreboard",timeout=40).json(); print("season", r.get("season"), (r.get("leagues") or [{}])[0].get("calendarStartDate"))
