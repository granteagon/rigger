"""Route one proposed interruption. No access to prompts, project data or permissions."""
import argparse
import json


def disposition(reason, *, source, specialist, independent, pending, urgent):
    if reason in ("routine", "answered"):
        return "decide"
    if reason == "optional":
        return "defer"
    # An outstanding approval cannot be supplied by a source or specialist.
    if reason != "approval":
        if source:
            return "check-source"
        if specialist:
            return "consult"
    if independent and (pending or not urgent):
        return "continue"
    if pending:
        return "wait"
    return "ask"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("reason", choices=("routine", "answered", "optional", "fact", "choice", "approval"))
    parser.add_argument("--source", action="store_true", help="authorized evidence remains to check")
    parser.add_argument("--specialist", action="store_true", help="a qualified contributor can resolve this")
    parser.add_argument("--independent", action="store_true", help="other authorized work can proceed")
    parser.add_argument("--pending", action="store_true", help="the same question is already open")
    parser.add_argument("--urgent", action="store_true", help="waiting would cause material harm")
    print(json.dumps(disposition(**vars(parser.parse_args()))))
