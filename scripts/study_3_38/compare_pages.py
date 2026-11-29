"""Step 4 compare: page built from live answers vs page built from local files.

  python -I scripts/study_3_38/compare_pages.py <live_pages_dir> <local_pages_dir> <out.json>

For each of the 11 pages: identical (byte for byte as JSON) or the list of every
difference. Lists of cards are compared by card id: which cards are only on one
side, whether the order differs, and each field that differs on a shared card.
Every number in STUDY_3_38.md about pages comes from this output.
"""
import json, pathlib, sys

live_dir, local_dir, out = map(pathlib.Path, sys.argv[1:4])
ids = json.loads((pathlib.Path(__file__).resolve().parents[2] / "fixtures" / "local_copy_3_38" / "diseases_used.json").read_text())


def deep(a, b, path=""):
    """Every path where a and b differ (lists of plain values compared in order)."""
    if type(a) != type(b):
        return [(path, a, b)]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append((f"{path}.{k}", "<missing>", b[k]))
            elif k not in b:
                out.append((f"{path}.{k}", a[k], "<missing>"))
            else:
                out += deep(a[k], b[k], f"{path}.{k}")
        return out
    if isinstance(a, list):
        if a == b:
            return []
        if len(a) == len(b) and all(not isinstance(x, (dict, list)) for x in a + b):
            return [(path, a, b)]
        if len(a) != len(b):
            return [(f"{path}[len]", len(a), len(b))] + [
                d for x, y in zip(a, b) for d in deep(x, y, path + "[]")][:5]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += deep(x, y, f"{path}[{i}]")
        return out
    return [] if a == b else [(path, a, b)]


def short(v, n=140):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= n else s[:n] + "…"


def compare_section(name, a, b):
    """Differences for one top-level key. Cards (dicts with an id) are matched by id."""
    diffs = []
    if isinstance(a, list) and isinstance(b, list) and all(isinstance(x, dict) and "id" in x for x in a + b):
        ka, kb = [x["id"] for x in a], [x["id"] for x in b]
        only_live, only_local = [i for i in ka if i not in kb], [i for i in kb if i not in ka]
        for i in only_live:
            diffs.append({"kind": "card only in live", "section": name, "card": i,
                          "name": next(x.get("medicine") or x.get("name") for x in a if x["id"] == i)})
        for i in only_local:
            diffs.append({"kind": "card only in local", "section": name, "card": i,
                          "name": next(x.get("medicine") or x.get("name") for x in b if x["id"] == i)})
        shared_a = [i for i in ka if i in kb]
        shared_b = [i for i in kb if i in ka]
        if shared_a != shared_b:
            diffs.append({"kind": "order differs", "section": name, "cards": len(shared_a)})
        da, db = {x["id"]: x for x in a}, {x["id"]: x for x in b}
        for i in shared_a:
            for path, x, y in deep(da[i], db[i]):
                diffs.append({"kind": "field differs", "section": name, "card": i,
                              "name": da[i].get("medicine") or da[i].get("name"), "path": path, "live": short(x), "local": short(y)})
    else:
        for path, x, y in deep(a, b, name):
            diffs.append({"kind": "field differs", "section": name, "path": path,
                          "live": short(x), "local": short(y)})
    return diffs


def counts(page):
    c = {k: len(v) for k, v in page.items() if isinstance(v, list)}
    c["left_out"] = page.get("left_out")
    return c


result = {}
for d in ids:
    live = json.loads((live_dir / f"{d['id']}.json").read_text())
    local = json.loads((local_dir / f"{d['id']}.json").read_text())
    diffs = []
    for key in sorted(set(live) | set(local)):
        if key not in live:
            diffs.append({"kind": "section only in local", "section": key})
        elif key not in local:
            diffs.append({"kind": "section only in live", "section": key})
        else:
            diffs += compare_section(key, live[key], local[key])
    result[d["id"]] = {"name": d["name"], "identical": live == local, "live_counts": counts(live),
                       "local_counts": counts(local), "differences": diffs}
    print(f"{d['id']} {d['name']}: {'IDENTICAL' if live == local else f'{len(diffs)} difference(s)'}")
out.write_text(json.dumps(result, indent=1, ensure_ascii=False))
