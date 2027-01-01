"""Normalize current Cricsheet JSON and legacy YAML into one event stream."""

import json
from collections import defaultdict

import yaml

BOWLER_WICKETS = {
    "bowled",
    "caught",
    "caught and bowled",
    "lbw",
    "stumped",
    "hit wicket",
}


def load_match(path):
    with path.open(encoding="utf-8") as f:
        match = json.load(f) if path.suffix == ".json" else yaml.safe_load(f)
    teams = match["info"]["teams"]
    if len(teams) != 2 or teams[0] == teams[1] or not match.get("innings"):
        raise ValueError("Expected two teams and at least one innings")
    return match


def overs(balls, size):
    return f"{balls // size}.{balls % size}"


def deliveries(innings):
    if "overs" in innings:
        for over in innings["overs"]:
            for index, ball in enumerate(over["deliveries"], 1):
                yield int(over["over"]), index, ball
    else:
        # YAML ball labels such as 2.10 can lose precision as floats.
        sequence = defaultdict(int)
        for event in innings["deliveries"]:
            ((label, ball),) = event.items()
            over = int(str(label).split(".")[0])
            sequence[over] += 1
            yield over, sequence[over], ball


def summarize(match):
    size = match["info"].get("balls_per_over", 6)
    players = defaultdict(lambda: defaultdict(int))
    totals = []
    events = []
    for number, raw in enumerate(match["innings"], 1):
        inn = raw if "team" in raw else next(iter(raw.values()))
        team = inn["team"]
        penalty = inn.get("penalty_runs", {})
        extras = total = penalty.get("pre", 0) + penalty.get("post", 0)
        outs = legal = 0
        spells = defaultdict(lambda: [0, 0])
        for over, index, ball in deliveries(inn):
            batter = ball.get("batter") or ball["batsman"]
            bowler = ball["bowler"]
            partner = ball["non_striker"]
            players[partner]["batted"] = 1
            bat, bowl = players[batter], players[bowler]
            runs = ball["runs"]
            scored = runs["batter"] if "batter" in runs else runs["batsman"]
            if (
                min(scored, runs["extras"]) < 0
                or runs["total"] != scored + runs["extras"]
            ):
                raise ValueError("Inconsistent delivery runs")
            extra = ball.get("extras", {})
            wide = extra.get("wides", 0)
            noball = extra.get("noballs", 0)
            valid = int(not (wide or noball))
            charged = scored + wide + noball
            legal += valid
            total += runs["total"]
            extras += runs["extras"]
            bat["batted"] = 1
            bat["runs"] += scored
            bat["balls"] += int(not wide)
            for key, n in [("fours", 4), ("sixes", 6)]:
                bat[key] += int(scored == n and not runs.get("non_boundary"))
            bowl["conceded"] += charged
            bowl["legal"] += valid
            spells[over, bowler][0] += valid
            spells[over, bowler][1] += charged
            wickets = ball.get("wickets", [ball["wicket"]] if "wicket" in ball else [])
            for wicket in wickets:
                kind = wicket["kind"]
                if kind not in {"retired hurt", "retired not out", "absent hurt"}:
                    players[wicket["player_out"]]["dismissals"] += 1
                    outs += 1
                bowl["wickets"] += int(kind in BOWLER_WICKETS)
            events.append(
                (
                    number,
                    over,
                    index,
                    team,
                    batter,
                    partner,
                    bowler,
                    scored,
                    runs["extras"],
                    extra,
                    wickets,
                )
            )
        for (_, bowler), (balls, cost) in spells.items():
            if balls == size and not cost:
                players[bowler]["maidens"] += 1
        totals.append(
            (
                number,
                team,
                total,
                outs,
                overs(legal, size),
                extras,
                inn.get("declared", False),
                (inn.get("target") or {}).get("runs"),
            )
        )
    if not events:
        raise ValueError("No deliveries in match")
    return players, totals, events
