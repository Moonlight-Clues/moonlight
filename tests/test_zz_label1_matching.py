"""Ticket LABEL1: the matching logic of scripts/label_check.py, on made-up inputs. No network."""

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("label_check", ROOT / "scripts" / "label_check.py")
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


def record(substances=(), generic=(), head="", indications=(), spl=()):
    return {"status": "found", "substance_name": list(substances), "generic_name": list(generic),
            "product_head": head, "indications": list(indications), "spl_active": list(spl)}


def run(rec, medicine="Examplamine", forms=("Examplamine",), own=("bipolar disorder",), wider=(), narrower=()):
    return lc.flags_for(rec, medicine, list(forms), lc.usable_terms(own), lc.usable_terms(wider),
                        lc.usable_terms(narrower))


# ---- ingredients

def test_substance_name_is_used_first_and_duplicates_collapse():
    names, where = lc.ingredients_of(record(substances=["EXAMPLAMINE", "Examplamine"], generic=["other"]))
    assert names == ["EXAMPLAMINE"] and where == "substance_name"


def test_generic_name_is_split_when_there_is_no_substance_name():
    names, where = lc.ingredients_of(record(generic=["ALPHA SULFATE, BETA, AND GAMMA"]))
    assert names == ["ALPHA SULFATE", "BETA", "GAMMA"] and where == "generic_name"


def test_the_free_text_product_line_is_not_read():
    names, where = lc.ingredients_of(record(head="BRANDX alpha sulfate, beta ALPHA BETA STARCH"))
    assert names == [] and where == "none"


def test_no_names_at_all():
    assert lc.ingredients_of(record()) == ([], "none")


# ---- COMBINATION

def test_one_medicine_in_two_salts_is_not_a_combination():
    assert not lc.is_combination(["Examplamine sodium", "Examplamine hydrochloride"])


def test_two_medicines_are_a_combination():
    assert lc.is_combination(["Alpha", "Beta"])


def test_combination_flag_from_a_record():
    assert run(record(substances=["EXAMPLAMINE", "OTHERAMINE"]))["COMBINATION"] == "yes"
    assert run(record(substances=["EXAMPLAMINE"]))["COMBINATION"] == "no"


# ---- SALT

def test_same_name_is_not_a_salt_flag():
    assert run(record(substances=["EXAMPLAMINE"]))["SALT"] == "no"


def test_a_form_the_card_lists_is_not_a_salt_flag():
    out = run(record(substances=["EXAMPLAMINE HYDROCHLORIDE"]), forms=("Examplamine", "Examplamine hydrochloride"))
    assert out["SALT"] == "no" and out["matched"] == "EXAMPLAMINE HYDROCHLORIDE"


def test_a_salt_the_card_does_not_list_is_flagged():
    out = run(record(substances=["EXAMPLAMINE HYDROCHLORIDE"]))
    assert out["SALT"] == "yes" and out["matched"] == ""


def test_water_form_words_do_not_make_a_difference():
    assert run(record(substances=["EXAMPLAMINE ANHYDROUS"]))["SALT"] == "no"


def test_combination_label_that_holds_the_card_medicine_is_not_a_salt_flag():
    out = run(record(substances=["EXAMPLAMINE", "OTHERAMINE"]))
    assert out["SALT"] == "no" and out["others"] == "OTHERAMINE"


def test_no_ingredient_names_leaves_both_flags_blank():
    out = run(record(indications=["for bipolar disorder"]))
    assert out["COMBINATION"] == "" and out["SALT"] == "" and out["ingredients_from"] == "none"


# ---- DISEASE_NOT_NAMED

def test_disease_named():
    assert run(record(substances=["EXAMPLAMINE"], indications=["Treatment of Bipolar Disorder."]))[
        "DISEASE_NOT_NAMED"] == "no"


def test_plural_and_punctuation_still_match():
    assert run(record(indications=["for the bipolar disorders, in adults"]))["DISEASE_NOT_NAMED"] == "no"


def test_synonym_counts():
    out = run(record(indications=["for manic-depressive illness"]), own=("bipolar disorder", "manic depressive illness"))
    assert out["DISEASE_NOT_NAMED"] == "no"


def test_wider_group_counts():
    out = run(record(indications=["for mood disorders"]), wider=("mood disorder",))
    assert out["DISEASE_NOT_NAMED"] == "no"


def test_not_named_is_flagged():
    assert run(record(indications=["for headaches"]))["DISEASE_NOT_NAMED"] == "yes"


def test_a_generic_word_alone_is_not_a_term():
    assert lc.usable_terms(["disease", "Disorders", "bipolar disorder"]) == ["bipolar disorder"]


def test_no_indications_leaves_those_flags_blank():
    out = run(record(substances=["EXAMPLAMINE"]))
    assert out["DISEASE_NOT_NAMED"] == "" and out["NARROWER_TYPE"] == ""


# ---- NARROWER_TYPE

def test_narrower_type_named():
    out = run(record(indications=["for manic episodes of bipolar I disorder"]), narrower=("bipolar I disorder",))
    assert out["NARROWER_TYPE"] == "yes" and out["narrower_names"] == "bipolar i disorder"


def test_narrower_type_not_named():
    out = run(record(indications=["for bipolar disorder"]), narrower=("bipolar I disorder",))
    assert out["NARROWER_TYPE"] == "no"


def test_a_narrower_name_equal_to_the_disease_itself_does_not_count():
    out = run(record(indications=["for bipolar disorder"]), narrower=("bipolar disorder",))
    assert out["NARROWER_TYPE"] == "no"


# ---- NOT_IN_OPENFDA and the source kinds

def test_not_found_sets_only_that_flag():
    out = run(None)
    assert out["NOT_IN_OPENFDA"] == "yes"
    assert all(out[f] == "" for f in ("COMBINATION", "SALT", "DISEASE_NOT_NAMED", "NARROWER_TYPE"))


def test_source_kinds():
    sid = "3354e50f-4dc5-413f-b5ae-87353ab8913d"
    assert lc.source_kind(f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={sid.upper()}") == (
        "dailymed", sid)
    assert lc.source_kind("https://www.ema.europa.eu/en/medicines/human/EPAR/x") == ("ema", None)
    assert lc.source_kind("https://www.pmda.go.jp/english/x.html") == ("pmda", None)
    assert lc.source_kind(None) == ("none", None)
    assert lc.source_kind("https://atcddd.fhi.no/atc_ddd_index/?code=A10BF01")[0].startswith("other:")


def test_the_approved_tab_rows_leave_out_the_two_other_boxes():
    facts = {"approved": [{"id": "a"}, {"id": "b"}, {"id": "c"}], "no_regulator_box": ["b"],
             "wrong_approvals_box": ["c"], "narrower": [{"id": "n"}], "wider_group": [{"id": "w"}]}
    assert [(b, c["id"]) for b, c in lc.approved_rows(facts)] == [("main", "a"), ("narrower", "n"), ("wider", "w")]


def test_first_file_reads_slugs_and_ignores_the_rest_of_each_line(tmp_path):
    f = tmp_path / "label_check_first.txt"
    f.write_text("# list\nbipolar-disorder 1234\n/disease/asthma, 99\n\nbipolar-disorder\n")
    assert lc.read_first(f) == ["bipolar-disorder", "asthma"]


# ---- DailyMed SPL fallback

SPL = """<document xmlns="urn:hl7-org:v3"><component><section><subject><manufacturedProduct>
<manufacturedProduct><ingredient classCode="ACTIB"><ingredientSubstance><name>ALPHA SULFATE</name>
<activeMoiety><activeMoiety><name>ALPHA</name></activeMoiety></activeMoiety></ingredientSubstance></ingredient>
<ingredient classCode="ACTIB"><ingredientSubstance><name>BETA</name></ingredientSubstance></ingredient>
<ingredient classCode="IACT"><ingredientSubstance><name>STARCH</name></ingredientSubstance></ingredient>
</manufacturedProduct></manufacturedProduct></subject></section></component></document>"""


def test_spl_actives_reads_only_the_active_ingredients():
    assert lc.spl_actives(SPL) == ["ALPHA SULFATE", "BETA"]


def test_spl_actives_of_broken_text_is_empty():
    assert lc.spl_actives("not xml") == []


def test_spl_names_are_used_when_openfda_gives_none():
    names, where = lc.ingredients_of(record(spl=["ALPHA", "BETA"]))
    assert names == ["ALPHA", "BETA"] and where == "dailymed_spl"
    assert lc.ingredients_of(record(substances=["X"], spl=["ALPHA"])) == (["X"], "substance_name")


def test_flags_use_the_spl_names():
    out = lc.flags_for(record(), "Alpha", ["Alpha"], [], [], [], spl_active=["ALPHA", "BETA"])
    assert out["COMBINATION"] == "yes" and out["SALT"] == "no" and out["ingredients_from"] == "dailymed_spl"


def test_not_in_openfda_still_reads_the_spl_names():
    out = lc.flags_for(None, "Alpha", ["Alpha"], [], [], [], spl_active=["ALPHA"])
    assert out["NOT_IN_OPENFDA"] == "yes" and out["COMBINATION"] == "no" and out["SALT"] == "no"
    assert out["DISEASE_NOT_NAMED"] == ""


def test_still_unclear_stays_blank():
    out = lc.flags_for(record(indications=["x"]), "Alpha", ["Alpha"], [], [], [])
    assert out["COMBINATION"] == "" and out["SALT"] == "" and out["ingredients_from"] == "none"


def test_cache_only_makes_no_request_and_does_not_stop_the_run(tmp_path):
    fetcher = lc.Fetcher(tmp_path, None, get=lc._no_request, spl=lc._no_request)
    (tmp_path / "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa.json").write_text('{"status": "not_found"}')
    assert fetcher.read("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")["status"] == "not_found"
    try:
        fetcher.read("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        assert False
    except lc.Stop as stop:
        assert stop.reason == "cache"


# ---- OTHER_TYPE, NARROWER_TYPE on main rows only, narrower-box terms, LINK_DEAD

def two(rec, **kw):
    """The bipolar II page, on made-up text."""
    return lc.flags_for(rec, "Examplamine", ["Examplamine"], lc.usable_terms(["bipolar II disorder"]), [],
                        lc.usable_terms(["bipolar II disorder with rapid cycling"]),
                        siblings=lc.usable_terms(["bipolar I disorder", "cyclothymic disorder"]), **kw)


def test_other_type_a_sibling_subtype_is_named():
    out = two(record(substances=["EXAMPLAMINE"], indications=["for manic episodes of bipolar I disorder"]))
    assert out["OTHER_TYPE"] == "yes" and out["other_type_names"] == "bipolar i disorder"
    assert out["DISEASE_NOT_NAMED"] == "yes" and out["NARROWER_TYPE"] == "no"


def test_other_type_not_flagged_when_only_this_disease_or_its_narrower_type_is_named():
    assert two(record(indications=["for bipolar II disorder"]))["OTHER_TYPE"] == "no"
    out = two(record(indications=["for bipolar II disorder with rapid cycling"]))
    assert out["OTHER_TYPE"] == "no" and out["NARROWER_TYPE"] == "yes"


def test_other_type_and_narrower_type_are_main_list_only():
    for box in ("narrower", "wider"):
        out = two(record(indications=["bipolar I disorder, bipolar II disorder with rapid cycling"]), box=box)
        assert out["OTHER_TYPE"] == "" and out["NARROWER_TYPE"] == "" and out["DISEASE_NOT_NAMED"] == "no"


def test_narrower_box_terms_are_the_narrower_diseases_own_name_and_synonyms():
    class Fake:
        def by_name(self, name):
            return ["X1"]

        def synonyms(self, disease_id):
            return ["small thing syndrome"]

    card = {"label": "Not listed as approved for this exact disease. Approved for Tiny thing, which the database lists under this disease."}
    assert lc.narrower_box_terms(card, Fake()) == ["tiny thing", "small thing syndrome"]
    assert lc.narrower_box_terms({"label": "other words"}, Fake()) == []


def test_link_flag():
    assert [lc.link_flag(c) for c in (404, 410, 200, 301, 403, 500, "unclear")] == ["yes", "yes", "no", "no", "", "", ""]


def test_a_dead_link_is_asked_once_and_remembered(tmp_path):
    asked = []
    fetcher = lc.Fetcher(tmp_path, None, link_get=lambda url: asked.append(url) or 404, sleep=lambda s: None)
    rows = [{"label_link": "https://example.test/a", "flags": {"LINK_DEAD": ""}},
            {"label_link": "https://example.test/a", "flags": {"LINK_DEAD": ""}},
            {"label_link": "", "flags": {"LINK_DEAD": ""}}]
    assert lc.check_links(rows, fetcher) is None
    assert asked == ["https://example.test/a"]
    assert [r["flags"]["LINK_DEAD"] for r in rows] == ["yes", "yes", ""]
    assert lc.Fetcher(tmp_path, None, link_get=lc._no_request).read_link("https://example.test/a") == 404


def test_link_checks_are_paced_under_four_a_second(tmp_path):
    sleeps, now = [], [0.0]
    fetcher = lc.Fetcher(tmp_path, None, link_get=lambda url: 200, sleep=lambda s: (sleeps.append(s), now.__setitem__(0, now[0] + s)),
                         clock=lambda: now[0])
    fetcher.read_link("https://example.test/1")
    fetcher.read_link("https://example.test/2")
    assert sleeps and sleeps[0] >= 0.25


def test_ttd_links_are_their_own_kind():
    assert lc.source_kind("https://ttd.idrblab.cn/data/drug/details/D0BP9C") == ("ttd", None)


def test_a_page_that_ends_on_the_front_page_is_gone():
    ask = "https://site.test/dailymed/drugInfo.cfm?setid=x"
    assert lc.sent_to_front_page(ask, "https://site.test/dailymed/index.cfm")
    assert lc.sent_to_front_page(ask, "https://site.test/")
    assert not lc.sent_to_front_page(ask, ask)
    assert not lc.sent_to_front_page(ask, "https://site.test/other/page.html")
    assert not lc.sent_to_front_page("https://site.test/", "https://site.test/index.html")
