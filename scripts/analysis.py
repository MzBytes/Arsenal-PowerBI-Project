"""Recompute every headline number of the report from the raw files.

Two uses:
  1. A second, independent check of the Power BI measures (the numbers must match).
  2. Writes docs/assets/data.json, the data the study-guide website draws its charts from.
Run:  python scripts/analysis.py
"""
import csv
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

lookup = list(csv.DictReader(open(RAW / "team_lookup.csv", encoding="utf-8")))
FD2CODE = {r["FootballDataName"]: r["Code"] for r in lookup}
FM2CODE = {r["FotMobName"]: r["Code"] for r in lookup}
FMID2CODE = {r["FotMobTeamId"]: r["Code"] for r in lookup}
CODE = {r["Code"]: r for r in lookup}

SET_PIECE = {"FromCorner": "Corner", "SetPiece": "Free kick (indirect)", "FreeKick": "Direct free kick",
             "ThrowInSetPiece": "Throw-in"}
OPEN_PLAY = {"RegularPlay": "Open play", "FastBreak": "Counter-attack", "IndividualPlay": "Individual play"}


def situation_group(sit, own_goal):
    if own_goal:
        return "Own goal", "Own goal by opponent"
    if sit == "Penalty":
        return "Penalty", "Penalty"
    if sit in SET_PIECE:
        return "Set piece", SET_PIECE[sit]
    return "Open play", OPEN_PLAY.get(sit, sit)


# ---------- results (football-data.co.uk) ----------
def load_results(path, season):
    rows = []
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if not r["HomeTeam"]:
            continue
        d = datetime.strptime(r["Date"], "%d/%m/%Y")
        hg, ag = int(r["FTHG"]), int(r["FTAG"])
        for team, opp, gf, ga, venue, sh, sot in (
                (r["HomeTeam"], r["AwayTeam"], hg, ag, "Home", r["HS"], r["HST"]),
                (r["AwayTeam"], r["HomeTeam"], ag, hg, "Away", r["AS"], r["AST"])):
            pts = 3 if gf > ga else 1 if gf == ga else 0
            rows.append(dict(season=season, date=d, time=r["Time"], team=FD2CODE[team], opp=FD2CODE[opp],
                             gf=gf, ga=ga, pts=pts, venue=venue, res="W" if pts == 3 else "D" if pts else "L",
                             home=FD2CODE[r["HomeTeam"]], away=FD2CODE[r["AwayTeam"]], shots=int(sh), sot=int(sot)))
    rows.sort(key=lambda x: (x["team"], x["date"], x["time"]))
    mw = defaultdict(int)
    for x in rows:
        mw[x["team"]] += 1
        x["mw"] = mw[x["team"]]
    return rows


cur = load_results(RAW / "E0_2526.csv", "2025/26")
prev = load_results(RAW / "E0_2425.csv", "2024/25")

# attach FotMob xG + match id (key = season + home + away, unique inside a season)
fm = {}
for r in csv.DictReader(open(RAW / "fotmob_matches_2526.csv", encoding="utf-8")):
    fm[(FM2CODE[r["HomeTeam"]], FM2CODE[r["AwayTeam"]])] = r
for x in cur:
    m = fm[(x["home"], x["away"])]
    x["match_id"] = m["MatchID"]
    home = x["venue"] == "Home"
    x["xg"] = float(m["Home_xG"] if home else m["Away_xG"])
    x["xga"] = float(m["Away_xG"] if home else m["Home_xG"])


def table(rows, upto=38):
    t = defaultdict(lambda: dict(p=0, gf=0, ga=0, w=0, d=0, l=0, mp=0))
    for x in rows:
        if x["mw"] > upto:
            continue
        s = t[x["team"]]
        s["p"] += x["pts"]; s["gf"] += x["gf"]; s["ga"] += x["ga"]; s["mp"] += 1
        s[x["res"].lower()] += 1
    return sorted(t.items(), key=lambda kv: (-kv[1]["p"], -(kv[1]["gf"] - kv[1]["ga"]), -kv[1]["gf"]))


final = table(cur)
order = [t for t, _ in final]
TOP4, TOP6 = order[:4], order[:6]
ars = [x for x in cur if x["team"] == "ARS"]

out = {"teams": {c: {"name": CODE[c]["ShortName"], "colour": CODE[c]["Colour"]} for c in CODE}}
out["table"] = [dict(pos=i + 1, team=t, **s, gd=s["gf"] - s["ga"]) for i, (t, s) in enumerate(final)]
out["top4"], out["top6"] = TOP4, TOP6

# Q1 title race
race = {}
for t in TOP4:
    c, pts = 0, []
    for x in [r for r in cur if r["team"] == t]:
        c += x["pts"]; pts.append(c)
    race[t] = pts
positions = {n: {t: i + 1 for i, (t, _) in enumerate(table(cur, n))} for n in range(1, 39)}
ars_pos = [positions[n]["ARS"] for n in range(1, 39)]
top_for_good = max(n for n in range(1, 39) if ars_pos[n - 1] != 1) + 1
out["race"] = {"points": race, "arsenal_position": ars_pos, "top_for_good_from": top_for_good,
               "weeks_top": sum(p == 1 for p in ars_pos),
               "arsenal_results": [dict(mw=x["mw"], opp=x["opp"], venue=x["venue"], gf=x["gf"], ga=x["ga"],
                                        res=x["res"], date=x["date"].strftime("%d %b %Y"), xg=x["xg"], xga=x["xga"])
                                   for x in ars]}

# Q2 attack vs defence
league_gf = sum(s["gf"] for _, s in final) / 20
top4_gf = sum(s["gf"] for t, s in final if t in TOP4) / 4
top4_ga = sum(s["ga"] for t, s in final if t in TOP4) / 4
out["attack_defence"] = {"league_avg_gf": league_gf, "league_avg_ga": league_gf, "top4_avg_gf": top4_gf,
                         "top4_avg_ga": top4_ga, "teams": [dict(team=t, gf=s["gf"], ga=s["ga"]) for t, s in final]}

# Q3 xG
season = list(csv.DictReader(open(RAW / "fotmob_team_season_stats.csv", encoding="utf-8")))
xg_rows = []
for t, s in final:
    xs = [x for x in cur if x["team"] == t]
    xg_rows.append(dict(team=t, gf=s["gf"], ga=s["ga"], xg=round(sum(x["xg"] for x in xs), 2),
                        xga=round(sum(x["xga"] for x in xs), 2)))
cum_g = cum_xg = cum_ga = cum_xga = 0
ars_cum = []
for x in ars:
    cum_g += x["gf"]; cum_xg += x["xg"]; cum_ga += x["ga"]; cum_xga += x["xga"]
    ars_cum.append(dict(mw=x["mw"], goals=cum_g, xg=round(cum_xg, 2), ga=cum_ga, xga=round(cum_xga, 2)))
out["xg"] = {"teams": xg_rows, "arsenal_cumulative": ars_cum}

# Q4 set pieces (goals credited to the team that benefits; own goals flip sides)
goals = []
home_away = {r["MatchID"]: (r["HomeTeamId"], r["AwayTeamId"]) for r in csv.DictReader(open(RAW / "fotmob_matches_2526.csv", encoding="utf-8"))}
for g in csv.DictReader(open(RAW / "fotmob_goals_2526.csv", encoding="utf-8")):
    h, a = home_away[g["MatchID"]]
    own = g["IsOwnGoal"] == "1"
    benefit = (a if g["TeamId"] == h else h) if own else g["TeamId"]
    grp, detail = situation_group(g["Situation"], own)
    goals.append(dict(team=FMID2CODE[benefit], player=g["Player"], minute=int(g["Minute"] or 0), group=grp,
                      detail=detail, match=g["MatchID"]))
by_team = defaultdict(lambda: defaultdict(int))
for g in goals:
    by_team[g["team"]][g["group"]] += 1
ars_detail = defaultdict(int)
for g in goals:
    if g["team"] == "ARS":
        ars_detail[g["detail"]] += 1
out["set_pieces"] = {"by_team": {t: dict(v) for t, v in by_team.items()}, "arsenal_detail": dict(ars_detail)}

# Q5 home and away
ha = {}
for name, rows in (("2025/26", cur), ("2024/25", prev)):
    a = [x for x in rows if x["team"] == "ARS"]
    ha[name] = {v: dict(pts=sum(x["pts"] for x in a if x["venue"] == v),
                        w=sum(x["res"] == "W" for x in a if x["venue"] == v),
                        d=sum(x["res"] == "D" for x in a if x["venue"] == v),
                        l=sum(x["res"] == "L" for x in a if x["venue"] == v),
                        gf=sum(x["gf"] for x in a if x["venue"] == v),
                        ga=sum(x["ga"] for x in a if x["venue"] == v)) for v in ("Home", "Away")}
out["home_away"] = ha

# Q6 players
pm = list(csv.DictReader(open(RAW / "fotmob_arsenal_player_match.csv", encoding="utf-8")))
ga_by_match = {x["match_id"]: x["ga"] for x in ars}
players = defaultdict(lambda: dict(apps=0, starts=0, min=0, g=0, a=0, cs=0, xg=0.0, xa=0.0, pos=""))
for r in pm:
    p = players[r["Player"]]
    p["pos"] = p["pos"] or r["Position"]
    p["apps"] += 1; p["starts"] += int(r["Started"]); p["min"] += int(r["Minutes"])
    p["g"] += int(r["Goals"]); p["a"] += int(r["Assists"])
    p["xg"] += float(r["xG"]); p["xa"] += float(r["xA"])
    if ga_by_match[r["MatchID"]] == 0 and int(r["Minutes"]) >= 60 and r["Position"] in ("GK", "DEF"):
        p["cs"] += 1
out["players"] = sorted([dict(name=n, **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in p.items()})
                         for n, p in players.items()], key=lambda p: -p["min"])

# Q7 big games
big = []
for x in ars:
    big.append(dict(mw=x["mw"], opp=x["opp"], venue=x["venue"], gf=x["gf"], ga=x["ga"], pts=x["pts"],
                    group="Top 6" if x["opp"] in TOP6 else "Rest of league"))
grp = {}
for gname in ("Top 6", "Rest of league"):
    s = [b for b in big if b["group"] == gname]
    grp[gname] = dict(games=len(s), pts=sum(b["pts"] for b in s), gf=sum(b["gf"] for b in s),
                      ga=sum(b["ga"] for b in s), ppg=round(sum(b["pts"] for b in s) / len(s), 2))
# how did the other top-6 sides do against the "rest"? (context for the finding)
rest_ppg = {}
for t in TOP6:
    s = [x for x in cur if x["team"] == t and x["opp"] not in TOP6]
    rest_ppg[t] = round(sum(x["pts"] for x in s) / len(s), 2)
out["big_games"] = {"matches": [b for b in big if b["group"] == "Top 6"], "groups": grp,
                    "top6_ppg_vs_rest": rest_ppg}

# extra team question: how many points did Arsenal win from losing or level positions late? -> keep simple:
# "Where were the points won?" by match phase (first / second half of the season)
halves = {h: sum(x["pts"] for x in ars if (x["mw"] <= 19) == (h == "1-19")) for h in ("1-19", "20-38")}
out["extra"] = {"points_by_half": halves,
                "one_goal_wins": sum(1 for x in ars if x["res"] == "W" and x["gf"] - x["ga"] == 1),
                "clean_sheet_wins": sum(1 for x in ars if x["res"] == "W" and x["ga"] == 0),
                "clean_sheets": sum(1 for x in ars if x["ga"] == 0)}

docs = ROOT / "docs" / "assets"
docs.mkdir(parents=True, exist_ok=True)
(docs / "data.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")

# ---- console summary ----
print("Final top 6:", TOP6)
print("Arsenal position by MW:", ars_pos, "top for good from MW", top_for_good, "weeks top", out["race"]["weeks_top"])
print("League avg GF/GA %.2f | Top-4 avg GF %.2f GA %.2f" % (league_gf, top4_gf, top4_ga))
a = next(r for r in xg_rows if r["team"] == "ARS")
print("Arsenal xG %.1f vs goals %d (diff %+.1f) | xGA %.1f vs GA %d (diff %+.1f)" % (a["xg"], a["gf"], a["gf"] - a["xg"], a["xga"], a["ga"], a["xga"] - a["ga"]))
print("Arsenal goals by group:", dict(by_team["ARS"]), "detail:", dict(ars_detail))
print("Set-piece goals by team:", sorted(((t, v.get("Set piece", 0)) for t, v in by_team.items()), key=lambda x: -x[1])[:6])
print("Home/away:", ha)
print("Top scorers:", sorted(((p["name"], p["g"]) for p in out["players"]), key=lambda x: -x[1])[:5])
print("Top assists:", sorted(((p["name"], p["a"]) for p in out["players"]), key=lambda x: -x[1])[:5])
print("Clean sheets (GK/DEF 60+ min):", sorted(((p["name"], p["cs"]) for p in out["players"]), key=lambda x: -x[1])[:6])
print("Minutes:", [(p["name"], p["min"]) for p in out["players"][:6]])
print("Big games:", grp, "Top-6 ppg vs rest:", rest_ppg)
print("Extra:", out["extra"])
