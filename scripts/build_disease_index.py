"""Ticket IX1. Write the disease index's rows from pages.sqlite.

    python scripts/build_disease_index.py [--pages moonlight/pages.sqlite]
                                          [--ot moonlight/moonlight_ot.sqlite]
                                          [--sitemap moonlight/sitemap]
                                          [--out moonlight/disease_index/diseases.json]

The rows are the listed pages, read with the sitemap's own function
(build_sitemap.listed_rows), so the index and the sitemap list the same pages.
Each row keeps the slug, the name as the page shows it, and the page's own
"Also called" names (Open Targets' exact synonyms), which the search reads.
Ticket SR1: each row also keeps every other exact synonym the Open Targets
copy holds for it (--ot, the copy's release must be the pages' release). The
search finds a page by them, and shows only the page's own name.

With --sitemap, the sitemap files already written are read back and the
build stops unless their /disease/ addresses are exactly the index's: none
missing, none extra.

Any problem stops the build and writes nothing; the Dockerfile runs this, so
a failed build leaves the live site as it is. Nothing is asked over the network.
"""

import argparse
import json
import pathlib
import sys
import xml.etree.ElementTree as ET
from typing import List, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import build_sitemap  # noqa: E402  (the sitemap's own list)
from moonlight import disease_index, ot_copy  # noqa: E402

DEFAULT_PAGES = ROOT / "moonlight" / "pages.sqlite"
DEFAULT_OUT = disease_index.DEFAULT_FILE
DISEASE_PREFIX = build_sitemap.HOST + "/disease/"


class Stop(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


def release_of(pages: pathlib.Path) -> str:
    import sqlite3
    lite = sqlite3.connect(f"file:{pages}?mode=ro", uri=True)
    try:
        found = lite.execute("select value from build where key = 'release'").fetchone()
    except sqlite3.Error:
        found = None
    finally:
        lite.close()
    return found[0] if found else ""


def sitemap_disease_slugs(folder: pathlib.Path) -> List[str]:
    """Every /disease/<slug> in the sitemap files the index file names."""
    ns = {"s": build_sitemap.NAMESPACE}
    try:
        parts = [e.text for e in ET.parse(folder / "sitemap.xml").getroot().findall("s:sitemap/s:loc", ns)]
        slugs = []
        for part in parts:
            name = part.rsplit("/", 1)[-1]
            for loc in ET.parse(folder / name).getroot().findall("s:url/s:loc", ns):
                if loc.text.startswith(DISEASE_PREFIX):
                    slugs.append(loc.text[len(DISEASE_PREFIX):])
    except (OSError, ET.ParseError) as error:
        raise Stop(f"cannot read the sitemap in {folder}: {error}")
    return slugs


def compare(index_slugs: List[str], sitemap_slugs: List[str]) -> dict:
    index, sitemap = set(index_slugs), set(sitemap_slugs)
    return {"index": len(index_slugs), "sitemap": len(sitemap_slugs),
            "missing": sorted(sitemap - index), "extra": sorted(index - sitemap),
            "repeated": len(index_slugs) - len(index) + len(sitemap_slugs) - len(sitemap)}


def exact_synonyms(ot: pathlib.Path, ids: List[str], release: str) -> dict:
    """Ticket SR1. id -> every exact synonym the copy holds for it."""
    import sqlite3
    try:
        lite = ot_copy.open_read_only(ot)
        try:
            found = lite.execute("select value from meta where key = 'release'").fetchone()
            if not found or found[0] != release:
                raise Stop(f"the Open Targets copy {ot} is release {found[0] if found else None!r}, "
                           f"the pages are {release!r}")
            exact = {}
            for disease_id in ids:
                row = lite.execute("select exact from disease where id = ?", (disease_id,)).fetchone()
                if row and row[0]:
                    exact[disease_id] = json.loads(row[0])
            return exact
        finally:
            lite.close()
    except (sqlite3.Error, ValueError) as error:
        raise Stop(f"cannot read the Open Targets copy {ot}: {error}")


def build(pages: pathlib.Path, out: pathlib.Path, sitemap: Optional[pathlib.Path] = None,
          addresses: Optional[dict] = None, ot: Optional[pathlib.Path] = None) -> dict:
    try:
        rows = build_sitemap.listed_rows(pages, addresses)
        exact = exact_synonyms(ot, [row[0] for row in rows], release_of(pages)) if ot is not None else None
        listed = disease_index.rows_for_file(rows, exact)
    except (build_sitemap.SitemapError, disease_index.IndexBuildError) as error:
        raise Stop(str(error))
    slugs = [r["slug"] for r in listed]
    result = {"rows": len(listed)}
    if sitemap is not None:
        check = compare(slugs, sitemap_disease_slugs(sitemap))
        result["sitemap"] = check
        if check["missing"] or check["extra"] or check["repeated"]:
            raise Stop(f"the index and the sitemap differ: {json.dumps(check)[:2000]}")
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".part")
    part.write_text(json.dumps({"release": release_of(pages), "rows": listed}, ensure_ascii=False,
                               separators=(",", ":")), encoding="utf-8")
    part.replace(out)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pages", type=pathlib.Path, default=DEFAULT_PAGES)
    parser.add_argument("--sitemap", type=pathlib.Path, default=None)
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument("--ot", type=pathlib.Path, default=ot_copy.file_path())
    args = parser.parse_args(argv)
    try:
        if not args.ot.is_file():
            raise Stop(f"no Open Targets copy at {args.ot}")
        result = build(args.pages, args.out, args.sitemap, ot=args.ot)
    except Stop as error:
        print("stopped:", error, file=sys.stderr)
        return 1
    line = f"wrote {result['rows']} rows to {args.out}"
    if "sitemap" in result:
        s = result["sitemap"]
        line += (f"; sitemap /disease/ addresses {s['sitemap']}, index {s['index']}, "
                 f"missing {len(s['missing'])}, extra {len(s['extra'])}")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
