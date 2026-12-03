"""DW3 design study. Counts for the disease index page, from pages.sqlite (P4)
and Moonlight's Open Targets copy. Reads only; writes counts.json and
listed.json next to the --out folder. No network.

    python docs/index_design/count.py --pages pages.sqlite --copy moonlight_ot.sqlite --out FOLDER
"""
import argparse, collections, gzip, html, json, pathlib, re, sqlite3, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.build_sitemap import listed_slugs  # the sitemap's own list  # noqa: E402

NOT_BODY_AREAS = {"EFO_0000651": "phenotype", "EFO_0001444": "measurement",
                  "GO_0008150": "biological_process", "EFO_0002571": "medical procedure",
                  "MONDO_0005583": "non-human animal disease"}


def capital(text):
    return text[:1].upper() + text[1:]


def natural(text):
    """Numbers inside a name sort as numbers: type 2 comes before type 10."""
    return [(0, int(t)) if t.isdigit() else (1, t) for t in re.findall(r"\d+|\D+", text.casefold())]


def letter(name):
    first = name[:1].upper()
    return first if "A" <= first <= "Z" else "0-9"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pages", required=True); p.add_argument("--copy", required=True); p.add_argument("--out", required=True)
    a = p.parse_args()
    out = pathlib.Path(a.out)
    slugs = set(listed_slugs(pathlib.Path(a.pages)))
    lite = sqlite3.connect(f"file:{a.pages}?mode=ro", uri=True)
    build = dict(lite.execute("select key, value from build"))
    rows = [r for r in lite.execute("select id, slug, name, approved_main, trials_tab, approved_tab, level from page") if r[1] in slugs]
    levels = collections.Counter(r[0] for r in lite.execute("select level from page"))
    copy = sqlite3.connect(f"file:{a.copy}?mode=ro", uri=True)
    names = dict(copy.execute("select id, name from disease"))
    areas_of = {i: json.loads(t or "[]") for i, t in copy.execute("select id, therapeutic_areas from disease")}
    rows.sort(key=lambda r: (natural(r[2]), r[1]))
    listed = [{"id": r[0], "slug": r[1], "name": capital(r[2]), "approved": r[3], "trials": r[4],
               "areas": areas_of.get(r[0], [])} for r in rows]
    per_letter = collections.Counter(letter(d["name"]) for d in listed)
    area_n = collections.Counter(len(d["areas"]) for d in listed)
    body_n = collections.Counter(len([x for x in d["areas"] if x not in NOT_BODY_AREAS]) for d in listed)
    per_area = collections.Counter(x for d in listed for x in d["areas"])
    name_only = "".join(f'<li><a href="/disease/{d["slug"]}">{html.escape(d["name"])}</a></li>' for d in listed)
    with_counts = "".join(f'<li><a href="/disease/{d["slug"]}">{html.escape(d["name"])}</a><span>{d["approved"]} approved · {d["trials"]} in trials</span></li>' for d in listed)
    counts = {
        "build": {k: build.get(k) for k in ("release", "copy_built", "trials_checked", "rows", "listed", "unlisted")},
        "levels": dict(levels), "listed": len(listed),
        "with_approval": sum(d["approved"] >= 1 for d in listed),
        "trials_only": sum(d["approved"] == 0 for d in listed),
        "per_letter": dict(sorted(per_letter.items())),
        "areas_per_disease": dict(sorted(area_n.items())),
        "body_areas_per_disease": dict(sorted(body_n.items())),
        "per_area": {f"{k} {names.get(k)}": v for k, v in per_area.most_common()},
        "longest_names": sorted((d["name"] for d in listed), key=len)[-5:],
        "name_len_over_40": sum(len(d["name"]) > 40 for d in listed),
        "html_bytes": {"name_only": len(name_only.encode()), "name_only_gzip": len(gzip.compress(name_only.encode())),
                       "with_counts": len(with_counts.encode()), "with_counts_gzip": len(gzip.compress(with_counts.encode()))},
    }
    (out / "counts.json").write_text(json.dumps(counts, indent=1, ensure_ascii=False))
    (out / "listed.json").write_text(json.dumps(listed, ensure_ascii=False))
    print(json.dumps(counts, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
