"""Ticket HP-7. Image-build check: every row in moonlight/everyday_words.json must
point at a page that is in the files just built.

  disease rows   -> an id in pages.sqlite with a page address (slug not null)
  medicine rows  -> an id in medicines.sqlite with a page (page != '')
  protein rows   -> an id in proteins.sqlite

Any row whose page is missing is listed and the script exits 1, so the image
build fails and the live site stays as it is. Reads only those four files;
nothing is asked over the network. (The pytest version, in
tests/test_everyday_words_hp7.py, does the same for local runs.)

  python scripts/check_everyday_words.py --words moonlight/everyday_words.json \
      --pages moonlight/pages.sqlite --medicines moonlight/medicines.sqlite \
      --proteins moonlight/proteins.sqlite
"""
import argparse
import json
import sqlite3
import sys

QUERIES = {
    "disease": ("pages", "select id from page where slug is not null"),
    "medicine": ("medicines", "select id from medicine where page != ''"),
    "protein": ("proteins", "select id from protein"),
}


def ids_in(path, query):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return {row[0] for row in con.execute(query)}
    finally:
        con.close()


def missing(rows, files):
    """The rows whose page id is not in the file for their kind."""
    have = {}
    for kind, (name, query) in QUERIES.items():
        have[kind] = ids_in(files[name], query)
    return [r for r in rows if r.get("page_id") not in have.get(r.get("kind"), set())]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--words", required=True)
    ap.add_argument("--pages", required=True)
    ap.add_argument("--medicines", required=True)
    ap.add_argument("--proteins", required=True)
    args = ap.parse_args(argv)
    with open(args.words, encoding="utf-8") as f:
        rows = json.load(f)
    files = {"pages": args.pages, "medicines": args.medicines, "proteins": args.proteins}
    try:
        bad = missing(rows, files)
    except sqlite3.Error as error:
        print(f"check_everyday_words: cannot read a built file: {error}", file=sys.stderr)
        return 1
    if bad:
        print(f"check_everyday_words: {len(bad)} row(s) point at a page that is not in the build:", file=sys.stderr)
        for r in bad[:50]:
            print(f"  {r.get('typed')!r}: {r.get('kind')} {r.get('page_id')} ({r.get('source')})", file=sys.stderr)
        return 1
    print(f"check_everyday_words: all {len(rows)} rows point at a page in the build")
    return 0


if __name__ == "__main__":
    sys.exit(main())
