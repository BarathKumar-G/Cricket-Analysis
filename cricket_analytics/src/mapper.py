"""Write a complete scorecard in one transaction per Cricsheet match."""

from psycopg2.extras import Json, execute_values

from .parser import overs, summarize


def scalar(cur, query, args=()):
    cur.execute(query, args)
    row = cur.fetchone()
    return row[0] if row else None


def save_match(conn, external_id, match):
    info = match["info"]
    stats, innings, events = summarize(match)
    size = info.get("balls_per_over", 6)
    with conn, conn.cursor() as cur:
        # The legacy schema uses manually assigned integer keys. Serialize writers
        # while allocating IDs; readers can still query committed matches.
        cur.execute("LOCK TABLE matches,players,teams IN SHARE ROW EXCLUSIVE MODE")
        mid = scalar(
            cur, "SELECT match_id FROM matches WHERE cricsheet_id=%s", (external_id,)
        )
        if mid and scalar(
            cur, "SELECT 1 FROM deliveries WHERE match_id=%s LIMIT 1", (mid,)
        ):
            return False
        source = scalar(
            cur, "SELECT source_id FROM data_sources WHERE source_name='cricsheet'"
        )
        teams = {}
        for team in info["teams"]:
            tid = scalar(
                cur,
                "SELECT team_id FROM teams WHERE team_name=%s ORDER BY team_id LIMIT 1",
                (team,),
            )
            if tid is None:
                tid = scalar(
                    cur,
                    "INSERT INTO teams(team_id,team_name,data_source_id) SELECT COALESCE(MAX(team_id),0)+1,%s,%s FROM teams RETURNING team_id",
                    (team, source),
                )
            teams[team] = tid

        def opponent(team):
            return next(t for name, t in teams.items() if name != team)

        fmt = info["match_type"]
        cur.execute(
            "INSERT INTO match_formats(format_name) VALUES (%s) ON CONFLICT DO NOTHING",
            (fmt,),
        )
        format_id = scalar(
            cur, "SELECT format_id FROM match_formats WHERE format_name=%s", (fmt,)
        )
        event = info.get("event") or {}
        number = str(event.get("match_number", ""))
        values = (
            info["dates"][0],
            *teams.values(),
            info.get("venue"),
            format_id,
            info.get("season"),
            event.get("name") or info.get("competition"),
            int(number) if number.isdigit() else None,
            source,
            size,
            external_id,
        )
        mid = scalar(
            cur,
            """INSERT INTO matches(match_id,match_date,team1,team2,venue,format_id,season,series_name,match_number,data_source_id,balls_per_over,cricsheet_id)
            SELECT COALESCE(MAX(match_id),0)+1,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s FROM matches
            ON CONFLICT(cricsheet_id) DO UPDATE SET format_id=excluded.format_id,team1=excluded.team1,team2=excluded.team2,balls_per_over=excluded.balls_per_over
            RETURNING match_id""",
            values,
        )
        # Repair metadata-only rows left by an earlier sync.
        cur.execute("DELETE FROM innings WHERE match_id=%s", (mid,))
        cur.execute("DELETE FROM match_innings WHERE match_id=%s", (mid,))
        outcome = info.get("outcome", {})
        winner = (
            outcome.get("winner")
            or outcome.get("eliminator")
            or outcome.get("bowl_out")
        )
        margin = outcome.get("by", {})
        label = " ".join(f"{v} {k}" for k, v in margin.items()) or outcome.get(
            "result", "win" if winner else "unknown"
        )
        cur.execute(
            """INSERT INTO results(match_id,winning_team,result_type) VALUES (%s,%s,%s)
            ON CONFLICT(match_id) DO UPDATE SET winning_team=excluded.winning_team,result_type=excluded.result_type""",
            (mid, teams[winner] if winner else None, label),
        )
        registry = info.get("registry", {}).get("people", {})
        ids = {}

        def player(name):
            if not name:
                return None
            if name not in ids:
                code = registry.get(name)
                if code:
                    pid = scalar(
                        cur,
                        "SELECT player_id FROM players WHERE cricsheet_id=%s",
                        (code,),
                    )
                else:
                    pid = scalar(
                        cur,
                        "SELECT player_id FROM players WHERE name=%s AND cricsheet_id IS NULL",
                        (name,),
                    )
                if pid is None:
                    pid = scalar(
                        cur,
                        "INSERT INTO players(player_id,name,cricsheet_id,data_source_id) SELECT COALESCE(MAX(player_id),0)+1,%s,%s,%s FROM players RETURNING player_id",
                        (name, code, source),
                    )
                ids[name] = pid
            return ids[name]

        rows = []
        for (
            n,
            o,
            b,
            t,
            striker,
            partner,
            bowler,
            runs,
            extras,
            extra,
            wickets,
        ) in events:
            wicket = wickets[0] if wickets else {}
            fielders = wicket.get("fielders", [])
            fielder = fielders[0] if fielders else None
            if isinstance(fielder, dict):
                fielder = fielder.get("name")
            rows.append(
                (
                    mid,
                    n,
                    o,
                    b,
                    teams[t],
                    opponent(t),
                    player(striker),
                    player(partner),
                    player(bowler),
                    runs,
                    extras,
                    next(iter(extra), None),
                    wicket.get("kind"),
                    player(wicket.get("player_out")),
                    player(fielder),
                    Json(wickets),
                    Json(extra),
                )
            )
        execute_values(
            cur,
            """INSERT INTO deliveries(match_id,innings_number,over_number,ball_number,batting_team_id,bowling_team_id,
            striker_id,non_striker_id,bowler_id,runs_scored,extras,extra_type,wicket_type,wicket_player_id,fielder_id,wicket_details,extra_details) VALUES %s""",
            rows,
        )
        execute_values(
            cur,
            """INSERT INTO match_innings(match_id,innings_number,batting_team_id,bowling_team_id,total_runs,total_wickets,total_overs,extras,declared,target) VALUES %s""",
            [(mid, n, teams[t], opponent(t), *values) for n, t, *values in innings],
        )
        execute_values(
            cur,
            """INSERT INTO innings(match_id,player_id,runs,balls_faced,fours,sixes,runs_conceded,wickets,overs,maidens,legal_balls,dismissals,batted) VALUES %s""",
            [
                (
                    mid,
                    player(name),
                    s["runs"],
                    s["balls"],
                    s["fours"],
                    s["sixes"],
                    s["conceded"],
                    s["wickets"],
                    overs(s["legal"], size),
                    s["maidens"],
                    s["legal"],
                    s["dismissals"],
                    bool(s["batted"]),
                )
                for name, s in stats.items()
            ],
        )
        return True
