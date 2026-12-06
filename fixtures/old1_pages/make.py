"""Ticket OLD1. Makes pages.sqlite here: a small saved pages file for the tests of the old search box.

Since OLD1, /api/search reads Moonlight's own pages file (one_search.Names), not Open Targets. The old
tests that typed words into the old box had only saved Open Targets answers, so they now need a pages
file. This is a cut of the real 26.09 pages.sqlite, never made-up rows:

- From tests/fixtures/index_ix1/pages_26_09.json.xz (IX1's cut of pages.sqlite: every page's id, slug,
  level, name, and each listed page's "Also called" names).
- For each word in WORDS (every word those tests type), every page the real engine finds for it among
  all 20,562 pages, built with one_search.Names.build as api.py builds it (no Open Targets copy, the
  measurement ids of moonlight/addresses.json). So for those words this file answers exactly as the
  whole 26.09 file would, without the copy's hidden synonyms and parents.
- Each page's facts hold only its "Also called" names; every count is 0. The build table holds the
  release, so the footer names the same release as with no pages file (the index file's 26.09).

Run from the repository root:  python3 fixtures/old1_pages/make.py
"""

import json
import lzma
import pathlib
import sqlite3
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from moonlight import disease_page, one_search  # noqa: E402

SOURCE = ROOT / "tests" / "fixtures" / "index_ix1" / "pages_26_09.json.xz"
OUT = pathlib.Path(__file__).resolve().parent / "pages.sqlite"

WORDS = (
    "pulmonary arterial hypertension", "flu", "Diabaties", "high blood pressure", "diabetes",
    "asthma", "multiple sclerosis", "multipel sclerosys", "autism spectrum disorder", "schizophrenia",
    "breast cancer", "epilepsy", "lupus", "DCMP", "dilated cardiomyopathy",
    "high cholesterol", "tooth decay", "UTI", "Crohn's",  # MAIN 9: HP-7's rows, as /search opens them
)

COUNTS = ("corrections", "approved_rows", "approved_main", "approved_red_main", "approved_narrower",
          "approved_wider", "approved_red", "approved_no_regulator", "trials_tab", "clues_main",
          "proteins_total")
SCHEMA = ("create table build(key text primary key, value text not null);\n"
          "create table page(id text primary key, slug text unique, level text not null, name text not null, "
          "release text not null, " + ", ".join(f"{c} integer not null" for c in COUNTS)
          + ", facts text not null, proteins text not null);\n")


def write(path, release, pages):
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.execute("insert into build values ('release', ?)", (release,))
    for disease_id, slug, level, name, also in pages:
        con.execute(f"insert into page values (?, ?, ?, ?, ?, {', '.join('0' for _ in COUNTS)}, ?, '[]')",
                    (disease_id, slug, level, name, release,
                     json.dumps({"about_disease": {"also_called": also or []}}, ensure_ascii=False)))
    con.commit()
    con.close()


def main():
    data = json.loads(lzma.decompress(SOURCE.read_bytes()))
    measurements = json.loads((ROOT / "moonlight" / "addresses.json").read_text(encoding="utf-8"))["measurements"]
    with tempfile.TemporaryDirectory() as folder:
        whole = pathlib.Path(folder) / "whole.sqlite"
        write(whole, data["release"], data["pages"])
        names = one_search.Names.build(disease_page.Pages.open(whole), None, None, measurements)
    wanted = {hit.entry.id for word in WORDS for hit in names.search(word).rows}
    kept = [page for page in data["pages"] if page[0] in wanted]
    OUT.unlink(missing_ok=True)
    write(OUT, data["release"], kept)
    print(f"{len(kept)} pages of {len(data['pages'])} for {len(WORDS)} words -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
