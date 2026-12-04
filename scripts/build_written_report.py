"""Builds the written report as a PDF (HTML laid out like a Word document, printed with Microsoft Edge).

Output: report/Football_DataVizProject_Report.html and .pdf
Run:  python scripts/build_written_report.py
"""
import json
import subprocess
import tempfile
import time
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report"
OUT.mkdir(exist_ok=True)
data = json.loads((ROOT / "docs" / "assets" / "data.json").read_text(encoding="utf-8"))
measures = json.loads((ROOT / "docs" / "assets" / "measures.json").read_text(encoding="utf-8"))
IMG = ROOT / "docs" / "assets" / "img"

fig_no = 0


def figure(name, caption, width="100%"):
    global fig_no
    fig_no += 1
    return (f'<div class="fig"><img src="{(IMG / name).as_uri()}" style="width:{width}">'
            f'<p class="cap">Figure {fig_no}: {escape(caption)}</p></div>')


ha = data["home_away"]
bg = data["big_games"]["groups"]

folders = {}
for m in measures:
    folders.setdefault(m["folder"][2:], []).append(m["name"])
measure_rows = "".join(f"<tr><td>{escape(f)}</td><td class='c'>{len(n)}</td><td>{escape(', '.join(n))}</td></tr>"
                       for f, n in folders.items())
dax = {m["name"]: m["dax"] for m in measures}

home_away_rows = "".join(
    f"<tr><td>{s}</td><td>{v}</td><td class='c'>{ha[s][v]['w']}</td><td class='c'>{ha[s][v]['d']}</td>"
    f"<td class='c'>{ha[s][v]['l']}</td><td class='c'>{ha[s][v]['gf']}</td><td class='c'>{ha[s][v]['ga']}</td>"
    f"<td class='c'>{ha[s][v]['pts']}</td></tr>"
    for s in ("2024/25", "2025/26") for v in ("Home", "Away"))

html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Data Visualization Project - Topic A</title>
<style>
@page {{ size: A4; margin: 2.3cm 2.2cm 2.2cm 2.2cm;
  @bottom-center {{ content: counter(page); font: 10pt Calibri, Arial, sans-serif; color: #444; }} }}
@page :first {{ @bottom-center {{ content: none; }} }}
body {{ font: 11pt/1.4 Calibri, "Segoe UI", Arial, sans-serif; color: #000; }}
h1 {{ font-size: 15pt; color: #1f3864; margin: 16pt 0 6pt; font-weight: bold; }}
h1, h2 {{ break-after: avoid; page-break-after: avoid; }}
h2 {{ font-size: 12pt; color: #1f3864; margin: 10pt 0 4pt; font-weight: bold; }}
p {{ margin: 0 0 7pt; text-align: justify; }}
ol, ul {{ margin: 0 0 7pt 18pt; padding: 0; }} li {{ margin-bottom: 3pt; text-align: justify; }}
table {{ border-collapse: collapse; width: 100%; margin: 4pt 0 4pt; font-size: 9.5pt; }}
th, td {{ border: 1px solid #000; padding: 2.5pt 5pt; vertical-align: top; text-align: left; }}
th {{ background: #d9d9d9; font-weight: bold; }}
td.c, th.c {{ text-align: center; }}
.tcap {{ font-size: 9.5pt; font-style: italic; text-align: center; margin: 0 0 9pt; }}
.fig {{ margin: 6pt 0 8pt; text-align: center; page-break-inside: avoid; }}
.fig img {{ border: 1px solid #999; }}
.cap {{ font-size: 9.5pt; font-style: italic; text-align: center; margin: 3pt 0 0; }}
.code {{ font: 8.5pt/1.3 Consolas, "Courier New", monospace; border: 1px solid #999; padding: 5pt 7pt; margin: 3pt 0 8pt;
  white-space: pre-wrap; page-break-inside: avoid; }}
.cover {{ height: 24.5cm; text-align: center; page-break-after: always; display: flex; flex-direction: column; }}
.cover .uni {{ font-size: 16pt; font-weight: bold; margin-top: 1.2cm; }}
.cover .fac {{ font-size: 13pt; margin-top: 4pt; }}
.cover .course {{ font-size: 12pt; margin-top: 4pt; }}
.cover .title {{ font-size: 22pt; font-weight: bold; color: #1f3864; margin-top: 4cm; line-height: 1.25; }}
.cover .sub {{ font-size: 13pt; margin-top: 10pt; }}
.cover table {{ width: 70%; margin: 2.2cm auto 0; font-size: 11pt; }}
.cover .date {{ margin-top: auto; font-size: 11pt; }}
.small {{ font-size: 9.5pt; }}
</style></head><body>

<div class="cover">
  <div class="uni">Alexandria University</div>
  <div class="fac">Faculty of Computer and Data Sciences</div>
  <div class="course">Data Visualization</div>
  <div class="title">Why Did Arsenal Win the<br>2025/26 Premier League?</div>
  <div class="sub">Power BI Project Report &ndash; Topic A (Football)</div>
  <table>
    <tr><th style="width:55%">Team member</th><th>Student ID</th></tr>
    <tr><td>&nbsp;</td><td>&nbsp;</td></tr><tr><td>&nbsp;</td><td>&nbsp;</td></tr><tr><td>&nbsp;</td><td>&nbsp;</td></tr>
    <tr><td>&nbsp;</td><td>&nbsp;</td></tr><tr><td>&nbsp;</td><td>&nbsp;</td></tr>
  </table>
  <p style="text-align:center;margin-top:14pt">Team: DataVizProject &nbsp;&nbsp;|&nbsp;&nbsp; File: Football_DataVizProject_PowerBI.pbix</p>
  <div class="date">December 2026</div>
</div>

<h1>1. Introduction</h1>
<p>Arsenal won the 2025/26 Premier League with 85 points (26 wins, 7 draws and 5 losses, 71 goals scored and 27 conceded),
finishing 7 points ahead of Manchester City. The aim of our project is to explain why this happened using data. We built an
interactive Power BI report with a home page and eight question pages, one page for each question in the project
description plus a page for our own questions.</p>
<p>In short, our analysis shows that the main reason was the defence. Arsenal conceded 8 goals fewer than any other team and
allowed the lowest expected goals against (xGA) in the league. They also scored the most set-piece goals (23) and were very strong
at home (47 of 57 possible points). Against the other top-six teams they were only average, but they almost never dropped points
against the rest of the league.</p>

<h1>2. Data Sources</h1>
<table>
<tr><th style="width:21%">Source</th><th>Data we used</th><th style="width:30%">Files</th><th class="c" style="width:9%">Rows</th></tr>
<tr><td>football-data.co.uk</td><td>All Premier League matches of 2025/26 and 2024/25: date, teams, goals, shots, corners and cards.</td><td>E0_2526.csv, E0_2425.csv</td><td class="c">760</td></tr>
<tr><td>FotMob (Opta data)</td><td>xG and xGA for each 2025/26 match, the situation of every goal (open play, corner, penalty ...), Arsenal player statistics per match and season totals per team.</td><td>fotmob_matches_2526.csv, fotmob_goals_2526.csv, fotmob_arsenal_player_match.csv, fotmob_team_season_stats.csv</td><td class="c">2,051</td></tr>
<tr><td>Our own lookup table</td><td>Links the team names used by the two sources (for example "Man City" and "Manchester City") to one code.</td><td>team_lookup.csv</td><td class="c">23</td></tr>
</table>
<p class="tcap">Table 1: Data sources</p>
<p>The project description suggests Understat for xG. When we collected the data Understat was not available (the site showed a
maintenance message) and FBref no longer publishes xG, so we used FotMob, which gives xG per match and per shot from the Opta model.
To check the data we compared our league table with the official one (it matches exactly) and checked that the FotMob goals add up
to the final score of all 380 matches.</p>

<h1>3. Data Cleaning in Power Query</h1>
<ol>
<li>We created a text parameter <i>DataFolder</i> for the folder of the CSV files and a small function <i>fnReadCsv</i> that reads a file and promotes the headers, so every query reads files the same way.</li>
<li>From the results files we kept 16 of more than 130 columns (the betting odds were removed), removed empty rows and changed the data types. The date column was converted using the English (UK) locale because the file uses the day/month/year format.</li>
<li>We added a Season column and appended the two seasons into one table.</li>
<li>Each match row was split into a home row and an away row (with a Venue column), and the two were appended. This gives one row per team per match (1,520 rows), which makes it easy to calculate anything for one team.</li>
<li>We added the columns Points (3, 1 or 0) and Result (W, D or L).</li>
<li>We created the Matchweek column as the project requires: we grouped the rows by season and team, sorted each group by date and time, and added an index column starting from 1.</li>
<li>Team names were replaced by codes by merging with the lookup table.</li>
<li>The FotMob xG values were merged using season, home team and away team as the key, and xG and xGA were chosen depending on the venue.</li>
<li>In the goals table, FotMob stores an own goal under the team of the player who scored it, so we moved own goals to the team that benefited from them.</li>
<li>In the player table we replaced ratings of 0 (players who were not rated) with null and added a clean-sheet flag (goalkeeper or defender, at least 60 minutes, team conceded 0).</li>
<li>The dimension tables were created in Power Query: final league positions using Group By and sorting, a date table from a list of dates, a matchweek table (1 to 38) and small tables typed by hand for seasons and goal types.</li>
</ol>

<h1>4. Data Model</h1>
<p>We used a star schema with four fact tables and seven dimension tables (Figure 1). All 19 relationships are one-to-many with a single
filter direction, from the dimension to the fact table.</p>
<ul>
<li><b>Fact tables:</b> FactTeamMatch (one row per team per match), FactGoal (one row per goal), FactPlayerMatch (one row per Arsenal player per match) and FactTeamSeason (one row per team per season).</li>
<li><b>Dimension tables:</b> DimTeam, DimOpponent, DimDate, DimMatchweek, DimSeason, DimPlayer and DimSituation. DimOpponent is a copy of DimTeam used for the opponent, so we can filter Arsenal's games by the opponent's group (top six or rest of league).</li>
<li>All measures are stored in a separate table called _Measures.</li>
</ul>
{figure("pbi-model.png", "Data model in Power BI (Model view)")}

<h1>5. DAX Measures</h1>
<p>We wrote {len(measures)} measures, organised in display folders (Table 2). The most important ones are the running totals and the rankings.</p>
<table><tr><th style="width:18%">Folder</th><th class="c" style="width:7%">No.</th><th>Measures</th></tr>{measure_rows}</table>
<p class="tcap">Table 2: DAX measures by folder</p>
<p><b>Running total.</b> Running Points adds up the points from matchweek 1 to the current matchweek:</p>
<div class="code">{escape(dax["Running Points"])}</div>
<p><b>Ranking.</b> League Position ranks the teams after each matchweek by points, then goal difference, then goals scored:</p>
<div class="code">{escape(dax["League Position"])}</div>
<p>Other examples are <i>Goals Against Rank</i> (RANKX, 1 = best defence), <i>League Avg Goals Against</i> (AVERAGEX over all teams)
and <i>Points vs Top 6</i> (CALCULATE with a filter on the opponent group).</p>

<h1>6. Report Pages</h1>
<p>The report has nine pages: a home page and eight question pages. All pages use the same theme and layout: a header with the question,
navigation buttons, KPI cards with a short answer, and charts whose titles state the finding. In total there are 64 visuals of 12
types (cards, line, bar, column, scatter, table, matrix, donut, treemap, gauge, decomposition tree and slicers).</p>
<ul>
<li><b>Slicers:</b> club (page 1), season (page 2), goal type (page 4), venue (page 5), position (page 6) and opponent group (page 7).</li>
<li><b>Drill-through:</b> page 7 (Big games) uses the opponent as its drill-through field. Right-clicking an opponent, for example in the games table on page 8, opens page 7 filtered to that club.</li>
<li><b>Custom tooltip:</b> on page 1 the league position line shows the match, points won, points so far, xG and xGA when hovering a week.</li>
<li><b>Buttons and bookmarks:</b> every page has navigation buttons, and page 1 has two bookmarks ("Arsenal vs City" and "Whole top 4").</li>
</ul>
{figure("pbi-race.jpg", "Page 1 - the title race", "88%")}

<h1>7. Main Findings</h1>
<h2>Q1. Title race</h2>
<p>Arsenal were first after 32 of their 38 matches. They went top at matchweek 7, lost first place only at matchweek 33 after losing 2-1 at
Manchester City, and then won their last five games. They were top for good from matchweek 34.</p>
<h2>Q2. Attack and defence</h2>
<p>Arsenal won mainly because they conceded less. Their 71 goals were the second highest (City scored 77), but their 27 goals conceded were
the lowest by 8 (City 35). The league average was 52.3 goals scored and conceded per team, and the top-four average was 68.3 scored and
40.3 conceded.</p>
<h2>Q3. Expected goals</h2>
<p>Arsenal scored 71 goals from 65.0 xG (6 more than expected) and conceded 27 from 28.2 xGA (about as expected). The important point is
that their xGA was by far the lowest in the league (next was City with 44.9), so opponents did not create many good chances.</p>
<h2>Q4. Set pieces</h2>
<p>23 of Arsenal's 71 goals (32%) came from set pieces: 17 from corners, 4 from free kicks and 2 from throw-ins. This was the highest number
in the league. 40 goals (56%) came from open play, 4 from penalties and 4 were own goals by opponents.</p>
<h2>Q5. Home and away</h2>
<table><tr><th>Season</th><th>Venue</th><th class="c">W</th><th class="c">D</th><th class="c">L</th><th class="c">GF</th><th class="c">GA</th><th class="c">Points</th></tr>{home_away_rows}</table>
<p class="tcap">Table 3: Arsenal at home and away</p>
<p>Most points were won at home (47 of 57). Compared with 2024/25 the total increased by 11 points, 8 of them at home, mainly because home
draws went down from 6 to 2.</p>
<h2>Q6. Key players</h2>
<p>Viktor Gyokeres scored the most goals (14, twice as many as the next players). Odegaard and Trossard had the most assists (6 each). David
Raya kept 19 clean sheets and played the most minutes (3,330), followed by Rice (3,099) and Zubimendi (3,001).</p>
<h2>Q7. Big games</h2>
<p>Against the other top-six teams Arsenal got {bg['Top 6']['pts']} points from {bg['Top 6']['games']} games (3 wins, 2 draws, 5 losses),
which is {bg['Top 6']['ppg']:.2f} points per game. Against the other teams they got {bg['Rest of league']['pts']} points from
{bg['Rest of league']['games']} games ({bg['Rest of league']['ppg']:.2f} per game), the best record in the league. So the title was
won through consistency against the rest of the league, not by winning the big games.</p>
<h2>Q8. Our own questions</h2>
<p>Arsenal kept 19 clean sheets and 17 of their 26 wins came without conceding, which gave 53 points (62% of the total). 14 wins were by
one goal only. The points were spread evenly over the season (45 in the first 19 games and 40 in the last 19).</p>

<h1>8. Limitations</h1>
<ul>
<li>The report shows which factors are linked to Arsenal's success, but it cannot prove the causes (for example coaching, injuries or the fixture list).</li>
<li>xG and the goal situations come from one provider (FotMob/Opta). Other providers such as Understat would give slightly different values.</li>
<li>Some samples are small. Ten games against the top six are not enough to make strong conclusions about big games.</li>
<li>The player clean-sheet rule is our own choice, and the top four and top six are based on the final table, not on how strong the teams were at the time of each match.</li>
</ul>

<h1>9. Conclusion</h1>
<p>Arsenal won the 2025/26 league mainly because of their defence, which allowed very few chances, together with strong set pieces and a
very good home record. Their consistency against teams outside the top six was more important than their results in the big games.</p>
<p class="small"><b>References:</b> football-data.co.uk (match results), fotmob.com (xG, goal situations and player statistics), Microsoft Power BI documentation.</p>
</body></html>"""

html_path = OUT / "Football_DataVizProject_Report.html"
html_path.write_text(html, encoding="utf-8")
pdf = OUT / "Football_DataVizProject_Report.pdf"
if pdf.exists():
    pdf.unlink()
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
profile = tempfile.mkdtemp(prefix="edge-pdf-")
subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                "--no-first-run", f"--print-to-pdf={pdf}", html_path.as_uri()], check=True, timeout=120)
for _ in range(120):
    if pdf.exists() and pdf.stat().st_size > 0:
        time.sleep(1)
        break
    time.sleep(0.5)
print("written", pdf, pdf.stat().st_size)
