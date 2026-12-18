"""Owner-selected offline workflow maintenance. Operations are read-only unless explicit."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import unique
from task import require
from workspace import identifier, space_path
import workflow_edits as edits
import diagnosis
import trials


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=("edit", "restore", "points", "scope", "review", "dismiss", "trial", "followup"))
    parser.add_argument("space")
    parser.add_argument("--approve")
    parser.add_argument("--scope")
    parser.add_argument("--finding")
    parser.add_argument("--reader", action="append", help="limit read-only review to one authorized workflow")
    args = parser.parse_args()
    base = space_path(args.space)
    op = args.operation
    reader = None
    if args.reader is not None:
        require(len(args.reader) == 1 and identifier(args.reader[0]) and op in ("scope", "review", "trial")
                and args.approve is None and args.finding is None, "restricted review is read-only")
        reader = args.reader[0]
    require(not args.approve or op in ("edit", "restore", "trial"), "unexpected approval")
    require(bool(args.finding) == (op == "dismiss"), "select one finding for dismissal only")
    require(bool(args.scope) == (op in ("review", "dismiss", "trial")), "preview scope before analysis")
    if op == "points":
        require(not args.approve, "listing does not take approval")
        return edits.points(base)
    raw = sys.stdin.buffer.read(262145)
    require(len(raw) <= 262144, "input exceeds 256 KiB")
    packet = json.loads(raw.decode(), object_pairs_hook=unique)
    if op == "trial":
        return trials.trial(base, packet, args.scope, args.approve, reader=reader)
    if op == "followup":
        return trials.followup(base, packet)
    if op == "scope":
        return diagnosis.scope(base, packet, reader=reader)[0]
    if op in ("review", "dismiss"):
        return diagnosis.review(base, packet, args.scope, args.finding, reader=reader)
    if op == "restore":
        require(isinstance(packet, dict) and set(packet) == {"point"}, "select one point")
        plan = edits.restore(base, packet["point"])
    else:
        plan = edits.preview(base, packet)
    return edits.apply(base, plan, args.approve) if args.approve else plan[0]


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, UnicodeError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Maintenance stopped: {exc}")
    except (OSError, TypeError, KeyError, AttributeError, IndexError):
        sys.exit("Maintenance stopped: unavailable or invalid private record. Check the selection and snapshot.")
