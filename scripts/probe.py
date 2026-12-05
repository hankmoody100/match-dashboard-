"""Erreichbarkeits-Test möglicher Zusatzquellen von GitHub-Servern aus (nur Lesezugriff, öffentliche Endpunkte)."""
import datetime as dt, json, requests
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept": "application/json"}
d = dt.date.today(); ds, dd = d.isoformat(), d.strftime("%Y%m%d")
T = {
 "ESPN Fußball Premier League (Quoten?)": f"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates={dd}",
 "ESPN Fußball Bundesliga": f"https://site.api.espn.com/apis/site/v2/sports/soccer/ger.1/scoreboard?dates={dd}",
 "ESPN Fußball Österreich": f"https://site.api.espn.com/apis/site/v2/sports/soccer/aut.1/scoreboard?dates={dd}",
 "ESPN NBA": f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={dd}",
 "ESPN NFL": "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard",
 "ESPN Tennis ATP": "https://site.api.espn.com/apis/site/v2/sports/tennis/atp/scoreboard",
 "Sofascore": f"https://api.sofascore.com/api/v1/sport/football/scheduled-events/{ds}",
 "Sofascore www": f"https://www.sofascore.com/api/v1/sport/football/scheduled-events/{ds}",
 "FotMob": f"https://www.fotmob.com/api/matches?date={dd}",
 "OpenLigaDB": "https://api.openligadb.de/getmatchdata/bl1",
 "Pinnacle (Gast)": "https://guest.api.arcadia.pinnacle.com/0.1/sports/29/matchups?withSpecials=false",
 "Smarkets Börse": "https://api.smarkets.com/v3/events/?state=upcoming&type_domain=football&limit=5",
 "Kalshi": "https://api.elections.kalshi.com/trade-api/v2/events?status=open&limit=5",
 "Polymarket": "https://gamma-api.polymarket.com/events?tag_slug=soccer&active=true&closed=false&limit=3",
 "Bluesky Suche": "https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts?q=Bayern&limit=3",
 "Reddit": "https://www.reddit.com/r/soccer/search.json?q=Bayern&restrict_sr=1&sort=new&limit=3",
 "TheSportsDB": f"https://www.thesportsdb.com/api/v1/json/123/eventsday.php?d={ds}&s=Soccer",
 "ClubElo": f"http://api.clubelo.com/{ds}",
 "EuroLeague": "https://api-live.euroleague.net/v2/competitions/E/seasons/E2026/games?teamCode=",
 "NHL": "https://api-web.nhle.com/v1/schedule/now",
 "NBA cdn": "https://cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard_00.json",
 "Understat": "https://understat.com/league/Bundesliga",
 "Transfermarkt Verletzte": "https://www.transfermarkt.com/bundesliga/verletztespieler/wettbewerb/L1",
 "Football-Data Fixtures": "https://www.football-data.co.uk/fixtures.csv",
 "Tennis Explorer": "https://www.tennisexplorer.com/matches/",
 "Flashscore Feed": "https://www.flashscore.com/x/feed/f_1_0_3_en_1",
 "OddsPortal": "https://www.oddsportal.com/football/",
 "BetExplorer": "https://www.betexplorer.com/football/",
 "Covers NBA": "https://www.covers.com/sport/basketball/nba/matchups",
 "Blogabet": "https://blogabet.com/tips",
 "Open-Meteo": "https://api.open-meteo.com/v1/forecast?latitude=47.4&longitude=9.7&hourly=temperature_2m&forecast_days=1",
 "Wikipedia": "https://en.wikipedia.org/api/rest_v1/page/summary/FC_Bayern_Munich",
}
out = {}
for name, url in T.items():
    try:
        r = requests.get(url, headers=UA, timeout=20)
        body = r.text[:400].replace("\n", " ")
        extra = ""
        if "espn" in url and r.ok:
            j = r.json(); evs = j.get("events", [])
            odds = [((e.get("competitions") or [{}])[0].get("odds") or [{}])[0].get("provider", {}).get("name") for e in evs]
            extra = f"Spiele {len(evs)}, Quotenanbieter {sorted(set(o for o in odds if o))}"
        out[name] = {"status": r.status_code, "bytes": len(r.content), "extra": extra, "head": body[:160]}
    except Exception as e:
        out[name] = {"status": "ERR", "head": str(e)[:160]}
    print(f"{str(out[name]['status']):>4}  {out[name].get('bytes','-'):>8}  {name}  {out[name].get('extra','')}", flush=True)
