"""Ticket DEF1. Match each disease page's description to its MONDO author.

    python scripts/build_description_credits.py --obo MONDO.obo --copy moonlight/moonlight_ot.sqlite

Open Targets 26.12 (moonlight/ot_pin.json) used MONDO 2026-10-06. The page text
is the description the page shows: the copy's text, with spaces at the ends
taken off, and nothing when the disease is on hidden_descriptions.json.

A row is kept when that text equals the disease's own MONDO definition,
character for character, and the definition names a credit. The author is
Orphanet, NCIt, or other:

    Orphanet   every database credit is an Orphanet id
    NCIt       every database credit is an NCIt id
    other      a credit is there, and it is not one of those two on its own

A paper, an ORCID, or a web address is not a database credit. A definition
with no credit is left out. A page whose id is not a MONDO id is matched
through a MONDO term that cross-references that id, and kept when the
definition text is the page text and the authors agree.

The file this writes is moonlight/description_credits.json. The running site
reads that file. It does not fetch MONDO.
"""

import argparse
import collections
import hashlib
import json
import pathlib
import re
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PIN = ROOT / "moonlight" / "ot_pin.json"
ADDRESSES = ROOT / "moonlight" / "addresses.json"
HIDDEN = ROOT / "moonlight" / "hidden_descriptions.json"
OUT = ROOT / "moonlight" / "description_credits.json"
SKIPPED = ("GSSO_000703", "GSSO_000705", "GSSO_000706")
DEF_RE = re.compile(r'^def: "(.*)"\s*\[(.*)\]\s*$', re.S)
NOT_A_DATABASE = ("PMID:", "doi:", "https://orcid.org/", "http://orcid.org/")


def unescape(text: str) -> str:
    return text.replace(r"\"", '"').replace(r"\n", "\n").replace(r"\\", "\\")


def database_credits(parts):
    kept = []
    for part in parts:
        if part.startswith(NOT_A_DATABASE) or part.startswith("http://") or part.startswith("https://"):
            continue
        kept.append(part)
    return kept


def author_of(parts):
    """orphanet, ncit, other, or None when the definition names no credit."""
    if not parts:
        return None
    databases = database_credits(parts)
    if not databases:
        return "other"
    kinds = set()
    for part in databases:
        if part.startswith("Orphanet:"):
            kinds.add("orphanet")
        elif part.startswith(("NCIT:", "NCIt:", "NCI:")):
            kinds.add("ncit")
        else:
            kinds.add("other")
    if kinds == {"orphanet"}:
        return "orphanet"
    if kinds == {"ncit"}:
        return "ncit"
    return "other"


def sha256_of(path: pathlib.Path) -> str:
    feed = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            feed.update(block)
    return feed.hexdigest()


def parse_obo(path: pathlib.Path):
    """mondo id -> (definition text or None, author or None).
    Cross-reference -> the MONDO ids that carry it."""
    defs = {}
    xrefs = collections.defaultdict(set)
    cur = None
    buf = None

    def commit():
        nonlocal cur, buf
        if cur is None or not cur.get("id"):
            cur, buf = None, None
            return
        text, author = None, None
        raw = cur.get("defraw")
        if raw:
            match = DEF_RE.match(raw.strip())
            if not match:
                raise SystemExit(f"unreadable definition for {cur['id']}")
            text = unescape(match.group(1))
            parts = [p.strip() for p in match.group(2).split(",") if p.strip()]
            author = author_of(parts)
        defs[cur["id"]] = (text, author)
        for token in cur["xrefs"]:
            xrefs[token].add(cur["id"])
        cur, buf = None, None

    with path.open(encoding="utf-8") as handle:
        first = handle.readline()
        if not first.startswith("format-version:"):
            raise SystemExit("this is not an OBO file")
        version = ""
        for line in handle:
            if line.startswith("data-version:"):
                version = line.split(":", 1)[1].strip()
                break
        if version != "releases/2026-10-06":
            raise SystemExit(f"MONDO data-version is {version!r}, not releases/2026-10-06")
        handle.seek(0)
        for line in handle:
            if line.startswith("[Term]"):
                commit()
                cur = {"id": None, "xrefs": []}
                buf = None
                continue
            if cur is None:
                continue
            if buf is not None:
                buf += line
                if re.search(r'(?<!\\)"\s*\[.*\]\s*$', buf):
                    cur["defraw"] = buf
                    buf = None
                continue
            if line.startswith("id: "):
                cur["id"] = line[4:].strip()
            elif line.startswith("def: "):
                if re.search(r'(?<!\\)"\s*\[.*\]\s*$', line):
                    cur["defraw"] = line
                else:
                    buf = line
            elif line.startswith("xref: "):
                cur["xrefs"].append(line[6:].split()[0].strip())
            elif line.startswith("["):
                commit()
    commit()
    return defs, xrefs


def curie(disease_id: str) -> str:
    prefix, rest = disease_id.split("_", 1)
    return f"{prefix}:{rest}"


def pages_of() -> dict:
    addresses = json.loads(ADDRESSES.read_text(encoding="utf-8"))
    found = dict(addresses["slugs"])
    for disease_id in SKIPPED:
        found.setdefault(disease_id, None)
    return found


def match(defs, xrefs, descriptions, hidden):
    authors = {}
    left = collections.Counter()
    for disease_id in sorted(pages_of()):
        raw = descriptions.get(disease_id) or ""
        if disease_id in hidden or not raw.strip():
            left["no_page_text"] += 1
            continue
        page_text = raw.strip()
        if disease_id.startswith("MONDO_"):
            found = defs.get(curie(disease_id))
            if found is None or found[0] is None:
                left["no_mondo_definition"] += 1
                continue
            text, author = found
            if author is None:
                left["definition_has_no_credit"] += 1
                continue
            if text == page_text:
                authors[disease_id] = author
            else:
                left["text_differs"] += 1
            continue
        kinds = set()
        for mondo_id in xrefs.get(curie(disease_id), ()):
            text, author = defs.get(mondo_id, (None, None))
            if text == page_text and author is not None:
                kinds.add(author)
        if len(kinds) == 1:
            authors[disease_id] = kinds.pop()
        elif len(kinds) > 1:
            left["authors_disagree"] += 1
        else:
            left["text_is_not_the_credited_definition"] += 1
    return authors, left


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--obo", type=pathlib.Path, required=True)
    parser.add_argument("--copy", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, default=OUT)
    args = parser.parse_args()
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    digest = sha256_of(args.copy)
    if digest != pin["sha256"]:
        raise SystemExit("the Open Targets copy does not match ot_pin.json")
    mondo_sha = sha256_of(args.obo)
    defs, xrefs = parse_obo(args.obo)
    con = sqlite3.connect(f"{args.copy.resolve().as_uri()}?mode=ro", uri=True)
    release = con.execute("select value from meta where key = 'release'").fetchone()[0]
    if release != pin["release"]:
        raise SystemExit(f"the copy's release is {release}, not {pin['release']}")
    descriptions = dict(con.execute("select id, description from disease"))
    hidden = {row["disease_id"] for row in json.loads(HIDDEN.read_text(encoding="utf-8"))}
    authors, left = match(defs, xrefs, descriptions, hidden)
    counts = collections.Counter(authors.values())
    payload = {
        "ot_release": pin["release"],
        "ot_sha256": pin["sha256"],
        "mondo": "2026-10-06",
        "mondo_sha256": mondo_sha,
        "rule": ("A row is here when the page text equals that disease's credited "
                 "MONDO definition, character for character."),
        "counts": {name: counts[name] for name in ("orphanet", "ncit", "other")},
        "left_out": dict(sorted(left.items())),
        "authors": dict(sorted(authors.items())),
    }
    text = json.dumps(payload, indent=1) + "\n"
    args.out.write_text(text, encoding="utf-8")
    print(json.dumps({"counts": payload["counts"], "left_out": payload["left_out"],
                      "rows": len(authors), "mondo_sha256": mondo_sha}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
