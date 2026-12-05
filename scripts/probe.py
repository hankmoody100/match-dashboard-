import requests, re
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
for y in (2026, 2025):
    url = f"https://understat.com/league/EPL/{y}"
    r = requests.get(f"https://understat.com/getLeagueData/EPL/{y}", headers={**UA, "X-Requested-With": "XMLHttpRequest", "Referer": url}, timeout=30)
    print(y, "API", r.status_code, r.headers.get("content-type"), len(r.text), r.text[:120].replace("\n"," "))
    try:
        j = r.json(); print("  keys", list(j.keys()), {k: len(v) if hasattr(v, "__len__") else v for k, v in j.items()})
    except Exception as e: print("  kein JSON", e)
    p = requests.get(url, headers=UA, timeout=30)
    print(y, "Seite", p.status_code, len(p.text), [m for m in ("playersData", "teamsData", "datesData", "getLeagueData") if m in p.text])
r = requests.get("https://understat.com/getPlayerData/1250", headers={**UA, "X-Requested-With": "XMLHttpRequest", "Referer": "https://understat.com/player/1250"}, timeout=30)
print("Spieler", r.status_code, r.text[:200].replace("\n"," "))
