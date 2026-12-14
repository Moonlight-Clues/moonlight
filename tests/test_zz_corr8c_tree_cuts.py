"""Ticket CORR8c. Nine signed cuts in moonlight/tree_cuts.json.

A signed row drops that child from the parent's family and that parent from the
child's family, after fetch_family returns. An unsigned row cuts nothing. A bad
row raises and no pair from the file is applied. sort_into_tabs is not changed.

Saved fixtures only (fixtures/corr8c/pages.json). The family question is answered
by patching fetch._ask, the one function fetch_family asks through. No network.
The 175 MB Open Targets copy is not opened.
"""

import json
import pathlib
from unittest.mock import patch

import pytest

from moonlight import corrections_page, engine, fetch, mcp_server
from moonlight.fetch import Listed
from moonlight.records import Disease

pytestmark = pytest.mark.corr8c  # the cuts are set aside for older pins unless a test opts in

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = json.loads((ROOT / "fixtures" / "corr8c" / "pages.json").read_text(encoding="utf-8"))
FAMILIES = PAGES["families"]
APPROVED = PAGES["approved"]

PAIRS = (
    ("MONDO_0004948", "MONDO_0004967"),
    ("MONDO_0018935", "MONDO_0004948"),
    ("MONDO_0004947", "MONDO_0015759"),
    ("MONDO_0004967", "MONDO_0018908"),
    ("MONDO_0005083", "MONDO_0002406"),
    ("MONDO_0009693", "MONDO_0005170"),
    ("MONDO_0011849", "MONDO_0008383"),
    ("MONDO_0007254", "MONDO_0003274"),
    ("MONDO_0011438", "MONDO_0002406"),
)
KEPT = ("MONDO_0000873", "MONDO_0018908")  # lymphoblastic lymphoma under NHL

# Signed by Shreshth, 2026-12-14. The page and the MCP list show these, never "reason".
HEADING = "Disease link removed"
PUBLIC = (
    "B-cell chronic lymphocytic leukemia is not a kind of acute lymphoblastic leukemia.",
    "Hairy cell leukemia is a separate disease from chronic lymphocytic leukemia, with its own medicines.",
    "Medicines approved for B-cell acute lymphoblastic leukemia no longer show under B-cell non-Hodgkin lymphoma.",
    "Medicines approved for acute lymphoblastic leukemia no longer show under non-Hodgkin lymphoma. Lymphoblastic lymphoma stays there.",
    "Psoriasis is not a kind of dermatitis.",
    "Plasma cell myeloma is a plasma cell cancer, not a myeloid neoplasm.",
    "Psoriatic arthritis is not a kind of rheumatoid arthritis.",
    "Breast cancer is not grouped with thoracic cancers such as lung cancer.",
    "Acne is not a kind of dermatitis.",
)

# The 45 proposal pairs. 44 leave the page's narrower box. Row 189 stays.
PROPOSAL = (
    [("MONDO_0004967", med) for med in (
        "CHEMBL1201587", "CHEMBL487253", "CHEMBL3039502", "CHEMBL1096882",
        "CHEMBL1873475", "CHEMBL2216870", "CHEMBL1743048", "CHEMBL1201836",
        "CHEMBL3137309")]
    + [("MONDO_0004948", med) for med in ("CHEMBL1619", "CHEMBL1201558", "CHEMBL1580")]
    + [("MONDO_0015759", "CHEMBL5095440")]
    + [("MONDO_0018908", med) for med in (
        "CHEMBL2108728", "CHEMBL1750", "CHEMBL803", "CHEMBL1425", "CHEMBL1863514")]
    + [("MONDO_0002406", med) for med in ("CHEMBL1200666", "CHEMBL1201835")]
    + [("MONDO_0005170", med) for med in (
        "CHEMBL325041", "CHEMBL451887", "CHEMBL513", "CHEMBL53463", "CHEMBL1743010",
        "CHEMBL2141296", "CHEMBL852", "CHEMBL483254", "CHEMBL18442", "CHEMBL43452")]
    + [("MONDO_0008383", med) for med in (
        "CHEMBL514800", "CHEMBL2364648", "CHEMBL1743034", "CHEMBL1201835")]
    + [("MONDO_0003274", med) for med in (
        "CHEMBL1773", "CHEMBL554", "CHEMBL189963", "CHEMBL3545262")]
    + [("MONDO_0002406", med) for med in (
        "CHEMBL1265", "CHEMBL1200370", "CHEMBL1043", "CHEMBL532", "CHEMBL691",
        "CHEMBL455", "CHEMBL38")]
)
STAYS = ("MONDO_0018908", "CHEMBL1863514")


def setup_function():
    fetch.forget_tree_cuts()


def teardown_function():
    fetch.forget_tree_cuts()


def _listed(ids):
    return tuple(Listed(id=one, name=one, forms=((one, one),), sources=()) for one in ids)


def _row(child, parent, **over):
    row = {
        "id": "C-900",
        "child_id": child,
        "parent_id": parent,
        "child_name": "Child",
        "parent_name": "Parent",
        "reason": "a signed cut",
        "public": "A public line.",
        "signed_by": "Shreshth",
        "signed_on": "2026-12-13",
    }
    row.update(over)
    return row


def _use(rows):
    fetch.forget_tree_cuts()
    return patch.object(fetch, "_read_tree_cuts", return_value=rows)


def _ask_saved(query, variables):
    if query != fetch.FAMILY_QUERY:
        raise AssertionError("the test asked something other than the family")
    disease_id = variables["diseaseId"]
    record = FAMILIES[disease_id]
    return {"disease": {"id": disease_id, "name": record["name"],
                        "parents": record["parents"], "children": record["children"]}}


def _tabs(disease_id, families, approved, ask):
    """The page's boxes, from a family answer and each neighbour's approved ids."""
    disease = Disease(id=disease_id, name=families[disease_id]["name"])
    with patch.object(fetch, "_ask", side_effect=ask):
        family = fetch.fetch_family(disease)
    neighbours = [engine.Neighbour(engine.CHILD, entry, _listed(approved.get(entry.id, ())), ())
                  for entry in family.children]
    neighbours += [engine.Neighbour(engine.PARENT, entry, _listed(approved.get(entry.id, ())), ())
                   for entry in family.parents]
    own = _listed(approved.get(disease_id, ()))
    return engine.sort_into_tabs({}, own, (), neighbours)


def _saved_tabs(disease_id):
    return _tabs(disease_id, FAMILIES, APPROVED, _ask_saved)


def _narrower_ids(tabs):
    return {card.id for card in tabs.narrower}


def test_a_row_missing_a_signature_cuts_nothing():
    parent, child = "MONDO_P", "MONDO_C"
    families = {
        parent: {"name": "Parent", "parents": [], "children": [{"id": child, "name": "Child"}]},
        child: {"name": "Child", "parents": [{"id": parent, "name": "Parent"}], "children": []},
    }
    approved = {parent: ["CHEMBL_W"], child: ["CHEMBL_M"]}

    def ask(query, variables):
        record = families[variables["diseaseId"]]
        return {"disease": {"id": variables["diseaseId"], "name": record["name"],
                            "parents": record["parents"], "children": record["children"]}}

    unsigned = _row(child, parent, signed_by="", signed_on="")
    with _use([unsigned]):
        parent_tabs = _tabs(parent, families, approved, ask)
        child_tabs = _tabs(child, families, approved, ask)
    assert "CHEMBL_M" in _narrower_ids(parent_tabs)
    assert "CHEMBL_W" in {card.id for card in child_tabs.wider_group}


def test_a_bad_row_refuses_the_whole_list():
    good = _row("MONDO_C", "MONDO_P")
    other = _row("MONDO_C2", "MONDO_P", id="C-901", reason="another cut")
    parent = Disease(id="MONDO_P", name="Parent")

    def ask(query, variables):
        return {"disease": {"id": "MONDO_P", "name": "Parent", "parents": [],
                            "children": [{"id": "MONDO_C", "name": "Child"},
                                         {"id": "MONDO_C2", "name": "Child two"}]}}

    missing = {key: value for key, value in good.items() if key != "reason"}
    with _use([missing, other]):
        with pytest.raises(ValueError):
            fetch.signed_tree_cuts()
        with pytest.raises(ValueError):
            with patch.object(fetch, "_ask", side_effect=ask):
                fetch.fetch_family(parent)
    with _use([dict(good, reason=""), other]):
        with pytest.raises(ValueError):
            fetch.signed_tree_cuts()
    with _use([dict(good, public=""), other]):
        with pytest.raises(ValueError):
            fetch.signed_tree_cuts()
    with _use([dict(good, public="  "), other]):
        with pytest.raises(ValueError):
            fetch.signed_tree_cuts()
    # The same pair twice: the other pair in the file is not applied either.
    with _use([good, dict(good, id="C-902"), other]):
        with pytest.raises(ValueError):
            fetch.signed_tree_cuts()
        with pytest.raises(ValueError):
            with patch.object(fetch, "_ask", side_effect=ask):
                fetch.fetch_family(parent)


def test_signed_cut_removes_the_childs_medicines_from_the_parent_narrower_box():
    parent, child = "MONDO_P", "MONDO_C"
    families = {
        parent: {"name": "Parent", "parents": [], "children": [{"id": child, "name": "Child"}]},
    }
    approved = {child: ["CHEMBL_M"]}

    def ask(query, variables):
        record = families[variables["diseaseId"]]
        return {"disease": {"id": variables["diseaseId"], "name": record["name"],
                            "parents": record["parents"], "children": record["children"]}}

    with _use([_row(child, parent)]):
        tabs = _tabs(parent, families, approved, ask)
    assert "CHEMBL_M" not in _narrower_ids(tabs)


def test_signed_cut_removes_the_parents_medicines_from_the_childs_wider_box():
    parent, child = "MONDO_P", "MONDO_C"
    families = {
        child: {"name": "Child", "parents": [{"id": parent, "name": "Parent"}], "children": []},
    }
    approved = {parent: ["CHEMBL_W"]}

    def ask(query, variables):
        record = families[variables["diseaseId"]]
        return {"disease": {"id": variables["diseaseId"], "name": record["name"],
                            "parents": record["parents"], "children": record["children"]}}

    with _use([_row(child, parent)]):
        tabs = _tabs(child, families, approved, ask)
    assert "CHEMBL_W" not in {card.id for card in tabs.wider_group}


def test_a_medicine_on_a_second_child_stays_and_the_label_drops_the_cut_child():
    # Nelarabine stays on ALL through the T-cell children. The CLL name drops.
    all_tabs = _saved_tabs("MONDO_0004967")
    nelarabine = next(card for card in all_tabs.narrower if card.id == "CHEMBL1201112")
    assert "B-cell chronic lymphocytic leukemia" not in nelarabine.label
    assert "T-cell acute lymphoblastic leukemia" in nelarabine.label

    # The lung-cancer trio stays on thoracic cancer. The breast-cancer name drops.
    thoracic = _saved_tabs("MONDO_0003274")
    for med in ("CHEMBL3707227", "CHEMBL92", "CHEMBL34259"):
        card = next(card for card in thoracic.narrower if card.id == med)
        assert "breast cancer" not in card.label
        assert "lung cancer" in card.label

    # The three asparaginases stay on NHL through lymphoblastic lymphoma.
    nhl = _saved_tabs("MONDO_0018908")
    for med in ("CHEMBL2108989", "CHEMBL1863514", "CHEMBL2108931"):
        card = next(card for card in nhl.narrower if card.id == med)
        assert "acute lymphoblastic leukemia" not in card.label
        assert "lymphoblastic lymphoma" in card.label


def test_the_pages_own_approved_list_stays():
    parent, child = "MONDO_P", "MONDO_C"
    families = {
        parent: {"name": "Parent", "parents": [], "children": [{"id": child, "name": "Child"}]},
    }
    approved = {parent: ["CHEMBL_OWN"], child: ["CHEMBL_OWN"]}

    def ask(query, variables):
        record = families[variables["diseaseId"]]
        return {"disease": {"id": variables["diseaseId"], "name": record["name"],
                            "parents": record["parents"], "children": record["children"]}}

    with _use([_row(child, parent)]):
        tabs = _tabs(parent, families, approved, ask)
    assert [card.id for card in tabs.approved] == ["CHEMBL_OWN"]
    assert "CHEMBL_OWN" not in _narrower_ids(tabs)


def test_the_file_holds_the_nine_pairs_and_not_the_lymphoblastic_lymphoma_pair():
    rows = fetch.tree_cuts()
    assert [(row["child_id"], row["parent_id"]) for row in rows] == list(PAIRS)
    assert all(row["signed_by"] == "Shreshth" and row["signed_on"] == "2026-12-14" for row in rows)
    assert [row["id"] for row in rows] == [f"C-{n}" for n in range(581, 590)]
    assert [row["public"] for row in rows] == list(PUBLIC)
    assert KEPT not in {(row["child_id"], row["parent_id"]) for row in rows}
    hairy = rows[1]
    assert hairy["child_id"] == "MONDO_0018935"
    assert "It is a slowly progressive chronic lymphocytic leukemia (CLL)." in hairy["reason"]
    assert hairy["reason"] != hairy["public"]

    shown = [row for row in corrections_page.rows() if row.correction_id and row.correction_id >= "C-581"]
    nine = [row for row in shown if row.correction_id <= "C-589"]
    assert [row.correction_id for row in nine] == [f"C-{n}" for n in range(581, 590)]
    assert corrections_page.TREE_CUT_LINE == HEADING
    assert [row.lines for row in nine] == [(HEADING, row["public"]) for row in rows]
    assert [row.date for row in nine] == ["2026-12-14"] * 9
    for page_row, row in zip(nine, rows):
        assert row["reason"] not in page_row.shows
    assert [(row.disease, row.medicine) for row in nine] == [
        (row["parent_name"], row["child_name"]) for row in rows]
    assert [row.source for row in nine] == [
        f"https://platform.opentargets.org/disease/{row['parent_id']}" for row in rows]
    page = corrections_page.page_html()
    for line in PUBLIC:
        assert line in page
    assert "The copy lists it as a direct child" not in page
    found, notes, cursor = [], {}, ""
    wanted = {f"C-{n}" for n in range(581, 590)}
    while True:
        answer = mcp_server.corrections_answer(cursor=cursor)
        for row in answer["rows"]:
            if row["correction_id"] in wanted:
                found.append(row["correction_id"])
                notes[row["correction_id"]] = row["note"]
        if not answer["next_cursor"]:
            break
        cursor = answer["next_cursor"]
    assert found == [f"C-{n}" for n in range(581, 590)]
    assert [notes[f"C-{n}"] for n in range(581, 590)] == [f"{HEADING} {line}" for line in PUBLIC]
    for row in rows:
        assert row["reason"] not in notes[row["id"]]


def test_the_heading_is_signed_by_shreshth_and_pinned_word_for_word():
    source = (ROOT / "moonlight" / "corrections_page.py").read_text(encoding="utf-8")
    assert 'TREE_CUT_LINE = "Disease link removed"  # signed Shreshth 2026-12-14\n' in source


def test_the_proposal_rows():
    assert len(PROPOSAL) == 45
    by_page = {}
    for page, _med in PROPOSAL:
        by_page.setdefault(page, _saved_tabs(page))
    absent = [(page, med) for page, med in PROPOSAL if med not in _narrower_ids(by_page[page])]
    assert len(absent) == 44
    assert STAYS not in absent
    page, med = STAYS
    card = next(card for card in by_page[page].narrower if card.id == med)
    assert "lymphoblastic lymphoma" in card.label
    # Obecabtagene leaves the NHL page as well as the B-cell NHL page.
    assert "CHEMBL5095440" not in _narrower_ids(by_page["MONDO_0018908"])
    assert "CHEMBL5095440" not in _narrower_ids(by_page["MONDO_0015759"])


def test_nelarabine_stays_on_acute_lymphoblastic_leukemia():
    assert "CHEMBL1201112" in _narrower_ids(_saved_tabs("MONDO_0004967"))


def test_the_myeloid_page_keeps_ruxolitinib_and_tagraxofusp():
    ids = _narrower_ids(_saved_tabs("MONDO_0005170"))
    assert "CHEMBL1789941" in ids
    assert "CHEMBL4297573" in ids
    myeloma = {
        "CHEMBL325041", "CHEMBL451887", "CHEMBL513", "CHEMBL53463", "CHEMBL1743010",
        "CHEMBL2141296", "CHEMBL852", "CHEMBL483254", "CHEMBL18442", "CHEMBL43452",
    }
    assert myeloma.isdisjoint(ids)


def test_cutting_both_skin_links_removes_tazarotene_and_keeps_prednisolone():
    tabs = _saved_tabs("MONDO_0002406")
    ids = _narrower_ids(tabs)
    assert "CHEMBL1657" not in ids
    prednisolone = next(card for card in tabs.narrower if card.id == "CHEMBL131")
    assert "atopic eczema" in prednisolone.label
