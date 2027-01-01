import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4
from zipfile import ZipFile

from src.db import ROOT, connect, setup
from src.downloader import download
from src.mapper import save_match, scalar
from src.parser import load_match, summarize

DEMO = ROOT / "examples/demo.json"


class Parsing(unittest.TestCase):
    def test_extras_and_run_out(self):
        players, totals, events = summarize(load_match(DEMO))
        self.assertEqual(len(events), 7)
        self.assertEqual(totals[0][2:6], (9, 1, "0.3", 3))
        self.assertEqual(players["Ravi"]["balls"], 3)
        self.assertEqual(players["Ravi"]["runs"], 6)
        self.assertEqual(players["Devi"]["wickets"], 0)
        self.assertEqual(players["Devi"]["conceded"], 8)
        self.assertEqual(players["Arun"]["dismissals"], 1)

    def test_legacy_yaml(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "legacy.yaml"
            file.write_text("""info: {teams: [Red, Blue]}
innings:
- 1st innings:
    team: Blue
    deliveries:
    - 0.1:
        batsman: Sal
        non_striker: Nat
        bowler: Max
        runs: {batsman: 0, extras: 0, total: 0}
        wicket: {kind: bowled, player_out: Sal}
""")
            players, totals, _ = summarize(load_match(file))
            self.assertEqual(players["Max"]["wickets"], 1)
            self.assertEqual(totals[0][3], 1)

    def test_archive(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            with ZipFile(root / "ipl_json.zip", "w") as archive:
                archive.write(DEMO, "demo.json")
                archive.writestr("README.txt", "example")
            self.assertEqual(list(download(root, "ipl")), [root / "ipl/demo.json"])
            self.assertEqual(load_match(root / "ipl/demo.json"), load_match(DEMO))


@unittest.skipUnless(
    os.getenv("CRICKET_TEST_DB") == "1", "set CRICKET_TEST_DB=1 for PostgreSQL"
)
class Database(unittest.TestCase):
    def setUp(self):
        self.conn = connect()
        self.addCleanup(self.conn.close)
        self.schema = "test_" + uuid4().hex
        with self.conn, self.conn.cursor() as cur:
            cur.execute(f"CREATE SCHEMA {self.schema}")
            cur.execute(f"SET search_path TO {self.schema}")
        self.addCleanup(self.drop_schema)
        setup(self.conn)

    def drop_schema(self):
        self.conn.rollback()
        with self.conn, self.conn.cursor() as cur:
            cur.execute(f"DROP SCHEMA {self.schema} CASCADE")

    def test_import_twice(self):
        match = load_match(DEMO)
        self.assertTrue(save_match(self.conn, "demo", match))
        setup(self.conn)
        self.assertFalse(save_match(self.conn, "demo", match))
        with self.conn.cursor() as cur:
            self.assertEqual(scalar(cur, "SELECT COUNT(*) FROM deliveries"), 7)
            self.assertEqual(
                scalar(cur, "SELECT winning_team FROM match_details"), "Chennai Falcons"
            )
            self.assertEqual(
                scalar(cur, "SELECT economy_rate FROM player_stats WHERE name='Devi'"),
                16,
            )
            self.assertEqual(
                scalar(cur, "SELECT total_runs FROM player_stats WHERE name='Ravi'"), 6
            )

    def test_rollback(self):
        match = load_match(DEMO)
        match["info"]["outcome"]["winner"] = "unknown"
        with self.assertRaises(KeyError):
            save_match(self.conn, "invalid", match)
        with self.conn.cursor() as cur:
            self.assertEqual(scalar(cur, "SELECT COUNT(*) FROM matches"), 0)
            self.assertEqual(scalar(cur, "SELECT COUNT(*) FROM teams"), 0)

    def test_long_innings(self):
        match = load_match(DEMO)
        ball = match["innings"][0]["overs"][0]["deliveries"][0]
        match["innings"][0]["overs"] = [
            dict(over=n, deliveries=[ball] * 6) for n in range(12)
        ]
        save_match(self.conn, "long", match)
        with self.conn.cursor() as cur:
            self.assertEqual(scalar(cur, "SELECT max(overs) FROM innings"), 12)
            self.assertEqual(
                scalar(cur, "SELECT strike_rate FROM player_stats WHERE name='Ravi'"),
                400,
            )

    def test_dashboard(self):
        from streamlit.testing.v1 import AppTest

        save_match(self.conn, "demo", load_match(DEMO))
        with patch.dict(os.environ, PGOPTIONS="-c search_path=" + self.schema):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
            for view in app.sidebar.selectbox[0].options:
                app.sidebar.selectbox[0].select(view).run()
                self.assertFalse(app.error or app.exception, view)
                self.assertTrue(app.dataframe, view)
