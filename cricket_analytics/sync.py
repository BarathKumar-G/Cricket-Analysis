"""Download or import a directory of Cricsheet scorecards."""

import argparse
import logging
from contextlib import closing
from itertools import islice
from pathlib import Path

from src.db import connect, setup
from src.downloader import FORMATS, download
from src.mapper import save_match
from src.parser import load_match


def files(args):
    if args.no_download:
        yield from sorted(
            p
            for p in args.data_dir.rglob("*")
            if p.suffix in {".yaml", ".yml", ".json"} and p.is_file()
        )
    else:
        for kind in args.format or ("test", "odi", "t20i", "ipl", "hundred"):
            yield from download(args.data_dir, kind, args.refresh)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--format", choices=FORMATS, action="append")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--no-download", action="store_true")
    parser.add_argument(
        "--refresh", action="store_true", help="Refresh cached archives"
    )
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("limit must be positive")
    if args.no_download and (args.refresh or args.format):
        parser.error("Use --data-dir for offline imports")
    inserted = skipped = failed = 0
    with closing(connect()) as conn:
        setup(conn)
        for path in islice(files(args), args.limit):
            try:
                if save_match(conn, path.stem, load_match(path)):
                    inserted += 1
                else:
                    skipped += 1
            except Exception as exc:
                logging.error("%s: %s", path, exc)
                failed += 1
    print(f"Imported {inserted}, skipped {skipped}, failed {failed}")
    if not inserted + skipped + failed:
        parser.error("No scorecards found")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
