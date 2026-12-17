"""Run with python3 -I -B from the installed skill. No arbitrary source or path arguments."""
import argparse
import sys
from pathlib import Path
from zipfile import BadZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import releases


def main(root):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    sub.add_parser("notice")
    sub.add_parser("notices").add_argument("setting", choices=["on", "off"])
    args = parser.parse_args()
    if args.command == "check":
        return releases.check(root)
    if args.command == "notice":
        try:
            releases.notices(root, "notice")
        except (OSError, ValueError, TypeError):
            pass  # An optional notice must never block the user's actual work.
        return
    releases.notices(root, args.setting)
    print("Weekly release notices:", args.setting)


if __name__ == "__main__":
    try:
        sys.exit(main(HERE.parent))
    except (OSError, ValueError, RuntimeError, BadZipFile) as exc:
        sys.exit(f"Rigger maintenance stopped: {exc}")
