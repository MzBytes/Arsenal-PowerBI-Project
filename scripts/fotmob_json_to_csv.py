"""Turn the FotMob export (collected in the browser from the public match pages) into flat CSV files.

Input : data/raw/fotmob_export.json  -> {"matches": [...], "res": {matchId: {...}}, "pl": {matchId: [...]}}
Output: data/raw/fotmob_matches_2526.csv        one row per match (xG, shots, possession)
        data/raw/fotmob_goals_2526.csv          one row per goal (team, scorer, minute, situation)
        data/raw/fotmob_arsenal_player_match.csv one row per Arsenal player per match
These are still "raw" files: names, types and joins are cleaned later in Power Query.
"""
import csv
import json
import sys
from pathlib import Path

RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "data" / "raw"
data = json.loads((RAW / "fotmob_export.json").read_text(encoding="utf-8-sig"))
matches, res, pl = data["matches"], data["res"], data["pl"]
POS = {0: "GK", 1: "DEF", 2: "MID", 3: "FWD"}


def pair(v, i):
    if not v:
        return ""
    x = v[i]
    return str(x).replace("%", "") if x is not None else ""


with open(RAW / "fotmob_matches_2526.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["MatchID", "KickoffUTC", "Round", "HomeTeamId", "HomeTeam", "AwayTeamId", "AwayTeam", "Score",
                "Home_xG", "Away_xG", "HomeShots", "AwayShots", "HomeShotsOnTarget", "AwayShotsOnTarget",
                "HomePossession", "AwayPossession"])
    for m in matches:
        r = res.get(m["id"], {})
        w.writerow([m["id"], m["t"], m["rd"], m["hid"], m["h"], m["aid"], m["a"], m["sc"],
                    pair(r.get("xg"), 0), pair(r.get("xg"), 1), pair(r.get("sh"), 0), pair(r.get("sh"), 1),
                    pair(r.get("sot"), 0), pair(r.get("sot"), 1), pair(r.get("poss"), 0), pair(r.get("poss"), 1)])

with open(RAW / "fotmob_goals_2526.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["MatchID", "TeamId", "Player", "Minute", "Situation", "ShotType", "IsOwnGoal", "Shot_xG"])
    for m in matches:
        for g in res.get(m["id"], {}).get("goals", []):
            w.writerow([m["id"], *g])

with open(RAW / "fotmob_arsenal_player_match.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["MatchID", "PlayerID", "Player", "Position", "Started", "IsGoalkeeper", "Minutes", "Goals",
                "Assists", "xG", "xA", "Rating", "Shots", "ChancesCreated"])
    for mid, rows in pl.items():
        for r in rows:
            pid, name, pos, started, gk, *rest = r
            w.writerow([mid, pid, name, POS.get(pos, ""), started or 0, gk, *rest])

print("matches", len(matches), "with stats", sum(1 for m in matches if res.get(m["id"], {}).get("xg")),
      "goals", sum(len(v.get("goals", [])) for v in res.values()), "arsenal matches", len(pl))
