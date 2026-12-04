"""Ticket MP2: the medicine-pages data build (scripts/build_medicines.py).

No network. Two inputs:
  - tests/fixtures/pages_p4/proof_cut_26_09.sqlite.xz, the cut of the
    published 26.09 copy that P4's tests use (18 diseases). A real
    pages.sqlite is built from it here by P4's own build, then inverted;
  - a tiny copy made here with P2's own schema, for folding, mirror-image
    forms, withdrawn medicines and proteins.

The hard rule (DW1, the sildenafil / PAH case): a medicine page and a disease
page never disagree. Checked both ways against the page's own way of putting
cards into boxes, written out again here from web/index.html draw() (the
"piles" its Report link uses), not imported from the build.
"""

import contextlib
import importlib.util
import json
import lzma
import pathlib
import sqlite3

import pytest

from moonlight import api, fetch, ot_copy

# The real moonlight/salt_parents.json, as the real build reads it (tests/conftest.py).
pytestmark = pytest.mark.salt_parents

ROOT = pathlib.Path(__file__).resolve().parent.parent
CUT = ROOT / "tests" / "fixtures" / "pages_p4" / "proof_cut_26_09.sqlite.xz"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


P4 = _load("build_pages")
MP2 = _load("build_medicines")

PAH = "MONDO_0015924"
SILDENAFIL = "CHEMBL192"
NITRIC_OXIDE = "CHEMBL1200689"  # C-127: red on the PAH page
GIVOSIRAN, GIVOSIRAN_SODIUM = "CHEMBL4297760", "CHEMBL4594265"  # salt_parents.json, C-278


@contextlib.contextmanager
def _offline_app_put_back():
    """P4's build closes fetch's door to live and starts the app; put it all back."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fetch, "_post_json", fetch._post_json)
        mp.setattr(fetch, "_send", fetch._send)
        mp.setenv(ot_copy.FILE_ENV, str(ROOT / "tests" / "fixtures" / "no_ot_copy_here.sqlite"))
        try:
            yield
        finally:
            P4.stop_app()
            ot_copy.forget()
            api.forget_answers()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """pages.sqlite for the 18 proof diseases, from P4's own build, then the medicines file."""
    folder = tmp_path_factory.mktemp("mp2")
    copy = folder / "proof_cut.sqlite"
    copy.write_bytes(lzma.decompress(CUT.read_bytes()))
    slugs = json.loads(P4.ADDRESSES.read_text())["slugs"]
    pages = folder / "pages.sqlite"
    with _offline_app_put_back():
        P4.build(copy, pages, [(d, slugs.get(d)) for d in P4.PROOF_DISEASES], workers=1, log=lambda line: None)
    out = folder / "medicines.sqlite"
    MP2.build(pages, copy, out, log=lambda line: None)
    return {"copy": copy, "pages": pages, "out": out}


def _pages(path):
    lite = sqlite3.connect(path)
    found = {i: {"slug": s, "name": n, "level": lv, "facts": json.loads(f)}
             for i, s, n, lv, f in lite.execute("select id, slug, name, level, facts from page")}
    lite.close()
    return found


def _medicines(path):
    lite = sqlite3.connect(path)
    lite.row_factory = sqlite3.Row
    rows = {}
    for r in lite.execute("select * from medicine"):
        row = dict(r)
        for key in ("forms", "proteins", "withdrawal", "diseases"):
            row[key] = json.loads(row[key])
        rows[row["id"]] = row
    record = dict(lite.execute("select key, value from build").fetchall())
    lite.close()
    return rows, record


def page_piles(facts):
    """(box, card) for every card the page draws, exactly as web/index.html draw() sorts them.
    Written here on its own so the build is checked against the page, not against itself."""
    wrong = facts.get("wrong_approvals_box") or []
    no_record = set(facts.get("no_regulator_box") or [])
    approved = facts.get("approved") or []
    narrower = facts.get("narrower") or []
    wider = facts.get("wider_group") or []
    piles = []
    not_wrong = [c for c in approved if c["id"] not in wrong]
    piles += [("approved", c) for c in not_wrong if c["id"] not in no_record]
    piles += [("no_regulator", c) for c in not_wrong if c["id"] in no_record]
    piles += [("narrower", c) for c in narrower if c["id"] not in wrong]
    piles += [("wider_group", c) for c in wider if c["id"] not in wrong]
    card_of = {}
    for items in (approved, narrower, wider):  # a later list's card wins, as Map.set does
        for c in items:
            card_of[c["id"]] = c
    piles += [("red", card_of[i]) for i in wrong if i in card_of]
    piles += [("in_trials", c) for c in facts.get("being_studied") or []]
    piles += [("more_in_trials", c) for c in facts.get("more_in_trials") or []]
    piles += [("new_in_trials", c) for c in facts.get("new_in_trials") or []]
    return piles


# --------------------------------------------------- the hard rule, both ways

def test_every_card_on_a_disease_page_is_on_its_medicines_row_in_the_same_box(built):
    pages = _pages(built["pages"])
    rows, _ = _medicines(built["out"])
    checked = 0
    for disease_id, page in pages.items():
        for box, card in page_piles(page["facts"]):
            row = rows.get(card["id"])
            assert row is not None, (disease_id, box, card["id"])
            entries = [e for e in row["diseases"].get(box, []) if e["disease_id"] == disease_id]
            assert len(entries) == 1, (disease_id, box, card["id"])
            assert entries[0]["card"] == card  # same words, same source link, same notes
            checked += 1
    assert checked > 300


def test_every_disease_on_a_medicines_row_has_that_card_in_that_box_on_its_page(built):
    pages = _pages(built["pages"])
    rows, _ = _medicines(built["out"])
    checked = 0
    for medicine_id, row in rows.items():
        for box, entries in row["diseases"].items():
            for entry in entries:
                page = pages[entry["disease_id"]]
                on_page = [c for b, c in page_piles(page["facts"]) if b == box and c["id"] == medicine_id]
                assert on_page == [entry["card"]], (medicine_id, box, entry["disease_id"])
                assert entry["disease_slug"] == page["slug"]
                assert entry["disease_name"] == page["name"]
                assert entry["disease_level"] == page["level"]
                checked += 1
    assert checked > 300


def test_sildenafil_on_pah_sits_where_the_pah_page_puts_it(built):
    pages = _pages(built["pages"])
    rows, _ = _medicines(built["out"])
    on_page = [box for box, card in page_piles(pages[PAH]["facts"]) if card["id"] == SILDENAFIL]
    assert on_page == ["approved"]
    on_row = [box for box, entries in rows[SILDENAFIL]["diseases"].items()
              for e in entries if e["disease_id"] == PAH]
    assert on_row == on_page
    assert rows[SILDENAFIL]["forms"] == ["Sildenafil", "Sildenafil Citrate"]


def test_a_red_card_keeps_its_correction_words_and_only_its_own_disease_row_is_red(built):
    pages = _pages(built["pages"])
    rows, _ = _medicines(built["out"])
    red = [e for e in rows[NITRIC_OXIDE]["diseases"].get("red", []) if e["disease_id"] == PAH]
    assert len(red) == 1
    page_card = [c for b, c in page_piles(pages[PAH]["facts"]) if b == "red" and c["id"] == NITRIC_OXIDE]
    assert red[0]["card"]["warning"] == page_card[0]["warning"]
    assert not [e for e in rows[NITRIC_OXIDE]["diseases"].get("approved", []) if e["disease_id"] == PAH]


def test_the_build_counts_the_clinicaltrials_gov_only_names_it_cannot_attach(built):
    pages = _pages(built["pages"])
    _, record = _medicines(built["out"])
    names = sum(len((p["facts"].get("ctgov_only") or {}).get("cards") or []) for p in pages.values())
    assert int(record["ctgov_only_names_not_attached"]) == names


def test_box_counts_on_the_row_match_its_diseases(built):
    rows, _ = _medicines(built["out"])
    for row in rows.values():
        for box in MP2.BOXES:
            assert row[f"n_{box}"] == len(row["diseases"].get(box, []))
        ids = {e["disease_id"] for entries in row["diseases"].values() for e in entries}
        assert row["n_diseases"] == len(ids)
        assert row["listed"] == int(bool(row["n_approved"] or row["n_in_trials"]
                                         or row["n_more_in_trials"] or row["n_new_in_trials"]))


def test_new_clues_are_not_built(built):
    rows, record = _medicines(built["out"])
    assert all("new_clues" not in row["diseases"] for row in rows.values())
    assert record["new_clues"] == "not built"


# ---------------------------------------------------- the build stops

def test_a_pages_file_from_another_copy_stops_the_build(built, tmp_path):
    other = tmp_path / "other.sqlite"
    other.write_bytes(built["copy"].read_bytes() + b"\0")
    with pytest.raises(MP2.BuildError, match="copy"):
        MP2.build(built["pages"], other, tmp_path / "m.sqlite", log=lambda line: None)
    assert not (tmp_path / "m.sqlite").exists()


def test_a_pages_file_from_other_hand_lists_stops_the_build(built, tmp_path, monkeypatch):
    monkeypatch.setattr(MP2.P4, "hand_lists_fingerprint", lambda root=None: "0" * 64)
    with pytest.raises(MP2.BuildError, match="hand lists"):
        MP2.build(built["pages"], built["copy"], tmp_path / "m.sqlite", log=lambda line: None)


def test_the_same_medicine_twice_in_one_box_of_one_page_stops_the_build():
    card = {"id": "CHEMBL1", "medicine": "A", "forms": ["A"]}
    with pytest.raises(MP2.BuildError, match="twice"):
        MP2.invert([("MONDO_1", "one", "One", "listed", {"approved": [card, dict(card)]})])


# ------------------------------------------- a tiny copy: forms and proteins

def _tiny_copy(path, drugs, warnings=(), moas=(), targets=()):
    schema = P4.ot_copy_schema()
    lite = sqlite3.connect(path)
    lite.executescript(schema["tables"])
    lite.execute("insert into meta values ('release', '26.09')")
    lite.executemany("insert into drug values (?,?,?,?,?)",
                     [(i, n, s, p, json.dumps(c)) for i, n, s, p, c in drugs])
    lite.executemany("insert into drug_warning(drug_id, warning_type) values (?,?)", warnings)
    lite.executemany("insert into moa(drug_id, action_type, targets) values (?,?,?)",
                     [(d, a, json.dumps(t)) for d, a, t in moas])
    lite.executemany("insert into target(id, symbol, name, function_texts) values (?,?,?,'[]')", targets)
    lite.commit()
    lite.close()
    return path


def test_a_salt_folds_into_its_parent_by_open_targets_and_by_salt_parents_json(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [
        (SILDENAFIL, "SILDENAFIL", "APPROVAL", None, ["CHEMBL1737"]),
        ("CHEMBL1737", "SILDENAFIL CITRATE", "APPROVAL", SILDENAFIL, []),
        (GIVOSIRAN, "GIVOSIRAN", "APPROVAL", None, []),
        (GIVOSIRAN_SODIUM, "GIVOSIRAN SODIUM", "APPROVAL", None, []),  # no OT parent: the hand list folds it
    ])
    families = MP2.families_from_copy(ot_copy.Copy(copy))
    assert families[SILDENAFIL]["forms"] == ["Sildenafil", "Sildenafil Citrate"]
    assert families[GIVOSIRAN]["form_ids"] == [GIVOSIRAN, GIVOSIRAN_SODIUM]
    assert "CHEMBL1737" not in families and GIVOSIRAN_SODIUM not in families


def test_mirror_image_medicines_stay_separate(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [
        ("CHEMBL1503", "OMEPRAZOLE", "APPROVAL", None, []),
        ("CHEMBL1201320", "ESOMEPRAZOLE", "APPROVAL", None, ["CHEMBL1200851"]),
        ("CHEMBL1200851", "ESOMEPRAZOLE MAGNESIUM", "APPROVAL", "CHEMBL1201320", []),
    ])
    families = MP2.families_from_copy(ot_copy.Copy(copy))
    assert families["CHEMBL1503"]["forms"] == ["Omeprazole"]
    assert families["CHEMBL1201320"]["forms"] == ["Esomeprazole", "Esomeprazole Magnesium"]


def test_a_withdrawn_medicine_is_marked_not_dropped(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [
        ("CHEMBL9", "SITAXENTAN", "APPROVAL", None, ["CHEMBL10"]),
        ("CHEMBL10", "SITAXENTAN SODIUM", "APPROVAL", "CHEMBL9", []),
        ("CHEMBL11", "NEVER APPROVED", "PHASE_2", None, []),
    ], warnings=[("CHEMBL10", "Withdrawn")])
    rows = MP2.rows_for(MP2.invert([]), ot_copy.Copy(copy), withdrawals=[], discontinued=[])
    assert rows["CHEMBL9"]["withdrawn"] == 1
    assert rows["CHEMBL9"]["withdrawal"]["database"] is True
    assert rows["CHEMBL9"]["listed"] == 0 and rows["CHEMBL9"]["n_diseases"] == 0
    assert "CHEMBL11" not in rows  # approved nowhere and on no page: no row (Q8)


def test_a_hand_withdrawal_is_marked_on_the_medicine(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [("CHEMBL817", "ROSIGLITAZONE", "APPROVAL", None, [])])
    entry = {"id": "C-222", "medicine_id": "CHEMBL817", "disease_id": "MONDO_0005148", "region": "US",
             "date": "2026-11-26", "source": "https://example.org/x"}
    rows = MP2.rows_for(MP2.invert([]), ot_copy.Copy(copy), withdrawals=[entry], discontinued=[])
    assert rows["CHEMBL817"]["withdrawal"]["by_hand"] == [entry]
    assert rows["CHEMBL817"]["withdrawn"] == 1


def test_proteins_and_direction_come_from_every_form_s_mechanisms(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [
        ("CHEMBL1", "AMBRISENTAN", "APPROVAL", None, ["CHEMBL2"]),
        ("CHEMBL2", "AMBRISENTAN SALT", "APPROVAL", "CHEMBL1", []),
    ], moas=[("CHEMBL1", "ANTAGONIST", ["ENSG_A"]),
             ("CHEMBL2", "BINDING AGENT", ["ENSG_B", "ENSG_C"])],
        targets=[("ENSG_A", "EDNRA", "endothelin receptor type A")])
    families = MP2.families_from_copy(ot_copy.Copy(copy))
    assert families["CHEMBL1"]["proteins"] == [
        {"id": "ENSG_A", "symbol": "EDNRA", "direction": "down", "machine": 1, "piece_of_machine": False},
        {"id": "ENSG_B", "symbol": None, "direction": "unknown", "machine": 2, "piece_of_machine": True},
        {"id": "ENSG_C", "symbol": None, "direction": "unknown", "machine": 2, "piece_of_machine": True},
    ]


def test_the_copy_holds_no_medicine_type_so_none_is_guessed(tmp_path):
    copy = _tiny_copy(tmp_path / "c.sqlite", [("CHEMBL1", "A", "APPROVAL", None, [])])
    rows = MP2.rows_for(MP2.invert([]), ot_copy.Copy(copy), withdrawals=[], discontinued=[])
    assert rows["CHEMBL1"]["type"] is None


def test_slugs_that_clash_each_get_the_id_as_a_tail():
    assert MP2.slugs_for({"CHEMBL1": "Insulin", "CHEMBL2": "INSULIN", "CHEMBL3": "Ambrisentan"}) == {
        "CHEMBL1": "insulin-chembl1", "CHEMBL2": "insulin-chembl2", "CHEMBL3": "ambrisentan"}
