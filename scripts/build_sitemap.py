"""Ticket G6. Write the sitemap files from pages.sqlite (P4).

    python scripts/build_sitemap.py [--pages moonlight/pages.sqlite]
                                    [--out moonlight/sitemap]

One line per page whose level is "listed" (Q2 A), as
https://moonlightclues.com/disease/<slug>, in A to Z order of slug. At most
50,000 lines per file (sitemap-1.xml, sitemap-2.xml ...), and sitemap.xml, the
index that names every file. Never listed: unlisted pages, the skip list,
measurements, or any row with no slug.

Any problem (no file, no listed page, a slug that is not plain letters, digits
and hyphens) stops the build and writes nothing. The out folder's old
sitemap files are replaced, so a smaller rebuild leaves no stale file.
"""

import argparse
import json
import pathlib
import re
import shutil
import sqlite3
import sys
from typing import Dict, Iterable, List, Optional
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOST = "https://moonlightclues.com"
MAX_URLS = 50000
NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
DEFAULT_PAGES = ROOT / "moonlight" / "pages.sqlite"
DEFAULT_OUT = ROOT / "moonlight" / "sitemap"
ADDRESSES = ROOT / "moonlight" / "addresses.json"
SKIPPED = ("GSSO_000703", "GSSO_000705", "GSSO_000706")  # same list as build_pages.SKIPPED
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class SitemapError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


def listed_slugs(pages: pathlib.Path, addresses: Optional[dict] = None) -> List[str]:
    """Slugs of the listed pages, sorted. Skip-list and measurement ids are
    dropped even if a row says listed."""
    pages = pathlib.Path(pages)
    if not pages.is_file():
        raise SitemapError(f"no pages file at {pages}")
    if addresses is None:
        addresses = json.loads(ADDRESSES.read_text(encoding="utf-8"))
    blocked = set(SKIPPED) | set(addresses.get("measurements", []))
    lite = sqlite3.connect(f"file:{pages}?mode=ro", uri=True)
    try:
        rows = lite.execute("select id, slug from page where level = 'listed' and slug is not null").fetchall()
    except sqlite3.Error as error:
        raise SitemapError(f"cannot read {pages}: {error}")
    finally:
        lite.close()
    slugs = []
    for disease_id, slug in rows:
        if disease_id in blocked:
            continue
        if not _SLUG.fullmatch(slug):
            raise SitemapError(f"slug of {disease_id} is not plain: {slug!r}")
        slugs.append(slug)
    if not slugs:
        raise SitemapError("no listed page: nothing to put in a sitemap")
    return sorted(set(slugs))


def _xml(root: str, entries: Iterable[str], tag: str) -> str:
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<{root} xmlns="{NAMESPACE}">']
    lines += [f"<{tag}><loc>{escape(loc)}</loc></{tag}>" for loc in entries]
    lines.append(f"</{root}>")
    return "\n".join(lines) + "\n"


def make(slugs: List[str], max_urls: int = MAX_URLS) -> Dict[str, str]:
    """File name -> text, for the index and every part."""
    files: Dict[str, str] = {}
    parts = [slugs[i:i + max_urls] for i in range(0, len(slugs), max_urls)]
    for n, part in enumerate(parts, 1):
        files[f"sitemap-{n}.xml"] = _xml("urlset", [f"{HOST}/disease/{s}" for s in part], "url")
    files["sitemap.xml"] = _xml("sitemapindex", [f"{HOST}/sitemap-{n}.xml" for n in range(1, len(parts) + 1)],
                                "sitemap")
    return files


def build(pages: pathlib.Path, out: pathlib.Path, addresses: Optional[dict] = None,
          max_urls: int = MAX_URLS) -> List[str]:
    """Write the files into out. Returns the file names written."""
    files = make(listed_slugs(pages, addresses), max_urls)
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("sitemap*.xml"):
        old.unlink()
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")
    return sorted(files)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pages", type=pathlib.Path, default=DEFAULT_PAGES)
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        names = build(args.pages, args.out)
    except SitemapError as error:
        print("stopped:", error, file=sys.stderr)
        return 1
    print(f"wrote {len(names)} files to {args.out}: {', '.join(names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
