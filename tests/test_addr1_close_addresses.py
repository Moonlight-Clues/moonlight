"""Ticket ADDR1 (MAIN 15). A wrong-but-close address 301s to the page it meant,
and only when that page exists.

- /obstetrics-and-gynaecology -> /obstetrics-gynaecology, and the same for every
  department whose name is written with "and" (from departments.json).
- /departments/<slug> -> /<slug> for a real department.
- /diseases/<slug> -> /disease/<slug>, and the same for medicines and proteins.
  A letter page (/diseases/a, /proteins/b, /diseases/0-9) stays as it is.

The query string stays. A missing target stays the 404 it is today. A switch
that is off stays a plain 404: no redirect into a page behind it.

The plural entity addresses join BOT3's limited paths. The 301 itself is never
counted and never answered 429. Department addresses are not entity pages, so
they stay unlimited. No network.
"""

import pytest
from fastapi.testclient import TestClient

from moonlight import api, department_pages, departments, disease_index, doctor_view, page_limit, protein_shape

QUERY = "tab=approved&order=az&q=a%20b"
AND_FORMS = {
    "nephrology-and-urology": "nephrology-urology",
    "endocrinology-and-metabolism": "endocrinology-metabolism",
    "gastroenterology-and-hepatology": "gastroenterology-hepatology",
    "rheumatology-and-orthopaedics": "rheumatology-orthopaedics",
    "obstetrics-and-gynaecology": "obstetrics-gynaecology",
    "ear-nose-and-throat": "ear-nose-throat",
}


class Shelf:
    """by_slug for the slugs a test says exist. Nothing else."""

    def __init__(self, slugs):
        self.record = {"release": "26.12"}
        self.slugs = set(slugs)

    def by_slug(self, slug):
        if slug in self.slugs:
            return {"slug": slug}
        return None


def _index(*pairs):
    rows = [{"slug": slug, "name": name, "also_called": []} for slug, name in pairs]
    return disease_index.Index(rows, "26.12")


def _view():
    return doctor_view.build(
        (doctor_view.Listed("D1", "x", "x", 0),), {"D1": ()}, {}, "26.12", "2026-12-07",
        departments.departments(), {})


def _ip(n=8):
    return {"X-Forwarded-For": f"203.0.113.{n}", "User-Agent": "Mozilla/5.0 Firefox/120.0"}


def _plain_404(answer):
    assert answer.status_code == 404 and answer.json() == {"detail": "Not Found"}
    assert "location" not in answer.headers


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("CANONICAL_HOST", raising=False)
    monkeypatch.delenv(page_limit.SETTING, raising=False)
    monkeypatch.delenv(departments.SETTING, raising=False)
    monkeypatch.delenv(api.MEDICINE_PAGES_SETTING, raising=False)
    monkeypatch.delenv(protein_shape.SETTING, raising=False)
    page_limit.forget()
    yield TestClient(api.app, follow_redirects=False)
    page_limit.forget()


def _doctor_on(monkeypatch):
    monkeypatch.setenv(departments.SETTING, "1")
    view = _view()
    monkeypatch.setattr(doctor_view, "current", lambda *args, **kwargs: view)
    return view


# ---------------------------------------------------------------- departments


def test_and_spellings_are_the_department_names_written_with_and():
    assert department_pages.and_spellings() == AND_FORMS
    named = {dept.slug: dept.name for dept in departments.departments()}
    for written, real in AND_FORMS.items():
        assert " and " in named[real].lower()
        assert written != real
    for dept in departments.departments():
        if " and " in dept.name.lower():
            assert dept.slug in AND_FORMS.values()


def test_and_forms_are_registered_once_and_clash_with_nothing():
    ours = {"/" + written for written in AND_FORMS}
    seen = {}
    for route in api.app.routes:
        path = getattr(route, "path", "")
        if path in ours:
            seen.setdefault(path, []).append(route)
    assert set(seen) == ours and all(len(found) == 1 for found in seen.values())
    clean = {"/" + slug for slug in department_pages.clean_slugs()}
    short = {"/" + name for name in department_pages.SHORT_NAMES}
    assert not (ours & clean) and not (ours & short)


@pytest.mark.parametrize("written, real", sorted(AND_FORMS.items()))
def test_an_and_form_301s_to_the_department_and_keeps_the_query(monkeypatch, client, written, real):
    _doctor_on(monkeypatch)
    answer = client.get(f"/{written}?{QUERY}")
    assert answer.status_code == 301
    assert answer.headers["location"] == f"/{real}?{QUERY}"


def test_the_traffic_example_is_obstetrics_and_gynaecology(monkeypatch, client):
    _doctor_on(monkeypatch)
    answer = client.get("/obstetrics-and-gynaecology?letter=C")
    assert answer.status_code == 301
    assert answer.headers["location"] == "/obstetrics-gynaecology?letter=C"
    assert client.get("/obstetrics-gynaecology").status_code == 200


def test_an_and_form_with_no_query_has_no_question_mark(monkeypatch, client):
    _doctor_on(monkeypatch)
    answer = client.get("/ear-nose-and-throat")
    assert answer.status_code == 301
    assert answer.headers["location"] == "/ear-nose-throat"


def test_a_name_without_and_gets_no_and_form(client):
    """Infectious diseases has no "and", so that spelling was never an address."""
    _plain_404(client.get("/infectious-and-diseases"))


def test_and_form_stays_plain_404_when_doctor_view_is_off(client):
    _plain_404(client.get(f"/obstetrics-and-gynaecology?{QUERY}"))


def test_and_form_stays_plain_404_when_the_department_page_is_missing(monkeypatch, client):
    monkeypatch.setenv(departments.SETTING, "1")
    view = _view()
    empty = doctor_view.View(view.index, {}, view.release, view.checked)
    monkeypatch.setattr(doctor_view, "current", lambda *args, **kwargs: empty)
    _plain_404(client.get("/obstetrics-and-gynaecology?letter=C"))


def test_departments_slug_301s_and_keeps_the_whole_query(monkeypatch, client):
    _doctor_on(monkeypatch)
    answer = client.get(f"/departments/cardiology?{QUERY}")
    assert answer.status_code == 301
    assert answer.headers["location"] == f"/cardiology?{QUERY}"


def test_an_unknown_department_slug_stays_404(monkeypatch, client):
    _doctor_on(monkeypatch)
    answer = client.get("/departments/no-such-department?letter=A")
    assert answer.status_code == 404 and "location" not in answer.headers


def test_departments_slug_stays_plain_404_when_doctor_view_is_off(client):
    _plain_404(client.get("/departments/cardiology?letter=A"))


def test_a_department_redirect_is_never_counted(monkeypatch, client):
    _doctor_on(monkeypatch)
    monkeypatch.setenv(page_limit.SETTING, "1")
    for _ in range(page_limit.MAX_AN_HOUR):
        assert page_limit.take("203.0.113.8") is None
    answer = client.get("/obstetrics-and-gynaecology?letter=A", headers=_ip())
    assert answer.status_code == 301
    assert page_limit.count("203.0.113.8") == page_limit.MAX_AN_HOUR
    again = client.get("/departments/cardiology?letter=A", headers=_ip())
    assert again.status_code == 301
    assert page_limit.count("203.0.113.8") == page_limit.MAX_AN_HOUR


# ---------------------------------------------------------------- diseases, medicines, proteins


def _entity_pages(monkeypatch):
    monkeypatch.setattr(api, "_pages", Shelf({
        "epithelioid-sarcoma", "asthma", "a", "0-9", "search", "z"}))
    monkeypatch.setattr(api, "_index", _index(
        ("asthma", "Asthma"), ("22q11", "22q11.2 deletion syndrome")))
    monkeypatch.setattr(api, "_medicines", Shelf({"aspirin", "z", "search"}))
    monkeypatch.setattr(api, "_medicine_index", _index(("aspirin", "Aspirin")))
    monkeypatch.setattr(api, "_proteins", Shelf({"smarcb1", "s", "search"}))
    monkeypatch.setattr(api, "_protein_index", _index(
        ("smarcb1", "SMARCB1"), ("braf", "BRAF")))
    monkeypatch.setenv(api.MEDICINE_PAGES_SETTING, "1")
    monkeypatch.setenv(protein_shape.SETTING, "1")


@pytest.mark.parametrize("wrong, right", [
    ("/diseases/epithelioid-sarcoma", "/disease/epithelioid-sarcoma"),
    ("/medicines/aspirin", "/medicine/aspirin"),
    ("/proteins/smarcb1", "/protein/smarcb1"),
])
def test_a_plural_slug_301s_to_the_entity_and_keeps_the_query(monkeypatch, client, wrong, right):
    _entity_pages(monkeypatch)
    answer = client.get(f"{wrong}?{QUERY}")
    assert answer.status_code == 301
    assert answer.headers["location"] == f"{right}?{QUERY}"


def test_a_plural_slug_with_no_query_has_no_question_mark(monkeypatch, client):
    _entity_pages(monkeypatch)
    answer = client.get("/proteins/smarcb1")
    assert answer.status_code == 301
    assert answer.headers["location"] == "/protein/smarcb1"


@pytest.mark.parametrize("path", [
    "/diseases/no-such-disease-addr1",
    "/medicines/no-such-medicine-addr1",
    "/proteins/no-such-protein-addr1",
])
def test_a_missing_entity_stays_404(monkeypatch, client, path):
    _entity_pages(monkeypatch)
    answer = client.get(path + "?tab=approved")
    assert answer.status_code == 404 and "location" not in answer.headers


def test_a_disease_404_stays_the_not_found_page_when_pages_are_missing(monkeypatch, client):
    monkeypatch.setattr(api, "_pages", None)
    monkeypatch.setattr(api, "_index", _index(("asthma", "Asthma")))
    answer = client.get("/diseases/epithelioid-sarcoma")
    assert answer.status_code == 404 and "location" not in answer.headers


@pytest.mark.parametrize("path, location", [
    ("/diseases/a", None),
    ("/diseases/A?tab=approved", "/diseases/a"),
    ("/diseases/0-9", None),
    ("/diseases/z", "404"),
    ("/medicines/a", None),
    ("/medicines/A?tab=approved", "/medicines/a"),
    ("/medicines/z", "404"),
    ("/proteins/b", None),
    ("/proteins/B?tab=shape", "/proteins/b"),
    ("/proteins/s", None),
])
def test_letter_pages_stay_as_they_are(monkeypatch, client, path, location):
    """A letter page is never sent to an entity page, even when that slug exists
    (disease "a" and "0-9" and "z", medicine "z", protein "s"). A capital letter
    still 301s to the small letter, and the query string stays dropped, as today."""
    _entity_pages(monkeypatch)
    answer = client.get(path)
    if location is None:
        assert answer.status_code == 200, path
        assert "location" not in answer.headers
    elif location == "404":
        # A letter with no names is the not-found page today, and stays that way
        # even when an entity page uses that one letter as its slug.
        assert answer.status_code == 404 and "location" not in answer.headers, path
    else:
        assert answer.status_code == 301 and answer.headers["location"] == location, path


def test_search_stays_the_search_page(monkeypatch, client):
    _entity_pages(monkeypatch)
    for path in ("/diseases/search?q=sarcoma", "/medicines/search?q=aspirin", "/proteins/search?q=smarcb1"):
        answer = client.get(path)
        assert answer.status_code == 200 and "location" not in answer.headers, path


def test_medicine_switch_off_does_not_redirect(monkeypatch, client):
    _entity_pages(monkeypatch)
    monkeypatch.delenv(api.MEDICINE_PAGES_SETTING, raising=False)
    _plain_404(client.get(f"/medicines/aspirin?{QUERY}"))
    _plain_404(client.get("/medicines/a"))


def test_protein_switch_off_does_not_redirect(monkeypatch, client):
    _entity_pages(monkeypatch)
    monkeypatch.delenv(protein_shape.SETTING, raising=False)
    _plain_404(client.get(f"/proteins/smarcb1?{QUERY}"))
    _plain_404(client.get("/proteins/b"))


# ---------------------------------------------------------------- BOT3


@pytest.mark.parametrize("path", [
    "/diseases/epithelioid-sarcoma", "/medicines/aspirin", "/proteins/smarcb1",
    "/diseases/no-such-disease-addr1",
])
def test_plural_entity_paths_are_limited(path):
    assert page_limit.limited_path(path)


@pytest.mark.parametrize("path", [
    "/diseases", "/diseases/a", "/diseases/A", "/diseases/0-9", "/diseases/search",
    "/medicines/a", "/medicines/0-9", "/proteins", "/proteins/b", "/proteins/search",
    "/obstetrics-and-gynaecology", "/departments/cardiology", "/departments",
    "/diseasex",
])
def test_letter_pages_and_departments_are_not_limited(path):
    assert not page_limit.limited_path(path)


def test_a_close_redirect_is_never_counted_or_rate_limited(monkeypatch, client):
    _entity_pages(monkeypatch)
    monkeypatch.setenv(page_limit.SETTING, "1")
    for _ in range(page_limit.MAX_AN_HOUR):
        assert page_limit.take("203.0.113.8") is None
    for path, location in (
            ("/diseases/epithelioid-sarcoma?tab=approved", "/disease/epithelioid-sarcoma?tab=approved"),
            ("/medicines/aspirin?tab=approved", "/medicine/aspirin?tab=approved"),
            ("/proteins/smarcb1?tab=shape", "/protein/smarcb1?tab=shape")):
        answer = client.get(path, headers=_ip())
        assert answer.status_code == 301 and answer.headers["location"] == location, path
    assert page_limit.count("203.0.113.8") == page_limit.MAX_AN_HOUR


def test_a_missing_plural_entity_is_counted_and_can_be_limited(monkeypatch, client):
    _entity_pages(monkeypatch)
    monkeypatch.setenv(page_limit.SETTING, "1")
    answer = client.get("/diseases/no-such-disease-addr1", headers=_ip())
    assert answer.status_code == 404
    assert page_limit.count("203.0.113.8") == 1
    for _ in range(page_limit.MAX_AN_HOUR - 1):
        assert page_limit.take("203.0.113.8") is None
    blocked = client.get("/medicines/no-such-medicine-addr1", headers=_ip())
    assert blocked.status_code == 429 and blocked.content == b""
    assert "retry-after" in blocked.headers


def test_a_letter_page_is_not_counted_even_over_the_limit(monkeypatch, client):
    _entity_pages(monkeypatch)
    monkeypatch.setenv(page_limit.SETTING, "1")
    for _ in range(page_limit.MAX_AN_HOUR):
        page_limit.take("203.0.113.8")
    answer = client.get("/diseases/a", headers=_ip())
    assert answer.status_code == 200
    assert page_limit.count("203.0.113.8") == page_limit.MAX_AN_HOUR


def test_switch_off_plural_is_plain_404_and_still_a_limited_path(monkeypatch, client):
    """No redirect into a page behind a switch. The path is still an entity path, so a
    visit that does not redirect is counted, the same way /protein/<slug> is today."""
    _entity_pages(monkeypatch)
    monkeypatch.delenv(protein_shape.SETTING, raising=False)
    monkeypatch.setenv(page_limit.SETTING, "1")
    answer = client.get("/proteins/smarcb1?tab=shape", headers=_ip(4))
    _plain_404(answer)
    assert page_limit.count("203.0.113.4") == 1
