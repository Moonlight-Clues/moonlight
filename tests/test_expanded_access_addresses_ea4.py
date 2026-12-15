"""Ticket EA4. Two more addresses for the expanded access list page, behind EXPANDED_ACCESS_ENABLED.

EXAMPLE (each line below is a test; saved files only, no network):
- On: /expanded-access/<department> answers 301 to /expanded-access#<department>, for each section the list page
  draws (its departments with a record, and Other when it has records).
- On: a department with no section, a name that is no department, and a name in other letters all answer 404.
- On: /expandedaccess answers 301 to /expanded-access.
- Off: every one of those addresses answers the plain 404 of an address the site never had, as before.
- Neither address is in the sitemap.
"""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_expanded_access_ea1 as ea1  # noqa: E402  (its test site and its helpers)

from moonlight import api, departments as dep, expanded_access as ea, expanded_access_page as eap  # noqa: E402

pytestmark = ea1.pytestmark if hasattr(ea1, "pytestmark") else []
site = ea1.site
on = ea1.on
ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture
def placed(monkeypatch):
    """The list page with every decided disease page in the first department only: that department and Other have
    a section, the other fifteen departments have none."""
    data = ea.current()
    slugs = [d.slug for d in dep.departments()]
    ids = sorted({d for e in data.entries for d in e.disease_ids})
    shown = ea1._site(data, {d: (d.lower().replace("_", "-"), f"name of {d}") for d in ids},
                      {d: (slugs[0],) for d in ids})
    monkeypatch.setattr(api, "_ea_site", lambda data: shown)
    drawn = [slug for slug, _, _ in eap.sections(data, shown)]
    assert drawn == [slugs[0], eap.OTHER_SLUG]  # the example needs both kinds of section
    return {"drawn": drawn, "empty": slugs[1:]}


def _plain_404(site, path):
    never = site.get("/never-had-this-address")
    answer = site.get(path)
    assert answer.status_code == 404 == never.status_code, path
    assert answer.content == never.content, path


# ---------------------------------------------------------------- switch on

def test_on_each_drawn_department_answers_301_to_its_section(site, on, placed):
    for slug in placed["drawn"]:
        answer = site.get(f"/expanded-access/{slug}")
        assert answer.status_code == 301, slug
        assert answer.headers["location"] == f"/expanded-access#{slug}", slug


def test_on_every_drawn_section_of_the_real_list_page_is_one_address(site, on, monkeypatch):
    """With every decided page listed and placed (EA1's example site), each section the page draws has its address,
    and the anchor is an id on the page itself."""
    data = ea.current()
    shown = ea1._listed_site(data)
    monkeypatch.setattr(api, "_ea_site", lambda data: shown)
    drawn = [slug for slug, _, _ in eap.sections(data, shown)]
    assert len(drawn) > 2
    page = site.get("/expanded-access").text
    for slug in drawn:
        answer = site.get(f"/expanded-access/{slug}")
        assert (answer.status_code, answer.headers["location"]) == (301, f"/expanded-access#{slug}")
        assert f'<section class="ea-sec" id="{slug}"' in page, slug


def test_on_a_department_with_no_section_is_a_404(site, on, placed):
    assert placed["empty"]
    for slug in placed["empty"]:
        _plain_404(site, f"/expanded-access/{slug}")


def test_on_other_with_no_records_under_it_is_a_404(site, on, monkeypatch):
    data = ea.current()
    shown = ea1._listed_site(data)
    monkeypatch.setattr(api, "_ea_site", lambda data: shown)
    monkeypatch.setattr(eap, "sections", lambda data, site: [("cardiology", "Cardiology", [])])
    _plain_404(site, f"/expanded-access/{eap.OTHER_SLUG}")
    assert site.get("/expanded-access/cardiology").status_code == 301


@pytest.mark.parametrize("name", ["no-such-department", "Other", "OTHER", "expanded-access", "%20", "other%23x"])
def test_on_any_other_name_is_a_404(site, on, placed, name):
    _plain_404(site, f"/expanded-access/{name}")


def test_on_a_department_name_in_other_letters_is_a_404(site, on, placed):
    _plain_404(site, f"/expanded-access/{placed['drawn'][0].upper()}")


def test_on_the_short_address_answers_301_to_the_list_page(site, on):
    answer = site.get("/expandedaccess")
    assert answer.status_code == 301 and answer.headers["location"] == "/expanded-access"
    assert site.get(answer.headers["location"]).status_code == 200


def test_on_the_redirects_keep_the_canonical_host(site, on, placed, monkeypatch):
    monkeypatch.setenv("CANONICAL_HOST", "moonlightclues.com")
    host = {"host": "moonlightclues.com"}
    assert site.get("/expandedaccess", headers=host).headers["location"] == "https://moonlightclues.com/expanded-access"
    slug = placed["drawn"][0]
    assert site.get(f"/expanded-access/{slug}", headers=host).headers["location"] == \
        f"https://moonlightclues.com/expanded-access#{slug}"


# ---------------------------------------------------------------- switch off

@pytest.mark.parametrize("path", ["/expandedaccess", "/expanded-access/other", "/expanded-access/no-such-department"])
def test_off_every_new_address_is_the_plain_404(site, path, monkeypatch):
    monkeypatch.delenv(ea.SETTING, raising=False)
    _plain_404(site, path)


def test_off_a_department_address_is_the_plain_404(site, monkeypatch):
    monkeypatch.delenv(ea.SETTING, raising=False)
    for slug in [d.slug for d in dep.departments()]:
        _plain_404(site, f"/expanded-access/{slug}")


def test_off_nothing_is_read(site, monkeypatch):
    monkeypatch.delenv(ea.SETTING, raising=False)
    monkeypatch.setattr(ea, "current", lambda: pytest.fail("expanded access data read with the switch off"))
    for path in ("/expandedaccess", "/expanded-access/other"):
        assert site.get(path).status_code == 404


# ---------------------------------------------------------------- not in the sitemap

def test_neither_address_is_in_the_sitemap():
    source = (ROOT / "moonlight" / "api.py").read_text(encoding="utf-8")
    start = source.index("EXPANDED_ACCESS_SHORT =")
    assert "sitemap" not in source[start:source.index("# Ticket TRIALS1.", start)].lower()
    sitemap = (ROOT / "scripts" / "build_sitemap.py").read_text(encoding="utf-8").lower()
    for word in ("expandedaccess", "expanded-access", "expanded_access"):
        assert word not in sitemap
