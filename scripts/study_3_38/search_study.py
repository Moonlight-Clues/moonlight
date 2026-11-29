"""Step 5: how far can view/search_disease (+ the disease table) support today's
disease search? Measured on the saved live answers; no search engine is built.

  python -I scripts/study_3_38/search_study.py <out.json>

Test texts: the 11 diseases' names from fixtures/staging_3_36/live/search/ and
all 12 saved searches in fixtures/search/. For each text, the live answer
(total, top 10 ids, each hit's group list "category") against three plain
matchers over the downloads:
  exact  : the text equals the name or an exact "also called" name (letters
           folded, spaces trimmed), as moonlight/fetch.py's _is_what_was_typed
  words  : every word of the text is a word of the name or of any also-called name
  terms  : every word of the text is a word of the index's own "terms" lists
Nothing is ranked like Open Targets does; "top10 from words, naive order" only
shows how far a plain order gets.
"""
import glob, json, pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import LOCAL, REPO, S36
import duckdb

out = pathlib.Path(sys.argv[1])
con = duckdb.connect()
rows = con.execute(f"select id,name,category,keywords,terms,multiplier from read_parquet('{LOCAL}/view/search_disease/*.parquet')").fetchall()
dis = {r[0]: r for r in con.execute(f"select id,name,synonyms from read_parquet('{LOCAL}/output/disease/*.parquet')").fetchall()}
plain = lambda s: " ".join((s or "").split()).casefold()
words = lambda s: set(re.findall(r"[a-z0-9]+", (s or "").casefold()))

idx = {}
for i, name, cat, kw, terms, mult in rows:
    exact = [name] + list((dis[i][2] or {}).get("hasExactSynonym") or []) if i in dis else [name]
    idx[i] = {"name": name, "category": list(cat or []), "mult": mult,
              "exact_plain": {plain(x) for x in exact},
              "kw_words": set().union(*[words(x) for x in (kw or [])]) if kw else set(),
              "name_words": set().union(*[words(x) for x in exact]),
              "terms_words": set().union(*[words(x) for x in (terms or [])]) if terms else set()}

cases = []
for f in sorted(glob.glob(str(S36 / "live/search/*.json"))):
    j = json.loads(open(f).read())
    cases.append((j["request"]["variables"]["text"], j["answer"]["data"]["search"]))
for f in sorted(glob.glob(str(REPO / "fixtures/search/*.request.json"))):
    req = json.loads(open(f).read())
    ans = json.loads(open(f.replace(".request.", ".response.")).read())
    cases.append((req["variables"]["text"] if "variables" in req else req["text"], ans["data"]["search"]))


def lev(a, b, cap=2):
    """Edit distance, stopping above cap."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


result = []
vocab = None
for text, live in cases:
    q = words(text)
    exact = [i for i, r in idx.items() if plain(text) in r["exact_plain"]]
    by_words = [i for i, r in idx.items() if q and q <= r["name_words"]]
    by_terms = [i for i, r in idx.items() if q and q <= (r["kw_words"] | r["terms_words"])]
    hits = [h for h in (live["hits"] or []) if h["entity"] == "disease"]
    live_ids = [h["id"] for h in hits]
    naive = sorted(by_words, key=lambda i: (i not in exact, -idx[i]["mult"], idx[i]["name"]))[:10]
    entry = {
        "text": text, "live_total": live["total"], "live_hits": len(hits),
        "local_exact": len(exact), "local_all_words_in_names": len(by_words), "local_all_words_in_index_terms": len(by_terms),
        "live_top_hit": hits[0]["name"] if hits else None,
        "live_first_hit_found_by_exact": bool(hits) and hits[0]["id"] in exact,
        "live_hits_all_in_index_terms_set": sum(i in set(by_terms) for i in live_ids),
        "live_hits_all_in_names_set": sum(i in set(by_words) for i in live_ids),
        "category_equal_for_live_hits": sum(idx[h["id"]]["category"] == (h.get("category") or []) for h in hits if h["id"] in idx),
        "category_same_set_for_live_hits": sum(sorted(idx[h["id"]]["category"]) == sorted(h.get("category") or []) for h in hits if h["id"] in idx),
        "live_hit_ids_in_local_index": sum(h["id"] in idx for h in hits),
        "also_called_equal_for_live_hits": sum(
            [t for g in (h.get("object") or {}).get("synonyms", []) if g["relation"] == "hasExactSynonym" for t in g["terms"]]
            == list((dis[h["id"]][2] or {}).get("hasExactSynonym") or []) for h in hits if h["id"] in dis),
        "naive_top10_overlap_with_live_top10": len(set(naive) & set(live_ids)),
        "naive_top1_equals_live_top1": bool(naive) and bool(hits) and naive[0] == hits[0]["id"],
    }
    if not by_words and not exact and hits:
        # one-edit/two-edit match of every word against the words of all names (a typo)
        if vocab is None:
            vocab = set().union(*[r["name_words"] for r in idx.values()])
        fixed = {w: [v for v in vocab if lev(w, v) <= 2 and v[:1] == w[:1]][:3] for w in q}
        entry["typo_candidates_per_word"] = fixed
    result.append(entry)
    print(text, "| live", live["total"], "| exact", len(exact), "| words", len(by_words), "| terms", len(by_terms))
out.write_text(json.dumps({"index_rows": len(rows), "index_rows_disease_table": len(dis),
                           "index_ids_missing_from_disease_table": sum(1 for i in idx if i not in dis),
                           "cases": result}, indent=1))
