import sys, json, datetime as dt
sys.path.insert(0, "scripts"); import players
players.BUDGET = 40; players.DAY_BUDGET = 60
d = players.run("/tmp", dt.datetime.now(dt.timezone.utc))
t = sorted(d["teams"].items(), key=lambda kv: -kv[1]["g"])[:3]
for tn, T in t:
    print(tn, {k: T[k] for k in ("lgs","g","cf","ca","fo","yc","sh","goals")})
    for p in T["players"][:4]: print("   ", dict(zip(d["pcols"], p)))
