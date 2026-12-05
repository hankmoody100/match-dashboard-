import sys, json, datetime as dt
sys.path.insert(0, "scripts")
import players
now = dt.datetime.now(dt.timezone.utc)
d = players.run("/tmp", now, lambda x: 1e9, force=True)
fm = d.get("form", {})
for code, rows in d["leagues"].items():
    top = sorted(rows, key=lambda p: -float(p.get("goals") or 0))[:3]
    print(code, len(rows), [(p["player_name"], p["team_title"], p["goals"], p["shots"], p["yellow_cards"], p["time"]) for p in top])
k = next(iter(fm), None); print("Beispiel-Verlauf", k, fm.get(k))
