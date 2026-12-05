import json, requests
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0 Safari/537.36", "Accept": "application/json"}
B = "https://guest.api.arcadia.pinnacle.com/0.1"
for sid, name in ((29,"Fußball"),(33,"Tennis"),(4,"Basketball"),(19,"Eishockey"),(18,"Handball"),(15,"Football")):
    m = requests.get(f"{B}/sports/{sid}/matchups?withSpecials=false", headers=UA, timeout=30)
    p = requests.get(f"{B}/sports/{sid}/markets/straight?primaryOnly=true", headers=UA, timeout=30)
    mj, pj = m.json(), (p.json() if p.ok else [])
    mu = [x for x in mj if x.get("type") == "matchup" and not x.get("parentId")]
    print(f"== {name}: matchups {len(mu)} von {len(mj)}, markets {p.status_code} {len(pj)}")
    if mu:
        x = mu[0]; print(json.dumps({k: x.get(k) for k in ("id","startTime","league","participants","status","isLive","type","units")}, ensure_ascii=False)[:700])
    ids = {x["id"] for x in mu}
    pm = [y for y in pj if y.get("matchupId") in ids]
    for y in pm[:4]: print("   ", json.dumps({k: y.get(k) for k in ("matchupId","type","period","key","isAlternate","prices")})[:300])
    leagues = {}
    for x in mu: leagues[x["league"]["name"]] = leagues.get(x["league"]["name"], 0) + 1
    print("   Ligen:", len(leagues), sorted(leagues.items(), key=lambda kv: -kv[1])[:12])
k = requests.get("https://api.elections.kalshi.com/trade-api/v2/events?status=open&limit=200&with_nested_markets=true", headers=UA, timeout=30).json()
cats = {}
for e in k.get("events", []): cats[e.get("category")] = cats.get(e.get("category"), 0) + 1
print("Kalshi Kategorien:", cats)
sp = [e for e in k.get("events", []) if (e.get("category") or "").lower() == "sports"][:3]
for e in sp: print("  ", e.get("title"), "|", [(m.get("yes_sub_title"), m.get("yes_bid"), m.get("yes_ask")) for m in (e.get("markets") or [])][:3])
