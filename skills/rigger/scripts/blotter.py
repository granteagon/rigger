"""Reconcile fictional, single-order position rows against a fixed paper ledger."""
from bindings import freshness, timestamp
from task import require
from workspace import fields, identifier, strings

CHECK = "Count each execution ID once. Hold conflicting notices for a desk reviewer."


def validate_position(row):
    fields(row, ["instrument", "opening", "blotter", "side", "ordered", "cancelled", "fills", "quote"])
    require(identifier(row["instrument"]) and row["side"] in ("buy", "sell")
            and all(type(row[k]) is int for k in ("opening", "blotter", "ordered", "cancelled"))
            and 0 <= row["cancelled"] <= row["ordered"] and row["ordered"] > 0
            and isinstance(row["fills"], list) and len(row["fills"]) <= 100, "invalid paper position")
    for fill in row["fills"]:
        fields(fill, ["execution", "units"])
        require(identifier(fill["execution"]) and type(fill["units"]) is int and fill["units"] > 0,
                "invalid execution notice")


def reconcile(case, by_id=True):
    fields(case, ["item", "as_of", "max_age_minutes", "positions"])
    at, limit, rows = timestamp(case["as_of"]), case["max_age_minutes"], case["positions"]
    require(type(limit) is int and limit > 0 and isinstance(rows, list) and 1 <= len(rows) <= 100,
            "supply a positive quote age and paper positions")
    # Index the whole session before computing any totals. A conflicting later notice
    # also makes the earlier instrument uncertain, even if its own row looked complete.
    seen, conflicts = {}, set()
    for row in rows:
        validate_position(row)
        for fill in row["fills"]:
            key = fill["execution"]
            identity = (row["instrument"], fill["units"])
            if seen.setdefault(key, identity) != identity:
                conflicts.add(key)
    require(strings([row["instrument"] for row in rows]), "repeat instrument")
    lines, exceptions, reasons = [], [], {}

    def flag(instrument, kind, evidence, follow_up):
        exceptions.append({"instrument": instrument, "issue": kind, "evidence": evidence,
                           "owner": "Desk reviewer", "next_check": follow_up})
        reasons[instrument + "." + kind] = evidence

    for row in rows:
        name = row["instrument"]
        ids, notices, filled = set(), [], 0
        uncertain = False
        for fill in row["fills"]:
            key = fill["execution"]
            if key in conflicts:
                status = "conflict"
                uncertain = True
            elif by_id and key in ids:
                status = "duplicate"
            else:
                status = "counted"
                filled += fill["units"]
            ids.add(key)
            notices.append(dict(fill, status=status))
        if uncertain:
            flag(name, "execution", "Conflicting notices for " + ", ".join(sorted(ids & conflicts)),
                 "Compare both notices with the original fill record.")
        elif by_id and filled + row["cancelled"] != row["ordered"]:
            uncertain = True
            flag(name, "balance", f'{filled} filled plus {row["cancelled"]} cancelled differs from {row["ordered"]}.',
                 "Verify the missing or excess units against the paper order.")
        delta = filled if row["side"] == "buy" else -filled
        closing = None if uncertain else row["opening"] + delta
        difference = None if uncertain else closing - row["blotter"]
        if difference:
            flag(name, "quantity", f'Expected {closing}, blotter {row["blotter"]}, difference {difference:+d}.',
                 "Compare counted execution IDs with the blotter entries.")
        quote = row["quote"]
        if quote is None:
            status = "missing"
        else:
            fields(quote, ["observed_at", "price_cents"])
            require(type(quote["price_cents"]) is int and quote["price_cents"] > 0, "invalid paper price")
            status = freshness({"observed_at": quote["observed_at"], "max_age_minutes": limit}, at)
        if status != "current":
            observed = quote["observed_at"] if quote else "no observation"
            flag(name, "valuation", f"{status} quote ({observed}) at {case['as_of']}, limit {limit} minutes.",
                 "Obtain a current paper quote and recheck the valuation.")
        lines.append({"instrument": name, "opening": row["opening"], "side": row["side"], "notices": notices,
                      "ordered": row["ordered"], "cancelled": row["cancelled"], "filled": None if uncertain else filled,
                      "expected_close": closing, "blotter": row["blotter"], "difference": difference,
                      "quote": quote, "quote_status": status,
                      "value_cents": closing * quote["price_cents"] if status == "current" and not uncertain else None})
    return {"item": case["item"], "as_of": case["as_of"], "max_age_minutes": limit, "lines": lines,
            "draft": exceptions, "held": list(reasons), "hold_reasons": reasons}


def rehearsal(data):
    require(len(data["records"]) >= 2, "show a new paper session")
    first, later, *others = [reconcile(case) for case in data["records"]]
    totals = [[line["expected_close"] for line in case["lines"]] for case in [first, later, *others]]
    require(totals == data["expected"], "unexpected paper positions")
    later["without_check"] = reconcile(data["records"][1], by_id=False)
    return {"first": first, "simulated_approval": CHECK, "later": later, "other_cases": others,
            "human_decision": "A desk reviewer must resolve exceptions before signing off the paper ledger."}


def contrast(result):
    later = result["later"]
    for raw, checked in zip(later["without_check"]["lines"], later["lines"]):
        if raw["difference"] and checked["difference"] == 0:
            return raw["expected_close"], checked["expected_close"]
    raise ValueError("show an execution ID check that reconciles a discrepancy")
