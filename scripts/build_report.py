"""Writes the Power BI report pages and visuals (PBIR format) of Football_DataVizProject_PowerBI.

Each page below lists its visuals. A visual is a dict made by one of the helpers (card, line, bar, ...).
Every chart title states the finding, not just the field name (project rule 5.2).
Run:  python scripts/build_report.py
"""
import json
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "powerbi" / "Football_DataVizProject_PowerBI.Report"
DEFN = REPORT / "definition"
NS = uuid.UUID("0d7c9a52-3f0e-4c47-8f43-5b8a1e0c2d99")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
V_VISUAL = "2.4.0"
V_PAGE = "2.1.0"

RED, INK, PAPER, GOLD, GREY, NAVY, SKY = "#DB0007", "#1B1A17", "#F6F1E7", "#B08D3C", "#9A968C", "#1F3A5F", "#6CABDD"
W, H = 1280, 720


def nid(*parts):
    return uuid.uuid5(NS, "/".join(parts)).hex[:20]


# ---------- expression helpers ----------
def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, int):
        return {"expr": {"Literal": {"Value": f"{v}L"}}}
    if isinstance(v, float):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def col(table, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}


def mea(prop, table="_Measures"):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop}}


def agg(table, prop, fn=0):
    return {"Aggregation": {"Expression": col(table, prop), "Function": fn}}


def ref(field):
    if "Measure" in field:
        f = field["Measure"]
        return f"{f['Expression']['SourceRef']['Entity']}.{f['Property']}", f["Property"]
    if "Column" in field:
        f = field["Column"]
        return f"{f['Expression']['SourceRef']['Entity']}.{f['Property']}", f["Property"]
    c = field["Aggregation"]["Expression"]["Column"]
    name = {0: "Sum", 1: "Avg", 3: "Min", 4: "Max", 5: "CountNonNull"}[field["Aggregation"]["Function"]]
    return f"{name}({c['Expression']['SourceRef']['Entity']}.{c['Property']})", f"{name} of {c['Property']}"


def proj(field, display=None, active=None):
    qr, native = ref(field)
    p = {"field": field, "queryRef": qr, "nativeQueryRef": native}
    if display:
        p["displayName"] = display
    if active is not None:
        p["active"] = active
    return p


def roles(**kw):
    state = {}
    for role, fields in kw.items():
        if fields:
            state[role] = {"projections": [proj(*f) if isinstance(f, tuple) else proj(f) for f in fields]}
    return state


def cond_in(field, values):
    """Categorical filter field IN (values)."""
    table = field["Column"]["Expression"]["SourceRef"]["Entity"]
    prop = field["Column"]["Property"]
    return {
        "Version": 2,
        "From": [{"Name": "t", "Entity": table, "Type": 0}],
        "Where": [{"Condition": {"In": {
            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
            "Values": [[{"Literal": {"Value": "'" + v + "'" if isinstance(v, str) else f"{v}L"}}] for v in values]}}}]}


def flt(name, field, values):
    return {"name": name, "field": field, "type": "Categorical", "filter": cond_in(field, values)}


def title_obj(text, size=13, subtitle=None):
    o = {"title": [{"properties": {"show": lit(True), "text": lit(text), "fontSize": lit(float(size)),
                                   "fontColor": color(INK), "bold": lit(True), "fontFamily": lit("Segoe UI Semibold")}}],
         "background": [{"properties": {"show": lit(True), "color": color("#FFFFFF"), "transparency": lit(0.0)}}],
         "border": [{"properties": {"show": lit(True), "color": color("#E4DCCB"), "radius": lit(10.0)}}],
         "dropShadow": [{"properties": {"show": lit(False)}}],
         "padding": [{"properties": {"top": lit(6.0), "bottom": lit(6.0), "left": lit(10.0), "right": lit(10.0)}}]}
    if subtitle:
        o["subTitle"] = [{"properties": {"show": lit(True), "text": lit(subtitle), "fontColor": color("#5E5A50"),
                                         "fontSize": lit(10.0)}}]
    return o


def visual(kind, pos, query=None, objects=None, title=None, subtitle=None, filters=None, sort=None, container=None, extra=None):
    v = {"visualType": kind}
    if query:
        v["query"] = {"queryState": query}
        if sort:
            v["query"]["sortDefinition"] = {"sort": [{"field": sort[0], "direction": sort[1]}], "isDefaultSort": False}
    if objects:
        v["objects"] = objects
    vco = title_obj(title, subtitle=subtitle) if title else {}
    if container:
        vco.update(container)
    if vco:
        v["visualContainerObjects"] = vco
    v["drillFilterOtherVisuals"] = True
    if extra:
        v.update(extra)
    out = {"position": pos, "visual": v}
    if filters:
        out["filterConfig"] = {"filters": filters}
    return out


def P(x, y, w, h, z=0):
    return {"x": x, "y": y, "z": z, "width": w, "height": h}


# ---------- visual builders ----------
def card(x, y, w, h, measure, label, color_hex=INK, ars=True, filters=None):
    fl = list(filters or [])
    if ars:
        fl.append(flt("CardArs", F_TEAMKEY, ["ARS"]))
    return visual("card", P(x, y, w, h, 1000), roles(Values=[(mea(measure), label)]), filters=fl or None, objects={
        "labels": [{"properties": {"color": color(color_hex), "fontSize": lit(20.0 if h > 80 else 16.0), "fontFamily": lit("Segoe UI Semibold")}}],
        "categoryLabels": [{"properties": {"show": lit(True), "color": color("#5E5A50"), "fontSize": lit(10.0 if h > 80 else 9.0)}}]},
        container={"background": [{"properties": {"show": lit(True), "color": color("#FFFFFF")}}],
                   "border": [{"properties": {"show": lit(True), "color": color("#E4DCCB"), "radius": lit(10.0)}}]})


def textbox(x, y, w, h, runs, bg=None):
    paragraphs = []
    for r in runs:
        text, size, colr, bold = r
        paragraphs.append({"textRuns": [{"value": text, "textStyle": {"fontSize": f"{size}pt", "color": colr,
                                                                     "fontWeight": "bold" if bold else "normal",
                                                                     "fontFamily": "Segoe UI"}}]})
    cont = {"background": [{"properties": {"show": lit(bool(bg)), "color": color(bg or "#FFFFFF")}}],
            "border": [{"properties": {"show": lit(bool(bg)), "color": color("#E4DCCB"), "radius": lit(10.0)}}]}
    return visual("textbox", P(x, y, w, h, 2000), objects={"general": [{"properties": {"paragraphs": paragraphs}}]}, container=cont)


def shape(x, y, w, h, fill, radius=0):
    return visual("shape", P(x, y, w, h, 0), objects={
        "shape": [{"properties": {"tileShape": lit("rectangle"), "roundEdge": lit(float(radius))}}],
        "fill": [{"properties": {"show": lit(True)}},
                 {"properties": {"fillColor": color(fill), "transparency": lit(0.0)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit(False)}}]},
        container={"background": [{"properties": {"show": lit(False)}}], "border": [{"properties": {"show": lit(False)}}]})


def nav_button(x, y, w, h, text, target_page, active=False):
    fill = RED if active else "#FFFFFF"
    fc = "#FFFFFF" if active else INK
    return visual("actionButton", P(x, y, w, h, 3000), objects={
        "icon": [{"properties": {"show": lit(False)}}, {"properties": {"shapeType": lit("blank")}, "selector": {"id": "default"}}],
        "text": [{"properties": {"show": lit(True)}},
                 {"properties": {"text": lit(text), "fontColor": color(fc), "fontSize": lit(10.0),
                                 "fontFamily": lit("Segoe UI Semibold"), "horizontalAlignment": lit("center")}, "selector": {"id": "default"}}],
        "fill": [{"properties": {"show": lit(True)}},
                 {"properties": {"fillColor": color(fill), "transparency": lit(0.0)}, "selector": {"id": "default"}}],
        "outline": [{"properties": {"show": lit(True)}},
                    {"properties": {"lineColor": color(RED if active else "#D9CFBB"), "transparency": lit(0.0)}, "selector": {"id": "default"}}],
        "shape": [{"properties": {"roundEdge": lit(14.0)}, "selector": {"id": "default"}}]},
        container={"visualLink": [{"properties": {"show": lit(True), "type": lit("PageNavigation"),
                                                  "navigationSection": lit(target_page)}}],
                   "background": [{"properties": {"show": lit(False)}}], "border": [{"properties": {"show": lit(False)}}]})


def slicer(x, y, w, h, field, label, mode="Dropdown", default=None, single=False):
    objs = {"data": [{"properties": {"mode": lit(mode)}}],
            "header": [{"properties": {"show": lit(True), "text": lit(label), "fontColor": color(INK), "fontSize": lit(10.0)}}],
            "items": [{"properties": {"fontColor": color(INK), "fontSize": lit(10.0)}}]}
    if single:
        objs["selection"] = [{"properties": {"singleSelect": lit(True)}}]
    if default:
        objs["general"] = [{"properties": {"filter": {"filter": cond_in(field, default)}}}]
    return visual("slicer", P(x, y, w, h, 4000), roles(Values=[(field, label)]), objects=objs,
                  container={"background": [{"properties": {"show": lit(True), "color": color("#FFFFFF")}}],
                             "border": [{"properties": {"show": lit(True), "color": color("#E4DCCB"), "radius": lit(10.0)}}]})


def series_colors(field, mapping, default=None):
    out = [{"properties": {"fill": color(default)}}] if default else []
    for value, hexv in mapping.items():
        out.append({"properties": {"fill": color(hexv)},
                    "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": field,
                                                                      "Right": {"Literal": {"Value": f"'{value}'"}}}}}]}})
    return out


def line(x, y, w, h, title, cat, values, series=None, filters=None, colors=None, subtitle=None, y_reverse=False, labels=False,
         tooltip_page=None):
    objs = {"lineStyles": [{"properties": {"strokeWidth": lit(3)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit(True), "gridlineShow": lit(False)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit(True), "gridlineStyle": lit("dotted")}}],
            "legend": [{"properties": {"show": lit(True), "position": lit("Top")}}]}
    if y_reverse:
        objs["valueAxis"][0]["properties"].update({"invertAxis": lit(True), "start": lit(1.0), "end": lit(20.0)})
    if labels:
        objs["labels"] = [{"properties": {"show": lit(True)}}]
    if colors:
        objs["dataPoint"] = colors
    q = roles(Category=[cat], Y=values, Series=[series] if series else None)
    cont = None
    if tooltip_page:
        cont = {"visualTooltip": [{"properties": {"show": lit(True), "type": lit("ReportPage"), "section": lit(tooltip_page),
                                                  "showChartSpecificTooltips": lit(False)}}]}
    return visual("lineChart", P(x, y, w, h, 500), q, objects=objs, title=title, subtitle=subtitle, filters=filters, container=cont)


def bar(x, y, w, h, title, cat, values, kind="clusteredBarChart", series=None, filters=None, sort=None, colors=None,
        subtitle=None, single_color=None, labels=True):
    objs = {"labels": [{"properties": {"show": lit(labels), "fontSize": lit(9.0)}}],
            "legend": [{"properties": {"show": lit(bool(series) or len(values) > 1), "position": lit("Top")}}],
            "valueAxis": [{"properties": {"gridlineStyle": lit("dotted")}}]}
    if colors:
        objs["dataPoint"] = colors
    elif single_color:
        objs["dataPoint"] = [{"properties": {"fill": color(single_color)}}]
    q = roles(Category=[cat], Y=values, Series=[series] if series else None)
    return visual(kind, P(x, y, w, h, 500), q, objects=objs, title=title, subtitle=subtitle, filters=filters, sort=sort)


def scatter(x, y, w, h, title, details, xm, ym, filters=None, subtitle=None, legend=None, colors=None):
    objs = {"categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(8.0)}}],
            "bubbles": [{"properties": {"bubbleSize": lit(4)}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit(True), "gridlineStyle": lit("dotted")}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit(True), "gridlineStyle": lit("dotted")}}]}
    if colors:
        objs["dataPoint"] = colors
    q = roles(Category=[details], X=[xm], Y=[ym], Series=[legend] if legend else None)
    return visual("scatterChart", P(x, y, w, h, 500), q, objects=objs, title=title, subtitle=subtitle, filters=filters)


def table(x, y, w, h, title, fields, filters=None, sort=None, subtitle=None):
    objs = {"grid": [{"properties": {"gridHorizontal": lit(True), "rowPadding": lit(3)}}],
            "columnHeaders": [{"properties": {"fontColor": color("#FFFFFF"), "backColor": color(INK), "fontSize": lit(9.0)}}],
            "values": [{"properties": {"fontSize": lit(9.0)}}]}
    return visual("tableEx", P(x, y, w, h, 500), roles(Values=fields), objects=objs, title=title, subtitle=subtitle,
                  filters=filters, sort=sort)


def matrix(x, y, w, h, title, rows, cols, values, filters=None, subtitle=None):
    objs = {"columnHeaders": [{"properties": {"fontColor": color("#FFFFFF"), "backColor": color(INK), "fontSize": lit(9.0)}}],
            "rowHeaders": [{"properties": {"fontSize": lit(9.0)}}], "values": [{"properties": {"fontSize": lit(9.0)}}],
            "subTotals": [{"properties": {"rowSubtotals": lit(True), "columnSubtotals": lit(True)}}]}
    return visual("pivotTable", P(x, y, w, h, 500), roles(Rows=rows, Columns=cols, Values=values), objects=objs,
                  title=title, subtitle=subtitle, filters=filters)


def donut(x, y, w, h, title, cat, value, filters=None, colors=None, subtitle=None):
    objs = {"labels": [{"properties": {"show": lit(True), "labelStyle": lit("Category, percent of total")}}],
            "legend": [{"properties": {"show": lit(False)}}]}
    if colors:
        objs["dataPoint"] = colors
    return visual("donutChart", P(x, y, w, h, 500), roles(Category=[cat], Y=[value]), objects=objs, title=title,
                  subtitle=subtitle, filters=filters)


def treemap(x, y, w, h, title, group, value, filters=None, subtitle=None):
    objs = {"labels": [{"properties": {"show": lit(True)}}], "categoryLabels": [{"properties": {"show": lit(True)}}],
            "legend": [{"properties": {"show": lit(False)}}]}
    return visual("treemap", P(x, y, w, h, 500), roles(Group=[group], Values=[value]), objects=objs, title=title,
                  subtitle=subtitle, filters=filters)


def gauge(x, y, w, h, title, value, maxv, subtitle=None, filters=None):
    objs = {"dataPoint": [{"properties": {"fill": color(RED), "target": color(INK)}}],
            "calloutValue": [{"properties": {"color": color(INK)}}]}
    return visual("gauge", P(x, y, w, h, 500), roles(Y=[value], MaxValue=[maxv]), objects=objs, title=title,
                  subtitle=subtitle, filters=filters)


def decomp(x, y, w, h, title, value, explain, filters=None, subtitle=None):
    return visual("decompositionTreeVisual", P(x, y, w, h, 500), roles(Analyze=[value], ExplainBy=explain),
                  title=title, subtitle=subtitle, filters=filters)


# ---------- fields ----------
F_TEAM = col("DimTeam", "Team")
F_TEAMKEY = col("DimTeam", "TeamKey")
F_TOP4 = col("DimTeam", "IsTop4")
F_SEASON = col("DimSeason", "Season")
F_MW = col("DimMatchweek", "Matchweek")
F_VENUE = col("FactTeamMatch", "Venue")
F_OPP = col("DimOpponent", "Opponent")
F_OPPGRP = col("DimOpponent", "OpponentGroup")
F_PLAYER = col("DimPlayer", "Player")
F_POS = col("DimPlayer", "PositionName")
F_SITGRP = col("DimSituation", "SituationGroup")
F_SIT = col("DimSituation", "Situation")
F_MONTH = col("DimDate", "MonthYear")
F_MARGIN = col("FactTeamMatch", "Margin")

ONLY_ARS = lambda n: flt(n, F_TEAMKEY, ["ARS"])  # noqa: E731
TOP4 = lambda n: flt(n, F_TOP4, ["Top 4"])  # noqa: E731
SEASON_2526 = flt("PageSeason", F_SEASON, ["2025/26"])

TEAM_COLOURS = {"Arsenal": RED, "Man City": SKY, "Man United": INK, "Aston Villa": GOLD, "Liverpool": "#7A7A7A",
                "Bournemouth": "#C9B79C"}

PAGES = [
    ("home", "Home"), ("race", "1 Title race"), ("attack", "2 Attack & defence"), ("xg", "3 Expected goals"),
    ("setpieces", "4 Set pieces"), ("homeaway", "5 Home & away"), ("players", "6 Key players"),
    ("biggames", "7 Big games"), ("extra", "8 Our questions"), ("player", "Player profile"), ("tooltip", "Match tooltip"),
]
NAV = [p for p in PAGES if p[0] not in ("player", "tooltip")]


def header(page_key, title, question):
    vs = [shape(0, 0, W, 64, INK),
          textbox(24, 6, 760, 54, [(title, 20, "#FFFFFF", True), (question, 10, "#E9E2D2", False)])]
    # navigation bar
    x = 24
    for key, label in NAV:
        short = label if key != "home" else "Home"
        w = 128 if key != "home" else 64
        vs.append(nav_button(x, 72, w, 26, short.replace("Attack & defence", "Attack/defence"), pid(key), active=(key == page_key)))
        x += w + 6
    return vs


def pid(key):
    return "p_" + key


def answer_box(x, y, w, h, text):
    return textbox(x, y, w, h, [("THE ANSWER", 8, RED, True), (text, 11, INK, False)], bg="#FFFFFF")


def page_home():
    vs = [shape(0, 0, W, 300, INK),
          textbox(40, 26, 760, 150, [("PREMIER LEAGUE 2025/26", 11, "#E9C46A", True),
                                    ("Why did Arsenal win the league?", 30, "#FFFFFF", True),
                                    ("85 points, 7 clear of Manchester City. This report follows the season match by match and "
                                     "tests seven explanations with data.", 12, "#E9E2D2", False)]),
          answer_box(820, 26, 420, 150, "Mainly defence. Arsenal conceded 27 goals, the fewest in the league by 8, and allowed "
                     "the fewest chances (lowest xGA). A league-best 23 set-piece goals and an excellent home record "
                     "(47 of 57 points) turned that defence into wins.")]
    kpis = [("Points", "Points"), ("Record W-D-L", "Won-Drawn-Lost"), ("Goals For", "Goals scored"),
            ("Goals Against", "Goals conceded"), ("Clean Sheets", "Clean sheets")]
    x = 40
    for m, label in kpis:
        vs.append(card(x, 196, 228, 90, m, label, RED if m in ("Points", "Goals Against") else INK))
        x += 240
    vs.append(table(40, 310, 700, 395, "Final table: Arsenal finished 7 points clear of Manchester City",
                    [(col("DimTeam", "FinalPosition"), "Pos"), (F_TEAM, "Club"), (mea("Matches Played"), "P"),
                     (mea("Wins"), "W"), (mea("Draws"), "D"), (mea("Losses"), "L"), (mea("Goals For"), "GF"),
                     (mea("Goals Against"), "GA"), (mea("Goal Difference"), "GD"), (mea("Points"), "Pts")],
                    sort=(mea("Points"), "Descending")))
    vs.append(textbox(760, 310, 480, 40, [("Explore the questions", 14, INK, True)]))
    y = 352
    for i, (key, label) in enumerate(NAV[1:]):
        vs.append(nav_button(760 + (i % 2) * 244, y + (i // 2) * 42, 236, 34, label, pid(key)))
    vs.append(textbox(760, 528, 480, 177, [
        ("HOW TO USE THIS REPORT", 8, RED, True),
        ("Click a button to open a question. Every page has slicers (filters) at the top right. Right-click a player "
         "on page 6 and choose Drill through to open his profile. Hover over Arsenal's position line on page 1 to see the match "
         "behind each week.", 10, INK, False),
        ("Data: football-data.co.uk (results), FotMob (xG, goal types, player stats).", 8, "#5E5A50", False)], bg="#FFFFFF"))
    return vs


def page_race():
    vs = header("race", "1  The title race", "How did Arsenal's points grow week by week compared with their rivals? When did they go top for good?")
    vs += [
        slicer(1040, 104, 216, 70, F_TEAM, "Clubs shown", mode="Dropdown"),
        card(24, 110, 190, 76, "Weeks Top of the Table", "Matchweeks in 1st place", RED),
        card(226, 110, 190, 76, "Top for Good from Matchweek", "Top for good from MW", INK),
        card(428, 110, 190, 76, "Points", "Final points", INK),
        answer_box(630, 104, 400, 82, "Arsenal were top after 32 of their 38 games. They lost first place only once after "
                   "MW 7 (MW 33, after losing at Man City) and were never caught from MW 34."),
        line(24, 196, 800, 512, "Arsenal pulled clear in the autumn and held on in the spring",
             F_MW, [(mea("Running Points"), "Points so far")], series=(F_TEAM, "Club"),
             filters=[TOP4("TopFour")], colors=series_colors(F_TEAM, TEAM_COLOURS),
             subtitle="Running total of points after each matchweek (game number 1-38), final top four",
             tooltip_page=pid("tooltip")),
        line(836, 196, 420, 512, "Arsenal were 1st in every week but one from MW 7",
             F_MW, [(mea("League Position"), "League position")], filters=[ONLY_ARS("OnlyArs")],
             colors=[{"properties": {"fill": color(RED)}}], y_reverse=True,
             subtitle="Arsenal's place after each game (1 = top). Hover a week to see the match",
             tooltip_page=pid("tooltip")),
    ]
    return vs


def page_attack():
    vs = header("attack", "2  Attack and defence", "Did Arsenal win because they scored more or because they conceded less?")
    vs += [
        slicer(1040, 104, 216, 70, F_SEASON, "Season", default=["2025/26"], single=True),
        card(24, 110, 196, 76, "Goals For", "Arsenal goals scored", INK),
        card(232, 110, 196, 76, "Goals Against", "Arsenal goals conceded", RED),
        card(440, 110, 196, 76, "Goals Against Rank", "Defence rank (1 = best)", RED),
        card(648, 110, 196, 76, "Goals For Rank", "Attack rank (1 = best)", INK),
        answer_box(856, 104, 176, 82, "Conceding less. Attack: 2nd. Defence: 1st by a mile."),
        bar(24, 196, 400, 512, "Arsenal conceded 27: 8 fewer than any other club", F_TEAM,
            [(mea("Goals Against"), "Goals conceded")], sort=(mea("Goals Against"), "Ascending"),
            colors=series_colors(F_TEAM, {"Arsenal": RED}, default="#B9B2A3"), single_color=None,
            subtitle="Goals conceded by every club (fewer is better)"),
        scatter(436, 196, 420, 512, "Arsenal sit alone in the low-conceding corner", (F_TEAM, "Club"),
                (mea("Goals For"), "Goals scored"), (mea("Goals Against"), "Goals conceded"),
                subtitle="Each dot is a club. Right = scores more, lower = concedes less",
                colors=series_colors(F_TEAM, {"Arsenal": RED}, default="#6E695E")),
        bar(868, 196, 388, 250, "Arsenal scored 19 more than the average club...", F_TEAM,
            [(mea("Goals For"), "Goals scored"), (mea("League Avg Goals For"), "League average"),
             (mea("Top 4 Avg Goals For"), "Top-4 average")], kind="clusteredColumnChart", filters=[ONLY_ARS("ArsOnly1")],
            labels=True),
        bar(868, 458, 388, 250, "...but conceded 25 fewer than the average club", F_TEAM,
            [(mea("Goals Against"), "Goals conceded"), (mea("League Avg Goals Against"), "League average"),
             (mea("Top 4 Avg Goals Against"), "Top-4 average")], kind="clusteredColumnChart", filters=[ONLY_ARS("ArsOnly2")],
            labels=True),
    ]
    vs[-4]["visual"]["objects"]["dataPoint"] = series_colors(F_TEAM, {"Arsenal": RED}, default="#B9B2A3")
    return vs


def page_xg():
    vs = header("xg", "3  Expected goals (xG)", "Did Arsenal score more, or concede fewer, goals than expected?")
    vs += [
        card(24, 110, 196, 76, "xG", "Arsenal xG (expected scored)", INK),
        card(232, 110, 196, 76, "Goals minus xG", "Goals minus xG", INK),
        card(440, 110, 196, 76, "xGA", "Arsenal xGA (expected conceded)", RED),
        card(648, 110, 196, 76, "Goals Prevented (xGA minus GA)", "xGA minus goals conceded", RED),
        answer_box(856, 104, 400, 82, "Both, a little: 71 goals from 65 xG (+6) and 27 conceded from 28 xGA (+1). "
                   "The big story is xGA itself: rivals created by far the least against Arsenal."),
        scatter(24, 196, 520, 512, "Arsenal allowed the least chance quality in the league (xGA 28)", (F_TEAM, "Club"),
                (mea("xG"), "xG created"), (mea("xGA"), "xG allowed"),
                subtitle="Each dot is a club: right = creates more, lower = allows less",
                colors=series_colors(F_TEAM, {"Arsenal": RED}, default="#6E695E")),
        line(556, 196, 350, 250, "Arsenal's goals ran slightly ahead of their xG all season", F_MW,
             [(mea("Running Goals For"), "Goals"), (mea("Running xG"), "xG")], filters=[ONLY_ARS("ArsXg")]),
        line(556, 458, 350, 250, "Goals conceded tracked xGA almost exactly", F_MW,
             [(mea("Running Goals Against"), "Goals conceded"), (mea("Running xGA"), "xGA")], filters=[ONLY_ARS("ArsXga")]),
        bar(918, 196, 338, 512, "Finishing: Arsenal scored 6 more than expected", F_TEAM,
            [(mea("Goals minus xG"), "Goals minus xG")], sort=(mea("Goals minus xG"), "Descending"),
            colors=series_colors(F_TEAM, {"Arsenal": RED}, default="#B9B2A3"),
            subtitle="Goals scored minus xG, every club"),
    ]
    return vs


SIT_COLOURS = {"Open play": INK, "Set piece": RED, "Penalty": GOLD, "Own goal": GREY}


def page_setpieces():
    vs = header("setpieces", "4  Set pieces", "What share of Arsenal's goals came from set pieces and what share from open play?")
    vs += [
        slicer(1040, 104, 216, 70, F_SITGRP, "Goal type"),
        card(24, 110, 196, 76, "Set-Piece Goals", "Set-piece goals", RED),
        card(232, 110, 196, 76, "Set-Piece Share", "Share of all goals", RED),
        card(440, 110, 196, 76, "Open-Play Goals", "Open-play goals", INK),
        card(648, 110, 196, 76, "Set-Piece Goals Conceded", "Set-piece goals conceded", INK),
        answer_box(856, 104, 176, 82, "32% set pieces (23 of 71), 56% open play."),
        donut(24, 196, 380, 512, "About 1 in 3 Arsenal goals came from a set piece", F_SITGRP, (mea("Goals Scored (events)"), "Goals"),
              filters=[ONLY_ARS("ArsDonut")], colors=series_colors(F_SITGRP, SIT_COLOURS),
              subtitle="Arsenal goals by how they were created"),
        treemap(416, 196, 400, 512, "Corners alone produced 17 goals", F_SIT, (mea("Goals Scored (events)"), "Goals"),
                filters=[ONLY_ARS("ArsTree")], subtitle="Arsenal goals by situation"),
        bar(828, 196, 428, 512, "No club scored more set-piece goals than Arsenal (23)", F_TEAM,
            [(mea("Set-Piece Goals"), "Set-piece goals")], sort=(mea("Set-Piece Goals"), "Descending"),
            colors=series_colors(F_TEAM, {"Arsenal": RED}, default="#B9B2A3"), subtitle="Set-piece goals, every club (penalties excluded)"),
    ]
    return vs


def page_homeaway():
    vs = header("homeaway", "5  Home and away", "Where did Arsenal win their points? How does this compare with 2024/25?")
    vs += [
        slicer(1040, 104, 216, 70, F_VENUE, "Venue"),
        card(24, 110, 196, 76, "Home Points", "Home points", RED, filters=[flt("CardSeason", F_SEASON, ["2025/26"])]),
        card(232, 110, 196, 76, "Away Points", "Away points", INK, filters=[flt("CardSeason", F_SEASON, ["2025/26"])]),
        card(440, 110, 196, 76, "Points vs Previous Season", "Points vs 2024/25", RED, filters=[flt("CardSeason", F_SEASON, ["2025/26"])]),
        answer_box(648, 104, 384, 82, "At home: 47 points (15 wins in 19), 8 more than in 2024/25. "
                   "Away improved too (+3), mostly by turning draws into wins."),
        bar(24, 196, 520, 300, "The 11-point jump came mostly from home games (+8)", F_VENUE,
            [(mea("Points"), "Points")], kind="clusteredColumnChart", series=(F_SEASON, "Season"),
            filters=[ONLY_ARS("ArsHA")], colors=series_colors(F_SEASON, {"2025/26": RED, "2024/25": GREY})),
        gauge(556, 196, 330, 300, "Arsenal took 47 of a possible 57 home points", (mea("Home Points"), "Home points"),
              (mea("Max Home Points"), "Maximum"), filters=[ONLY_ARS("ArsGauge"), flt("GaugeSeason", F_SEASON, ["2025/26"])]),
        matrix(898, 196, 358, 300, "Home draws fell from 6 to 2", [(F_SEASON, "Season")], [(F_VENUE, "Venue")],
               [(mea("Wins"), "W"), (mea("Draws"), "D"), (mea("Losses"), "L"), (mea("Points"), "Pts")],
               filters=[ONLY_ARS("ArsMatrix")]),
        bar(24, 508, 1232, 200, "Arsenal won 15 home games in 2025/26: their strongest home record of the two seasons",
            F_MW, [(mea("Points"), "Points")], kind="clusteredColumnChart", series=(F_VENUE, "Venue"),
            filters=[ONLY_ARS("ArsMw"), flt("MwSeason", F_SEASON, ["2025/26"])],
            colors=series_colors(F_VENUE, {"Home": RED, "Away": INK}), labels=False,
            subtitle="Points won in each of the 38 games (3 = win, 1 = draw), coloured by venue"),
    ]
    return vs


def page_players():
    vs = header("players", "6  Key players", "Which players gave the most goals, assists, clean sheets and minutes?")
    pf = [ONLY_ARS("ArsPl")]
    vs += [
        slicer(1040, 104, 216, 70, F_POS, "Position"),
        answer_box(24, 104, 1004, 82, "Gyokeres scored 14 (twice anyone else). Odegaard and Trossard made 6 assists each. "
                   "Raya kept 19 clean sheets and played every minute but one game; Rice (3,099) and Zubimendi (3,001) "
                   "were the outfield ever-presents. Right-click a player > Drill through > Player profile."),
        bar(24, 196, 300, 512, "Gyokeres scored twice as many league goals as anyone else", F_PLAYER,
            [(mea("Player Goals"), "Goals")], sort=(mea("Player Goals"), "Descending"), single_color=RED, filters=pf),
        bar(336, 196, 300, 512, "Assists were shared: no player made more than 6", F_PLAYER,
            [(mea("Player Assists"), "Assists")], sort=(mea("Player Assists"), "Descending"), single_color=INK, filters=pf),
        bar(648, 196, 280, 250, "Raya and the centre-backs kept the clean sheets", F_PLAYER,
            [(mea("Player Clean Sheets"), "Clean sheets")], sort=(mea("Player Clean Sheets"), "Descending"),
            single_color=GOLD, filters=pf),
        treemap(648, 458, 280, 250, "Defenders and midfielders took most minutes", F_POS, (mea("Minutes"), "Minutes"),
                filters=pf),
        table(940, 196, 316, 512, "Raya, Rice and Zubimendi played the most minutes",
              [(F_PLAYER, "Player"), (mea("Appearances"), "Apps"), (mea("Minutes"), "Mins"), (mea("Player Goals"), "G"),
               (mea("Player Assists"), "A"), (mea("Player Clean Sheets"), "CS")], sort=(mea("Minutes"), "Descending"),
              filters=pf),
    ]
    return vs


def page_biggames():
    vs = header("biggames", "7  Big games", "How did Arsenal do against the top 6 compared with the other teams?")
    pf = [ONLY_ARS("ArsBig")]
    vs += [
        slicer(1040, 104, 216, 70, F_OPPGRP, "Opponent group"),
        card(24, 110, 196, 76, "PPG vs Top 6", "Points per game vs top 6", INK),
        card(232, 110, 196, 76, "PPG vs Rest", "Points per game vs the rest", RED),
        card(440, 110, 196, 76, "Points vs Top 6", "Points from 10 big games", INK),
        answer_box(648, 104, 384, 82, "Not by winning big games: only 11 points from 10 games against the top 6 "
                   "(1.1 per game). Arsenal won the league by beating everyone else: 74 points from 28 games."),
        bar(24, 196, 400, 300, "Against the rest Arsenal took 2.6 points a game, against the top 6 only 1.1", F_OPPGRP,
            [(mea("Points per Game"), "Points per game")], kind="clusteredColumnChart", filters=pf,
            colors=series_colors(F_OPPGRP, {"Top 6": INK, "Rest of league": RED})),
        matrix(436, 196, 420, 300, "Arsenal won only 3 of their 10 games against the top 6",
               [(F_OPP, "Opponent")], [(F_VENUE, "Venue")], [(mea("Match Score"), "Score")],
               filters=pf + [flt("BigOnly", F_OPPGRP, ["Top 6"])]),
        decomp(868, 196, 388, 300, "Most dropped points came from the top 6", (mea("Points Dropped"), "Points dropped"),
               [(F_OPPGRP, "Opponent group"), (F_VENUE, "Venue"), (F_OPP, "Opponent")], filters=pf),
        bar(24, 508, 1232, 200, "Points per game against the rest of the league: Arsenal were the best by far",
            F_TEAM, [(mea("PPG vs Rest"), "Points per game vs the rest")], kind="clusteredColumnChart",
            filters=[flt("Top6Teams", col("DimTeam", "TableGroup"), ["Top 6"])], sort=(mea("PPG vs Rest"), "Descending"),
            colors=series_colors(F_TEAM, {"Arsenal": RED}, default="#B9B2A3"), subtitle="The six best clubs, points per game against the other 14"),
    ]
    return vs


def page_extra():
    vs = header("extra", "8  Our questions", "Extra questions chosen by our team: when were the points won, and how close were the games?")
    pf = [ONLY_ARS("ArsEx")]
    vs += [
        card(24, 110, 220, 76, "Points from Clean Sheets", "Points from clean-sheet games", RED),
        card(256, 110, 220, 76, "Share of Points from Clean Sheets", "Share of all points", RED),
        answer_box(488, 104, 768, 82, "Q8a: 17 of 26 wins came with a clean sheet, worth 53 points (62% of the total). "
                   "Q8b: 14 wins were by a single goal: Arsenal won tight games rather than thrashing teams. "
                   "Q8c: points came steadily (45 in the first half, 40 in the second)."),
        bar(24, 196, 400, 512, "Q8b. Arsenal won 14 games by a single goal", F_MARGIN,
            [(mea("Matches Played"), "Games")], kind="clusteredColumnChart", filters=pf, single_color=RED,
            sort=(col("FactTeamMatch", "Margin"), "Ascending")),
        bar(436, 196, 820, 250, "Q8c. Arsenal collected points steadily from August to May", F_MONTH,
            [(mea("Points per Game"), "Points per game")], kind="clusteredColumnChart", filters=pf, single_color=INK),
        table(436, 458, 820, 250, "Every Arsenal game: 19 clean sheets, only 5 defeats",
              [(col("DimMatchweek", "Matchweek"), "MW"), (col("FactTeamMatch", "Date"), "Date"), (F_OPP, "Opponent"),
               (F_VENUE, "Venue"), (col("FactTeamMatch", "Score"), "Score"), (col("FactTeamMatch", "Result"), "Result"),
               (agg("FactTeamMatch", "xG"), "xG"), (agg("FactTeamMatch", "xGA"), "xGA")], filters=pf),
    ]
    return vs


def page_player():
    vs = [shape(0, 0, W, 64, INK),
          visual("card", P(24, 8, 760, 50, 2000), roles(Values=[(mea("Selected Player Title"), "Player")]), objects={
              "labels": [{"properties": {"color": color("#FFFFFF"), "fontSize": lit(16.0)}}],
              "categoryLabels": [{"properties": {"show": lit(False)}}]},
              container={"background": [{"properties": {"show": lit(False)}}]}),
          nav_button(1100, 18, 150, 30, "Back to Key players", pid("players"))]
    x = 24
    for m, label in [("Appearances", "Appearances"), ("Minutes", "Minutes"), ("Player Goals", "Goals"),
                     ("Player Assists", "Assists"), ("Player Clean Sheets", "Clean sheets"), ("Average Rating", "Avg rating")]:
        vs.append(card(x, 80, 196, 80, m, label, RED if m == "Player Goals" else INK))
        x += 206
    vs.append(line(24, 176, 600, 530, "How his goals added up over the season", F_MW,
                   [(mea("Running Player Goals"), "Goals so far")], colors=[{"properties": {"fill": color(RED)}}]))
    vs.append(table(636, 176, 620, 530, "Every league match he played",
                    [(col("FactPlayerMatch", "FixtureLabel"), "Match"), (agg("FactPlayerMatch", "Minutes"), "Mins"),
                     (agg("FactPlayerMatch", "Goals"), "G"), (agg("FactPlayerMatch", "Assists"), "A"),
                     (agg("FactPlayerMatch", "xG"), "xG"), (agg("FactPlayerMatch", "Rating", 1), "Rating")]))
    return vs


def page_tooltip():
    return [
        visual("card", P(8, 8, 304, 60, 10), roles(Values=[(mea("Tooltip Match Text"), "Match")]), objects={
            "labels": [{"properties": {"color": color(INK), "fontSize": lit(16.0)}}],
            "categoryLabels": [{"properties": {"show": lit(False)}}]}),
        card(8, 76, 148, 70, "xG", "xG", INK, ars=False), card(164, 76, 148, 70, "xGA", "xGA", RED, ars=False),
        card(8, 154, 148, 70, "Points", "Points won", RED, ars=False), card(164, 154, 148, 70, "Running Points", "Points so far", INK, ars=False),
    ]


BUILDERS = {"home": page_home, "race": page_race, "attack": page_attack, "xg": page_xg, "setpieces": page_setpieces,
            "homeaway": page_homeaway, "players": page_players, "biggames": page_biggames, "extra": page_extra,
            "player": page_player, "tooltip": page_tooltip}


def page_json(key, display):
    p = {"$schema": f"{SCHEMA}/page/{V_PAGE}/schema.json", "name": pid(key), "displayName": display,
         "displayOption": "FitToPage", "height": H, "width": W,
         "objects": {"background": [{"properties": {"color": color(PAPER), "transparency": lit(0.0)}}],
                     "outspace": [{"properties": {"color": color(PAPER)}}]}}
    filters = [] if key in ("homeaway", "attack") else [dict(SEASON_2526)]
    if key == "player":
        p["pageBinding"] = {"name": "PlayerDrill", "type": "Drillthrough",
                            "parameters": [{"name": "PlayerParam", "boundFilter": "PlayerDrillFilter",
                                            "fieldExpr": F_PLAYER}]}
        filters.append({"name": "PlayerDrillFilter", "field": F_PLAYER, "type": "Categorical", "howCreated": "Drillthrough"})
    if key == "tooltip":
        p["height"], p["width"] = 232, 320
        p["displayOption"] = "ActualSize"
        p["visibility"] = "HiddenInViewMode"
        p["type"] = "Tooltip"
        p["pageBinding"] = {"name": "TooltipBinding", "type": "Tooltip", "parameters": []}
    if key == "player":
        p["visibility"] = "HiddenInViewMode"
    if filters:
        p["filterConfig"] = {"filters": filters}
    return p


def write():
    pages_dir = DEFN / "pages"
    keep = {}  # visuals added by hand in Power BI Desktop (e.g. the bookmark navigator) survive a rebuild
    for vj in pages_dir.glob("*/visuals/*/visual.json"):
        if json.loads(vj.read_text(encoding="utf-8"))["visual"]["visualType"] in ("bookmarkNavigator",):
            keep[vj.parent.relative_to(pages_dir)] = vj.read_text(encoding="utf-8")
    if pages_dir.exists():
        shutil.rmtree(pages_dir)
    pages_dir.mkdir(parents=True)
    count, types = 0, set()
    for key, display in PAGES:
        pdir = pages_dir / pid(key)
        (pdir / "visuals").mkdir(parents=True)
        (pdir / "page.json").write_text(json.dumps(page_json(key, display), indent=2), encoding="utf-8")
        for i, v in enumerate(BUILDERS[key]()):
            name = nid(key, str(i))
            v = {"$schema": f"{SCHEMA}/visualContainer/{V_VISUAL}/schema.json", "name": name, **v}
            v["position"]["tabOrder"] = i
            vdir = pdir / "visuals" / name
            vdir.mkdir()
            (vdir / "visual.json").write_text(json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8")
            if v["visual"]["visualType"] not in ("shape", "textbox", "actionButton"):
                count += 1
                types.add(v["visual"]["visualType"])
    for rel, txt in keep.items():
        (pages_dir / rel).mkdir(parents=True, exist_ok=True)
        (pages_dir / rel / "visual.json").write_text(txt, encoding="utf-8")
    (pages_dir / "pages.json").write_text(json.dumps({
        "$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json",
        "pageOrder": [pid(k) for k, _ in PAGES], "activePageName": pid("home")}, indent=2), encoding="utf-8")
    print(f"{len(PAGES)} pages, {count} data visuals, types: {sorted(types)}")


if __name__ == "__main__":
    write()
