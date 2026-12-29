"""Run with python3 -I -B from the installed skill. No arbitrary source or path arguments."""
import argparse
import json
import sys
from pathlib import Path
from zipfile import BadZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import releases
import core_update
from factory_upgrade import Factory


def main(root):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    sub.add_parser("update").add_argument("--apply", metavar="REVIEWED_COMMIT")
    sub.add_parser("rollback")
    sub.add_parser("notice")
    sub.add_parser("notices").add_argument("setting", choices=["on", "off"])
    upgrade = sub.add_parser("upgrade").add_mutually_exclusive_group(required=True)
    upgrade.add_argument("--preview", action="store_true")
    upgrade.add_argument("--apply", metavar="PREVIEW_DIGEST")
    upgrade.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    if args.command == "upgrade":
        factory = Factory(root)
        if args.preview:
            return factory.preview()
        if args.rollback:
            return factory.rollback()
        return factory.apply(args.apply)
    if args.command == "update":
        if core_update.update(root, args.apply):
            # The verified replacement is complete. Optional setup cannot undo it.
            try:
                import reminders
                offers = reminders.offer()
                if offers:
                    print("Optional prompt reminders:", json.dumps(offers))
            except (OSError, ImportError, ValueError, RuntimeError):
                print("Prompt reminder setup unavailable. Call Rigger directly.")
        return
    if args.command == "rollback":
        return core_update.rollback(root)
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
    except (OSError, ValueError, RuntimeError, BadZipFile, SyntaxError, ImportError, KeyError, TypeError) as exc:
        sys.exit(f"Rigger maintenance stopped: {exc}")
