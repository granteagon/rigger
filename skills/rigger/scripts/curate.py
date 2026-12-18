"""Review one owner's selected practices and prepare a separate portable contribution."""
import argparse
import json
from pathlib import Path
import sys
from subprocess import TimeoutExpired

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import unique
from exchange import LIMIT, wire
from practices import choose, compare
from task import require
from workspace import space_path


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=["nominate", "select", "reject", "export"])
    parser.add_argument("space")
    parser.add_argument("workflow")
    parser.add_argument("--approve")
    args = parser.parse_args()
    require(args.approve is None or args.operation == "export", "only an export accepts approval")
    raw = sys.stdin.buffer.read(LIMIT + 1)
    require(len(raw) <= LIMIT, "curation input exceeds 256 KiB")
    packet = json.loads(raw.decode(), object_pairs_hook=unique)
    base = space_path(args.space)
    if args.operation == "export":
        from portable_practice import export
        return export(base, args.workflow, packet, args.approve)
    if args.operation == "nominate":
        return compare(base, args.workflow, packet)[0]
    return choose(base, args.workflow, packet, args.operation == "reject")[0]


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(wire(main()))
    except TimeoutExpired:
        sys.exit("Curation stopped: clean verification timed out.")
    except (ValueError, RuntimeError, OverflowError) as exc:
        sys.exit(f"Curation stopped: {exc}")
    except (OSError, TypeError, KeyError, AttributeError, IndexError, StopIteration):
        sys.exit("Curation stopped: missing or invalid private evidence or contribution.")
