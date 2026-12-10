"""Ticket TRIALS1. A small trials file, a small pages file and a small Open Targets copy for the /trials tests.

All made here, in the real files' own shapes (scripts/build_trials.py, scripts/build_pages.py,
scripts/build_ot_copy.py); no network and no real file. The cases the ticket names are in it:
multiple sclerosis in South Korea (none), a trial with no phase, a list past 500 rows.
"""

import json
import sqlite3
import zlib

ZDICT = b'{"protocolSection":{"identificationModule":{"nctId":"briefTitle"}}}'
CHECKED = "2026-12-07"

MS, BREAST, PAH, PAIN, EMPTY, NOPAGE, CHRONIC = ("MONDO_0005301", "MONDO_0007254", "MONDO_0015924", "HP_0012531",
                                                  "MONDO_0000009", "EFO_0009999", "HP_0012532")
DISEASES = {MS: ("multiple-sclerosis", "multiple sclerosis"), BREAST: ("breast-cancer", "breast cancer"),
            PAH: ("pulmonary-arterial-hypertension", "pulmonary arterial hypertension"),
            PAIN: ("pain", "Pain"), EMPTY: ("rare-thing", "rare thing"), CHRONIC: ("chronic-pain", "Chronic pain")}
BREAST_RECRUITING = 1205  # past 500 rows: three pages


def nct(n):
    return "NCT%08d" % n


def study(number, title, status="RECRUITING", phases=("PHASE2",), start="2026-03"):
    section = {"identificationModule": {"nctId": nct(number), "briefTitle": title},
               "designModule": {"phases": list(phases)},
               "statusModule": {"overallStatus": status}}
    if start:
        section["statusModule"]["startDateStruct"] = {"date": start, "type": "ACTUAL"}
    return {"protocolSection": section}


def scene():
    """[(number, study, countries, diseases)], then the pretend medicine links."""
    rows = []
    n = 100
    def add(title, countries, diseases, **more):
        nonlocal n
        n += 1
        rows.append((n, study(n, title, **more), countries, diseases, more.get("start", "2026-03")))
    # Multiple sclerosis: 5 recruiting, none in South Korea; 1 by invitation; others that must stay out.
    add("MS trial one", ["United States", "France"], [MS])
    add("MS trial two", ["Germany"], [MS])
    add("MS trial three", ["United States"], [MS], phases=("PHASE1", "PHASE2"))
    add("MS trial four", ["Canada", "France", "Germany", "Spain", "Italy"], [MS], phases=("PHASE3",))
    add("MS trial five", ["France"], [MS])
    add("MS by invitation", ["Canada"], [MS], status="ENROLLING_BY_INVITATION")
    add("MS not yet", ["South Korea"], [MS], status="NOT_YET_RECRUITING")
    add("MS done", ["South Korea"], [MS], status="COMPLETED")
    # Pulmonary arterial hypertension: one with no phase and no start date.
    add("PAH no phase", ["United States"], [PAH], phases=("NA",), start=None)
    add("PAH phase 3", ["United States", "Spain"], [PAH], phases=("PHASE3",))
    add("PAH phase 2/3", ["Spain"], [PAH, PAIN], phases=("PHASE2", "PHASE3"))
    # Pain: one trial in South Korea; one linked also to a disease with no page.
    add("Pain Korea", ["South Korea"], [PAIN])
    add("Pain shared", ["United States", "South Korea"], [PAIN, NOPAGE])
    add("Chronic pain one", ["Germany"], [CHRONIC])
    add("Chronic pain two", ["Germany", "France"], [CHRONIC])
    # Only a disease with no page.
    add("Orphan trial", ["Peru"], [NOPAGE])
    # Breast cancer: many.
    for i in range(BREAST_RECRUITING):
        add("Breast trial %d" % i, ["United States"] if i % 5 else ["China", "United States"], [BREAST],
            start="%d-%02d" % (2020 + i % 7, 1 + i % 12))
    return rows


def write_trials(path, rows=None):
    rows = rows if rows is not None else scene()
    con = sqlite3.connect(path)
    con.executescript(
        "create table meta (run_date text not null, ot_release text not null, ot_source text not null, "
        "ctgov_api_version text, ctgov_data_timestamp text, compression text not null, counts text not null, "
        "zdict blob not null, countries_read_date text not null, countries_data_timestamp text, countries_counts text);"
        "create table studies (nct_id text primary key, start_date text, last_update text, study blob not null, "
        "countries text not null) without rowid;"
        "create table study_diseases (disease_id text not null, nct_id text not null, "
        "primary key (disease_id, nct_id)) without rowid;")
    con.execute("insert into meta values (?, '26.12', 'test', null, null, 'zlib', '{}', ?, ?, null, null)",
                (CHECKED, ZDICT, CHECKED))
    for number, body, countries, diseases, start in rows:
        packed = zlib.compressobj(zdict=ZDICT)
        blob = packed.compress(json.dumps(body).encode()) + packed.flush()
        con.execute("insert into studies values (?, ?, ?, ?, ?)", (nct(number), start, CHECKED, blob,
                                                                   json.dumps(sorted(countries))))
        for disease in diseases:
            con.execute("insert into study_diseases values (?, ?)", (disease, nct(number)))
    con.commit()
    con.close()


COUNTS = ("corrections", "approved_rows", "approved_main", "approved_red_main", "approved_narrower",
          "approved_wider", "approved_red", "approved_no_regulator", "trials_tab", "clues_main", "proteins_total")


def write_pages(path):
    con = sqlite3.connect(path)
    con.executescript("create table build(key text primary key, value text not null);"
                      "create table page(id text primary key, slug text unique, level text not null, name text not null, "
                      "release text not null, " + ", ".join(f"{c} integer not null" for c in COUNTS)
                      + ", facts text not null, proteins text not null);")
    con.execute("insert into build values ('release', '26.12')")
    for disease_id, (slug, name) in DISEASES.items():
        con.execute(f"insert into page values (?, ?, 'listed', ?, '26.12', {', '.join('0' for _ in COUNTS)}, ?, '[]')",
                    (disease_id, slug, name, json.dumps({"about_disease": {"also_called": []}})))
    con.commit()
    con.close()
