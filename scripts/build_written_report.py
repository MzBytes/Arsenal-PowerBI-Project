"""Builds the written report (HTML -> PDF with Microsoft Edge headless).

Output: report/Football_DataVizProject_Report.html and .pdf
Content required by the brief: question, data sources, cleaning steps, data model picture, list of DAX measures,
main findings (and their limits).
Run:  python scripts/build_written_report.py
"""
import json
import subprocess
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report"
OUT.mkdir(exist_ok=True)
data = json.loads((ROOT / "docs" / "assets" / "data.json").read_text(encoding="utf-8"))
measures = json.loads((ROOT / "docs" / "assets" / "measures.json").read_text(encoding="utf-8"))
IMG = ROOT / "docs" / "assets" / "img"


def img(name, caption, width="100%"):
    p = IMG / name
    if not p.exists():
        return f'<div class="ph">[{escape(caption)}]</div>'
    return f'<figure><img src="{p.as_uri()}" style="width:{width}"><figcaption>{escape(caption)}</figcaption></figure>'


def model_svg():
    nodes = [("FactTeamMatch", 330, 150, 1, "team x match - 1,520"), ("FactGoal", 150, 280, 1, "goal - 1,045"),
             ("FactPlayerMatch", 510, 280, 1, "player x match - 586"), ("FactTeamSeason", 330, 40, 1, "team x season - 40"),
             ("DimTeam", 120, 95, 0, "23 clubs"), ("DimOpponent", 545, 95, 0, "23 clubs"), ("DimSeason", 610, 190, 0, "2"),
             ("DimDate", 55, 190, 0, "699 days"), ("DimMatchweek", 330, 340, 0, "1-38"), ("DimSituation", 40, 330, 0, "9 goal types"),
             ("DimPlayer", 640, 340, 0, "25 players")]
    edges = [("FactTeamMatch", t) for t in ("DimTeam", "DimOpponent", "DimDate", "DimMatchweek", "DimSeason")] + \
            [("FactGoal", t) for t in ("DimTeam", "DimOpponent", "DimDate", "DimMatchweek", "DimSeason", "DimSituation")] + \
            [("FactPlayerMatch", t) for t in ("DimPlayer", "DimTeam", "DimOpponent", "DimDate", "DimMatchweek", "DimSeason")] + \
            [("FactTeamSeason", "DimTeam"), ("FactTeamSeason", "DimSeason")]
    pos = {n[0]: n for n in nodes}
    s = ['<svg viewBox="0 0 720 380" style="width:100%;font-family:Segoe UI,Arial">']
    for a, b in edges:
        A, B = pos[a], pos[b]
        s.append(f'<line x1="{A[1]}" y1="{A[2]}" x2="{B[1]}" y2="{B[2]}" stroke="#8f897c" stroke-width="1"/>')
        s.append(f'<text x="{B[1] + (A[1]-B[1])*.2}" y="{B[2] + (A[2]-B[2])*.2 - 3}" font-size="10" font-weight="700">1</text>')
        s.append(f'<text x="{A[1] + (B[1]-A[1])*.2}" y="{A[2] + (B[2]-A[2])*.2 - 3}" font-size="11" font-weight="700" fill="#DB0007">*</text>')
    for n, x, y, fact, sub in nodes:
        fill, stroke = ("#fbe3e1", "#DB0007") if fact else ("#fff", "#1B1A17")
        s.append(f'<rect x="{x-62}" y="{y-19}" width="124" height="38" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="{1.6 if fact else 1}"/>')
        s.append(f'<text x="{x}" y="{y-2}" text-anchor="middle" font-size="11.5" font-weight="700">{n}</text>')
        s.append(f'<text x="{x}" y="{y+12}" text-anchor="middle" font-size="9" fill="#6e695e">{sub}</text>')
    s.append("</svg>")
    return "".join(s)


d = data
ha = d["home_away"]
bg = d["big_games"]["groups"]
players = sorted(d["players"], key=lambda p: -p["g"])

KEY = ["Running Points", "League Position", "Top for Good from Matchweek", "League Avg Goals Against", "Goals Against Rank", "Set-Piece Share", "Points vs Top 6"]
folders = {}
for m in measures:
    folders.setdefault(m["folder"][2:], []).append(m["name"])
measure_rows = "".join(f"<tr><td><b>{escape(f)}</b> ({len(n)})</td><td>{escape(', '.join(n))}</td></tr>" for f, n in folders.items())
key_rows = "".join(f"<tr><td><b>{escape(m['name'])}</b></td><td><pre>{escape(m['dax'])}</pre></td></tr>" for m in measures if m["name"] in KEY)

html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Why did Arsenal win the 2025/26 Premier League?</title>
<style>
@page {{ size: A4; margin: 16mm 15mm 16mm 15mm; }}
body {{ font: 10.2pt/1.45 "Segoe UI", Arial, sans-serif; color: #1b1a17; }}
h1 {{ font: 700 22pt/1.1 Georgia, serif; margin: 0 0 4pt; }}
h2 {{ font: 700 13.5pt/1.2 Georgia, serif; margin: 14pt 0 6pt; color: #1b1a17; border-bottom: 2px solid #DB0007; padding-bottom: 3pt; }}
h3 {{ font: 700 11pt/1.2 "Segoe UI"; margin: 9pt 0 3pt; }}
p {{ margin: 0 0 6pt; }}
.sub {{ color: #6e695e; font-size: 10pt; }}
.answer {{ border-left: 5px solid #DB0007; background: #fbf4ee; padding: 8pt 10pt; margin: 8pt 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 4pt 0 8pt; }}
th {{ background: #1b1a17; color: #fff; text-align: left; padding: 3pt 5pt; }}
td {{ border-bottom: 1px solid #e4dccb; padding: 2.5pt 5pt; vertical-align: top; }}
code {{ font: 8pt Consolas, monospace; color: #4a463e; }}
pre {{ font: 7.8pt/1.3 Consolas, monospace; margin: 0; white-space: pre-wrap; }}
ol, ul {{ margin: 2pt 0 6pt 16pt; padding: 0; }} li {{ margin-bottom: 2pt; }}
figure {{ margin: 6pt 0; }} figure img {{ border: 1px solid #ddd3bf; }} figcaption {{ font-size: 8.5pt; color: #6e695e; }}
.ph {{ border: 1px dashed #b08d3c; padding: 20pt; text-align: center; color: #6e695e; }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10pt; }}
.pb {{ page-break-before: always; }}
.kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 6pt; margin: 8pt 0; }}
.kpis div {{ border: 1px solid #e4dccb; padding: 5pt; text-align: center; }} .kpis b {{ display: block; font: 700 17pt Georgia; color: #DB0007; }}
</style></head><body>

<h1>Why did Arsenal win the 2025/26 Premier League?</h1>
<p class="sub">Data Visualization project · Topic A (Football) · Team DataVizProject · Faculty of Computer and Data Sciences, Alexandria University · Power BI file: <b>Football_DataVizProject_PowerBI.pbix</b></p>

<h2>1. Question and short answer</h2>
<p>Arsenal won the 2025/26 Premier League with 85 points (26 wins, 7 draws, 5 losses; 71 goals scored, 27 conceded), 7 points ahead of Manchester City. Our report asks <b>why</b>, and tests seven explanations (the brief's questions 1-7) plus our own question 8, using match results, expected-goals data and player statistics.</p>
<div class="kpis"><div><b>85</b>points</div><div><b>27</b>goals conceded (1st)</div><div><b>28.2</b>xG against (1st)</div><div><b>23</b>set-piece goals (1st)</div><div><b>47/57</b>home points</div></div>
<div class="answer"><b>Answer.</b> Arsenal won the league mainly through defence: they conceded 8 fewer goals than any other club and allowed by far the least chance quality (xGA). They added the league's most set-piece goals and an excellent home record (15 wins in 19). They were ordinary against the top six (1.10 points per game) but almost never slipped against the other fourteen clubs (2.64 points per game, the best in the league).</div>

<h2>2. Data sources</h2>
<table><tr><th>Source</th><th>Data used</th><th>File(s)</th><th>Rows</th></tr>
<tr><td>football-data.co.uk</td><td>All 2025/26 and 2024/25 Premier League matches: date, teams, goals, shots, corners, cards</td><td>E0_2526.csv, E0_2425.csv</td><td>380 + 380</td></tr>
<tr><td>FotMob (Opta event data), public match pages</td><td>xG and xGA per match (380), every goal with its situation (1,045), Arsenal player stats per match (586), season team totals (40)</td><td>fotmob_matches_2526.csv, fotmob_goals_2526.csv, fotmob_arsenal_player_match.csv, fotmob_team_season_stats.csv</td><td>2,051</td></tr>
<tr><td>Our lookup table</td><td>Maps the club names used by the two sources to one code (ARS, MCI, …)</td><td>team_lookup.csv</td><td>23</td></tr></table>
<p><b>Why FotMob instead of Understat:</b> the brief recommends Understat for xG and set-piece goals, but Understat was offline during data collection and FBref no longer publishes xG. FotMob publishes the same kind of data (xG per match and per shot, goal situation) from Opta's model. <b>Checks:</b> our computed table reproduces the brief exactly (Arsenal 85 pts, 26-7-5, 71-27; City 78); FotMob goals reconcile with the final score of all 380 matches and total 1,045 goals, equal to football-data.</p>

<h2>3. Cleaning steps (Power Query)</h2>
<ol>
<li><b>Parameter and function.</b> <code>DataFolder</code> (text parameter with the CSV folder) and <code>fnReadCsv</code> (reads a UTF-8 CSV and promotes headers), reused by every query.</li>
<li><b>Results.</b> Kept 16 of 130+ columns (removed betting odds), removed blank rows, typed Date with the en-GB locale (dd/mm/yyyy) and numbers as whole numbers, added Season, appended the two seasons.</li>
<li><b>One row per team per match.</b> Built a home view (Team = HomeTeam, GoalsFor = FTHG, …) and an away view (Team = AwayTeam, GoalsFor = FTAG, …), each with a Venue column, and appended them (760 matches → 1,520 rows).</li>
<li><b>Points, Result, Matchweek.</b> Points = 3/1/0, Result = W/D/L. <b>Matchweek</b>: Group by Season and Team → sort each group by date and time → index column from 1 → expand. Matchweek is each team's game number 1-38 in date order, as the brief defines it.</li>
<li><b>Team codes.</b> Merged with the lookup table to replace names by codes (team, opponent, home, away).</li>
<li><b>xG.</b> Merged FotMob matches on Season + HomeKey + AwayKey (unique: each club hosts each opponent once a season) and picked xG/xGA/possession according to Venue. Added MatchKey, Score, FixtureLabel and Margin ("Won by 1", …).</li>
<li><b>Goals.</b> FotMob stores an own goal under the scorer's team; we credited it to the other team (BenefitTeamId), mapped it to a code, keyed the situation (own goals → "OwnGoal") and merged matchweek/opponent/venue from the team-match table.</li>
<li><b>Players.</b> Replaced rating 0 (player not rated) by null, joined Arsenal's match information, added the clean-sheet flag (goalkeeper or defender, 60+ minutes, team conceded 0).</li>
<li><b>Dimensions.</b> DimTeam: final 2025/26 and 2024/25 positions computed by Group by → sort by points, goal difference, goals → index; Top 6 group; Top 4 flag. DimOpponent: a renamed copy of DimTeam. DimDate: generated list of dates (1 Aug 2024 – 30 Jun 2026) with month and weekday. DimMatchweek: list 1-38. DimSeason and DimSituation: small hand-typed tables (situation codes grouped into open play / set piece / penalty / own goal).</li>
</ol>

<h2>4. Data model</h2>
<p>A star schema with <b>4 fact tables</b> (FactTeamMatch: team × match; FactGoal: goal; FactPlayerMatch: Arsenal player × match; FactTeamSeason: club × season) and <b>7 dimension tables</b> (DimTeam, DimOpponent, DimDate, DimMatchweek, DimSeason, DimPlayer, DimSituation), linked by 19 one-to-many relationships with single filter direction. DimOpponent is a role-playing copy of DimTeam so that Arsenal's games can be filtered by the opponent's group (top 6 / rest). All measures live in a separate <code>_Measures</code> table.</p>
{img("pbi-model.png", "Model view in Power BI Desktop")}
{model_svg()}

<h2>5. Report pages</h2>
<p>9 pages: Home and the eight question pages; <b>64 data visuals</b> of 12 types (card, line, clustered bar, clustered column, scatter, table, matrix, donut, treemap, gauge, decomposition tree, slicer). Every page uses the same theme ("Arsenal Story": cream background, red for Arsenal only) and the same layout: question header, navigation buttons, KPI cards and an answer box, then charts whose titles state the finding. Interactivity: six slicers (Club, Season, Goal type, Venue, Position, Opponent group), drill-through into page 7 Big games (right-click an opponent, e.g. on page 8; only the opponent is passed), a custom tooltip on Arsenal's league-position line (match, points, xG, xGA), navigation buttons on every page and bookmarks "Arsenal vs City" / "Whole top 4" on the title race.</p>
<div class="two">{img("pbi-home.jpg", "Home page")}{img("pbi-race.jpg", "Page 1 - Title race")}</div>

<h2>6. Main findings</h2>
<h3>Q1 Title race</h3><p>Arsenal led after 32 of their 38 games. They first went top at game 7, lost first place only at MW 33 (after a 2-1 defeat at Manchester City) and were <b>top for good from MW 34</b>, winning their last five games to finish 7 points clear.</p>
<h3>Q2 Attack and defence</h3><p><b>Conceding less.</b> Arsenal's 71 goals were the 2nd most (City 77), but their 27 conceded were the fewest by 8 (City 35). League average per club: 52.3 scored and conceded; top-4 average: 68.3 scored, 40.3 conceded. Against the league average Arsenal scored +19 but conceded −25.</p>
<h3>Q3 Expected goals</h3><p>Arsenal scored 71 from 65.0 xG (+6) and conceded 27 from 28.2 xGA (+1.2). The decisive number is the xGA itself, the lowest in the league by far (next: City 44.9): opponents rarely created good chances, so the defence was not mainly lucky.</p>
<h3>Q4 Set pieces</h3><p><b>23 of 71 goals (32%) came from set pieces</b> (17 corners, 4 free kicks, 2 throw-ins), the most in the league; 40 (56%) from open play, 4 penalties, 4 opponents' own goals (38% if penalties count as set pieces). Arsenal also conceded only 7 set-piece goals.</p>
<h3>Q5 Home and away</h3><table><tr><th>Season</th><th>Venue</th><th>W</th><th>D</th><th>L</th><th>GF</th><th>GA</th><th>Pts</th></tr>
{''.join(f"<tr><td>{s}</td><td>{v}</td><td>{ha[s][v]['w']}</td><td>{ha[s][v]['d']}</td><td>{ha[s][v]['l']}</td><td>{ha[s][v]['gf']}</td><td>{ha[s][v]['ga']}</td><td><b>{ha[s][v]['pts']}</b></td></tr>" for s in ('2024/25','2025/26') for v in ('Home','Away'))}</table>
<p>Most points came at home (47 of a possible 57). The 11-point improvement on 2024/25 (74 → 85) came mainly from home games (+8, home draws fell from 6 to 2) and partly away (+3).</p>
<h3>Q6 Key players</h3><p>Goals: {players[0]['name']} {players[0]['g']}, then Saka and Eze 7. Assists: Ødegaard and Trossard 6, Rice, Timber and Saka 5. Clean sheets (GK/DEF, 60+ min): Raya 19, Gabriel 17, Saliba 15. Minutes: Raya 3,330 (37 games), Rice 3,099, Zubimendi 3,001.</p>
<h3>Q7 Big games</h3><p>Against the top 6: {bg['Top 6']['pts']} points from {bg['Top 6']['games']} games (3 W, 2 D, 5 L), {bg['Top 6']['ppg']:.2f} per game. Against the rest: {bg['Rest of league']['pts']} from {bg['Rest of league']['games']}, {bg['Rest of league']['ppg']:.2f} per game, the best of any club (City 2.18). Arsenal won the title by consistency against the rest, not by winning big games.</p>
<h3>Q8 Our questions</h3><p>(a) 19 clean sheets; 17 of 26 wins came without conceding, worth 53 points (62% of the total). (b) 14 wins were by one goal. (c) Points came steadily: 45 in games 1-19, 40 in games 20-38.</p>
<h3>Limits</h3><ul>
<li>The analysis shows associations, not causes: it shows the defence was the biggest difference, not why (coaching, injuries, fixture list).</li>
<li>xG and goal situations come from one provider's model (FotMob/Opta); Understat or others would give slightly different values (FotMob's own season page shows 65.2 xG against our 65.0 sum of match values).</li>
<li>Small samples: 10 games against the top 6 is too few for strong conclusions about "big games".</li>
<li>The player clean-sheet rule (GK/DEF, 60+ minutes) is ours; "top 4/6" come from the final table, not from team strength at the time of each match.</li></ul>

<h2>7. List of DAX measures ({len(measures)})</h2>
<p>Key patterns: <b>running totals</b> (Running Points, Running Goal Difference, Running xG/xGA, Running Player Goals) use <code>CALCULATE(…, FILTER(ALL(DimMatchweek[Matchweek]), Matchweek &lt;= current))</code>; <b>rankings</b> (League Position, Goals Against/For Rank, xGA Rank, Set-Piece Goals Rank, Goals Rank) use <code>RANKX</code>; benchmarks use <code>AVERAGEX</code> over clubs.</p>
<table><tr><th style="width:18%">Folder</th><th>Measures</th></tr>{measure_rows}</table>
<h3>Key measures in full</h3><table><tr><th style="width:22%">Measure</th><th>DAX</th></tr>{key_rows}</table>
</body></html>"""

(OUT / "Football_DataVizProject_Report.html").write_text(html, encoding="utf-8")
pdf_old = OUT / "Football_DataVizProject_Report.pdf"
if pdf_old.exists():
    pdf_old.unlink()
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
pdf = OUT / "Football_DataVizProject_Report.pdf"
import tempfile
profile = tempfile.mkdtemp(prefix="edge-pdf-")
subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}", "--no-first-run", f"--print-to-pdf={pdf}",
                (OUT / "Football_DataVizProject_Report.html").as_uri()], check=True, timeout=120)
import time
for _ in range(120):
    if pdf.exists() and pdf.stat().st_size > 0:
        time.sleep(1)
        break
    time.sleep(0.5)
print("written", pdf, pdf.stat().st_size)
