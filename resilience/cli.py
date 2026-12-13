"""Command-line interface for the offline systems resilience exercises."""
from __future__ import annotations
import argparse
import json
import sys
from .iam_review import review_file
from .backup import create_backup, restore_backup, verify_backup

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="resilience", description="Offline identity and recovery engineering tools.")
    sub = parser.add_subparsers(dest="command", required=True)
    iam = sub.add_parser("iam-review", help="review a synthetic directory snapshot")
    iam.add_argument("snapshot")
    backup = sub.add_parser("backup", help="create, verify or restore a local backup archive")
    ops = backup.add_subparsers(dest="operation", required=True)
    create = ops.add_parser("create", help="create a new archive; never overwrite")
    create.add_argument("source_dir")
    create.add_argument("archive_path")
    verify = ops.add_parser("verify", help="verify archive contents and SHA-256 entries")
    verify.add_argument("archive_path")
    restore = ops.add_parser("restore", help="verify then restore into a new directory")
    restore.add_argument("archive_path")
    restore.add_argument("destination_dir")
    return parser

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "iam-review":
            result = review_file(args.snapshot)
        elif args.operation == "create":
            result = create_backup(args.source_dir, args.archive_path)
        elif args.operation == "verify":
            result = verify_backup(args.archive_path)
        else:
            result = restore_backup(args.archive_path, args.destination_dir)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
