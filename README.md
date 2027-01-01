# Cricket Analytics

Load Cricsheet ball-by-ball files into PostgreSQL and explore results in Streamlit. Includes Home, Player Statistics, Team Analysis, Match Analysis and Head to Head. Match Analysis shows the innings scorecard, cumulative delivery runs and individual balls.

## Quick start

Use Python 3.12, a local PostgreSQL server and an empty database owned by your development role. Run from the repository root.

```sh
cd cricket_analytics
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
createdb cricket_analytics
cp .env.example .env
```

On Windows activate with .venv\Scripts\Activate.ps1 and copy the example file with Copy-Item. Skip the copy if .env already exists. Set DB_DATABASE, DB_USER, DB_PASSWORD, DB_HOST and DB_PORT for your database.

### Offline demonstration

```sh
python sync.py --no-download --data-dir examples
streamlit run app.py
```

Open http://localhost:8501. The synthetic demo has seven deliveries including a wide, a no-ball, a bye and a run-out. The first team scores 9/1, the second 10/0. A second sync should skip the match. Use a separate empty database for real analysis. Legacy seed rows are in legacy_sample.sql for reference and are no longer inserted on startup.

### Import real data

```sh
python sync.py --format ipl --limit 10
python sync.py --format test --format odi --refresh
python sync.py --no-download --data-dir path/to/scorecards
```

With no arguments sync downloads Tests, ODIs, T20 internationals, IPL and The Hundred from [Cricsheet](https://cricsheet.org/downloads/) in that order. The limit counts files examined, including duplicates. Archives are cached until --refresh. Offline folders can contain current JSON or legacy YAML match files, with a stable match ID as each filename stem. Use a dedicated folder containing only trusted scorecards.

Each match is a single transaction. Completed IDs with delivery rows are skipped even on archive refresh. Metadata-only records from the previous importer are repaired. Invalid records roll back and cause a nonzero exit after processing the remaining files. Back up existing databases before upgrading. The importer widens legacy columns and rebuilds its reporting views. Use a new database if a prior installation mixed real and sample rows.

### Statistics

Delivery order includes illegal balls. Wides do not count as balls faced. Wides and no-balls do not advance overs. Byes and leg-byes are excluded from runs charged to bowlers. A run-out counts toward the team wicket total but not the bowler. Economy uses legal deliveries and balls per over, not decimal notation. Team win rate includes draws and no-results in the denominator. Scorecards include innings penalties, while the cumulative chart tracks only delivery runs. All innings, including super overs, contribute to aggregate player totals. Registry IDs distinguish namesakes when provided. Legacy records without registry IDs use names.

### Tests

```sh
python -m unittest discover -s tests -v
CRICKET_TEST_DB=1 python -m unittest discover -s tests -v
```

The second command also checks rollbacks, repeat imports, long innings and all five Streamlit pages. It requires schema creation rights on a development PostgreSQL database. It creates and drops isolated test schemas.
