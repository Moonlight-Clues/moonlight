"""Ticket PP-1. The protein data build (scripts/build_proteins.py).

No network. The small site MED3's tests build (tests/med3/helper.py): the 18 proof diseases from
the cut of the 26.09 copy, pages.sqlite by P4's own build with its New clue file, then
medicines.sqlite by MP2/MED3's build with the real facts and pinned addresses. Then
proteins.sqlite from those two.

The hard rule: a protein page never disagrees with a disease or medicine page. Checked both
ways, here against the rows the disease and medicine pages are drawn from (read with the pages'
own readers, moonlight/disease_page.py and moonlight/medicine_page.py), never against the
protein build's own lists.

Kashish's answers (PP-1, 5 Dec): rank for order only; one New clue row per disease with its
medicines inside; full-page medicines only; listed = a medicine with a main Approved card;
no symbol, no page; shared symbols get the symbol plus the id; the medicine pages' wide groups.
"""

import json
import pathlib
import sqlite3
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "med3"))
import helper  # noqa: E402  (tests/med3/helper.py)

from moonlight import disease_page, medicine_page, ot_copy, protein  # noqa: E402
FACTS_26_09 = pathlib.Path(__file__).resolve().parent / "fixtures" / "medicine_facts_26_09.json"  # OT2: the facts of the 26.09 proof cut

pytestmark = helper.MARKS

ROOT = helper.ROOT
MP2 = helper.load_script("build_medicines")
PP1 = helper.load_script("build_proteins")
PAH = "MONDO_0015924"
BMPR2 = "ENSG00000204217"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = tmp_path_factory.mktemp("pp1")
    links = folder / "clue_links.jsonl"
    cut, pages = helper.build_pages(folder, clue_links=links)
    medicines = folder / "medicines.sqlite"
    MP2.build(pages, cut, medicines, log=lambda line: None, clue_links=links,
              facts=FACTS_26_09, addresses=MP2.DEFAULT_ADDRESSES)
    out = folder / "proteins.sqlite"
    record = PP1.build(pages, medicines, cut, out, log=lambda line: None)
    return {"cut": cut, "pages": pages, "medicines": medicines, "out": out, "record": record, "folder": folder}


def _proteins(path):
    lite = sqlite3.connect(path)
    lite.row_factory = sqlite3.Row
    rows = {r["id"]: dict(r) for r in lite.execute("select * from protein")}
    for r in rows.values():
        r["diseases"], r["medicines"], r["clues"] = {}, {}, {}
    for r in lite.execute("select * from protein_disease"):
        rows[r["protein_id"]]["diseases"][r["disease_id"]] = (r["rank"], r["wide"])
    for r in lite.execute("select * from protein_medicine"):
        rows[r["protein_id"]]["medicines"][r["medicine_id"]] = r["direction"]
    for r in lite.execute("select * from protein_clue"):
        rows[r["protein_id"]]["clues"][r["disease_id"]] = json.loads(r["medicines"])
    record = dict(lite.execute("select key, value from build").fetchall())
    lite.close()
    return rows, record


def _disease_pages(path):
    """Every disease page with an address, as disease_page.Pages reads it for the server."""
    pages = disease_page.Pages.open(path)
    lite = sqlite3.connect(path)
    slugs = [s for (s,) in lite.execute("select slug from page where slug is not null")]
    lite.close()
    return {row["id"]: row for row in (pages.by_slug(s) for s in slugs)}


def _medicine_pages(path):
    """Every full medicine page, as medicine_page.Medicines reads it for the server."""
    medicines = medicine_page.Medicines.open(path)
    lite = sqlite3.connect(path)
    ids = [i for (i,) in lite.execute("select id from medicine where page = 'full'")]
    lite.close()
    return {i: medicines.by_id(i) for i in ids}


# --------------------------------------------------------- the hard rule, both ways

def test_every_disease_on_a_proteins_row_shows_it_in_its_top_proteins_at_that_place(built):
    rows, _ = _proteins(built["out"])
    pages = _disease_pages(built["pages"])
    checked = 0
    for row in rows.values():
        for disease_id, (rank, _wide) in row["diseases"].items():
            listed = [p["id"] for p in pages[disease_id]["proteins"]]
            assert listed.index(row["id"]) + 1 == rank, (row["symbol"], disease_id)
            checked += 1
    assert checked > 300


def test_every_protein_in_a_disease_pages_top_proteins_has_that_disease_on_its_row(built):
    rows, _ = _proteins(built["out"])
    pages = _disease_pages(built["pages"])
    checked = 0
    for disease_id, page in pages.items():
        for p in page["proteins"]:
            if p["id"] in rows:
                assert disease_id in rows[p["id"]]["diseases"], (disease_id, p["symbol"])
                checked += 1
    assert checked == sum(len(r["diseases"]) for r in rows.values())


def test_every_medicine_on_a_proteins_row_has_a_full_page_that_names_it_the_same_way(built):
    rows, _ = _proteins(built["out"])
    medicines = _medicine_pages(built["medicines"])
    checked = 0
    for row in rows.values():
        for medicine_id, direction in row["medicines"].items():
            assert medicine_id in medicines, (row["symbol"], medicine_id)  # full pages only (answer 3)
            on_page = [p for p in medicines[medicine_id]["proteins"] if p["id"] == row["id"]]
            assert len(on_page) == 1 and on_page[0]["direction"] == direction, (row["symbol"], medicine_id)
            checked += 1
    assert checked > 20


def test_every_full_medicine_page_protein_with_a_page_has_that_medicine_on_its_row(built):
    rows, _ = _proteins(built["out"])
    for medicine_id, page in _medicine_pages(built["medicines"]).items():
        for p in page["proteins"]:
            if p["id"] in rows:
                assert medicine_id in rows[p["id"]]["medicines"], (medicine_id, p["symbol"])


def test_medicines_without_a_full_page_are_on_no_proteins_row(built):
    rows, _ = _proteins(built["out"])
    lite = sqlite3.connect(built["medicines"])
    others = {i for (i,) in lite.execute("select id from medicine where page != 'full'")}
    lite.close()
    assert others
    assert not others & {m for r in rows.values() for m in r["medicines"]}


def test_new_clue_rows_are_the_medicine_pages_own_clue_rows_one_per_disease(built):
    rows, _ = _proteins(built["out"])
    medicines = _medicine_pages(built["medicines"])
    pages = _disease_pages(built["pages"])
    want = {}
    for medicine_id, page in medicines.items():
        for clue in page["clues"]:
            top = {p["symbol"]: p["id"] for p in pages[clue["disease_id"]]["proteins"]}
            for p in clue["proteins"]:
                want.setdefault(top[p["symbol"]], {}).setdefault(clue["disease_id"], set()).add(medicine_id)
    got = {pid: {d: set(m) for d, m in r["clues"].items()} for pid, r in rows.items() if r["clues"]}
    assert want and got == want
    for r in rows.values():
        for medicines_inside in r["clues"].values():
            assert medicines_inside == sorted(set(medicines_inside))  # one row per disease


# ------------------------------------------------------------- what a row holds

def test_bmpr2_on_pah_is_first_and_pah_is_not_a_wide_group(built):
    rows, _ = _proteins(built["out"])
    pages = _disease_pages(built["pages"])
    assert pages[PAH]["proteins"][0]["id"] == BMPR2  # PAGE_DESIGN 5: BMPR2 first on PAH
    assert rows[BMPR2]["symbol"] == "BMPR2"
    assert rows[BMPR2]["slug"] == "bmpr2"
    assert rows[BMPR2]["diseases"][PAH] == (1, 0)


def test_name_and_sentence_come_from_the_copy_through_protein_py(built):
    rows, _ = _proteins(built["out"])
    copy = ot_copy.Copy(built["cut"])
    hand = PP1.load_symbols(PP1.DEFAULT_SYMBOLS)
    for row in rows.values():
        found = copy.one("select symbol, name, function_texts from target where id = ?", (row["id"],))
        if found is None:  # PP-1b: the copy has no row for it; its symbol and name are the hand list's
            assert row["id"] in hand and row["sentence"] is None, row["symbol"]
            assert (row["symbol"], row["name"]) == (hand[row["id"]]["symbol"], hand[row["id"]]["name"])
            continue
        symbol, name, texts = found
        assert row["symbol"] == symbol
        assert row["name"] == name.strip()
        assert row["sentence"] == protein.sentence(json.loads(texts) if texts else [])


def test_wide_groups_are_the_medicine_pages_wide_groups(built):
    rows, _ = _proteins(built["out"])
    wide = MP2.wide_group_ids(ot_copy.Copy(built["cut"]))
    flags = [(d in wide, bool(w)) for r in rows.values() for d, (_rank, w) in r["diseases"].items()]
    assert all(a == b for a, b in flags)


def test_no_number_but_rank_is_stored(built):
    """Answer 1: rank for order only; no points, no disease counts."""
    lite = sqlite3.connect(built["out"])
    columns = {table: [c[1] for c in lite.execute(f"pragma table_info({table})")]
               for table in ("protein", "protein_disease", "protein_medicine", "protein_clue")}
    lite.close()
    assert columns == {
        "protein": ["id", "slug", "symbol", "name", "sentence", "level"],
        "protein_disease": ["protein_id", "disease_id", "rank", "wide"],
        "protein_medicine": ["protein_id", "medicine_id", "direction"],
        "protein_clue": ["protein_id", "disease_id", "medicines"],
    }


# ------------------------------------------------------------------- levels

def test_listed_means_a_medicine_on_it_has_a_main_approved_card(built):
    rows, _ = _proteins(built["out"])
    lite = sqlite3.connect(built["medicines"])
    listed_medicines = {i for (i,) in lite.execute("select id from medicine where page = 'full' and page_listed = 1")}
    lite.close()
    for row in rows.values():
        expect = "listed" if set(row["medicines"]) & listed_medicines else "unlisted"
        assert row["level"] == expect, row["symbol"]
        assert row["diseases"] or row["medicines"] or row["clues"]  # EMP1: nothing to show, no row
    levels = {r["level"] for r in rows.values()}
    assert levels == {"listed", "unlisted"}


def test_a_protein_with_nothing_to_show_or_no_symbol_gets_no_row():
    found = PP1.Gathered()
    found.diseases["ENSG1"]["MONDO_1"] = 1
    found.medicines["ENSG2"]["CHEMBL2"] = "down"
    found.listed_by["ENSG2"].add("CHEMBL2")
    targets = {"ENSG1": {"symbol": "ONE", "name": "one", "sentence": None},
               "ENSG3": {"symbol": "THREE", "name": "three", "sentence": None}}  # ENSG2: not in the copy
    rows, counts = PP1.rows_for(found, targets, set(), None)
    assert list(rows) == ["ENSG1"] and rows["ENSG1"]["level"] == "unlisted"
    assert counts["no_page_no_symbol"] == 1 and counts["no_page_no_symbol_listed"] == 1
    assert counts["no_page_on_no_page_in_copy"] == 1  # ENSG3


def test_a_protein_with_no_pinned_address_gets_no_row():
    found = PP1.Gathered()
    found.diseases["ENSG1"]["MONDO_1"] = 1
    found.diseases["ENSG2"]["MONDO_1"] = 2
    targets = {i: {"symbol": s, "name": s, "sentence": None} for i, s in (("ENSG1", "A"), ("ENSG2", "B"))}
    rows, counts = PP1.rows_for(found, targets, set(), {"ENSG1": "a"})
    assert list(rows) == ["ENSG1"] and counts["no_page_no_address"] == 1


# ---------------------------------------------------------------- addresses

def test_addresses_are_the_symbol_in_small_letters_and_shared_symbols_get_the_id():
    every = {"ENSG00000002586": "CD99", "ENSG00000292348": "CD99", "ENSG00000146648": "EGFR",
             "ENSG00000000001": "IL3RA", "ENSG00000000002": "Il3ra"}
    made = PP1.pin_addresses({i: every[i] for i in ("ENSG00000002586", "ENSG00000292348", "ENSG00000146648",
                                                     "ENSG00000000001")}, every)
    assert made["slugs"] == {"ENSG00000002586": "cd99-ensg00000002586", "ENSG00000292348": "cd99-ensg00000292348",
                             "ENSG00000146648": "egfr", "ENSG00000000001": "il3ra-ensg00000000001"}


def test_a_pinned_address_never_moves_and_a_newcomer_takes_the_tail():
    old = {"slugs": {"ENSG1": "abc"}}
    every = {"ENSG1": "ABC2", "ENSG2": "ABC"}  # the symbol changed; ABC is now someone else's
    made = PP1.pin_addresses({"ENSG1": "ABC2", "ENSG2": "ABC"}, every, old)
    assert made["slugs"] == {"ENSG1": "abc", "ENSG2": "abc-ensg2"}
    assert PP1.pin_addresses({"ENSG1": "ABC2", "ENSG2": "ABC"}, every, made) == made


def test_the_pinned_file_gives_every_protein_with_a_page_its_address():
    pinned = json.loads(PP1.DEFAULT_ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    assert pinned
    assert len(set(pinned.values())) == len(pinned)
    assert all(PP1.SLUG.fullmatch(s) for s in pinned.values())
    assert pinned[BMPR2] == "bmpr2" and pinned["ENSG00000146648"] == "egfr"
    assert pinned["ENSG00000002586"] == "cd99-ensg00000002586"


def test_the_build_with_the_pinned_file_keeps_its_addresses(built):
    out = built["folder"] / "proteins_pinned.sqlite"
    PP1.build(built["pages"], built["medicines"], built["cut"], out, log=lambda line: None,
              addresses=PP1.DEFAULT_ADDRESSES)
    rows, record = _proteins(out)
    pinned = json.loads(PP1.DEFAULT_ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    assert rows and all(r["slug"] == pinned[i] for i, r in rows.items())
    assert record["no_page_no_address"] == "0"


# ---------------------------------------------------------------- the record

def test_the_build_refuses_a_medicines_file_from_other_pages(built, tmp_path):
    other = tmp_path / "pages.sqlite"
    other.write_bytes(built["pages"].read_bytes() + b"\0")
    with pytest.raises(PP1.BuildError):
        PP1.build(other, built["medicines"], built["cut"], tmp_path / "p.sqlite", log=lambda line: None)
    assert not (tmp_path / "p.sqlite").exists()


def test_the_record_names_its_inputs_and_counts(built):
    rows, record = _proteins(built["out"])
    assert record["schema"] == "pp1-1"
    assert record["pages_sha256"] == MP2.P4.sha256_of(built["pages"])
    assert record["medicines_sha256"] == MP2.P4.sha256_of(built["medicines"])
    assert int(record["proteins"]) == len(rows)
    assert int(record["listed"]) + int(record["unlisted"]) == len(rows)
    assert int(record["clue_rows"]) == sum(len(r["clues"]) for r in rows.values())


def test_the_check_passes_both_ways_and_drawn(built):
    lines = []
    problems = PP1.check(built["pages"], built["medicines"], built["out"], built["cut"], render=3, log=lines.append)
    assert problems == []
    assert any("both ways" in line for line in lines)


def test_the_check_finds_a_missing_disease_a_missing_medicine_and_a_wrong_clue(built, tmp_path):
    broken = tmp_path / "proteins.sqlite"
    broken.write_bytes(built["out"].read_bytes())
    lite = sqlite3.connect(broken)
    lite.execute("delete from protein_disease where protein_id = ? and disease_id = ?", (BMPR2, PAH))
    medicine = lite.execute("select protein_id, medicine_id from protein_medicine limit 1").fetchone()
    lite.execute("delete from protein_medicine where protein_id = ? and medicine_id = ?", medicine)
    clue = lite.execute("select protein_id, disease_id from protein_clue limit 1").fetchone()
    lite.execute("update protein_clue set medicines = '[\"CHEMBL0\"]' where protein_id = ? and disease_id = ?", clue)
    lite.commit()
    lite.close()
    problems = PP1.check(built["pages"], built["medicines"], broken, built["cut"], log=lambda line: None)
    assert any(p.startswith(BMPR2) and "diseases" in p for p in problems)
    assert any(p.startswith(medicine[0]) and "medicines" in p for p in problems)
    assert any(p.startswith(clue[0]) and "New clue" in p for p in problems)


# ------------------------------------------------------------------ the image

def test_the_dockerfile_builds_and_checks_proteins_after_medicines():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    medicines = text.index("scripts/build_medicines.py build")
    build = text.index("scripts/build_proteins.py build")
    assert medicines < build < text.index("scripts/build_proteins.py check")
    assert "COPY scripts/build_proteins.py scripts/build_proteins.py" in text
    ignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    assert "!scripts/build_proteins.py" in ignore
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "moonlight/proteins.sqlite" in gitignore


def test_claude_md_names_the_protein_build():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    for name in ("build_proteins.py", "proteins.sqlite", "protein_addresses.json"):
        assert name in text, name


# ------------------------------------------- PP-1b: symbols for proteins the copy leaves unnamed
#
# moonlight/protein_symbols.json: Ensembl id, symbol, name, source (HGNC id). The build uses an
# entry only when the copy has no symbol for that id; the copy always wins when it has one.

SYMBOLS = ROOT / "moonlight" / "protein_symbols.json"
GPRC5D = "ENSG00000111291"
TALQUETAMAB = "CHEMBL4594503"
RXFP1 = "ENSG00000171509"


def _symbol_list():
    return json.loads(SYMBOLS.read_text(encoding="utf-8"))


class _StubCopy:
    """What targets_of reads from the Open Targets copy: its target rows."""

    def __init__(self, rows):
        self._rows = rows

    def rows(self, sql, *args):
        assert "from target" in sql
        return list(self._rows)


def test_the_symbol_list_is_21_proteins_each_with_all_four_fields_and_an_hgnc_source():
    entries = _symbol_list()
    assert len(entries) == 21
    for entry in entries:
        assert set(entry) == {"ensembl_id", "symbol", "name", "source"}, entry
        assert PP1.ENSEMBL.fullmatch(entry["ensembl_id"]), entry
        assert PP1.HGNC.fullmatch(entry["source"]), entry  # every entry has a source
        assert entry["symbol"] == entry["symbol"].strip() and entry["name"] == entry["name"].strip()
        assert PP1.SLUG.fullmatch(entry["symbol"].lower()), entry
    assert len({e["ensembl_id"] for e in entries}) == 21
    assert len({e["symbol"] for e in entries}) == 21
    by_id = {e["ensembl_id"]: e for e in entries}
    assert by_id[GPRC5D]["symbol"] == "GPRC5D" and by_id[GPRC5D]["source"] == "HGNC:13310"
    assert by_id[RXFP1]["symbol"] == "RXFP1"  # the one unlisted protein of NB-15's 21


def test_the_symbol_list_is_known_to_the_append_only_guard_by_its_ensembl_id():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from hand_ids import IDENTITY, hand_list_entries
    assert IDENTITY["protein_symbols"] == ("ensembl_id",)
    assert hand_list_entries("protein_symbols") == _symbol_list()


@pytest.mark.parametrize("bad", [
    [{"ensembl_id": "ENSG1", "symbol": "A", "name": "a", "source": "HGNC:1"}],              # not an Ensembl id
    [{"ensembl_id": "ENSG00000000001", "symbol": "A", "name": "a"}],                         # no source
    [{"ensembl_id": "ENSG00000000001", "symbol": "A", "name": "a", "source": "somewhere"}],  # source is no HGNC id
    [{"ensembl_id": "ENSG00000000001", "symbol": "", "name": "a", "source": "HGNC:1"}],      # no symbol
    [{"ensembl_id": "ENSG00000000001", "symbol": "A", "name": "a", "source": "HGNC:1"},
     {"ensembl_id": "ENSG00000000001", "symbol": "B", "name": "b", "source": "HGNC:2"}],     # one id twice
    [{"ensembl_id": "ENSG00000000001", "symbol": "A", "name": "a", "source": "HGNC:1"},
     {"ensembl_id": "ENSG00000000002", "symbol": "a", "name": "b", "source": "HGNC:2"}],     # one symbol twice
])
def test_the_build_refuses_a_symbol_list_that_breaks_the_hand_list_rules(bad, tmp_path):
    path = tmp_path / "protein_symbols.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(PP1.BuildError):
        PP1.load_symbols(path)


def test_the_copy_always_wins_and_the_list_fills_only_a_missing_symbol():
    hand = PP1.load_symbols(SYMBOLS)
    copy = _StubCopy([("ENSG00000204217", "BMPR2", "bone morphogenetic protein receptor type 2 ", "[]"),
                      ("ENSG00000000001", None, "", "[]"),               # a row with no symbol
                      ])
    wrong = dict(hand, ENSG00000204217={"symbol": "WRONG", "name": "wrong", "source": "HGNC:1"},
                 ENSG00000000001={"symbol": "NEWSYM", "name": "new name", "source": "HGNC:2"})
    targets = PP1.targets_of(copy, wrong)
    assert targets["ENSG00000204217"]["symbol"] == "BMPR2"           # the copy has one: it wins
    assert targets["ENSG00000204217"]["name"] == "bone morphogenetic protein receptor type 2"
    assert not targets["ENSG00000204217"].get("from_hand_list")
    assert targets["ENSG00000000001"]["symbol"] == "NEWSYM"          # a row, no symbol: the list
    assert targets["ENSG00000000001"]["name"] == "new name" and targets["ENSG00000000001"]["from_hand_list"]
    assert targets[GPRC5D] == {"symbol": "GPRC5D", "name": "G protein-coupled receptor class C group 5 member D",
                               "sentence": None, "from_hand_list": True}  # no row at all: the list
    assert PP1.targets_of(copy, {}) .get(GPRC5D) is None             # no list, no entry (as before)


def test_gprc5d_gets_a_page_and_talquetamabs_medicine_page_can_link_to_it():
    """Talquetamab's full medicine page lists GPRC5D by Ensembl id with no symbol (the copy has none
    for it). With the list, that id has a protein row and a pinned address, so the page can link."""
    found = PP1.Gathered()
    found.medicines[GPRC5D][TALQUETAMAB] = "down"
    found.listed_by[GPRC5D].add(TALQUETAMAB)  # talquetamab has a card on a disease's Approved list
    copy = _StubCopy([])  # the copy's target table does not hold GPRC5D
    pinned = json.loads(PP1.DEFAULT_ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    # before: no symbol, no page
    rows, counts = PP1.rows_for(found, PP1.targets_of(copy, {}), set(), pinned)
    assert rows == {} and counts["no_page_no_symbol"] == 1
    # after: a listed page at /protein/gprc5d, reached from the medicine
    rows, counts = PP1.rows_for(found, PP1.targets_of(copy, PP1.load_symbols(SYMBOLS)), set(), pinned)
    row = rows[GPRC5D]
    assert (row["symbol"], row["slug"], row["level"]) == ("GPRC5D", "gprc5d", "listed")
    assert row["medicines"] == [(TALQUETAMAB, "down")]
    assert counts["no_page_no_symbol"] == 0 and counts["no_page_no_address"] == 0


def test_every_symbol_in_the_list_has_its_address_pinned_as_the_bare_symbol():
    pinned = json.loads(PP1.DEFAULT_ADDRESSES.read_text(encoding="utf-8"))["slugs"]
    for entry in _symbol_list():
        assert pinned[entry["ensembl_id"]] == entry["symbol"].lower(), entry
    assert pinned[GPRC5D] == "gprc5d" and pinned[RXFP1] == "rxfp1"
    assert len(set(pinned.values())) == len(pinned)


def test_the_addresses_command_pins_the_symbols_of_the_list_and_keeps_every_older_address():
    old = {"slugs": {"ENSG00000204217": "bmpr2"}}
    targets = PP1.targets_of(_StubCopy([("ENSG00000204217", "BMPR2", "b", "[]")]), PP1.load_symbols(SYMBOLS))
    wanted = {i: t["symbol"] for i, t in targets.items()}
    made = PP1.pin_addresses(wanted, {i: t["symbol"] for i, t in targets.items()}, old)
    assert made["slugs"]["ENSG00000204217"] == "bmpr2" and made["slugs"][GPRC5D] == "gprc5d"
    assert len(made["slugs"]) == 22


def test_the_build_record_counts_the_symbols_it_took_from_the_list_and_the_copy_still_wins(built, tmp_path):
    rows, record = _proteins(built["out"])
    hand = PP1.load_symbols(SYMBOLS)
    from_list = {i for i in rows if i in hand}  # the cut's target table lacks these (see the first test)
    assert record["symbols_in_hand_list"] == "21" and record["symbols_from_hand_list"] == str(len(from_list))
    assert len(from_list) > 5 and all(rows[i]["symbol"] == hand[i]["symbol"] for i in from_list)
    # without the list those proteins have no page, and no other row changes
    out = tmp_path / "none.sqlite"
    PP1.build(built["pages"], built["medicines"], built["cut"], out, log=lambda line: None, symbols=None)
    plain, record = _proteins(out)
    assert set(plain) == set(rows) - from_list and record["symbols_from_hand_list"] == "0"
    assert all(plain[i] == rows[i] for i in plain)
    # a list entry for a protein the copy names is ignored: the copy wins
    wrong = tmp_path / "protein_symbols.json"
    wrong.write_text(json.dumps([{"ensembl_id": BMPR2, "symbol": "WRONG", "name": "wrong", "source": "HGNC:1"}]),
                     encoding="utf-8")
    out = tmp_path / "wrong.sqlite"
    PP1.build(built["pages"], built["medicines"], built["cut"], out, log=lambda line: None, symbols=wrong)
    again, record = _proteins(out)
    assert again[BMPR2]["symbol"] == "BMPR2" and record["symbols_from_hand_list"] == "0"
    assert set(again) == set(plain)
