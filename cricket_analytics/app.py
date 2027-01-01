"""Streamlit views backed only by matches and scorecards in PostgreSQL."""

from contextlib import closing

import pandas as pd
import psycopg2
import streamlit as st

from src.db import connect

st.set_page_config(page_title="Cricket Analytics", page_icon="🏏", layout="wide")


def query(sql, params=()):
    try:
        with closing(connect()) as conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return pd.DataFrame(
                cur.fetchall(), columns=[c.name for c in cur.description]
            )
    except psycopg2.Error:
        st.error(
            "Cannot load cricket data. Check PostgreSQL settings and run python sync.py first."
        )
        st.stop()


def choose(label, options):
    if not options:
        st.info("No records available yet.")
        st.stop()
    return st.selectbox(label, list(options), format_func=options.get)


def table(frame):
    if frame.empty:
        st.info("No results for this selection.")
    else:
        st.dataframe(frame, hide_index=True)


def metrics(**values):
    for col, (label, value) in zip(st.columns(len(values)), values.items()):
        col.metric(label.replace("_", " "), value if not pd.isna(value) else "—")


st.sidebar.title("Cricket Analytics")
page = st.sidebar.selectbox(
    "View",
    ["Home", "Player Statistics", "Team Analysis", "Match Analysis", "Head to Head"],
)
st.title("Cricket Analytics" if page == "Home" else page)
counts = query(
    "SELECT COUNT(*) AS matches,COUNT(*) FILTER (WHERE cricsheet_id='demo') AS demo FROM matches"
).iloc[0]
if not counts.matches:
    st.info(
        "No matches yet. Run python sync.py --no-download --data-dir examples to try the dashboard."
    )
    st.stop()
if counts.demo:
    st.caption("Includes a synthetic exhibition match for demonstration.")

if page == "Home":
    totals = query(
        "SELECT COUNT(*) AS balls, SUM(runs_scored+extras) AS runs FROM deliveries"
    ).iloc[0]
    metrics(Matches=counts.matches, Deliveries=totals.balls, Delivery_runs=totals.runs)
    left, right = st.columns(2)
    with left:
        st.subheader("Leading batters")
        table(
            query("""SELECT p.name,sum(i.runs) runs,sum(i.balls_faced) balls,
            round(100.0*sum(i.runs)/nullif(sum(i.balls_faced),0),2) strike_rate
            FROM innings i JOIN players p USING(player_id) GROUP BY p.player_id
            HAVING sum(i.balls_faced)>0 ORDER BY runs DESC LIMIT 10""")
        )
    with right:
        st.subheader("Leading bowlers")
        table(
            query("""SELECT p.name,sum(i.wickets) wickets,sum(i.runs_conceded) conceded
            FROM innings i JOIN players p USING(player_id) GROUP BY p.player_id
            HAVING sum(i.overs)>0 OR sum(i.wickets)>0 ORDER BY wickets DESC,conceded LIMIT 10""")
        )
    st.subheader("Latest results")
    table(
        query(
            "SELECT * FROM match_details ORDER BY match_date DESC,match_id DESC LIMIT 20"
        )
    )

elif page == "Player Statistics":
    options = query("SELECT player_id,name FROM players ORDER BY name")
    pid = choose(
        "Player",
        {r.player_id: f"{r.name} · {r.player_id}" for r in options.itertuples()},
    )
    rows = query(
        "SELECT * FROM player_match_performance WHERE player_id=%s ORDER BY match_date,match_id",
        (pid,),
    )
    if rows.empty:
        st.info("No recorded performances for this player.")
        st.stop()
    runs = rows.runs.sum()
    balls = rows.balls_faced.sum()
    metrics(
        Matches=len(rows),
        Runs=runs,
        Strike_rate=round(100 * runs / balls, 2) if balls else None,
        Wickets=rows.wickets.sum(),
    )
    profile = query("SELECT * FROM player_stats WHERE player_id=%s", (pid,)).iloc[0]
    metrics(
        Batting_average=profile.batting_average,
        Centuries=profile.centuries,
        Fifties=profile.half_centuries,
        Economy=profile.economy_rate,
        Five_wicket_hauls=profile.five_wicket_hauls,
    )
    st.subheader("Runs by match")
    st.bar_chart(rows, x="match_id", y="runs")
    table(rows.drop(columns=["player_id", "player_name", "role"]))

elif page == "Match Analysis":
    games = query("SELECT * FROM match_details ORDER BY match_date DESC,match_id DESC")
    mid = choose(
        "Match",
        {
            r.match_id: f"{r.match_date} · {r.team1_name} vs {r.team2_name} · #{r.match_id}"
            for r in games.itertuples()
        },
    )
    table(games[games.match_id == mid])
    st.subheader("Scorecard")
    table(
        query(
            """SELECT innings_number,team_name,total_runs,total_wickets,total_overs,extras
        FROM match_innings JOIN teams ON team_id=batting_team_id WHERE match_id=%s ORDER BY innings_number""",
            (mid,),
        )
    )
    table(
        query(
            """SELECT player_name,runs,balls_faced,fours,sixes,strike_rate,overs,wickets,runs_conceded,economy
        FROM player_match_performance WHERE match_id=%s ORDER BY runs DESC""",
            (mid,),
        )
    )
    st.subheader("Ball by ball")
    balls = query(
        """SELECT d.innings_number,d.over_number,d.ball_number,p.name batter,q.name bowler,
        runs_scored,extras,extra_type,wicket_type FROM deliveries d JOIN players p ON p.player_id=d.striker_id
        JOIN players q ON q.player_id=d.bowler_id WHERE match_id=%s ORDER BY innings_number,over_number,ball_number""",
        (mid,),
    )
    if not balls.empty:
        n = st.selectbox("Innings", sorted(balls.innings_number.unique()))
        balls = balls[balls.innings_number == n].reset_index(drop=True)
        balls["cumulative_runs"] = (balls.runs_scored + balls.extras).cumsum()
        st.line_chart(balls["cumulative_runs"])
    table(balls)
else:
    teams = query("SELECT team_id,team_name FROM teams ORDER BY team_name")
    options = {r.team_id: r.team_name for r in teams.itertuples()}
    first = choose("Team", options)
    condition = "(m.team1=%s OR m.team2=%s)"
    params = [first, first]
    if page == "Head to Head":
        second = choose("Opponent", {k: v for k, v in options.items() if k != first})
        condition += " AND (m.team1=%s OR m.team2=%s)"
        params.extend([second, second])
    games = query(
        "SELECT d.*,r.winning_team AS winner_id FROM match_details d JOIN matches m USING(match_id) LEFT JOIN results r USING(match_id) WHERE "
        + condition
        + " ORDER BY d.match_date DESC",
        params,
    )
    if not games.empty:
        wins = (games.winner_id == first).sum()
        losses = games.winner_id.count() - wins
        metrics(
            Matches=len(games),
            Wins=wins,
            Losses=losses,
            Other=len(games) - wins - losses,
            Win_rate=f"{100 * wins / len(games):.1f}%",
        )
    table(games.drop(columns="winner_id"))
    if page == "Team Analysis":
        st.subheader("Batting by player")
        table(
            query(
                """SELECT p.name,sum(runs_scored) runs,count(*) FILTER(WHERE extra_type IS DISTINCT FROM 'wides') balls
            FROM deliveries JOIN players p ON player_id=striker_id WHERE batting_team_id=%s
            GROUP BY p.player_id ORDER BY runs DESC""",
                (first,),
            )
        )
