"""Ticket G6. Write the sitemap files from pages.sqlite (P4).

    python scripts/build_sitemap.py [--pages moonlight/pages.sqlite]
                                    [--out moonlight/sitemap]

One line per page the site serves without noindex (disease_page.serves_noindex,
the same rule the page uses), as
https://moonlightclues.com/disease/<slug>, in A to Z order of slug. Ticket
IX1: first, the disease index, /diseases and /diseases/<letter> for each
letter that has a listed page (never /diseases/search). At most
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
import sqlite3
import sys
from typing import Dict, Iterable, List, Optional, Tuple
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
if str(ROOT) not in sys.path:  # run as a script, the moonlight package sits one folder up
    sys.path.insert(0, str(ROOT))


class SitemapError(RuntimeError):
    """Something the build must not guess about. Nothing is written."""


def listed_rows(pages: pathlib.Path, addresses: Optional[dict] = None) -> List[Tuple[str, str, str, List[str]]]:
    """(id, slug, name, "also called" names) of the pages a search engine may
    index, sorted by slug. A page disease_page.serves_noindex would mark is
    left out, so the sitemap and the page cannot disagree. Skip-list and
    measurement ids are dropped even if a row says listed.
    Ticket IX1: the disease index reads its rows here, so the index and the
    sitemap list the same pages."""
    from moonlight import disease_page
    pages = pathlib.Path(pages)
    if not pages.is_file():
        raise SitemapError(f"no pages file at {pages}")
    if addresses is None:
        addresses = json.loads(ADDRESSES.read_text(encoding="utf-8"))
    blocked = set(SKIPPED) | set(addresses.get("measurements", []))
    lite = sqlite3.connect(f"file:{pages}?mode=ro", uri=True)
    try:
        rows = lite.execute("select id, slug, name, facts, level from page "
                            "where slug is not null").fetchall()
    except sqlite3.Error as error:
        raise SitemapError(f"cannot read {pages}: {error}")
    finally:
        lite.close()
    found = {}
    for disease_id, slug, name, facts, level in rows:
        if disease_id in blocked:
            continue
        if disease_page.serves_noindex({"level": level}):
            continue
        if not _SLUG.fullmatch(slug):
            raise SitemapError(f"slug of {disease_id} is not plain: {slug!r}")
        found[slug] = (disease_id, slug, name, _also_called(facts))
    if not found:
        raise SitemapError("no listed page: nothing to put in a sitemap")
    return [found[slug] for slug in sorted(found)]


def _also_called(facts: str) -> List[str]:
    """The page's own "Also called" names (Open Targets' exact synonyms)."""
    try:
        about = (json.loads(facts or "{}") or {}).get("about_disease") or {}
    except ValueError:
        return []
    return [n for n in (about.get("also_called") or []) if isinstance(n, str) and n.strip()]


def listed_slugs(pages: pathlib.Path, addresses: Optional[dict] = None) -> List[str]:
    """Slugs of the listed pages, sorted. Skip-list and measurement ids are
    dropped even if a row says listed."""
    return [slug for _id, slug, _name, _also in listed_rows(pages, addresses)]


def index_paths(pages: pathlib.Path, addresses: Optional[dict] = None) -> List[str]:
    """Ticket IX1. /diseases and one /diseases/<letter> per letter that has a
    listed page, 0-9 first, from the same listed rows."""
    from moonlight import disease_index
    rows = [{"slug": slug, "name": disease_index.disease_page.display_name(_id, name)}
            for _id, slug, name, _also in listed_rows(pages, addresses)]
    try:
        index = disease_index.Index(rows)
    except disease_index.IndexBuildError as error:
        raise SitemapError(str(error))
    return ["/diseases"] + [disease_index.letter_path(key) for key in index.keys]


def _xml(root: str, entries: Iterable[str], tag: str) -> str:
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<{root} xmlns="{NAMESPACE}">']
    lines += [f"<{tag}><loc>{escape(loc)}</loc></{tag}>" for loc in entries]
    lines.append(f"</{root}>")
    return "\n".join(lines) + "\n"


def make(slugs: List[str], max_urls: int = MAX_URLS, index: Iterable[str] = ()) -> Dict[str, str]:
    """File name -> text, for the index and every part. Ticket IX1: the disease
    index's own addresses (index_paths), if given, come first."""
    files: Dict[str, str] = {}
    urls = [f"{HOST}{path}" for path in index] + [f"{HOST}/disease/{s}" for s in slugs]
    parts = [urls[i:i + max_urls] for i in range(0, len(urls), max_urls)]
    for n, part in enumerate(parts, 1):
        files[f"sitemap-{n}.xml"] = _xml("urlset", part, "url")
    files["sitemap.xml"] = _xml("sitemapindex", [f"{HOST}/sitemap-{n}.xml" for n in range(1, len(parts) + 1)],
                                "sitemap")
    return files


def build(pages: pathlib.Path, out: pathlib.Path, addresses: Optional[dict] = None,
          max_urls: int = MAX_URLS, with_index: bool = False) -> List[str]:
    """Write the files into out. Returns the file names written. Ticket IX1:
    with_index adds /diseases and its letter pages (the image's build does)."""
    index = index_paths(pages, addresses) if with_index else ()
    files = make(listed_slugs(pages, addresses), max_urls, index)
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
    parser.add_argument("--no-index", action="store_true",
                        help="leave out /diseases and its letter pages (ticket IX1 puts them in)")
    args = parser.parse_args(argv)
    try:
        names = build(args.pages, args.out, with_index=not args.no_index)
    except SitemapError as error:
        print("stopped:", error, file=sys.stderr)
        return 1
    print(f"wrote {len(names)} files to {args.out}: {', '.join(names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
