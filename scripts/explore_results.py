"""Quick checks on the football-data.co.uk results (used to verify the Power BI numbers)."""
import csv, sys
from collections import defaultdict
from datetime import datetime

def load(path):
    rows = []
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if not r["HomeTeam"]:
            continue
        d = datetime.strptime(r["Date"], "%d/%m/%Y")
        hg, ag = int(r["FTHG"]), int(r["FTAG"])
        for team, opp, gf, ga, venue in ((r["HomeTeam"], r["AwayTeam"], hg, ag, "Home"), (r["AwayTeam"], r["HomeTeam"], ag, hg, "Away")):
            pts = 3 if gf > ga else 1 if gf == ga else 0
            rows.append(dict(date=d, time=r["Time"], team=team, opp=opp, gf=gf, ga=ga, pts=pts, venue=venue))
    rows.sort(key=lambda x: (x["team"], x["date"], x["time"]))
    mw = defaultdict(int)
    for x in rows:
        mw[x["team"]] += 1
        x["mw"] = mw[x["team"]]
    return rows

def table(rows):
    t = defaultdict(lambda: dict(p=0, gf=0, ga=0, w=0, d=0, l=0))
    for x in rows:
        s = t[x["team"]]; s["p"] += x["pts"]; s["gf"] += x["gf"]; s["ga"] += x["ga"]
        s["w" if x["pts"] == 3 else "d" if x["pts"] == 1 else "l"] += 1
    return sorted(t.items(), key=lambda kv: (-kv[1]["p"], -(kv[1]["gf"] - kv[1]["ga"]), -kv[1]["gf"]))

cur = load(sys.argv[1]); prev = load(sys.argv[2])
final = table(cur)
order = [t for t, _ in final]
top4, top6 = order[:4], order[:6]
print("Top4", top4, "Top6", top6)
# position by matchweek
pos_by_mw = {}
for n in range(1, 39):
    tb = table([x for x in cur if x["mw"] <= n])
    pos_by_mw[n] = {t: i + 1 for i, (t, _) in enumerate(tb)}
ars = [pos_by_mw[n]["Arsenal"] for n in range(1, 39)]
print("Arsenal position by MW:", ars)
last_not_top = max([n for n in range(1, 39) if ars[n - 1] != 1], default=0)
print("Top for good from MW", last_not_top + 1)
cum = defaultdict(list)
for t in top4:
    c = 0
    for x in [r for r in cur if r["team"] == t]:
        c += x["pts"]; cum[t].append(c)
for t in top4: print(t, "pts by MW", cum[t])
lg = sum(s["gf"] for _, s in final) / 20
print("League avg GF/GA", lg, "Top4 avg GF", sum(s["gf"] for t, s in final if t in top4) / 4, "Top4 avg GA", sum(s["ga"] for t, s in final if t in top4) / 4)
for season, rows in (("2025/26", cur), ("2024/25", prev)):
    a = [x for x in rows if x["team"] == "Arsenal"]
    for v in ("Home", "Away"):
        s = [x for x in a if x["venue"] == v]
        print(season, v, "pts", sum(x["pts"] for x in s), "W/D/L", sum(x["pts"] == 3 for x in s), sum(x["pts"] == 1 for x in s), sum(x["pts"] == 0 for x in s), "GF", sum(x["gf"] for x in s), "GA", sum(x["ga"] for x in s))
a = [x for x in cur if x["team"] == "Arsenal"]
for grp, f in (("vs Top6", lambda x: x["opp"] in top6), ("vs Others", lambda x: x["opp"] not in top6)):
    s = [x for x in a if f(x)]
    print(grp, "games", len(s), "pts", sum(x["pts"] for x in s), "ppg", round(sum(x["pts"] for x in s) / len(s), 2), "GF", sum(x["gf"] for x in s), "GA", sum(x["ga"] for x in s))
for x in a:
    if x["opp"] in top6: print("  ", x["mw"], x["venue"], x["opp"], x["gf"], x["ga"])
print("Clean sheets", sum(x["ga"] == 0 for x in a))
# longest unbeaten etc
prevt = table(prev); print("2024/25 Arsenal", [s for t, s in prevt if t == "Arsenal"], "pos", [t for t, _ in prevt].index("Arsenal") + 1)
