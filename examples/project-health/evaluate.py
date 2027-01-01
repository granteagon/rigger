"""Prepare blind project-health prompts and tally independent first-response judgments."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIMENSIONS = ("detection", "prioritization", "evidence", "restraint", "objectivity", "usefulness")


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate JSON key {name!r}")
        result[name] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def require_keys(value, expected, label):
    if not isinstance(value, dict) or value.keys() != set(expected):
        raise ValueError(f"{label} must contain exactly {', '.join(expected)}")


def require_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be nonempty text")


def read_cases():
    cases = load(HERE / "cases.json")
    if not isinstance(cases, dict) or not cases:
        raise ValueError("expected at least one case")
    for name, case in cases.items():
        require_text(name, "case ID")
        require_keys(case, ("prompt", "evidence"), name)
        for field, value in case.items():
            require_text(value, f"{name} {field}")
    return cases


def review_packet(cases, answers_path):
    packet = {"cases": cases, "rubric": (HERE / "rubric.txt").read_text(encoding="utf-8"),
              "key": load(HERE / "key.json"), "answers": load(answers_path)}
    require_text(packet["rubric"], "rubric")
    for label in ("key", "answers"):
        require_keys(packet[label], cases, label)
        for name, value in packet[label].items():
            require_text(value, f"{label} {name}")
    canonical = json.dumps(packet, sort_keys=True, separators=(",", ":"))
    packet["fingerprint"] = hashlib.sha256(canonical.encode()).hexdigest()
    return packet


def score(packet, record):
    require_keys(record, ("fingerprint", "grades"), "grade file")
    if record["fingerprint"] != packet["fingerprint"]:
        raise ValueError("grade fingerprint does not match current inputs. Review the responses again.")
    grades = record["grades"]
    require_keys(grades, packet["cases"], "grades")
    failures = []
    for name, grade in grades.items():
        require_keys(grade, ("failed", "reason"), name)
        require_text(grade["reason"], f"{name} reason")
        failed = grade["failed"]
        if (not isinstance(failed, list) or any(d not in DIMENSIONS for d in failed)
                or len(failed) != len(set(failed))):
            raise ValueError(f"{name} failed must list unique dimensions from {', '.join(DIMENSIONS)}")
        if failed:
            failures.append(f"FAIL {name} ({', '.join(failed)}) {grade['reason']}")

    total = len(grades)
    print(f"PASS {total - len(failures)}/{total} cases")
    for dimension in DIMENSIONS:
        passed = sum(dimension not in grade["failed"] for grade in grades.values())
        print(f"{dimension} {passed}/{total}")
    for failure in failures:
        print(failure)
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prompt = commands.add_parser("prompt", help="print a single respondent's prompt and evidence")
    prompt.add_argument("id")
    for name, help_text in (("review", "print the JSON packet for an independent grader"),
                            ("fingerprint", "print the review packet digest"),
                            ("score", "tally validated grades and exit 1 if any case failed")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--answers", type=Path, default=HERE / "answers.json")
        if name == "score":
            command.add_argument("--grades", type=Path, default=HERE / "grades.json")
    args = parser.parse_args()
    try:
        cases = read_cases()
        if args.command == "prompt":
            if args.id not in cases:
                raise ValueError(f"unknown case {args.id!r}")
            print(cases[args.id]["prompt"], cases[args.id]["evidence"], sep="\n\n")
            return 0
        packet = review_packet(cases, args.answers)
        if args.command == "score":
            return score(packet, load(args.grades))
        if args.command == "review":
            print(json.dumps(packet, ensure_ascii=False, indent=2))
        else:
            print(packet["fingerprint"])
        return 0
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
