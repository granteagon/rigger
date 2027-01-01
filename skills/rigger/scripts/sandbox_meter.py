"""A local test executor. The immutable meter entry itself is the entire effect."""
from task import directory, publish, read, require


def supports(item):
    return type(item["amount"]) is int and item["amount"] > 0


def receipt(item, at):
    return dict(operation=item["operation"], amount=item["amount"], unit=item["unit"], at=at)


def lookup(base, operation):
    # An absent entry is definitive only for this synchronous local meter under the workspace lock.
    path = directory(base / "capacity" / "meter") / (operation + ".json")
    if not path.exists() and not path.is_symlink():
        return None
    entry = read(path)
    require(isinstance(entry, dict), "invalid meter receipt")
    return entry


def consume(base, item):
    require(supports(item), "meter cannot enforce this request")
    result = receipt(item, item["at"])
    path = directory(base / "capacity" / "meter") / (item["operation"] + ".json")
    publish(path, result)
    return result
