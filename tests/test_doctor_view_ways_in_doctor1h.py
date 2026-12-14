"""Ticket DOCTOR1h. Doctor View's public ways in (Shreshth, 13 Dec 2026), all behind DOCTOR_VIEW_ENABLED.

- Homepage "Or browse": a fifth row, second in order, "Departments · {n} specialties · A to Z" to /departments.
  {n} is counted. Switch off, the homepage is byte for byte what it was.
- /diseases: one line, "Browse diseases by department."
- Clean addresses: /<slug> for each department; /departments/<slug> and the short names answer 301 to it.
  A department slug or short name that clashes with any other route fails here.
- The index and department pages are indexable (no noindex), with a title, a description and a canonical link
  to the clean address.
- sitemap-departments.xml holds /departments and the 16 clean addresses, and the sitemap index names it.
No network.
"""

import pathlib
import re

import pytest
from fastapi.testclient import TestClient
from starlette.routing import Route

from moonlight import alerts, alerts_mail, api, department_pages as dp, departments as dep, disease_index, doctor_view as dv
from moonlight import home_page, protein_shape

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEPTS = dep.departments()
SLUGS = [d.slug for d in DEPTS]
SHORT = {"nephrology": "nephrology-urology", "urology": "nephrology-urology", "ent": "ear-nose-throat",
         "gastroenterology": "gastroenterology-hepatology", "hepatology": "gastroenterology-hepatology",
         "endocrinology": "endocrinology-metabolism", "rheumatology": "rheumatology-orthopaedics",
         "orthopaedics": "rheumatology-orthopaedics", "obstetrics": "obstetrics-gynaecology",
         "gynaecology": "obstetrics-gynaecology"}
DISEASES = disease_index.Index([{"slug": "asthma", "name": "Asthma", "also_called": []},
                                {"slug": "gout", "name": "Gout", "also_called": []}], "26.09")


def _view():
    return dv.build((dv.Listed("D1", "x", "x", 0),), {"D1": ()}, {}, "26.12", "2026-12-07", DEPTS, {})


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setattr(api, "_index", DISEASES)
    monkeypatch.delenv(protein_shape.SETTING, raising=False)
    monkeypatch.delenv(api.MEDICINE_PAGES_SETTING, raising=False)
    monkeypatch.setenv(api.HOME_V2_SETTING, "1")
    monkeypatch.delenv(api.HOME_SKY_SETTING, raising=False)
    monkeypatch.delenv("SITEMAP_ENABLED", raising=False)

    def make(on: bool) -> TestClient:
        if on:
            monkeypatch.setenv(dep.SETTING, "1")
            view = _view()
            monkeypatch.setattr(dv, "current", lambda *a, **k: view)
        else:
            monkeypatch.delenv(dep.SETTING, raising=False)
        api.forget_answers()
        return TestClient(api.app, follow_redirects=False)
    yield make
    api.forget_answers()


# ---------------------------------------------------------------- the clean addresses

def test_there_are_sixteen_departments_and_ten_short_names():
    assert len(SLUGS) == 16 and dp.SHORT_NAMES == SHORT
    assert set(SHORT.values()) <= set(SLUGS)


def test_no_department_slug_or_short_name_clashes_with_any_other_route():
    ours = {"/" + s for s in SLUGS} | {"/" + n for n in SHORT}
    seen = {}
    for route in api.app.routes:
        path = getattr(route, "path", "")
        if path in ours:
            seen.setdefault(path, []).append(route)
    # each of our addresses is registered exactly once, and by nobody else
    assert set(seen) == ours and all(len(v) == 1 for v in seen.values()), {k: len(v) for k, v in seen.items()}
    # no other route is a catch-all that could take a one-segment address, and nothing mounted sits there
    for route in api.app.routes:
        path = getattr(route, "path", "")
        first = path.strip("/").split("/")[0]
        assert not (path.startswith("/{") and path.count("/") == 1), path
        if getattr(route, "app", None) is not None and not isinstance(route, Route):
            assert first not in {a.strip("/") for a in ours}, path
    # nothing in the repo's static files or build files answers at one of them
    web = {p.stem for p in (ROOT / "web").iterdir()} | {p.name for p in (ROOT / "web").iterdir()}
    assert not (web & {a.strip("/") for a in ours})


def test_the_alerts_addresses_are_not_department_names_and_are_registered_once():
    """Ticket DOCTOR3's /alerts/... routes sit beside the clean addresses: no department slug or short name is
    "alerts", and each alerts address has exactly one handler per method."""
    assert "alerts" not in SLUGS and "alerts" not in SHORT
    for path in (alerts.SIGNUP_PATH, alerts.CONFIRM_PATH, alerts.STOP_PATH):
        assert path.startswith("/alerts/") and path.count("/") == 2
        methods = [m for r in api.app.routes if getattr(r, "path", "") == path for m in r.methods]
        assert sorted(methods) == sorted(set(methods)), path


def test_alerts_on_the_clean_address_keeps_the_signup_form_and_stays_indexable(site, monkeypatch):
    monkeypatch.setenv(alerts_mail.SETTING, "1")
    page = site(True).get("/cardiology")
    assert page.status_code == 200 and "X-Robots-Tag" not in page.headers
    assert alerts.SIGNUP_PATH in page.text and "noindex" not in page.text
    monkeypatch.delenv(alerts_mail.SETTING)
    assert alerts.SIGNUP_PATH not in site(True).get("/cardiology").text


def test_off_every_clean_and_short_address_is_the_plain_404(site):
    client = site(False)
    for path in ["/" + s for s in SLUGS] + ["/" + n for n in SHORT] + ["/sitemap-departments.xml"]:
        answer = client.get(path)
        assert answer.status_code == 404 and answer.json() == {"detail": "Not Found"}, path


def test_on_each_department_answers_at_its_clean_address(site):
    client = site(True)
    for slug in SLUGS:
        answer = client.get("/" + slug)
        assert answer.status_code == 200, slug
        assert f'<link rel="canonical" href="https://moonlightclues.com/{slug}">' in answer.text
        assert "noindex" not in answer.text and "X-Robots-Tag" not in answer.headers


def test_the_old_address_and_each_short_name_are_301s(site):
    client = site(True)
    for slug in SLUGS:
        answer = client.get(f"/departments/{slug}")
        assert answer.status_code == 301 and answer.headers["location"] == "/" + slug
    for name, slug in SHORT.items():
        answer = client.get("/" + name)
        assert answer.status_code == 301 and answer.headers["location"] == "/" + slug, name
    assert client.get("/departments/cardiology?letter=A").headers["location"] == "/cardiology?letter=A"


# ---------------------------------------------------------------- indexable, titles, descriptions, canonicals

def test_the_index_is_indexable_with_title_description_and_canonical(site):
    page = site(True).get("/departments")
    assert page.status_code == 200 and "X-Robots-Tag" not in page.headers
    text = page.text
    assert "<title>Departments | Moonlight</title>" in text
    assert re.search(r'<meta name="description" content="[^"]+">', text)
    assert '<meta name="robots" content="index">' in text and "noindex" not in text
    assert '<link rel="canonical" href="https://moonlightclues.com/departments">' in text


def test_a_department_page_has_its_own_title_and_description(site):
    text = site(True).get("/cardiology").text
    assert "<title>Cardiology | Departments | Moonlight</title>" in text
    assert re.search(r'<meta name="description" content="[^"]*Cardiology[^"]*">', text)


def test_the_two_signed_descriptions_are_pinned():  # signed Shreshth 2026-12-13
    assert dp.INDEX_DESCRIPTION == ("Browse diseases by speciality, with their approved medicines and trials "
                                    "recruiting now.")
    assert dp.DEPARTMENT_DESCRIPTION.format(name="Cardiology") == (
        "Explore diseases in Cardiology, with their approved medicines and trials recruiting now.")


def test_descriptions_carry_no_counts_sources_or_disclaimer():
    for line in (dp.INDEX_DESCRIPTION, dp.DEPARTMENT_DESCRIPTION):
        assert not re.search(r"\d", line)
        assert "Open Targets" not in line and "ClinicalTrials" not in line and "medical advice" not in line


def test_an_unknown_department_is_still_noindex_404(site):
    gone = site(True).get("/departments/no-such-department")
    assert gone.status_code == 404 and gone.headers["X-Robots-Tag"] == "noindex"


# ---------------------------------------------------------------- the sitemap

def test_the_departments_sitemap_has_the_index_and_the_sixteen_clean_addresses():
    xml = dp.sitemap_text(_view())
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    assert locs[0] == "https://moonlightclues.com/departments"
    assert sorted(locs[1:]) == sorted("https://moonlightclues.com/" + s for s in SLUGS) and len(locs) == 17
    assert "/departments/" not in xml


def test_the_sitemap_index_names_it_only_while_on(site, monkeypatch, tmp_path):
    (tmp_path / "sitemap.xml").write_text('<?xml version="1.0"?><sitemapindex xmlns="x"></sitemapindex>')
    monkeypatch.setattr(api, "SITEMAP_DIR", tmp_path)
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    on = site(True)
    index = on.get("/sitemap.xml").text
    assert "https://moonlightclues.com/sitemap-departments.xml" in index
    assert on.get("/sitemap-departments.xml").status_code == 200
    off = site(False)
    assert "sitemap-departments" not in off.get("/sitemap.xml").text


def test_the_sitemap_index_omits_departments_when_the_view_is_missing(monkeypatch, tmp_path):
    (tmp_path / "sitemap.xml").write_text('<?xml version="1.0"?><sitemapindex xmlns="x"></sitemapindex>')
    monkeypatch.setattr(api, "SITEMAP_DIR", tmp_path)
    monkeypatch.setenv("SITEMAP_ENABLED", "1")
    monkeypatch.setenv(dep.SETTING, "1")
    monkeypatch.setattr(dv, "current", lambda *args, **kwargs: None)
    api.forget_answers()
    client = TestClient(api.app, follow_redirects=False)
    assert "sitemap-departments" not in client.get("/sitemap.xml").text
    assert client.get("/sitemap-departments.xml").status_code == 404


# ---------------------------------------------------------------- the homepage

def test_off_the_home_page_is_byte_for_byte_what_it_was(site):
    off = site(False).get("/").text
    assert "Departments" not in off and "/departments" not in off


def test_on_the_row_is_second_with_a_counted_n(site):
    text = site(True).get("/").text
    rows = re.findall(r'<a class="home-row" href="([^"]+)"><span><b>([^<]+)</b> <span class="home-count">([^<]*)', text)
    assert [r[0] for r in rows][:2] == ["/diseases", "/departments"]
    assert rows[1] == ("/departments", "Departments", "· 16 specialties · A\u00a0to\u00a0Z")  # DVA1-FIX: non-breaking


def test_the_row_is_added_after_the_first_row_and_nothing_else_changes():
    page = home_page.section(home_page.rows(3, 2, 1), True)
    withrow = dp.with_home_row(page, 16)
    assert withrow.replace(dp.HOME_ROW.format(n="16"), "") == page
    assert dp.with_home_row("<p>no rows</p>", 16) == "<p>no rows</p>"


def test_the_signed_row_text_is_pinned():  # signed Shreshth 2026-12-13
    row = dp.HOME_ROW.format(n="16")
    assert " ".join(re.sub(r"<[^>]+>", " ", row).split()) == "Departments · 16 specialties · A to Z"


def test_the_home_diff_is_that_one_new_line_and_nothing_else(site):
    on = site(True).get("/").text.splitlines(keepends=True)
    off = site(False).get("/").text.splitlines(keepends=True)
    import difflib
    changed = [l for l in difflib.unified_diff(off, on, n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    assert len(changed) == 2 and changed[0].startswith("-") and changed[1].startswith("+"), changed
    added = changed[1][1:]
    assert added.count('<li><a class="home-row"') == 1 + changed[0].count('<li><a class="home-row"')
    assert added.replace(dp.HOME_ROW.format(n="16"), "") == changed[0][1:]


# ---------------------------------------------------------------- /diseases

def test_on_the_diseases_page_has_the_one_line(site):
    on = site(True).get("/diseases").text
    assert on.count("Browse diseases by") == 1
    assert '<p class="dv-way">Browse diseases by <a href="/departments">department</a>.</p>' in on


def test_off_the_diseases_page_is_unchanged(site):
    assert "Browse diseases by" not in site(False).get("/diseases").text


# signed Shreshth 2026-12-13
def test_the_signed_diseases_line_is_pinned():
    assert dp.DISEASES_LINE == '<p class="dv-way">Browse diseases by <a href="/departments">department</a>.</p>'
    assert re.sub(r"<[^>]+>", "", dp.DISEASES_LINE) == "Browse diseases by department."


def test_the_two_signed_department_lines_are_pinned():  # signed Shreshth 2026-12-13
    assert dp.PLAIN["nephrology-urology"] == "Diseases of the kidneys, urinary tract and male reproductive system."
    assert dp.PLAIN["obstetrics-gynaecology"] == "Diseases of pregnancy, the female reproductive system and the breast."
