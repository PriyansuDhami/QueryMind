"""Append an original, reviewed exercise to the persistent daily publication queue."""
import argparse
import json
from pathlib import Path
from .db import SessionLocal
from .daily_practice import append_question


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path, help='UTF-8 JSON question; see docs/DAILY_PRACTICE.md')
    args = parser.parse_args()
    if args.file.stat().st_size > 100000:
        raise SystemExit('Question file exceeds 100 KB.')
    with SessionLocal() as db:
        result = append_question(db, json.loads(args.file.read_text(encoding='utf-8')))
    print(f"Queued question {result['id']} for {result['publish_on']} (India time).")


if __name__ == '__main__':
    main()
