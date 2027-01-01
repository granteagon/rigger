"""Local billing sandbox. Only this adapter creates and reads the synthetic account secret."""
import hashlib
import hmac
import json
import secrets

from task import directory, publish, read, require


def supports(item):
    return item["unit"] == "usd-cents" and type(item["amount"]) is int and item["amount"] > 0


def receipt(item, at):
    fields = ("operation", "amount", "unit", "account", "case", "customer", "revision")
    return dict({k: item[k] for k in fields}, at=at, effect="sandbox-credit")


def signature(account, data):
    key = bytes.fromhex(read(account / "credential.json"))
    return hmac.new(key, json.dumps(data, sort_keys=True).encode(), hashlib.sha256).hexdigest()


def consume(base, item):
    require(supports(item), "unsupported sandbox credit")
    accounts = directory(base / "capacity" / "billing", create=True)
    account = directory(accounts / item["account"], create=True)
    if not (account / "credential.json").exists():
        publish(account / "credential.json", secrets.token_hex(32))
    data = receipt(item, item["at"])
    publish(account / (item["operation"] + ".json"), dict(data=data, signature=signature(account, data)))
    return data


def lookup(base, item):
    accounts = base / "capacity" / "billing"
    if not accounts.exists() or not (directory(accounts) / item["account"]).exists():
        return None
    account = directory(accounts / item["account"])
    path = account / (item["operation"] + ".json")
    if not path.exists() and not path.is_symlink():
        return None
    entry = read(path)
    require(isinstance(entry, dict) and isinstance(entry.get("data"), dict)
            and entry.get("signature") == signature(account, entry["data"]), "unverified sandbox receipt")
    return entry["data"]
