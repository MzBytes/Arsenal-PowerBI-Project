# Why did Arsenal win the 2025/26 Premier League?

Data Visualization project (Topic A, Football): an interactive **Power BI** report that answers the question with data,
plus a written report and a study-guide website for the team.

**Study guide (live):** https://mzbytes.github.io/Arsenal-PowerBI-Project/

## The answer in one paragraph

Arsenal won with 85 points (26-7-5, 71 scored, 27 conceded), 7 ahead of Manchester City, **mainly through defence**:
they conceded 8 fewer goals than any other club and allowed by far the least chance quality (xGA 28.2). They added
the league's most set-piece goals (23, 32% of their goals) and took 47 of 57 home points. They were ordinary against
the top six (1.10 points per game) but almost never slipped against the other fourteen clubs (2.64, the best in the league).

## Deliverables

| File | What |
|---|---|
| [`Football_DataVizProject_PowerBI.pbix`](Football_DataVizProject_PowerBI.pbix) | The Power BI report to submit (9 pages, model and 85 measures) |
| [`report/Football_DataVizProject_Report.pdf`](report/Football_DataVizProject_Report.pdf) | Written report: question, sources, cleaning steps, data model, DAX measures, findings, limits |
| [`powerbi/`](powerbi/) | The same report as a Power BI Project (`.pbip`): the model in TMDL and the pages in PBIR, readable text |
| [`docs/`](docs/) | The study-guide website (GitHub Pages) |
| [`data/raw/`](data/raw/) | The seven input files |
| [`scripts/`](scripts/) | Helpers: FotMob export → CSV, independent re-check of every number, model/report generators |

## Brief requirements → where they are met

| Requirement | Where |
|---|---|
| Import and clean data with Power Query, Matchweek created in Power Query | `Results_Long` query (home/away unpivot, Group by + index = Matchweek), 13 steps listed in the written report |
| Star schema, ≥ 1 fact and ≥ 2 dimensions | 4 facts (FactTeamMatch, FactGoal, FactPlayerMatch, FactTeamSeason), 7 dimensions, 19 one-to-many relationships |
| DAX incl. running totals and rankings | `Running Points`, `Running xG`, `League Position` (RANKX), `Goals Against Rank`, … (85 measures) |
| ≥ 5 pages, ≥ 20 visuals, ≥ 6 visual types | 9 pages (Home + 8 questions), 64 data visuals, 12 types (card, line, bar, column, scatter, table, matrix, donut, treemap, gauge, decomposition tree, slicer) |
| Titles state the finding, one theme | e.g. "Arsenal conceded 27: 8 fewer than any other club"; theme `Arsenal Story` |
| ≥ 3 slicers, drill-through, custom tooltip, buttons, bookmark | Club / Season / Goal-type / Venue / Position / Opponent-group slicers; drill-through into page 7 Big games (by opponent); custom tooltip on Arsenal's position line (page 1); navigation bar; bookmarks "Arsenal vs City" and "Whole top 4" |

## Data sources

* **football-data.co.uk**: every 2025/26 and 2024/25 Premier League match (`E0_2526.csv`, `E0_2425.csv`).
* **FotMob** (Opta event data), public match pages: xG/xGA for all 380 matches, the situation of all 1,045 goals,
  Arsenal player stats for 38 matches, season team totals. Understat (named in the brief) was offline during data
  collection and FBref no longer has xG, so FotMob was used for xG, xGA and set-piece goals.
* **team_lookup.csv**: our mapping of the club names used by the two sources to one code.

Checks: the computed table reproduces the brief (Arsenal 85, 26-7-5, 71-27; City 78); FotMob goals match the final
score of all 380 matches (1,045 goals in both sources).

## Opening the report

1. Install Power BI Desktop (free).
2. Open `Football_DataVizProject_PowerBI.pbix`. The data is already inside the file.
3. To refresh from the CSVs on another computer: *Home → Transform data → Edit parameters → DataFolder* = the full
   path of `data\raw\` (ending with `\`), then *Refresh*.

## Re-running the helpers (optional)

```powershell
python scripts/analysis.py              # recompute every headline number, writes docs/assets/data.json
python scripts/build_model.py           # writes the TMDL model files
python scripts/build_report.py          # writes the PBIR report pages
python scripts/build_written_report.py  # writes report/*.pdf
```
