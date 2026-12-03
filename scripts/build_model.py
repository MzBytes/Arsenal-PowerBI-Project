"""Writes the TMDL table, relationship and measure files of the Power BI semantic model.

Everything that defines the model lives in this one file:
  * TABLES        - each table's columns and the Power Query (M) code that loads and cleans it
  * RELATIONSHIPS - the star schema (every relationship is many-to-one, single direction)
  * MEASURES      - every DAX measure, grouped in display folders
Run:  python scripts/build_model.py
"""
from pathlib import Path
import textwrap
import uuid

ROOT = Path(__file__).resolve().parents[1]
DEF = ROOT / "powerbi" / "Football_DataVizProject_PowerBI.SemanticModel" / "definition"
NS = uuid.UUID("6f1c2d0a-5b7e-4c1a-9a51-3a2f0e9b7c11")


def tag(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


def q(name):
    return f"'{name}'" if any(c in name for c in " -/()%&") else name


# column spec: (name, dataType, extra dict)
S, I, D, F, B = "string", "int64", "dateTime", "double", "boolean"

TABLES = {}

TABLES["FactTeamMatch"] = dict(
    description="Fact table. One row per team per match, both seasons (2 x 380 matches x 2 teams = 1,520 rows).",
    columns=[
        ("TeamMatchKey", S, dict(hidden=True)), ("MatchKey", S, dict(hidden=True)), ("MatchID", I, dict(hidden=True, summarizeBy="none")),
        ("Season", S, {}), ("Date", D, dict(formatString="dd mmm yyyy")), ("Time", S, {}),
        ("Matchweek", I, dict(summarizeBy="none")), ("TeamKey", S, dict(hidden=True)), ("OpponentKey", S, dict(hidden=True)),
        ("HomeKey", S, dict(hidden=True)), ("AwayKey", S, dict(hidden=True)),
        ("Venue", S, {}), ("Result", S, {}), ("Score", S, {}), ("FixtureLabel", S, {}),
        ("Margin", S, dict(sortByColumn="MarginOrder")), ("MarginOrder", I, dict(hidden=True, summarizeBy="none")),
        ("GoalsFor", I, {}), ("GoalsAgainst", I, {}), ("Points", I, {}),
        ("Shots", I, {}), ("ShotsAgainst", I, {}), ("ShotsOnTarget", I, {}), ("ShotsOnTargetAgainst", I, {}),
        ("Corners", I, {}), ("YellowCards", I, {}), ("RedCards", I, {}),
        ("xG", F, dict(formatString="0.00")), ("xGA", F, dict(formatString="0.00")), ("Possession", I, {}),
    ],
    m="""
let
    Source = Results_Long,
    XgPerMatch = Table.SelectColumns(FotMob_Matches, {"Season", "HomeKey", "AwayKey", "MatchID", "Home_xG", "Away_xG", "HomePossession", "AwayPossession"}),
    // A home team meets each away team once per season, so Season + HomeKey + AwayKey identifies a match in both sources.
    MergedXg = Table.NestedJoin(Source, {"Season", "HomeKey", "AwayKey"}, XgPerMatch, {"Season", "HomeKey", "AwayKey"}, "FM", JoinKind.LeftOuter),
    ExpandedXg = Table.ExpandTableColumn(MergedXg, "FM", {"MatchID", "Home_xG", "Away_xG", "HomePossession", "AwayPossession"}),
    AddedXg = Table.AddColumn(ExpandedXg, "xG", each if [Venue] = "Home" then [Home_xG] else [Away_xG], type nullable number),
    AddedXga = Table.AddColumn(AddedXg, "xGA", each if [Venue] = "Home" then [Away_xG] else [Home_xG], type nullable number),
    AddedPossession = Table.AddColumn(AddedXga, "Possession", each if [Venue] = "Home" then [HomePossession] else [AwayPossession], Int64.Type),
    RemovedHelpers = Table.RemoveColumns(AddedPossession, {"Home_xG", "Away_xG", "HomePossession", "AwayPossession"}),
    AddedMatchKey = Table.AddColumn(RemovedHelpers, "MatchKey", each [Season] & "-" & [HomeKey] & "-" & [AwayKey], type text),
    AddedTeamMatchKey = Table.AddColumn(AddedMatchKey, "TeamMatchKey", each [MatchKey] & "-" & [TeamKey], type text),
    AddedScore = Table.AddColumn(AddedTeamMatchKey, "Score", each Text.From([GoalsFor]) & "-" & Text.From([GoalsAgainst]), type text),
    AddedFixture = Table.AddColumn(AddedScore, "FixtureLabel", each "MW" & Text.PadStart(Text.From([Matchweek]), 2, "0") & " " & (if [Venue] = "Home" then "vs " else "at ") & [OpponentKey], type text),
    AddedMargin = Table.AddColumn(AddedFixture, "Margin", each
        let d = [GoalsFor] - [GoalsAgainst] in
        if d >= 3 then "Won by 3+" else if d = 2 then "Won by 2" else if d = 1 then "Won by 1" else if d = 0 then "Draw" else if d = -1 then "Lost by 1" else "Lost by 2+", type text),
    AddedMarginOrder = Table.AddColumn(AddedMargin, "MarginOrder", each
        let d = [GoalsFor] - [GoalsAgainst] in
        if d >= 3 then 1 else if d = 2 then 2 else if d = 1 then 3 else if d = 0 then 4 else if d = -1 then 5 else 6, Int64.Type),
    Typed = Table.TransformColumnTypes(AddedMarginOrder, {{"MatchID", Int64.Type}})
in
    Typed""")

TABLES["FactGoal"] = dict(
    description="Fact table. One row per goal in 2025/26 (FotMob shot map), with how the goal was created.",
    columns=[
        ("GoalID", I, dict(hidden=True, summarizeBy="none")), ("MatchID", I, dict(hidden=True, summarizeBy="none")),
        ("Season", S, {}), ("Date", D, dict(formatString="dd mmm yyyy")), ("Matchweek", I, dict(summarizeBy="none")),
        ("TeamKey", S, dict(hidden=True)), ("OpponentKey", S, dict(hidden=True)), ("Venue", S, {}),
        ("Scorer", S, {}), ("Minute", I, dict(summarizeBy="none")), ("SituationKey", S, dict(hidden=True)),
        ("ShotType", S, {}), ("IsOwnGoal", I, dict(summarizeBy="none")), ("Shot_xG", F, dict(formatString="0.00")),
    ],
    m="""
let
    Source = fnReadCsv("fotmob_goals_2526.csv"),
    Typed = Table.TransformColumnTypes(Source, {{"MatchID", Int64.Type}, {"TeamId", Int64.Type}, {"Player", type text}, {"Minute", Int64.Type}, {"Situation", type text}, {"ShotType", type text}, {"IsOwnGoal", Int64.Type}}),
    TypedXg = Table.TransformColumnTypes(Typed, {{"Shot_xG", type number}}, "en-US"),
    MatchTeams = Table.SelectColumns(FotMob_Matches, {"MatchID", "HomeTeamId", "AwayTeamId"}),
    MergedMatch = Table.ExpandTableColumn(Table.NestedJoin(TypedXg, {"MatchID"}, MatchTeams, {"MatchID"}, "M", JoinKind.LeftOuter), "M", {"HomeTeamId", "AwayTeamId"}),
    // FotMob stores an own goal under the team of the player who scored it; the goal counts for the other team.
    AddedBenefitTeam = Table.AddColumn(MergedMatch, "BenefitTeamId", each if [IsOwnGoal] = 1 then (if [TeamId] = [HomeTeamId] then [AwayTeamId] else [HomeTeamId]) else [TeamId], Int64.Type),
    Codes = Table.SelectColumns(TeamLookup, {"FotMobTeamId", "Code"}),
    MappedTeam = Table.ExpandTableColumn(Table.NestedJoin(AddedBenefitTeam, {"BenefitTeamId"}, Codes, {"FotMobTeamId"}, "T", JoinKind.LeftOuter), "T", {"Code"}, {"TeamKey"}),
    AddedSituationKey = Table.AddColumn(MappedTeam, "SituationKey", each if [IsOwnGoal] = 1 then "OwnGoal" else [Situation], type text),
    TeamGames = Table.SelectColumns(Table.SelectRows(FactTeamMatch, each [MatchID] <> null), {"MatchID", "TeamKey", "Season", "Date", "Matchweek", "OpponentKey", "Venue"}),
    MergedGame = Table.ExpandTableColumn(Table.NestedJoin(AddedSituationKey, {"MatchID", "TeamKey"}, TeamGames, {"MatchID", "TeamKey"}, "G", JoinKind.LeftOuter), "G", {"Season", "Date", "Matchweek", "OpponentKey", "Venue"}),
    Renamed = Table.RenameColumns(MergedGame, {{"Player", "Scorer"}}),
    Kept = Table.SelectColumns(Renamed, {"MatchID", "Season", "Date", "Matchweek", "TeamKey", "OpponentKey", "Venue", "Scorer", "Minute", "SituationKey", "ShotType", "IsOwnGoal", "Shot_xG"}),
    AddedId = Table.AddIndexColumn(Kept, "GoalID", 1, 1, Int64.Type)
in
    AddedId""")

TABLES["FactPlayerMatch"] = dict(
    description="Fact table. One row per Arsenal player per 2025/26 league match he played (FotMob player stats).",
    columns=[
        ("PlayerMatchKey", S, dict(hidden=True)), ("MatchID", I, dict(hidden=True, summarizeBy="none")),
        ("PlayerID", I, dict(hidden=True, summarizeBy="none")), ("TeamKey", S, dict(hidden=True)),
        ("Season", S, {}), ("Date", D, dict(formatString="dd mmm yyyy")), ("Matchweek", I, dict(summarizeBy="none")),
        ("OpponentKey", S, dict(hidden=True)), ("Venue", S, {}), ("FixtureLabel", S, {}),
        ("Started", I, {}), ("Minutes", I, {}), ("Goals", I, {}), ("Assists", I, {}),
        ("xG", F, dict(formatString="0.00")), ("xA", F, dict(formatString="0.00")), ("Rating", F, dict(formatString="0.00", summarizeBy="average")),
        ("Shots", I, {}), ("ChancesCreated", I, {}), ("TeamConceded", I, {}), ("CleanSheet", I, {}),
    ],
    m="""
let
    Source = fnReadCsv("fotmob_arsenal_player_match.csv"),
    Typed = Table.TransformColumnTypes(Source, {{"MatchID", Int64.Type}, {"PlayerID", Int64.Type}, {"Player", type text}, {"Position", type text}, {"Started", Int64.Type}, {"IsGoalkeeper", Int64.Type}, {"Minutes", Int64.Type}, {"Goals", Int64.Type}, {"Assists", Int64.Type}, {"Shots", Int64.Type}, {"ChancesCreated", Int64.Type}}),
    TypedDecimals = Table.TransformColumnTypes(Typed, {{"xG", type number}, {"xA", type number}, {"Rating", type number}}, "en-US"),
    // FotMob gives a rating of 0 to players who came on too late to be rated: that is "no rating", not a score of zero.
    RatingZeroToNull = Table.ReplaceValue(TypedDecimals, 0, null, Replacer.ReplaceValue, {"Rating"}),
    ArsenalGames = Table.SelectColumns(Table.SelectRows(FactTeamMatch, each [TeamKey] = "ARS" and [Season] = "2025/26"), {"MatchID", "TeamKey", "Season", "Date", "Matchweek", "OpponentKey", "Venue", "FixtureLabel", "GoalsAgainst"}),
    MergedGame = Table.ExpandTableColumn(Table.NestedJoin(RatingZeroToNull, {"MatchID"}, ArsenalGames, {"MatchID"}, "G", JoinKind.Inner), "G", {"TeamKey", "Season", "Date", "Matchweek", "OpponentKey", "Venue", "FixtureLabel", "GoalsAgainst"}),
    Renamed = Table.RenameColumns(MergedGame, {{"GoalsAgainst", "TeamConceded"}}),
    // Clean sheet credit (Fantasy Premier League rule): goalkeeper or defender, played 60+ minutes, team conceded 0.
    AddedCleanSheet = Table.AddColumn(Renamed, "CleanSheet", each if [TeamConceded] = 0 and [Minutes] >= 60 and List.Contains({"GK", "DEF"}, [Position]) then 1 else 0, Int64.Type),
    AddedKey = Table.AddColumn(AddedCleanSheet, "PlayerMatchKey", each Text.From([MatchID]) & "-" & Text.From([PlayerID]), type text),
    Removed = Table.RemoveColumns(AddedKey, {"Player", "Position", "IsGoalkeeper"})
in
    Removed""")

TABLES["FactTeamSeason"] = dict(
    description="Fact table. One row per team per season with FotMob season totals (xG, set-piece goals, clean sheets ...).",
    columns=[
        ("TeamKey", S, dict(hidden=True)), ("Season", S, {}),
        ("SeasonxG", F, dict(formatString="0.0")), ("SeasonxGA", F, dict(formatString="0.0")),
        ("SetPieceGoals", I, {}), ("SetPiecexG", F, dict(formatString="0.0")), ("SetPieceGoalsConceded", I, {}),
        ("CleanSheets", I, {}), ("PossessionPct", F, dict(formatString="0.0", summarizeBy="average")),
        ("BigChances", I, {}), ("BigChancesMissed", I, {}), ("PenaltiesWon", I, {}),
        ("ShotsOnTargetPerMatch", F, dict(formatString="0.0", summarizeBy="average")),
        ("TouchesOppBox", I, {}), ("Corners", I, {}), ("YellowCards", I, {}),
    ],
    m="""
let
    Source = fnReadCsv("fotmob_team_season_stats.csv"),
    Typed = Table.TransformColumnTypes(Source, {{"Season", type text}, {"FotMobTeamId", Int64.Type}, {"Team", type text}, {"SetPieceGoals", Int64.Type}, {"SetPieceGoalsConceded", Int64.Type}, {"CleanSheets", Int64.Type}, {"BigChances", Int64.Type}, {"BigChancesMissed", Int64.Type}, {"PenaltiesWon", Int64.Type}, {"TouchesOppBox", Int64.Type}, {"Corners", Int64.Type}, {"YellowCards", Int64.Type}}),
    TypedDecimals = Table.TransformColumnTypes(Typed, {{"xG", type number}, {"xGA", type number}, {"SetPieceXG", type number}, {"PossessionPct", type number}, {"ShotsOnTargetPerMatch", type number}}, "en-US"),
    Codes = Table.SelectColumns(TeamLookup, {"FotMobTeamId", "Code"}),
    Mapped = Table.ExpandTableColumn(Table.NestedJoin(TypedDecimals, {"FotMobTeamId"}, Codes, {"FotMobTeamId"}, "T", JoinKind.LeftOuter), "T", {"Code"}, {"TeamKey"}),
    Renamed = Table.RenameColumns(Mapped, {{"xG", "SeasonxG"}, {"xGA", "SeasonxGA"}, {"SetPieceXG", "SetPiecexG"}}),
    Removed = Table.RemoveColumns(Renamed, {"FotMobTeamId", "Team"})
in
    Removed""")

TABLES["DimTeam"] = dict(
    description="Dimension. One row per club (23 clubs across the two seasons) with its final 2025/26 position and group.",
    columns=[
        ("TeamKey", S, {}), ("Team", S, {}), ("FullName", S, {}), ("Colour", S, {}),
        ("FinalPosition", I, dict(summarizeBy="none")), ("PreviousPosition", I, dict(summarizeBy="none")),
        ("TableGroup", S, dict(sortByColumn="TableGroupOrder")), ("TableGroupOrder", I, dict(hidden=True, summarizeBy="none")),
        ("IsTop4", S, {}), ("IsArsenal", S, {}),
    ],
    m="""
let
    Lookup = TeamLookup,
    FinalPositions = (season as text, columnName as text) as table =>
        let
            Rows = Table.SelectRows(Results_Long, each [Season] = season),
            Totals = Table.Group(Rows, {"TeamKey"}, {{"Pts", each List.Sum([Points]), Int64.Type}, {"GF", each List.Sum([GoalsFor]), Int64.Type}, {"GA", each List.Sum([GoalsAgainst]), Int64.Type}}),
            WithGD = Table.AddColumn(Totals, "GD", each [GF] - [GA], Int64.Type),
            // Premier League tie-breakers: points, then goal difference, then goals scored.
            Sorted = Table.Sort(WithGD, {{"Pts", Order.Descending}, {"GD", Order.Descending}, {"GF", Order.Descending}}),
            Ranked = Table.AddIndexColumn(Sorted, columnName, 1, 1, Int64.Type)
        in
            Table.SelectColumns(Ranked, {"TeamKey", columnName}),
    WithFinal = Table.ExpandTableColumn(Table.NestedJoin(Lookup, {"Code"}, FinalPositions("2025/26", "FinalPosition"), {"TeamKey"}, "F", JoinKind.LeftOuter), "F", {"FinalPosition"}),
    WithPrevious = Table.ExpandTableColumn(Table.NestedJoin(WithFinal, {"Code"}, FinalPositions("2024/25", "PreviousPosition"), {"TeamKey"}, "P", JoinKind.LeftOuter), "P", {"PreviousPosition"}),
    AddedGroup = Table.AddColumn(WithPrevious, "TableGroup", each if [FinalPosition] = null then "Not in 2025/26" else if [FinalPosition] <= 6 then "Top 6" else "Rest of league", type text),
    AddedGroupOrder = Table.AddColumn(AddedGroup, "TableGroupOrder", each if [TableGroup] = "Top 6" then 1 else if [TableGroup] = "Rest of league" then 2 else 3, Int64.Type),
    AddedTop4 = Table.AddColumn(AddedGroupOrder, "IsTop4", each if [FinalPosition] <> null and [FinalPosition] <= 4 then "Top 4" else "Not top 4", type text),
    AddedArsenal = Table.AddColumn(AddedTop4, "IsArsenal", each if [Code] = "ARS" then "Arsenal" else "Other clubs", type text),
    Renamed = Table.RenameColumns(AddedArsenal, {{"Code", "TeamKey"}, {"ShortName", "Team"}, {"FotMobName", "FullName"}}),
    Kept = Table.SelectColumns(Renamed, {"TeamKey", "Team", "FullName", "Colour", "FinalPosition", "PreviousPosition", "TableGroup", "TableGroupOrder", "IsTop4", "IsArsenal"})
in
    Kept""")

TABLES["DimOpponent"] = dict(
    description="Dimension. The same clubs as DimTeam, playing the role of the opponent (a role-playing dimension).",
    columns=[
        ("OpponentKey", S, {}), ("Opponent", S, {}), ("OpponentFullName", S, {}),
        ("OpponentFinalPosition", I, dict(summarizeBy="none")),
        ("OpponentGroup", S, dict(sortByColumn="OpponentGroupOrder")), ("OpponentGroupOrder", I, dict(hidden=True, summarizeBy="none")),
        ("OpponentIsTop4", S, {}),
    ],
    m="""
let
    Source = DimTeam,
    Renamed = Table.RenameColumns(Source, {{"TeamKey", "OpponentKey"}, {"Team", "Opponent"}, {"FullName", "OpponentFullName"}, {"FinalPosition", "OpponentFinalPosition"}, {"TableGroup", "OpponentGroup"}, {"TableGroupOrder", "OpponentGroupOrder"}, {"IsTop4", "OpponentIsTop4"}}),
    Kept = Table.SelectColumns(Renamed, {"OpponentKey", "Opponent", "OpponentFullName", "OpponentFinalPosition", "OpponentGroup", "OpponentGroupOrder", "OpponentIsTop4"})
in
    Kept""")

TABLES["DimDate"] = dict(
    description="Dimension. Calendar from 1 Aug 2024 to 30 Jun 2026 (marked as the model's date table).",
    data_category="Time",
    columns=[
        ("Date", D, dict(formatString="dd mmm yyyy", isKey=True)), ("Year", I, dict(summarizeBy="none")),
        ("MonthNumber", I, dict(hidden=True, summarizeBy="none")), ("Month", S, dict(sortByColumn="MonthNumber")),
        ("MonthYear", S, dict(sortByColumn="MonthYearSort")), ("MonthYearSort", I, dict(hidden=True, summarizeBy="none")),
        ("Weekday", S, dict(sortByColumn="WeekdayNumber")), ("WeekdayNumber", I, dict(hidden=True, summarizeBy="none")),
    ],
    m="""
let
    StartDate = #date(2024, 8, 1),
    EndDate = #date(2026, 6, 30),
    Dates = List.Dates(StartDate, Duration.Days(EndDate - StartDate) + 1, #duration(1, 0, 0, 0)),
    AsTable = Table.FromList(Dates, Splitter.SplitByNothing(), type table [Date = date]),
    AddedYear = Table.AddColumn(AsTable, "Year", each Date.Year([Date]), Int64.Type),
    AddedMonthNumber = Table.AddColumn(AddedYear, "MonthNumber", each Date.Month([Date]), Int64.Type),
    AddedMonth = Table.AddColumn(AddedMonthNumber, "Month", each Date.ToText([Date], "MMM", "en-GB"), type text),
    AddedMonthYear = Table.AddColumn(AddedMonth, "MonthYear", each Date.ToText([Date], "MMM yyyy", "en-GB"), type text),
    AddedMonthYearSort = Table.AddColumn(AddedMonthYear, "MonthYearSort", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type),
    AddedWeekday = Table.AddColumn(AddedMonthYearSort, "Weekday", each Date.ToText([Date], "ddd", "en-GB"), type text),
    AddedWeekdayNumber = Table.AddColumn(AddedWeekday, "WeekdayNumber", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type)
in
    AddedWeekdayNumber""")

TABLES["DimMatchweek"] = dict(
    description="Dimension. Matchweek 1 to 38 = a team's game number in date order.",
    columns=[
        ("Matchweek", I, dict(summarizeBy="none")), ("MatchweekLabel", S, dict(sortByColumn="Matchweek")),
        ("SeasonHalf", S, {}),
    ],
    m="""
let
    Source = Table.FromList({1..38}, Splitter.SplitByNothing(), type table [Matchweek = Int64.Type]),
    AddedLabel = Table.AddColumn(Source, "MatchweekLabel", each "MW " & Text.PadStart(Text.From([Matchweek]), 2, "0"), type text),
    AddedHalf = Table.AddColumn(AddedLabel, "SeasonHalf", each if [Matchweek] <= 19 then "First half (MW 1-19)" else "Second half (MW 20-38)", type text)
in
    AddedHalf""")

TABLES["DimSeason"] = dict(
    description="Dimension. The two seasons compared.",
    columns=[("Season", S, dict(sortByColumn="SeasonOrder")), ("SeasonOrder", I, dict(hidden=True, summarizeBy="none")), ("ArsenalFinish", S, {})],
    m="""
let
    Source = #table(type table [Season = text, SeasonOrder = Int64.Type, ArsenalFinish = text], {{"2024/25", 1, "2nd (74 pts)"}, {"2025/26", 2, "Champions (85 pts)"}})
in
    Source""")

TABLES["DimPlayer"] = dict(
    description="Dimension. One row per Arsenal player used in the 2025/26 league season.",
    columns=[
        ("PlayerID", I, dict(summarizeBy="none")), ("Player", S, {}),
        ("Position", S, dict(sortByColumn="PositionOrder")), ("PositionOrder", I, dict(hidden=True, summarizeBy="none")),
        ("PositionName", S, dict(sortByColumn="PositionOrder")),
    ],
    m="""
let
    Source = fnReadCsv("fotmob_arsenal_player_match.csv"),
    Typed = Table.TransformColumnTypes(Source, {{"PlayerID", Int64.Type}, {"Player", type text}, {"Position", type text}}),
    Kept = Table.SelectColumns(Typed, {"PlayerID", "Player", "Position"}),
    // A player can be listed in different positions in different games: keep the one he played most often.
    Grouped = Table.Group(Kept, {"PlayerID"}, {{"Player", each List.First([Player]), type text}, {"Position", each List.Mode([Position]), type text}}),
    AddedOrder = Table.AddColumn(Grouped, "PositionOrder", each if [Position] = "GK" then 1 else if [Position] = "DEF" then 2 else if [Position] = "MID" then 3 else 4, Int64.Type),
    AddedName = Table.AddColumn(AddedOrder, "PositionName", each if [Position] = "GK" then "Goalkeeper" else if [Position] = "DEF" then "Defender" else if [Position] = "MID" then "Midfielder" else "Forward", type text)
in
    AddedName""")

TABLES["DimSituation"] = dict(
    description="Dimension. How a goal was created (FotMob situation codes) and its group: open play, set piece, penalty, own goal.",
    columns=[
        ("SituationKey", S, {}), ("Situation", S, dict(sortByColumn="SituationOrder")),
        ("SituationGroup", S, dict(sortByColumn="GroupOrder")), ("SituationOrder", I, dict(hidden=True, summarizeBy="none")),
        ("GroupOrder", I, dict(hidden=True, summarizeBy="none")),
    ],
    m="""
let
    Source = #table(
        type table [SituationKey = text, Situation = text, SituationGroup = text, SituationOrder = Int64.Type, GroupOrder = Int64.Type],
        {
            {"RegularPlay", "Open play", "Open play", 1, 1},
            {"FastBreak", "Counter-attack", "Open play", 2, 1},
            {"IndividualPlay", "Solo run", "Open play", 3, 1},
            {"FromCorner", "Corner", "Set piece", 4, 2},
            {"SetPiece", "Indirect free kick", "Set piece", 5, 2},
            {"FreeKick", "Direct free kick", "Set piece", 6, 2},
            {"ThrowInSetPiece", "Long throw-in", "Set piece", 7, 2},
            {"Penalty", "Penalty", "Penalty", 8, 3},
            {"OwnGoal", "Own goal by opponent", "Own goal", 9, 4}
        })
in
    Source""")

RELATIONSHIPS = [
    ("FactTeamMatch", "TeamKey", "DimTeam", "TeamKey"),
    ("FactTeamMatch", "OpponentKey", "DimOpponent", "OpponentKey"),
    ("FactTeamMatch", "Date", "DimDate", "Date"),
    ("FactTeamMatch", "Matchweek", "DimMatchweek", "Matchweek"),
    ("FactTeamMatch", "Season", "DimSeason", "Season"),
    ("FactGoal", "TeamKey", "DimTeam", "TeamKey"),
    ("FactGoal", "OpponentKey", "DimOpponent", "OpponentKey"),
    ("FactGoal", "Date", "DimDate", "Date"),
    ("FactGoal", "Matchweek", "DimMatchweek", "Matchweek"),
    ("FactGoal", "Season", "DimSeason", "Season"),
    ("FactGoal", "SituationKey", "DimSituation", "SituationKey"),
    ("FactPlayerMatch", "PlayerID", "DimPlayer", "PlayerID"),
    ("FactPlayerMatch", "TeamKey", "DimTeam", "TeamKey"),
    ("FactPlayerMatch", "OpponentKey", "DimOpponent", "OpponentKey"),
    ("FactPlayerMatch", "Date", "DimDate", "Date"),
    ("FactPlayerMatch", "Matchweek", "DimMatchweek", "Matchweek"),
    ("FactPlayerMatch", "Season", "DimSeason", "Season"),
    ("FactTeamSeason", "TeamKey", "DimTeam", "TeamKey"),
    ("FactTeamSeason", "Season", "DimSeason", "Season"),
]

# (folder, name, format, DAX, description)
MEASURES = [
    # ---- results ----
    ("1 Results", "Matches Played", "0", "COUNTROWS ( FactTeamMatch )", "Number of team-match rows in the current filter."),
    ("1 Results", "Points", "0", "SUM ( FactTeamMatch[Points] )", "3 for a win, 1 for a draw, 0 for a loss."),
    ("1 Results", "Wins", "0", 'CALCULATE ( [Matches Played], FactTeamMatch[Result] = "W" ) + 0', ""),
    ("1 Results", "Draws", "0", 'CALCULATE ( [Matches Played], FactTeamMatch[Result] = "D" ) + 0', ""),
    ("1 Results", "Losses", "0", 'CALCULATE ( [Matches Played], FactTeamMatch[Result] = "L" ) + 0', ""),
    ("1 Results", "Record W-D-L", None, '[Wins] & "-" & [Draws] & "-" & [Losses]', "Text such as 26-7-5."),
    ("1 Results", "Points per Game", "0.00", "DIVIDE ( [Points], [Matches Played] )", ""),
    ("1 Results", "Win Rate", "0%", "DIVIDE ( [Wins], [Matches Played] )", ""),
    ("1 Results", "Goals For", "0", "SUM ( FactTeamMatch[GoalsFor] )", ""),
    ("1 Results", "Goals Against", "0", "SUM ( FactTeamMatch[GoalsAgainst] )", ""),
    ("1 Results", "Goal Difference", "+0;-0;0", "[Goals For] - [Goals Against]", ""),
    ("1 Results", "Clean Sheets", "0", "CALCULATE ( [Matches Played], FactTeamMatch[GoalsAgainst] = 0 ) + 0", "Matches in which the team conceded no goal."),
    ("1 Results", "Goals For per Game", "0.00", "DIVIDE ( [Goals For], [Matches Played] )", ""),
    ("1 Results", "Goals Against per Game", "0.00", "DIVIDE ( [Goals Against], [Matches Played] )", ""),
    ("1 Results", "Shots per Game", "0.0", "DIVIDE ( SUM ( FactTeamMatch[Shots] ), [Matches Played] )", ""),
    ("1 Results", "Shots Against per Game", "0.0", "DIVIDE ( SUM ( FactTeamMatch[ShotsAgainst] ), [Matches Played] )", ""),
    # ---- title race (running totals and ranking) ----
    ("2 Title race", "Running Points", "0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
RETURN
    CALCULATE (
        [Points],
        FILTER ( ALL ( DimMatchweek[Matchweek] ), DimMatchweek[Matchweek] <= CurrentWeek )
    )""", "Running total: points collected from matchweek 1 up to the matchweek on the axis."),
    ("2 Title race", "Running Goal Difference", "+0;-0;0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
RETURN
    CALCULATE (
        [Goal Difference],
        FILTER ( ALL ( DimMatchweek[Matchweek] ), DimMatchweek[Matchweek] <= CurrentWeek )
    )""", ""),
    ("2 Title race", "Running Goals For", "0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
RETURN
    CALCULATE (
        [Goals For],
        FILTER ( ALL ( DimMatchweek[Matchweek] ), DimMatchweek[Matchweek] <= CurrentWeek )
    )""", ""),
    ("2 Title race", "League Position", "0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
VAR TeamsThisSeason =
    FILTER ( ALL ( DimTeam ), NOT ISBLANK ( [Matches Played] ) )
RETURN
    IF (
        HASONEVALUE ( DimTeam[TeamKey] ) && NOT ISBLANK ( [Running Points] ),
        RANKX (
            TeamsThisSeason,
            [Running Points] * 10000 + [Running Goal Difference] * 100 + [Running Goals For],
            ,
            DESC,
            SKIP
        )
    )""", "Ranking: the team's place in the table after its Nth game (points, then goal difference, then goals scored)."),
    ("2 Title race", "Weeks Top of the Table", "0", """
COUNTROWS (
    FILTER ( ALL ( DimMatchweek[Matchweek] ), [League Position] = 1 )
)""", "How many matchweeks the team was first."),
    ("2 Title race", "Top for Good from Matchweek", "0", """
VAR LastWeekNotTop =
    MAXX (
        FILTER ( ALL ( DimMatchweek[Matchweek] ), [League Position] <> 1 ),
        DimMatchweek[Matchweek]
    )
VAR FinalWeek = CALCULATE ( MAX ( FactTeamMatch[Matchweek] ), ALL ( DimMatchweek ) )
VAR FinishedTop = CALCULATE ( [League Position], DimMatchweek[Matchweek] = FinalWeek )
RETURN
    IF ( FinishedTop = 1, LastWeekNotTop + 1 )""", "First matchweek after which the team never left first place."),
    ("2 Title race", "Points Gap to Arsenal", "+0;-0;0", """
VAR ArsenalPoints = CALCULATE ( [Running Points], DimTeam[TeamKey] = "ARS" )
RETURN
    IF ( NOT ISBLANK ( [Running Points] ), [Running Points] - ArsenalPoints )""", "Negative = points behind Arsenal at that matchweek."),
    # ---- league benchmarks ----
    ("3 Benchmarks", "League Avg Goals For", "0.0", """
AVERAGEX (
    FILTER ( ALL ( DimTeam ), NOT ISBLANK ( [Matches Played] ) ),
    [Goals For]
)""", "Average goals scored per club in the selected season."),
    ("3 Benchmarks", "League Avg Goals Against", "0.0", """
AVERAGEX (
    FILTER ( ALL ( DimTeam ), NOT ISBLANK ( [Matches Played] ) ),
    [Goals Against]
)""", ""),
    ("3 Benchmarks", "Top 4 Avg Goals For", "0.0", """
AVERAGEX (
    FILTER ( ALL ( DimTeam ), DimTeam[IsTop4] = "Top 4" ),
    [Goals For]
)""", "Average of the final 2025/26 top four: Arsenal, Man City, Man United, Aston Villa."),
    ("3 Benchmarks", "Top 4 Avg Goals Against", "0.0", """
AVERAGEX (
    FILTER ( ALL ( DimTeam ), DimTeam[IsTop4] = "Top 4" ),
    [Goals Against]
)""", ""),
    ("3 Benchmarks", "Goals For vs League Avg", "+0%;-0%;0%", "DIVIDE ( [Goals For] - [League Avg Goals For], [League Avg Goals For] )", ""),
    ("3 Benchmarks", "Goals Against vs League Avg", "+0%;-0%;0%", "DIVIDE ( [Goals Against] - [League Avg Goals Against], [League Avg Goals Against] )", "Negative is good: fewer goals conceded than the average club."),
    ("3 Benchmarks", "Goals Against Rank", "0", """
IF (
    HASONEVALUE ( DimTeam[TeamKey] ) && NOT ISBLANK ( [Matches Played] ),
    RANKX (
        FILTER ( ALL ( DimTeam ), NOT ISBLANK ( [Matches Played] ) ),
        [Goals Against],
        ,
        ASC,
        DENSE
    )
)""", "1 = fewest goals conceded."),
    ("3 Benchmarks", "Goals For Rank", "0", """
IF (
    HASONEVALUE ( DimTeam[TeamKey] ) && NOT ISBLANK ( [Matches Played] ),
    RANKX (
        FILTER ( ALL ( DimTeam ), NOT ISBLANK ( [Matches Played] ) ),
        [Goals For],
        ,
        DESC,
        DENSE
    )
)""", "1 = most goals scored."),
    # ---- xG ----
    ("4 Expected goals", "xG", "0.0", "SUM ( FactTeamMatch[xG] )", "Expected goals: the sum of the chance quality of every shot (FotMob model)."),
    ("4 Expected goals", "xGA", "0.0", "SUM ( FactTeamMatch[xGA] )", "Expected goals against: chance quality the team allowed."),
    ("4 Expected goals", "Goals For (xG matches)", "0", "CALCULATE ( [Goals For], NOT ISBLANK ( FactTeamMatch[xG] ) )", "Goals only in matches that have xG data (2025/26)."),
    ("4 Expected goals", "Goals Against (xG matches)", "0", "CALCULATE ( [Goals Against], NOT ISBLANK ( FactTeamMatch[xGA] ) )", ""),
    ("4 Expected goals", "Goals minus xG", "+0.0;-0.0;0.0", "[Goals For (xG matches)] - [xG]", "Positive = scored more than the chances were worth (good finishing or luck)."),
    ("4 Expected goals", "Goals Prevented (xGA minus GA)", "+0.0;-0.0;0.0", "[xGA] - [Goals Against (xG matches)]", "Positive = conceded fewer than the chances allowed were worth."),
    ("4 Expected goals", "xG Difference", "+0.0;-0.0;0.0", "[xG] - [xGA]", ""),
    ("4 Expected goals", "xG per Game", "0.00", "DIVIDE ( [xG], CALCULATE ( [Matches Played], NOT ISBLANK ( FactTeamMatch[xG] ) ) )", ""),
    ("4 Expected goals", "xGA per Game", "0.00", "DIVIDE ( [xGA], CALCULATE ( [Matches Played], NOT ISBLANK ( FactTeamMatch[xGA] ) ) )", ""),
    ("4 Expected goals", "Running xG", "0.0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
RETURN
    CALCULATE ( [xG], FILTER ( ALL ( DimMatchweek[Matchweek] ), DimMatchweek[Matchweek] <= CurrentWeek ) )""", ""),
    ("4 Expected goals", "Running xGA", "0.0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
RETURN
    CALCULATE ( [xGA], FILTER ( ALL ( DimMatchweek[Matchweek] ), DimMatchweek[Matchweek] <= CurrentWeek ) )""", ""),
    ("4 Expected goals", "Running Goals Against", "0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
RETURN
    CALCULATE ( [Goals Against], FILTER ( ALL ( DimMatchweek[Matchweek] ), DimMatchweek[Matchweek] <= CurrentWeek ) )""", ""),
    ("4 Expected goals", "xGA Rank", "0", """
IF (
    HASONEVALUE ( DimTeam[TeamKey] ) && NOT ISBLANK ( [xGA] ),
    RANKX ( FILTER ( ALL ( DimTeam ), NOT ISBLANK ( [xGA] ) ), [xGA], , ASC, DENSE )
)""", "1 = allowed the least chance quality."),
    # ---- goals by type ----
    ("5 Goal types", "Goals Scored (events)", "0", "COUNTROWS ( FactGoal ) + 0", "Goals counted from the goal-by-goal table."),
    ("5 Goal types", "Open-Play Goals", "0", 'CALCULATE ( [Goals Scored (events)], DimSituation[SituationGroup] = "Open play" )', ""),
    ("5 Goal types", "Set-Piece Goals", "0", 'CALCULATE ( [Goals Scored (events)], DimSituation[SituationGroup] = "Set piece" )', "Corners, free kicks and throw-ins (penalties counted separately)."),
    ("5 Goal types", "Penalty Goals", "0", 'CALCULATE ( [Goals Scored (events)], DimSituation[SituationGroup] = "Penalty" )', ""),
    ("5 Goal types", "Own Goals For", "0", 'CALCULATE ( [Goals Scored (events)], DimSituation[SituationGroup] = "Own goal" )', ""),
    ("5 Goal types", "Set-Piece Share", "0.0%", "DIVIDE ( [Set-Piece Goals], [Goals Scored (events)] )", "Share of all goals that came from set pieces."),
    ("5 Goal types", "Set-Piece Share incl. Penalties", "0.0%", "DIVIDE ( [Set-Piece Goals] + [Penalty Goals], [Goals Scored (events)] )", ""),
    ("5 Goal types", "Open-Play Share", "0.0%", "DIVIDE ( [Open-Play Goals], [Goals Scored (events)] )", ""),
    ("5 Goal types", "Corner Goals", "0", 'CALCULATE ( [Goals Scored (events)], DimSituation[SituationKey] = "FromCorner" )', ""),
    ("5 Goal types", "Set-Piece Goals Conceded", "0", "SUM ( FactTeamSeason[SetPieceGoalsConceded] )", "FotMob season total."),
    ("5 Goal types", "Set-Piece Goals Rank", "0", """
IF (
    HASONEVALUE ( DimTeam[TeamKey] ) && NOT ISBLANK ( [Matches Played] ),
    RANKX ( FILTER ( ALL ( DimTeam ), NOT ISBLANK ( [Matches Played] ) ), [Set-Piece Goals], , DESC, DENSE )
)""", ""),
    # ---- home and away ----
    ("6 Home and away", "Home Points", "0", 'CALCULATE ( [Points], FactTeamMatch[Venue] = "Home" )', ""),
    ("6 Home and away", "Away Points", "0", 'CALCULATE ( [Points], FactTeamMatch[Venue] = "Away" )', ""),
    ("6 Home and away", "Home Share of Points", "0%", "DIVIDE ( [Home Points], [Points] )", ""),
    ("6 Home and away", "Home Points per Game", "0.00", 'CALCULATE ( [Points per Game], FactTeamMatch[Venue] = "Home" )', ""),
    ("6 Home and away", "Away Points per Game", "0.00", 'CALCULATE ( [Points per Game], FactTeamMatch[Venue] = "Away" )', ""),
    ("6 Home and away", "Points vs Previous Season", "+0;-0;0", """
VAR ThisSeason = [Points]
VAR LastSeason = CALCULATE ( [Points], DimSeason[Season] = "2024/25" )
RETURN
    IF ( SELECTEDVALUE ( DimSeason[Season] ) = "2025/26", ThisSeason - LastSeason )""", ""),
    ("6 Home and away", "Max Home Points", "0", "19 * 3", "Maximum possible points from 19 home games (gauge target)."),
    # ---- big games ----
    ("7 Big games", "Points vs Top 6", "0", 'CALCULATE ( [Points], DimOpponent[OpponentGroup] = "Top 6" )', ""),
    ("7 Big games", "Points vs Rest", "0", 'CALCULATE ( [Points], DimOpponent[OpponentGroup] <> "Top 6" )', ""),
    ("7 Big games", "PPG vs Top 6", "0.00", 'CALCULATE ( [Points per Game], DimOpponent[OpponentGroup] = "Top 6" )', ""),
    ("7 Big games", "PPG vs Rest", "0.00", 'CALCULATE ( [Points per Game], DimOpponent[OpponentGroup] <> "Top 6" )', ""),
    ("7 Big games", "Points from Clean Sheets", "0", "CALCULATE ( [Points], FactTeamMatch[GoalsAgainst] = 0 )", ""),
    ("7 Big games", "Share of Points from Clean Sheets", "0%", "DIVIDE ( [Points from Clean Sheets], [Points] )", ""),
    ("7 Big games", "Points Dropped", "0", "[Matches Played] * 3 - [Points]", "Points that were available but not won."),
    # ---- players ----
    ("8 Players", "Appearances", "0", "COUNTROWS ( FactPlayerMatch ) + 0", ""),
    ("8 Players", "Starts", "0", "SUM ( FactPlayerMatch[Started] )", ""),
    ("8 Players", "Minutes", "#,0", "SUM ( FactPlayerMatch[Minutes] )", ""),
    ("8 Players", "Player Goals", "0", "SUM ( FactPlayerMatch[Goals] )", ""),
    ("8 Players", "Player Assists", "0", "SUM ( FactPlayerMatch[Assists] )", ""),
    ("8 Players", "Goal Contributions", "0", "[Player Goals] + [Player Assists]", "Goals + assists."),
    ("8 Players", "Player Clean Sheets", "0", "SUM ( FactPlayerMatch[CleanSheet] )", "Goalkeepers and defenders who played 60+ minutes in a match with no goal conceded."),
    ("8 Players", "Player xG", "0.0", "SUM ( FactPlayerMatch[xG] )", ""),
    ("8 Players", "Player xA", "0.0", "SUM ( FactPlayerMatch[xA] )", ""),
    ("8 Players", "Goals per 90", "0.00", "DIVIDE ( [Player Goals] * 90, [Minutes] )", ""),
    ("8 Players", "Average Rating", "0.00", "AVERAGE ( FactPlayerMatch[Rating] )", "FotMob match rating (0-10), only matches where the player was rated."),
    ("8 Players", "Share of Team Minutes", "0.0%", "DIVIDE ( [Minutes], CALCULATE ( [Minutes], ALL ( DimPlayer ) ) )", ""),
    ("8 Players", "Goals Rank", "0", """
IF (
    HASONEVALUE ( DimPlayer[PlayerID] ),
    RANKX ( ALL ( DimPlayer ), [Player Goals], , DESC, DENSE )
)""", "1 = Arsenal's top scorer."),
    ("8 Players", "Running Player Goals", "0", """
VAR CurrentWeek = MAX ( DimMatchweek[Matchweek] )
RETURN
    CALCULATE ( [Player Goals], FILTER ( ALL ( DimMatchweek[Matchweek] ), DimMatchweek[Matchweek] <= CurrentWeek ) )""", ""),
    # ---- labels used in titles and the tooltip ----
    ("9 Labels", "Selected Player Title", None, '"Player profile: " & SELECTEDVALUE ( DimPlayer[Player], "select a player" )', ""),
    ("9 Labels", "Match Score", None, 'CONCATENATEX ( FactTeamMatch, FactTeamMatch[Score], ", " )', "The score(s) of the matches in the filter, as text (used in the big-games matrix)."),
    ("9 Labels", "Tooltip Match Text", None, """
VAR Fixture = SELECTEDVALUE ( FactTeamMatch[FixtureLabel] )
VAR Score = SELECTEDVALUE ( FactTeamMatch[Score] )
RETURN
    IF ( NOT ISBLANK ( Fixture ), Fixture & "  " & Score )""", "For the tooltip page, e.g. 'MW33 at MCI  1-2'."),
]


def column_block(table, name, dtype, extra):
    lines = [f"\tcolumn {q(name)}", f"\t\tdataType: {dtype}"]
    if extra.get("isKey"):
        lines.append("\t\tisKey")
    if "formatString" in extra:
        lines.append(f"\t\tformatString: {extra['formatString']}")
    if extra.get("hidden"):
        lines.append("\t\tisHidden")
    lines.append(f"\t\tlineageTag: {tag(table, name)}")
    summarize = extra.get("summarizeBy", "sum" if dtype in (I, F) else "none")
    lines.append(f"\t\tsummarizeBy: {summarize}")
    lines.append(f"\t\tsourceColumn: {name}")
    if "sortByColumn" in extra:
        lines.append(f"\t\tsortByColumn: {q(extra['sortByColumn'])}")
    lines.append("")
    lines.append("\t\tannotation SummarizationSetBy = Automatic")
    lines.append("")
    return "\n".join(lines)


def m_block(m):
    body = textwrap.dedent(m).strip("\n")
    return "\n".join("\t\t\t\t" + ln if ln.strip() else "" for ln in body.splitlines())


def write_table(name, spec):
    out = []
    if spec.get("description"):
        out.append(f"/// {spec['description']}")
    out.append(f"table {name}")
    out.append(f"\tlineageTag: {tag(name)}")
    if spec.get("data_category"):
        out.append(f"\tdataCategory: {spec['data_category']}")
    out.append("")
    for c, t, e in spec["columns"]:
        out.append(column_block(name, c, t, e))
    out.append(f"\tpartition {name} = m")
    out.append("\t\tmode: import")
    out.append("\t\tsource =")
    out.append(m_block(spec["m"]))
    out.append("")
    out.append("\tannotation PBI_ResultType = Table")
    out.append("")
    (DEF / "tables" / f"{name}.tmdl").write_text("\n".join(out), encoding="utf-8")


def write_measures():
    out = ["/// Home of every DAX measure, grouped by question in display folders.", "table _Measures",
           f"\tlineageTag: {tag('_Measures')}", ""]
    for folder, name, fmt, dax, desc in MEASURES:
        if desc:
            out.append(f"\t/// {desc}")
        dax = textwrap.dedent(dax).strip("\n")
        if "\n" in dax:
            out.append(f"\tmeasure {q(name)} =")
            out.extend("\t\t\t" + ln if ln.strip() else "" for ln in dax.splitlines())
        else:
            out.append(f"\tmeasure {q(name)} = {dax}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out.append(f"\t\tdisplayFolder: {folder}")
        out.append(f"\t\tlineageTag: {tag('_Measures', name)}")
        out.append("")
    out += ["\tcolumn Placeholder", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {tag('_Measures', 'Placeholder')}",
            "\t\tsummarizeBy: none", "\t\tsourceColumn: Placeholder", "", "\t\tannotation SummarizationSetBy = Automatic", "",
            "\tpartition _Measures = m", "\t\tmode: import", "\t\tsource =",
            '\t\t\t\t#table(type table [Placeholder = text], {})', "", "\tannotation PBI_ResultType = Table", ""]
    (DEF / "tables" / "_Measures.tmdl").write_text("\n".join(out), encoding="utf-8")


def write_relationships():
    out = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        out.append(f"relationship {tag('rel', ft, fc, tt, tc)}")
        out.append(f"\tfromColumn: {ft}.{q(fc)}")
        out.append(f"\ttoColumn: {tt}.{q(tc)}")
        out.append("")
    (DEF / "relationships.tmdl").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    (DEF / "tables").mkdir(parents=True, exist_ok=True)
    for n, s in TABLES.items():
        write_table(n, s)
    write_measures()
    write_relationships()
    # list of measures for the written report / study guide
    import json
    (ROOT / "docs" / "assets").mkdir(parents=True, exist_ok=True)
    (ROOT / "docs" / "assets" / "measures.json").write_text(json.dumps(
        [dict(folder=f, name=n, format=fm, dax=textwrap.dedent(d).strip(), description=ds) for f, n, fm, d, ds in MEASURES],
        indent=1), encoding="utf-8")
    print(len(TABLES), "tables,", len(MEASURES), "measures,", len(RELATIONSHIPS), "relationships written")
