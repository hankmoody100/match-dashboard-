# Tendenz-Board Fußball

Simulation, Value-Vergleich, Quotenverlauf, ClubElo-Gegencheck, Schlagzeilen je Team,
Wetter, Modell-Check (Backtest) und ein Tipp-Protokoll mit Monatslimit.

## Wie es läuft
- GitHub Actions ruft alle 20 Minuten Daten ab (`scripts/fetch_football.py`).
- Jede Quelle hat ihren eigenen Takt: Quoten jeder Lauf, Ergebnisse und News alle 3 Std., ClubElo alle 2 Std.
- Ergebnis landet auf dem Zweig `gh-pages` (wird jedes Mal ersetzt, das Repo wächst nicht).
- GitHub Pages zeigt den Zweig `gh-pages`. Die Seite lädt sich alle 10 Minuten selbst neu.

## Namen zuordnen
Taucht ein Team bei ClubElo, News oder Wetter nicht auf, in `scripts/aliases.json` ergänzen:
`"Name wie im Board": {"search": "Name für News", "elo": "Name bei clubelo.com", "city": "Stadt"}`.
Offene ClubElo-Zuordnungen stehen in `data/elo.json` unter `unmatched` (auf dem Zweig gh-pages).

## Modell (scripts/model.py)
Rating-Modell mit Angriffs- und Abwehrwert je Team, gegnerbereinigt und zeitgewichtet.
Grundlage ist eine Mischung aus Toren und xG (Understat für die großen fünf Ligen,
sonst aus Schüssen geschätzt, siehe scripts/understat.py), dazu die Dixon-Coles-Remis-Korrektur.
Halbwertszeit, xG-Anteil und Korrektur werden einmal am Tag automatisch neu bestimmt.

## Quellen
football-data.co.uk, understat.com, clubelo.com, Google News (RSS), Open-Meteo.

## Tennis (scripts/tennis.py)
Umschalter ganz oben auf der Seite. Modell: Belag-Elo + Aufschlag-Return-Modell, Simulation Spiel für Spiel.
Quellen: Sackmann-Archiv (Aufschlagstatistik, Stand Mai 2026), TML-Database, tennis-data.co.uk (Ergebnisse, Quoten).
Kommende Matches mit Quoten: kostenloser Key von the-odds-api.com als GitHub-Secret `ODDS_API_KEY`
(Settings → Secrets and variables → Actions). Mit Key werden auch neue Ergebnisse gesammelt, damit die Elo-Werte aktuell bleiben.

## Länderspiele (scripts/international.py)
Reiter „Länderspiele“ im Fußball-Bereich. Elo aus allen Länderspielen seit 1872 (martj42/international_results),
kommende Spiele über The Odds API (Spielplan-Abfrage kostet keine Abrufe).

## Tennis, alle Turnierstufen
Spielplan zusätzlich aus Sofascore und Tennis Explorer (inkl. Challenger und ITF). Datenlage je Match:
●●● Aufschlag + Elo, ●●○ Elo, ●○○ Schätzung über Weltrangliste, ○○○ kaum Daten (Buchmacher-Tendenz oder 50/50).
Beide Seiten können Abrufe von GitHub-Servern blockieren; dann läuft das Board mit den übrigen Quellen weiter.

## Alle Spiele weltweit (scripts/allgames.py)
Reiter „Alle Spiele“: kompletter Spielplan aus Sofascore (alle Länder, Ligen, Pokale, Länderspiele) plus ESPN für Länderspiele.
Datenlage: ●●● tiefes Liga-Modell, ●●○ Länder-Elo oder ClubElo, ●○○ eigene Elo aus täglich gesammelten Ergebnissen, ○○○ keine Daten.
Die gesammelten Ergebnisse liegen in data/sf_results.json (2 Jahre rollierend) und machen die eigene Elo mit jedem Tag besser.

## Spieldetails für alle Spiele
Für Spiele der nächsten 36 Stunden (max. 120 Abrufe je Lauf): Form und Tabellenplatz, Serien/Tendenzen,
gemeldete Ausfälle (verletzt, gesperrt, fraglich) und ab 90 Minuten vor Anpfiff die bestätigte Aufstellung (Sofascore).
Top-Ligen zusätzlich: Ecken für/gegen, Fouls begangen/erlitten, Karten, Häufigkeiten und Prognose (Spielblatt → „Vor dem Spiel“).

## Basketball, Eishockey, Handball (scripts/multisport.py)
Schalter oben auf der Seite. Alle Ligen weltweit aus Sofascore, Ergebnisse werden gesammelt und einmalig 90 Tage
rückwirkend nachgeladen (10 Tage je Lauf). Modell: Elo mit Punkt-/Tordifferenz und Heimvorteil, Heim- und Auswärtsschnitte.
Basketball/Handball: Siegchance, Handicap, Gesamtpunkte. Eishockey: Sieg inkl. Verlängerung, 1/X/2 nach 60 Minuten, Tore.
Serien, Ausfälle und Aufstellungen für Top-Ligen in den 36 Stunden vor Beginn.

## Wettschein und Bet Builder
„+“ neben jedem Tipp legt ihn in den Schein (unten rechts). Tipps aus demselben Spiel werden zum Bet Builder.
Fußball und Eishockey: gemeinsame Chance exakt aus der Ergebnisverteilung (z. B. 1X + Unter 3,5). Sonst angenähert und markiert.
Buchmacher-Quote je Spiel eintragbar, Einsatz, möglicher Gewinn, Kopieren. Gespeichert im Browser.

## Was die Welt setzt (scripts/world.py)
Prognosemarkt-Preise und Handelsvolumen von Polymarket (öffentliche Gamma-API, ohne Key), stündlich.
Im Spielblatt neben dem Modell: einig oder uneinig, wie viel Geld gehandelt wurde.

## Offizielle US-Daten (scripts/usapis.py)
NBA: ESPN Verletztenbericht und Tabelle. NHL: offizielle NHL-Tabelle (api-web.nhle.com) und ESPN Verletztenbericht.
Bei jedem Lauf aktualisiert, im Spielblatt von NBA- und NHL-Spielen unter „Offizielle Daten“.

## Quellen-Übersicht
Knopf „Quellen“ oben rechts: welche Quelle läuft, welche ruht (eigener Takt), welche ausgefallen ist (data/status.json).

## Externer Auslöser (alle 15 Minuten, für den Check vor Spielbeginn)
cron-job.org ruft per POST https://api.github.com/repos/<user>/<repo>/actions/workflows/update-data.yml/dispatches
mit Header "Authorization: Bearer <Token>" und Body {"ref":"main"} auf. Token: Fine-grained, nur dieses Repo, Actions: Read and write.

## Ersatzquellen (falls Sofascore blockt)
Basketball: nba.com (ganze Saison), Eishockey: nhl.com (wochenweise), alle drei Sportarten und Fußball weltweit: TheSportsDB (Tagesplan).
Teams werden über den Namen zusammengeführt, damit sich die Quellen ergänzen.

## Best of the Day
Panel rechts (auf schmalen Bildschirmen über „★ Best of the Day“). Tipps des Tages aus allen Sportarten, sortiert nach erhöhter
Wahrscheinlichkeit: mit Buchmacher-Quote Abstand der Simulation zur Quote, sonst Abstand zum Üblichen für diesen Tipp.
Einstellbar: Tag, Anzahl, Mindest-/Höchstquote, Datenlage, Sportarten. Je Spiel ein Tipp, Plus-Knopf für den Schein.

## Echte Quoten
bet365 kostenlos für die Top-Ligen (football-data). bet365 und Interwetten für alle Sportarten über Odds-API.io,
sobald das GitHub-Secret ODDS_API_IO_KEY hinterlegt ist (kostenpflichtig, Tarif Solo).

## Sprache
Schalter DE | EN oben. In Englisch wird die gesamte Oberfläche übersetzt (Datum und Zahlen im englischen Format). Die Wahl wird im Browser gespeichert.
News werden je Team auf Deutsch und Englisch gesammelt und lassen sich im Spielblatt nach Sprache und Thema (Personal, Aufstellung, Trainer) filtern.

## Europacup (Champions League, Europa League, Conference League)
Über ESPN (zuverlässig von Servern aus), bewertet mit ClubElo. Pro Spiel: Startelf und Formation (ab ca. 90 Min. vor Anpfiff), Presse-Vorbericht und Artikel.

## Rückblick (scripts/recs.py)
Die offiziellen Tages-Empfehlungen werden bei jedem Lauf festgehalten, bis zum Anpfiff aktualisiert, dann eingefroren und
nach Spielende automatisch abgerechnet (data/recs.json, 21 Tage). Bereich „📈 Rückblick“ oben.

## Direktlinks
Pro Spiel: X-Live-Suche, Blogabet, Covers (US-Sport), Reddit, Google News. Automatisch einlesen geht dort nicht (Login, Bezahlschranke, Nutzungsbedingungen).

## Sortierung
Alle Spiel-Listen starten chronologisch. Top-10-Listen wählen die besten Tipps aus und zeigen sie nach Uhrzeit.

## Tages-Check (jeden Tag wird der Vortag geprüft)
Sobald alle Ergebnisse eines Tages da sind, wertet recs.py ihn kritisch aus: Trefferquote gegen Erwartung mit Zufallsbereich,
Aufschlüsselung nach Sportart, Tipp-Art und Weltmarkt, die größten Fehlgriffe. Weicht eine Tipp-Art über 14 Tage (mind. 12 Tipps)
deutlich und mehr als der Zufall erklärt von der Erwartung ab, wird sie schwächer gereiht (−3) bzw. leicht bevorzugt (+1,5).
Das gilt für die offiziellen Empfehlungen und für Best of the Day.

## iPhone / Handy
Unter 700 px Breite werden breite Tabellen zu Karten, Filter sind eingeklappt, Spielblätter kommen von unten,
Best of the Day und Schein sind Knöpfe unten. Als App: Safari → Teilen → „Zum Home-Bildschirm“ (eigenes Symbol, Vollbild).

## Marktquoten (scripts/sharp.py)
Pinnacle (öffentliche Gast-Schnittstelle): Spielplan und Quoten für Fußball (rund 1.300 Spiele, 245 Ligen), Tennis, Basketball,
Eishockey, Handball und NFL. DraftKings-Quoten über ESPN für Top-Ligen, NBA, NHL und NFL. Alle 30 Minuten.
Spiele ohne eigene Daten werden über die fairen Pinnacle-Wahrscheinlichkeiten bewertet, sonst halb Modell, halb Markt.
Empfehlungen und Best of the Day messen den Vorteil gegen diese Quoten. Spielblätter zeigen einen Quotenvergleich.

## Quellen-Test (.github/workflows/probe.yml)
Unter „Actions“ → „Quellen-Test“ → „Run workflow“ prüft, welche Zusatzquellen von GitHub aus erreichbar sind.
Stand 05.12.2026 gesperrt: Sofascore, Reddit, Bluesky, FotMob, Flashscore, NBA-Datei. Ersatz: Pinnacle, ESPN, TheSportsDB.

## Spieler & Spezial (🎯)

Eigene Rubrik oben in der Sportleiste. Daten: `scripts/players.py` liest ESPN-Spielberichte der Saison (Premier League, Bundesliga, La Liga, Serie A, Ligue 1, österreichische Bundesliga, Eredivisie, Primeira Liga, Champions League, Europa League, Conference League) und schreibt `data/players.json` (Rohdaten in `data/players_raw.json`). Abgeschlossene Spieltage werden nur einmal abgefragt; der Aufbau der ganzen Saison dauert einige Läufe.

- Torschützen: Torerwartung des Teams im Spiel × Anteil des Spielers an der Torgefahr (Tore und Schüsse) × erwarteter Einsatz. 🔥 = Lauf (4+ Tore in den letzten 5 Einsätzen, 3 Spiele in Folge getroffen oder 3 Tore inklusive des letzten Spiels).
- Schüsse: erwartete Schüsse und Schüsse aufs Tor, Chancen für 2+ / 3+ Schüsse und 1+ aufs Tor.
- Gelbe Karten: eigene Kartenquote und Fouls je Spiel, Kartenschnitt beider Teams, enge Spiele etwas höher.
- Ecken & Karten je Spiel: Ecken für und gegen je Team, Über/Unter-Linien für Ecken und Gelbe.

## Spiel-Check (💬)

Schwebender Knopf rechts unten. Spiel, Team oder Spieler eintippen (z. B. „Bayern“, „Arsenal Real Madrid“, „Lakers“, „Diallo“), dann kommt aus den Board-Daten: Einschätzung, Empfehlung, sicherster Tipp, Value-Tipp, mutiger Tipp, Kombi-Tipp, Bet-Builder-Kombis, bei Fußball Torschützen, Schüsse, Karten und Ecken, bei Basketball/Handball Handicap und Gesamtpunkte, dazu Quotenvergleich und alle Tipps mit + für den Wettschein. Fragen wie „Arsenal über 2,5“ werden erkannt.

Optional: eigener Anthropic-API-Schlüssel (console.anthropic.com) im Fenster hinterlegen. Dann schreibt Claude mit Websuche (Ausfälle, Aufstellung, Tabelle) eine ausführliche Einschätzung. Der Schlüssel bleibt nur im Browser (localStorage), die Kosten laufen über das eigene Konto.

## System (💰)

Einsatzplan mit festen Regeln. Einstellungen: Startkapital, Ziel, Quotenbereich, Einsatz-Modell (Block-System x aus n, fester Prozentsatz, halbes Kelly, Leiter mit Auszahlung), Blockgröße, Wetten pro Tag.
- Zeigt, wie viele Treffer die Quote verlangt (z. B. bei 1,44 mindestens 35 aus 50) und wie oft die Board-Tipps in diesem Bereich laut Rückblick treffen.
- Simulation (4.000 Durchläufe): Chance aufs Ziel, Pleite-Risiko, typische Bank nach 50/100/300/1000 Wetten.
- „Jetzt setzen“: passende Tipps der nächsten 24 Stunden mit Einsatz nach Plan; „Gesetzt“ legt sie in den Tracker (nur im Browser gespeichert), dort gewonnen/verloren markieren und echte Quote eintragen.
