"""Plan a bounded review from the foreman's brief. No discovery, dispatch or writes."""
import json
from graphlib import TopologicalSorter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blueprint import unique
from task import require, text
from workspace import fields, identifier, mapping, strings


def ids(values):
    require(strings(values) and all(map(identifier, values)), "expected distinct IDs")
    return set(values)


def validate(brief):
    fields(brief, ["decision", "needs", "specialists"], ["only", "exclude", "solo"])
    require(text(brief["decision"]), "missing decision")
    require(isinstance(brief.get("solo", False), bool), "invalid solo flag")
    needs, people = mapping(brief["needs"]), mapping(brief["specialists"])
    require(len(needs) <= 12 and len(people) <= 64, "review exceeds 12 jobs or 64 candidates")
    for skills in people.values():
        require(all(map(text, mapping(skills).values())), "missing qualification evidence")
    for job in needs.values():
        fields(job, ["capability", "why"], ["specialist", "after", "advisory", "independent", "authors"])
        require(identifier(job["capability"]) and text(job["why"]), "missing capability or reason")
        require("specialist" not in job or identifier(job["specialist"]), "invalid specialist")
        require(all(isinstance(job.get(key, False), bool) for key in ("advisory", "independent")),
                "invalid review flag")
        require(ids(job.get("after", [])) <= needs.keys(), "unknown prerequisite")
        ids(job.get("authors", []))
    allowed = ids(brief.get("only", list(people))) - ids(brief.get("exclude", []))
    return set() if brief.get("solo") else allowed.intersection(people)


def dependency_order(needs):
    graph = TopologicalSorter({name: job.get("after", []) for name, job in needs.items()})
    graph.prepare()
    while graph.is_active():
        ready = sorted(graph.get_ready())
        yield from ready
        graph.done(*ready)


def select(needs, eligible, order):
    """Keep the smallest team for each coverage set. At most 2**12 sets.

    Each person may cover all their compatible ordinary jobs OR one isolated
    judgment. Considering each person once prevents counting the same reviewer
    twice. Extra ordinary jobs can be discarded if their prerequisites fail.
    """
    teams = {frozenset(): (0, {})}
    for person in sorted(eligible):
        ordinary = frozenset(name for name in eligible[person] if not needs[name].get("independent"))
        options = [ordinary] if ordinary else []
        options.extend(frozenset([name]) for name in sorted(eligible[person] - ordinary))
        for covered, (size, assignments) in list(teams.items()):
            for option in options:
                combined = covered | option
                if combined in teams and teams[combined][0] <= size + 1:
                    continue
                teams[combined] = size + 1, {**assignments, **dict.fromkeys(option - covered, person)}

    required = {name for name in needs if not needs[name].get("advisory")}

    def usable(assigned):
        result = {}
        for name in order:
            if name in assigned and all(dep in result for dep in needs[name].get("after", [])):
                result[name] = assigned[name]
        return result

    def score(assigned):
        return len(required.intersection(assigned)), len(assigned), -len(set(assigned.values()))

    return max((usable(assigned) for _, assigned in teams.values()), key=score)


def plan(brief):
    allowed = validate(brief)
    needs, people = brief["needs"], brief["specialists"]
    order = list(dependency_order(needs))
    eligible = {person: {name for name, job in needs.items()
                         if job["capability"] in people[person] and job.get("specialist", person) == person
                         and person not in job.get("authors", [])}
                for person in allowed}
    chosen = select(needs, eligible, order)
    jobs, holds, waves = {}, [], []
    when, free = {}, {}
    for name in order:
        job = needs[name]
        after = job.get("after", [])
        row = jobs[name] = dict(job, after=after)
        requested = row.pop("specialist", None)
        if requested:
            row["requested"] = requested
        if name not in chosen:
            missing = [dep for dep in after if dep not in chosen]
            if missing:
                reason = "waiting for " + ", ".join(missing)
            elif brief.get("solo"):
                reason = "personal assessment only"
            elif requested in job.get("authors", []):
                reason = "the requested reviewer authored the work"
            elif any(name in options for options in eligible.values()):
                reason = "no distinct contributor for independent review"
            elif requested and (requested in brief.get("exclude", []) or
                                "only" in brief and requested not in brief["only"]):
                reason = "requested specialist outside permitted scope"
            else:
                reason = "no eligible specialist with qualification evidence"
            row.update(status="blocked", reason=reason)
            if not job.get("advisory"):
                holds.append(name)
            continue
        person = chosen[name]
        row.update(status="planned", specialist=person, evidence=people[person][job["capability"]])
        # A wave is a preview. Unrelated work need not wait for a whole wave.
        slot = max([free.get(person, 0)] + [when[dep] + 1 for dep in after])
        when[name], free[person] = slot, slot + 1
        if slot == len(waves):
            waves.append([])
        waves[slot].append(name)
    return dict(decision=brief["decision"], jobs=jobs, waves=waves,
                ready=waves[0] if waves else [], holds=sorted(holds))


if __name__ == "__main__":
    try:
        limit = 256 * 1024
        raw = sys.stdin.buffer.read(limit + 1)
        require(len(raw) <= limit, "review brief exceeds 256 KiB")
        print(json.dumps(plan(json.loads(raw.decode(), object_pairs_hook=unique))))
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        sys.exit(f"Participation planning stopped: {exc}")
