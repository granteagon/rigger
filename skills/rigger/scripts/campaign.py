"""Offline campaign drafts. The same voice reviewer sees a different scope for each brand."""
import knowledge
from task import require, text
from workspace import fields, identifier

CHECK = "Replace a generic superlative with a verified customer benefit for this brand."


def editorial_scope(briefs):
    # Only a simulated decision. Use the normal reader filter without opening a journal.
    brand = briefs[0]["brand"]
    spec = {"factories": {}, "workflows": {}}
    for brief in briefs:
        key = brief["brand"]
        require(identifier(key), "invalid brand")
        spec["factories"][key] = {"owner": key}
        spec["workflows"][key] = {"factory": key, "purpose": "Draft launch copy", "specialists": ["voice-review"]}
    decision = {"id": "editor-note", "subject": "opening", "owner": brand, "revision": 1,
                "status": "approved", "value": CHECK, "scope": "shared", "audience": [brand]}
    return spec, {"editor-note": {"record": decision, "authority": knowledge.digest(spec["factories"][brand]),
                                  "readers": {brand: knowledge.context(spec, brand)}}}


def draft(brief, spec, notes, *, strict=True):
    fields(brief, ["item", "brand", "product", "style", "scene", "fact", "benefit", "source",
                   "status", "metric", "asset", "asset_approved"])
    require(all(text(v) for k, v in brief.items() if k != "asset_approved")
            and type(brief["asset_approved"]) is bool and brief["style"] in ("plain", "playful")
            and brief["status"] in ("approved", "revoked"), "invalid launch brief")
    lessons = knowledge.recall(spec, notes, brief["brand"])["decisions"]
    product = brief["product"]
    held = {"metric": "No supporting measurement for “" + brief["metric"] + "”."}
    if not brief["asset_approved"]:
        held["asset"] = "Await artwork approval for " + brief["asset"] + "."
    handoff = {"from": "Brand lead", "to": "Social editor", "approved_name": product}
    if brief["asset_approved"]:
        handoff["artwork"] = brief["asset"]
    copy = {}
    if brief["status"] == "revoked":
        held["claim"] = "The source approval was withdrawn. Request a new review."
    else:
        handoff["verified_fact"] = brief["fact"]
        hook = brief["benefit"] if lessons else "Our best update yet."
        if brief["style"] == "plain":
            copy["short_post"] = f"{product} is here. {hook}"
            copy["linkedin"] = f'{brief["scene"]} With {product}, {brief["fact"]} {brief["benefit"]}'
        else:
            copy["short_post"] = f'{product} just landed! {brief["benefit"]}'
            copy["linkedin"] = f'{brief["scene"]} Meet {product}! Now {brief["fact"]}'
    # A held measurement can also be repeated in an approved text field.
    def normalized(value):
        return " ".join(value.casefold().split())

    require(not strict or all(normalized(brief["metric"]) not in normalized(value)
                for value in (*copy.values(), *handoff.values())), "held metric in campaign copy")
    voice = ({"short_post": "Name the product first. Use short sentences and no exclamation marks.",
              "linkedin": "Start with the customer's situation. Explain the feature in plain language."}
             if brief["style"] == "plain" else
             {"short_post": "Announce the arrival with an exclamation.",
              "linkedin": "Open with a playful question and introduce the product by name."})
    return {"item": brief["item"], "specialist": "voice-review", "handoff": handoff,
            "draft": copy, "voice": voice, "applied": [d["value"] for d in lessons],
            "evidence": {"source": brief["source"], "status": brief["status"]},
            "held": list(held), "hold_reasons": held}


def rehearsal(data, *, strict=True):
    rows = data["records"]
    require(len(rows) >= 3 and all("brand" in row for row in rows)
            and rows[0]["brand"] == rows[1]["brand"] != rows[2]["brand"],
            "show two briefs for one brand and a separate brand")
    spec, notes = editorial_scope(rows)
    first, baseline = [draft(row, spec, {}, strict=strict) for row in rows[:2]]
    later, *others = [draft(row, spec, notes, strict=strict) for row in rows[1:]]
    require([case["held"] for case in [first, later, *others]] == data["expected"],
            "unexpected campaign holds")
    first["editor_revision"] = draft(rows[0], spec, notes, strict=strict)["draft"]
    later["without_check"] = baseline
    return {"first": first, "simulated_approval": CHECK, "later": later, "other_cases": others,
            "human_decision": "The social lead must approve the final copy and artwork before publication."}


def contrast(result):
    later = result["later"]
    before, after = later["without_check"]["draft"], later["draft"]
    require(later["applied"] == [CHECK] and before and after and before["short_post"] != after["short_post"]
            and not result["other_cases"][0]["applied"], "show a scoped edit on an approved brief")
    return before["short_post"], after["short_post"]
