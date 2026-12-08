"""Ticket G1 (P5). addresses.json and the redirects for disease pages.

Rules come from PAGE_STRUCTURE.md section 3 and docs/reports/DISEASE_PAGE_REVIEW.md
sections 6 and 10 (Kashish, 3 Dec 2026, Q2 A and Q4 A). Saved files only, no
network. The redirect is behind a setting that is OFF by default, so with
nothing set the live site does not change at all.
"""

import importlib.util
import json
import pathlib

import pytest
from fastapi.testclient import TestClient

from moonlight import api, site_chrome

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "build_addresses.py"
SMALL = ROOT / "fixtures" / "ot_copy_p2" / "small_26_09.json"

spec = importlib.util.spec_from_file_location("build_addresses", SCRIPT)
ba = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ba)

MEASUREMENT_AREA = "EFO_0001444"
SETTING = "DISEASE_ADDRESS_REDIRECTS"


def row(disease_id, name, areas=("MONDO_0005151",)):
    """One disease as the build reads it: id, name, therapeutic areas."""
    return (disease_id, name, list(areas))


# ------------------------------------------------------------ slug rules

@pytest.mark.parametrize("name, slug", [
    ("pulmonary arterial hypertension", "pulmonary-arterial-hypertension"),
    ("Cushing syndrome", "cushing-syndrome"),
    ("complement 3 glomerulopathy", "complement-3-glomerulopathy"),
    ("  Spaces   and --- marks!! ", "spaces-and-marks"),
    ("Sjögren syndrome", "sjogren-syndrome"),                  # accents dropped
    ("Behçet disease", "behcet-disease"),
    ("type 2 diabetes mellitus", "type-2-diabetes-mellitus"),
    ("Alzheimer's disease", "alzheimers-disease"),
    ("HIV/AIDS", "hiv-aids"),
])
def test_slug_is_small_letters_numbers_and_hyphens(name, slug):
    assert ba.slugify(name) == slug


def test_long_names_are_kept_whole():
    name = "a very long disease name " * 8
    slug = ba.slugify(name)
    assert len(slug) > 100
    assert slug.startswith("a-very-long-disease-name-a-very")
    assert slug.endswith("disease-name")


def test_a_name_with_no_letters_or_numbers_is_a_stop():
    with pytest.raises(ba.AddressError, match="MONDO_1"):
        ba.build_addresses([row("MONDO_1", "!!!")])


# ------------------------------------------------------- measurements

def test_measurement_only_gets_no_slug():
    got = ba.build_addresses([
        row("EFO_0004352", "mortality", [MEASUREMENT_AREA]),
        row("MONDO_0015924", "pulmonary arterial hypertension"),
    ])
    assert got["slugs"] == {"MONDO_0015924": "pulmonary-arterial-hypertension"}
    assert got["measurements"] == ["EFO_0004352"]


def test_measurement_among_other_groups_is_still_a_disease():
    # Multiple sclerosis' old record sits under "measurement" AND disease groups
    # (fixtures/ms_lookalike). Only "measurement and nothing else" is hidden.
    got = ba.build_addresses([
        row("EFO_0803536", "multiple sclerosis symptom measurement",
            [MEASUREMENT_AREA, "MONDO_0005151", "EFO_0000618"]),
    ])
    assert got["slugs"] == {"EFO_0803536": "multiple-sclerosis-symptom-measurement"}
    assert got["measurements"] == []


def test_no_groups_at_all_is_a_disease_not_a_measurement():
    got = ba.build_addresses([row("MONDO_5", "some disease", [])])
    assert got["slugs"] == {"MONDO_5": "some-disease"}


# ---------------------------------------------------------- clashes

def clash(*pairs):
    return [row(i, n) for i, n in pairs]


def test_two_ids_get_their_prefix_as_the_tail_and_nobody_the_bare_slug():
    got = ba.build_addresses(clash(("Orphanet_163690", "Hypotonia - cystinuria syndrome"),
                                   ("MONDO_0011669", "hypotonia-cystinuria syndrome")))
    assert got["slugs"] == {
        "Orphanet_163690": "hypotonia-cystinuria-syndrome-orphanet",
        "MONDO_0011669": "hypotonia-cystinuria-syndrome-mondo",
    }
    assert "hypotonia-cystinuria-syndrome" not in got["slugs"].values()


def test_pik3ca_is_mondo_and_efo():
    got = ba.build_addresses(clash(("MONDO_1040002", "PIK3CA-related overgrowth spectrum"),
                                   ("EFO_0009146", "pik3ca related overgrowth spectrum")))
    assert got["slugs"] == {
        "MONDO_1040002": "pik3ca-related-overgrowth-spectrum-mondo",
        "EFO_0009146": "pik3ca-related-overgrowth-spectrum-efo",
    }


def test_ids_that_share_a_prefix_get_prefix_and_number():
    got = ba.build_addresses(clash(
        ("MONDO_0017855", "T-B- severe combined immunodeficiency"),
        ("MONDO_0044200", "T-B+ severe combined immunodeficiency"),
        ("MONDO_0044201", "T+ B+ severe combined immunodeficiency")))
    assert got["slugs"] == {
        "MONDO_0017855": "t-b-severe-combined-immunodeficiency-mondo-0017855",
        "MONDO_0044200": "t-b-severe-combined-immunodeficiency-mondo-0044200",
        "MONDO_0044201": "t-b-severe-combined-immunodeficiency-mondo-0044201",
    }


def test_only_the_ids_that_share_a_prefix_get_numbers():
    got = ba.build_addresses(clash(("MONDO_1", "same"), ("MONDO_2", "same"), ("Orphanet_3", "same")))
    assert got["slugs"] == {"MONDO_1": "same-mondo-1", "MONDO_2": "same-mondo-2",
                            "Orphanet_3": "same-orphanet"}


def test_the_rule_in_one_place():
    assert ba.clash_tails(["EFO_9", "MONDO_1"]) == {"EFO_9": "-efo", "MONDO_1": "-mondo"}
    assert ba.clash_tails(["MONDO_00A", "MONDO_00b"]) == {"MONDO_00A": "-mondo-00a", "MONDO_00b": "-mondo-00b"}


def test_a_clash_the_rule_cannot_separate_is_a_stop_that_names_the_ids():
    # No underscore, so there is no prefix to use.
    with pytest.raises(ba.AddressError) as err:
        ba.build_addresses(clash(("abc", "same"), ("def", "same")))
    assert "abc" in str(err.value) and "def" in str(err.value) and "same" in str(err.value)
    # Two ids that give the same tail (the number is the same, in small letters).
    with pytest.raises(ba.AddressError):
        ba.build_addresses(clash(("MONDO_AB", "same"), ("MONDO_ab", "same")))


def test_a_tail_that_lands_on_another_diseases_slug_is_a_stop():
    rows = clash(("MONDO_0011669", "same name"), ("Orphanet_1", "same name"),
                 ("MONDO_77", "same name mondo"))
    with pytest.raises(ba.AddressError, match="MONDO_77|MONDO_0011669"):
        ba.build_addresses(rows)


def test_a_measurement_does_not_clash_with_a_disease_of_the_same_name():
    got = ba.build_addresses([
        row("EFO_1", "same name", [MEASUREMENT_AREA]),
        row("MONDO_1", "same name"),
    ])
    assert got["slugs"] == {"MONDO_1": "same-name"}


def test_clash_names_that_differ_only_in_marks_still_clash():
    got = ba.build_addresses([row("A_1", "PIK3CA-related overgrowth spectrum"),
                              row("B_2", "PIK3CA related overgrowth spectrum")])
    assert set(got["slugs"].values()) == {"pik3ca-related-overgrowth-spectrum-a",
                                          "pik3ca-related-overgrowth-spectrum-b"}


def test_a_settled_clash_is_not_a_move_when_the_file_is_built_again():
    rows = clash(("MONDO_1", "same"), ("Orphanet_2", "same"))
    first = ba.build_addresses(rows)
    again = ba.build_addresses(rows, existing=first)
    assert again == first


# ------------------------------------------------- skipped, and empty slugs

def test_the_three_gsso_names_are_skipped_with_a_reason():
    assert set(ba.SKIPPED) == {"GSSO_000703", "GSSO_000705", "GSSO_000706"}
    assert all("keeps today's page" in why for why in ba.SKIPPED.values())
    got = ba.build_addresses([row("GSSO_000703", "бисексуа́лност"), row("MONDO_1", "a")])
    assert got["slugs"] == {"MONDO_1": "a"}
    assert got["measurements"] == []


def test_any_other_empty_slug_is_still_a_stop():
    with pytest.raises(ba.AddressError, match="GSSO_000999"):
        ba.build_addresses([row("GSSO_000999", "бисексуа́лност")])


# ---------------------------------------------------------------- folding

@pytest.mark.parametrize("name, slug", [
    ("Löfgren's syndrome", "lofgrens-syndrome"),
    ("Löfgren\u2019s syndrome", "lofgrens-syndrome"),
    ("COVID-19\u2013associated multisystem inflammatory syndrome in children",
     "covid-19-associated-multisystem-inflammatory-syndrome-in-children"),
    ("COVID-19\u2013associated multisystem inflammatory syndrome in adults",
     "covid-19-associated-multisystem-inflammatory-syndrome-in-adults"),
    ("em\u2014dash and en\u2013dash", "em-dash-and-en-dash"),
    ("diffuse low-grade glioma, MAPK pathway\u2013altered", "diffuse-low-grade-glioma-mapk-pathway-altered"),
    ("a / b (c)", "a-b-c"),
])
def test_folding(name, slug):
    assert ba.slugify(name) == slug


# ------------------------------------------------- the file only grows

def test_an_existing_slug_never_changes():
    old = {"slugs": {"MONDO_1": "old-name"}, "measurements": []}
    with pytest.raises(ba.AddressError, match="MONDO_1"):
        ba.build_addresses([row("MONDO_1", "new name")], existing=old)


def test_existing_entries_are_kept_when_the_name_changed_nothing():
    old = {"slugs": {"MONDO_1": "name"}, "measurements": ["EFO_1"]}
    got = ba.build_addresses([row("MONDO_1", "name"), row("MONDO_2", "other")],
                             existing=old)
    assert got["slugs"] == {"MONDO_1": "name", "MONDO_2": "other"}
    assert got["measurements"] == ["EFO_1"]


def test_an_id_missing_from_a_later_release_keeps_its_address():
    old = {"slugs": {"MONDO_1": "name", "MONDO_2": "gone"}, "measurements": []}
    got = ba.build_addresses([row("MONDO_1", "name")], existing=old)
    assert got["slugs"]["MONDO_2"] == "gone"


def test_a_new_name_cannot_take_an_address_that_already_belongs_to_another_id():
    old = {"slugs": {"MONDO_2": "taken"}, "measurements": []}
    with pytest.raises(ba.AddressError, match="MONDO_3"):
        ba.build_addresses([row("MONDO_3", "taken")], existing=old)


def test_the_same_input_gives_the_same_bytes():
    rows = [row("MONDO_2", "b"), row("MONDO_1", "a"), row("EFO_1", "m", [MEASUREMENT_AREA])]
    one = ba.render(ba.build_addresses(rows))
    two = ba.render(ba.build_addresses(list(reversed(rows))))
    assert one == two
    assert json.loads(one)["slugs"] == {"MONDO_1": "a", "MONDO_2": "b"}


# ---------------------------------------------------- the saved fixture

def test_the_small_fixture_reads_and_gives_cushing_syndrome():
    rows = ba.read_json_source(SMALL)
    got = ba.build_addresses(rows)
    assert got["slugs"] == {"MONDO_0018912": "cushing-syndrome"}
    assert got["measurements"] == []


def test_main_writes_the_file_from_the_fixture(tmp_path):
    out = tmp_path / "addresses.json"
    assert ba.main(["--source", str(SMALL), "--out", str(out)]) == 0
    assert json.loads(out.read_text())["slugs"] == {"MONDO_0018912": "cushing-syndrome"}


def test_main_stops_with_code_1_on_a_clash_the_rule_cannot_separate(tmp_path, capsys):
    src = tmp_path / "d.json"
    src.write_text(json.dumps({"diseases": [
        ["abc", "same name", "", {}, [], [], [], []],
        ["def", "same name", "", {}, [], [], [], []],
    ]}))
    out = tmp_path / "addresses.json"
    assert ba.main(["--source", str(src), "--out", str(out)]) == 1
    assert not out.exists()
    assert "abc" in capsys.readouterr().err


def test_the_committed_file_follows_its_own_rules():
    data = json.loads((ROOT / "moonlight" / "addresses.json").read_text())
    assert set(data) == {"slugs", "measurements"}
    slugs = list(data["slugs"].values())
    assert len(slugs) == len(set(slugs))
    assert all(ba.slugify(s) == s and s for s in slugs)
    assert not set(data["slugs"]) & set(data["measurements"])


# ------------------------------------------------------------ redirects

@pytest.fixture(autouse=True)
def _no_network_for_the_page_title(monkeypatch):
    """The page asks Open Targets for the name (og:title). Tests never do."""
    monkeypatch.setattr(api, "_og_title", lambda disease_id: api._HOME_TITLE)


@pytest.fixture
def addresses(tmp_path, monkeypatch):
    """A small addresses.json for the app, and the setting ON."""
    path = tmp_path / "addresses.json"
    path.write_text(json.dumps({
        "slugs": {"MONDO_0015924": "pulmonary-arterial-hypertension",
                  "MONDO_0018013": "complement-3-glomerulopathy"},
        "measurements": ["EFO_0004352"],
    }))
    monkeypatch.setattr(api, "ADDRESSES_FILE", path)
    api._addresses.cache_clear()
    monkeypatch.setenv(SETTING, "1")
    yield path
    api._addresses.cache_clear()


@pytest.fixture
def client():
    return TestClient(api.app, follow_redirects=False)


def test_a_disease_with_a_slug_gets_a_301(addresses, client):
    r = client.get("/?disease=MONDO_0015924")
    assert r.status_code == 301
    assert r.headers["location"] == "/disease/pulmonary-arterial-hypertension"


def test_tab_and_order_are_kept(addresses, client):
    r = client.get("/?disease=MONDO_0015924&tab=trials&order=az")
    assert r.status_code == 301
    assert r.headers["location"] == "/disease/pulmonary-arterial-hypertension?tab=trials&order=az"


def test_tab_alone_and_order_alone_are_kept(addresses, client):
    assert client.get("/?disease=MONDO_0015924&tab=clues").headers["location"] == \
        "/disease/pulmonary-arterial-hypertension?tab=clues"
    assert client.get("/?order=az&disease=MONDO_0015924").headers["location"] == \
        "/disease/pulmonary-arterial-hypertension?order=az"


def test_any_other_part_of_the_old_address_is_dropped(addresses, client):
    r = client.get("/?disease=MONDO_0015924&tab=trials&utm_source=wa&x=1")
    assert r.headers["location"] == "/disease/pulmonary-arterial-hypertension?tab=trials"


def test_an_odd_tab_value_is_copied_safely_not_trusted(addresses, client):
    r = client.get("/?disease=MONDO_0015924&tab=a%26b%0D%0AX%3A1")
    assert r.status_code == 301
    loc = r.headers["location"]
    assert "\r" not in loc and "\n" not in loc and " " not in loc
    assert loc == "/disease/pulmonary-arterial-hypertension?tab=a%26b%0D%0AX%3A1"


def test_a_measurement_goes_to_the_home_page(addresses, client):
    r = client.get("/?disease=EFO_0004352&tab=trials")
    assert r.status_code == 301
    assert r.headers["location"] == "/"


def test_a_badly_made_id_goes_to_the_home_page(addresses, client):
    for bad in ("nonsense", "MONDO_0015924/../x", "<script>"):
        r = client.get("/", params={"disease": bad})
        assert r.status_code == 301, bad
        assert r.headers["location"] == "/", bad


def test_an_id_with_no_slug_keeps_todays_page(addresses, client):
    r = client.get("/?disease=MONDO_9999999&tab=trials")
    assert r.status_code == 200
    assert r.text == _page_with_setting_off(client, "/?disease=MONDO_9999999&tab=trials")
    assert '<link rel="canonical" href="http://testserver/?disease=MONDO_9999999">' in r.text


def test_the_home_page_and_guide_are_not_redirected(addresses, client):
    assert client.get("/").status_code == 200
    assert client.get("/?guide=1").status_code == 200
    assert client.get("/?disease=").status_code == 200


def test_the_api_is_not_touched(addresses, client):
    assert client.get("/api/version").status_code == 200
    assert client.get("/robots.txt").status_code == 200


# ------------------------------------------------------- the setting

def _page_with_setting_off(client, url):
    import os
    saved = os.environ.pop(SETTING, None)
    try:
        return client.get(url).text
    finally:
        if saved is not None:
            os.environ[SETTING] = saved


@pytest.mark.parametrize("value", [None, "", "0", "off", "false", "no", "banana"])
def test_setting_off_means_no_change_at_all(addresses, client, monkeypatch, value):
    if value is None:
        monkeypatch.delenv(SETTING, raising=False)
    else:
        monkeypatch.setenv(SETTING, value)
    for url in ("/?disease=MONDO_0015924", "/?disease=MONDO_0015924&tab=trials&order=az",
                "/?disease=EFO_0004352", "/?disease=nonsense"):
        r = client.get(url)
        assert r.status_code == 200, url
        assert "location" not in r.headers, url


def test_setting_off_page_is_byte_for_byte_the_old_page(addresses, client, monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)
    r = client.get("/?disease=MONDO_0015924&tab=trials")
    expected = api._with_canonical(
        site_chrome.with_home_chrome(  # HP-1 (MAIN 8): the one header and footer, with the footer's facts
            api._with_og_title(api.PAGE.read_text(encoding="utf-8"), api._og_title("MONDO_0015924")),
            **api._index_extras()),
        "http://testserver", "MONDO_0015924")
    assert r.text == expected


def test_setting_off_never_reads_the_addresses_file(client, monkeypatch, tmp_path):
    monkeypatch.delenv(SETTING, raising=False)
    monkeypatch.setattr(api, "ADDRESSES_FILE", tmp_path / "missing.json")
    api._addresses.cache_clear()
    assert client.get("/?disease=MONDO_0015924").status_code == 200


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "on", "yes", " 1 "])
def test_setting_on_values(addresses, client, monkeypatch, value):
    monkeypatch.setenv(SETTING, value)
    assert client.get("/?disease=MONDO_0015924").status_code == 301


def test_the_setting_is_off_by_default_in_the_running_app(monkeypatch):
    monkeypatch.delenv(SETTING, raising=False)
    assert api._redirects_on() is False


def test_setting_on_with_a_missing_or_broken_file_changes_nothing(client, monkeypatch, tmp_path):
    monkeypatch.setenv(SETTING, "1")
    for content in (None, "not json", '{"slugs": 5}'):
        path = tmp_path / "a.json"
        if content is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(content)
        monkeypatch.setattr(api, "ADDRESSES_FILE", path)
        api._addresses.cache_clear()
        r = client.get("/?disease=MONDO_0015924")
        assert r.status_code == 200
    api._addresses.cache_clear()


# ------------------------------------------- the P2 copy as source

def test_the_p2_copy_is_read_as_a_source(tmp_path):
    import sqlite3
    db = tmp_path / "moonlight_ot.sqlite"
    con = sqlite3.connect(db)
    con.execute("create table disease(id text primary key, name text, therapeutic_areas text)")
    con.executemany("insert into disease values (?,?,?)", [
        ("MONDO_1", "Sjögren syndrome", json.dumps(["MONDO_0005151"])),
        ("EFO_1", "mortality", json.dumps([MEASUREMENT_AREA])),
        ("MONDO_2", "no groups", None),
    ])
    con.commit()
    con.close()
    got = ba.build_addresses(ba.read_source(db))
    assert got["slugs"] == {"MONDO_1": "sjogren-syndrome", "MONDO_2": "no-groups"}
    assert got["measurements"] == ["EFO_1"]
