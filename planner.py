"""Build an offline renewal plan using only fictional inventory metadata."""

import argparse
import csv
import io
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from report import html_report, text_report

HEADER = ["ref", "expires_at", "lead_days", "owner_assigned"]
LIMIT = 1_048_576
STATES = ("expired", "due", "upcoming", "later")


class Invalid(Exception):
    """Only static messages and record positions are safe to display."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Invalid("Invalid arguments. See --help for the expected format.")


def parse_utc(value: str) -> datetime:
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        try:
            return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            pass
    raise Invalid("Use a valid UTC timestamp in YYYY-MM-DDTHH:MM:SSZ format.")


def stamp(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


def classify(now: datetime, expiry: datetime, renew_at: datetime) -> str:
    # Conservative planning boundary. Never round an instant to a local date.
    if now >= expiry:
        return "expired"
    if now >= renew_at:
        return "due"
    if renew_at - now <= timedelta(days=7):
        return "upcoming"
    return "later"


def plan(data: bytes, now: datetime) -> dict:
    if len(data) > LIMIT:
        raise Invalid("Inventory exceeds 1 MiB.")
    rows = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if next(rows, None) != HEADER:
        raise Invalid("Expected the documented four-column header.")
    seen = set()
    items = []
    counts = dict.fromkeys(STATES, 0)
    for record, values in enumerate(rows, 2):
        if record > 10_001 or len(values) != 4:
            raise Invalid(f"Unexpected size or column count at record {record}.")
        ref, when, lead_days, owner = values
        if not re.fullmatch(r"C-[0-9]{4}", ref) or ref in seen:
            raise Invalid(f"Invalid or duplicate alias at record {record}.")
        seen.add(ref)
        if not re.fullmatch(r"[1-9][0-9]{0,2}", lead_days) or int(lead_days) > 180:
            raise Invalid(f"Lead time must be 1 to 180 whole days at record {record}.")
        if owner not in {"yes", "no"}:
            raise Invalid(f"Expected an owner flag at record {record}.")
        expiry = parse_utc(when)
        try:
            renewal = expiry - timedelta(days=int(lead_days))
        except OverflowError:
            raise Invalid(
                f"Renewal date outside supported range at record {record}."
            ) from None
        state = classify(now, expiry, renewal)
        counts[state] += 1
        items.append(
            {
                "record": record,
                "state": state,
                "expires_at": stamp(expiry),
                "renew_at": stamp(renewal),
                "owner_assigned": owner == "yes",
            }
        )
    if not items:
        raise Invalid("Expected at least one inventory record.")
    items.sort(key=lambda item: (item["expires_at"], item["record"]))
    return {
        "as_of": stamp(now),
        "counts": counts,
        "unassigned": sum(not item["owner_assigned"] for item in items),
        "items": items,
    }


def main(argv: list[str] | None = None) -> int:
    parser = Parser(prog="planner.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--as-of", help="UTC instant, e.g. 2026-12-13T12:00:00Z")
    parser.add_argument("--format", choices=("text", "json", "html"), default="text")
    try:
        args = parser.parse_args(argv)
        now = (
            parse_utc(args.as_of)
            if args.as_of is not None
            else datetime.now(timezone.utc).replace(microsecond=0)
        )
        if not args.inventory.is_file():
            raise Invalid("Expected a readable local file.")
        with args.inventory.open("rb") as source:
            result = plan(source.read(LIMIT + 1), now)
    except Invalid as exc:
        print(f"Invalid input. {exc}", file=sys.stderr)
        return 2
    except (csv.Error, OSError, ValueError):
        print("Could not read a valid UTF-8 CSV inventory.", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(result, indent=2))
    elif args.format == "html":
        print(html_report(result))
    else:
        print(text_report(result))
    return int(
        bool(
            result["counts"]["expired"]
            or result["counts"]["due"]
            or result["unassigned"]
        )
    )


if __name__ == "__main__":
    sys.exit(main())
