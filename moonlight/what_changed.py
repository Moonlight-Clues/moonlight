"""Ticket CHG1. What changed, on a disease page and a medicine page, and the Atom feeds.
Ticket CHG2. "All changes" opens a page of those same lines. The Atom feeds stay.

The box and the feeds say the same lines. They are changes in Open Targets'
lists and in Moonlight's own corrections. They are not news of new approvals.

Open Targets lines come from moonlight/what_changed.json, written at build
time by scripts/build_changes.py (the previous release's per-page row ids
against the pages just built). Hand lines are read from corrections.json when
the page is drawn, so a new correction shows up without a new release.

UNSIGNED. Every sentence below is new and waits for Kashish's signature.
"""

import datetime
import html
import json
import re
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

HERE_NAME = "what_changed.json"
# The canonical host (the same address disease_page.SITE uses).
SITE = "https://moonlightclues.com"
ATOM = "http://www.w3.org/2005/Atom"
BOX_LINES = 5
NAME_CAP = 5
SITE_CAP = 100

# UNSIGNED.
TITLE = "What changed"
SENTENCE = ("These are changes in Open Targets' lists and in Moonlight's own corrections, "
            "not news of new approvals.")
# UNSIGNED. Under the title, after SENTENCE.
CAUTION = "A medicine no longer listed here has not necessarily lost an approval."
ALL_CHANGES = "All changes"
# "All changes" measures 19 px. 12.5 px of padding on each side makes a 44 px tap,
# and the same negative margin gives that padding back, as the footer does.
ALL_CHANGES_STYLE = "display:inline;min-height:0;padding:12.5px 0;margin:-12.5px 0"
# Ticket DA2 / DA1-04: at least 8 px between entries on /changes.
DA2_CSS = "body[data-page=changes] .about-text{margin:0 0 8px}"
# "Open Targets {to} compared with {from}: newly in trials for this disease: {names}."
# "Open Targets {to} compared with {from}: no longer in trials for this disease: {names}."
# "Open Targets {to} compared with {from}: newly listed as approved for this disease: {names}."
# "Open Targets {to} compared with {from}: no longer listed as approved for this disease: {names}."
# "Open Targets {to} compared with {from}: moved from approved to in trials for this disease: {names}."
# A medicine page uses "for: {diseases}" where a disease page says "for this disease".
# "and {n} more"
# "{date} · Changed by hand: {medicine}. {note}"

# Same-day order, then a hand line. The phrase is the disease page's.
# An Open Targets line has no date. A hand line keeps its own.
_DISEASE_KINDS = (
    (0, "added_trials", "newly in trials for this disease"),
    (1, "removed_trials", "no longer in trials for this disease"),
    (2, "added_approved", "newly listed as approved for this disease"),
    (3, "removed_approved", "no longer listed as approved for this disease"),
    (4, "moved_to_trials", "moved from approved to in trials for this disease"),
)
# The medicine page names diseases, so the phrase ends at "for".
_MEDICINE_KINDS = (
    (0, "added_trials", "newly in trials for"),
    (1, "removed_trials", "no longer in trials for"),
    (2, "added_approved", "newly listed as approved for"),
    (3, "removed_approved", "no longer listed as approved for"),
    (4, "moved_to_trials", "moved from approved to in trials for"),
)
_HAND_RANK = 5
_DAY = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_ID_NUMBER = re.compile(r"(\d+)$")

_document = None
_corrections = None
_names = None
_site_xml = None


def forget() -> None:
    """Drop the saved file, the corrections and the site feed. Tests use it."""
    global _document, _corrections, _names, _site_xml
    _document = _corrections = _names = _site_xml = None


def _path(name: str):
    import pathlib
    return pathlib.Path(__file__).resolve().parent / name


def empty_document() -> dict:
    return {"from_release": "", "to_release": "", "copy_built": "", "diseases": {}, "medicines": {}}


def load_document() -> dict:
    """The build file, or an empty document when it is not there yet."""
    global _document
    if _document is None:
        path = _path(HERE_NAME)
        try:
            _document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _document = empty_document()
    return _document


def load_corrections() -> list:
    global _corrections
    if _corrections is None:
        try:
            _corrections = json.loads(_path("corrections.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _corrections = []
    return _corrections


def _name_table() -> Dict[str, str]:
    global _names
    if _names is None:
        try:
            found = json.loads(_path("names.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            found = {}
        _names = found if isinstance(found, dict) else {}
    return _names


def medicine_label(medicine_id: str) -> str:
    """The name the corrections page shows, then NAME1's plain name when there is one."""
    raw = _name_table().get(medicine_id)
    if not isinstance(raw, str) or not raw.strip():
        return ""
    from moonlight import explain, medicine_names
    return medicine_names.shown(medicine_id, explain._display(raw.strip()))


def shown_day(iso: str) -> str:
    """The corrections page's date, "7 Dec 2026". "" when the text has no day."""
    from moonlight.disease_page import short_day
    return short_day(iso or "")


def day_of(iso: str) -> Optional[datetime.date]:
    found = _DAY.match(iso or "")
    if not found:
        return None
    year, month, day = (int(found.group(i)) for i in (1, 2, 3))
    try:
        return datetime.date(year, month, day)
    except ValueError:
        return None


def esc_text(text) -> str:
    """Text between tags. Apostrophes stay, so a fixed sentence is word for word."""
    return html.escape("" if text is None else str(text), quote=False)


def esc_attr(text) -> str:
    return xml_escape("" if text is None else str(text), {'"': "&quot;"})


def feed_link(href: str) -> str:
    """The head's link to this page's feed. "" when the page has no feed."""
    if not href:
        return ""
    return (f'<link rel="alternate" type="application/atom+xml" title="{esc_attr(TITLE)}" '
            f'href="{esc_attr(href)}">')


def medicine_list_name(name: str, medicine_id: str = "") -> str:
    """The spelling a disease page's own list prints for this medicine.

    That list stores explain._display, then NAME1's plain name. The box and the
    feed use that spelling as it is. "(+)-MENTHOL" stays "(+)-MENTHOL", because
    that is what the page prints. "ABOBOTULINUMTOXINA" is "Abobotulinumtoxina",
    the heading the disease page already prints.
    """
    from moonlight import explain, medicine_names
    return medicine_names.shown(medicine_id or "", explain._display(name or ""))


def disease_list_name(name: str, disease_id: str = "") -> str:
    """The spelling a medicine page's own list prints for this disease."""
    from moonlight.disease_page import display_name
    return display_name(disease_id or "", name or "")


def join_names(names: Sequence[str]) -> str:
    """Up to five names, A to Z, then "and {n} more"."""
    ordered = sorted((n.strip() for n in names if isinstance(n, str) and n.strip()),
                     key=lambda n: (n.casefold(), n))
    if len(ordered) <= NAME_CAP:
        return ", ".join(ordered)
    more = len(ordered) - NAME_CAP
    return ", ".join(ordered[:NAME_CAP]) + f" and {more} more"


def _first_map(pairs: Iterable[Sequence[str]]) -> Dict[str, str]:
    found: Dict[str, str] = {}
    for key, name in pairs:
        if key and name and key not in found:
            found[key] = name
    return found


def diff_names(old_pairs: Iterable[Sequence[str]], new_pairs: Iterable[Sequence[str]]) -> Tuple[List[str], List[str]]:
    """(added names, removed names). The same id is the same row, even if its name changed."""
    old, new = _first_map(old_pairs), _first_map(new_pairs)
    added = [new[key] for key in new.keys() - old.keys()]
    removed = [old[key] for key in old.keys() - new.keys()]
    return _ordered(added), _ordered(removed)


def list_changes(old_approved, old_trials, new_approved, new_trials, still_approved=(),
                 already_approved=None) -> dict:
    """Names that joined or left this page's own lists.

    A row still shown on the Approved tab (its own list, or a narrower, wider
    or no-regulator box) is not "no longer listed as approved". A row that was
    already on that tab in the previous release, in any of those boxes, is not
    "newly listed as approved". A row that left that tab and joined In trials
    is only the moved line, not both of the others.

    already_approved is every id that was on the Approved tab. None means the
    previous file recorded only the own list, so that list is all that is known.
    """
    old_a, old_t = _first_map(old_approved), _first_map(old_trials)
    new_a, new_t = _first_map(new_approved), _first_map(new_trials)
    still = set(still_approved or ())
    # The own list is always subtracted. already_approved also drops a name that
    # sat in a folded box, which an older row file may not have recorded.
    already = set() if already_approved is None else set(already_approved)
    removed_ids = [key for key in old_a.keys() - new_a.keys() if key not in still]
    added_trial_ids = list(new_t.keys() - old_t.keys())
    moved_ids = [key for key in removed_ids if key in set(added_trial_ids)]
    moved = set(moved_ids)
    found = {}
    added_approved = _ordered(new_a[key] for key in (new_a.keys() - old_a.keys()) - already)
    removed_approved = _ordered(old_a[key] for key in removed_ids if key not in moved)
    added_trials = _ordered(new_t[key] for key in added_trial_ids if key not in moved)
    removed_trials = _ordered(old_t[key] for key in old_t.keys() - new_t.keys())
    # The name it has now, on the In trials list.
    moved_names = _ordered(new_t[key] for key in moved_ids)
    if added_approved:
        found["added_approved"] = added_approved
    if removed_approved:
        found["removed_approved"] = removed_approved
    if added_trials:
        found["added_trials"] = added_trials
    if removed_trials:
        found["removed_trials"] = removed_trials
    if moved_names:
        found["moved_to_trials"] = moved_names
    return found


def _ordered(names: Iterable[str]) -> List[str]:
    return sorted((n.strip() for n in names if isinstance(n, str) and n.strip()),
                  key=lambda n: (n.casefold(), n))


def _card_name(card: dict) -> str:
    name = card.get("medicine") or card.get("name") or ""
    return str(name).strip() if isinstance(name, str) else ""


def _card_key(card: dict) -> str:
    ident = card.get("id")
    if isinstance(ident, str) and ident.strip():
        return ident.strip()
    name = _card_name(card)
    return "name:" + name.casefold() if name else ""


def _pairs(cards) -> List[Tuple[str, str]]:
    found: Dict[str, str] = {}
    for card in cards or []:
        if not isinstance(card, dict):
            continue
        key, name = _card_key(card), _card_name(card)
        if key and name and key not in found:
            found[key] = name
    return list(found.items())


def _medicine_pairs(cards) -> List[Tuple[str, str]]:
    """(id, the name the disease page's list prints). A card with no id keeps its name key."""
    found = []
    for key, name in _pairs(cards):
        medicine_id = "" if key.startswith("name:") else key
        found.append((key, medicine_list_name(name, medicine_id)))
    return found


def disease_tab_rows(facts: dict) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    """(approved, in trials): this page's own lists, not the narrower or wider boxes.

    Approved is the main list only. A medicine approved for a narrower disease,
    or for a wider group, sits in a folded box and is not this disease's own list.
    In trials is this disease's own list, the two folded boxes under it (still
    trials for this disease) and the ClinicalTrials.gov-only cards.
    """
    facts = facts or {}
    approved = _medicine_pairs(facts.get("approved"))
    trials = _medicine_pairs(list(facts.get("being_studied") or []) + list(facts.get("more_in_trials") or [])
                             + list(facts.get("new_in_trials") or []))
    only = facts.get("ctgov_only") if isinstance(facts.get("ctgov_only"), dict) else {}
    ctgov = []
    for key, name in _pairs(only.get("cards") if isinstance(only, dict) else []):
        ctgov.append(("ctgov:" + key, medicine_list_name(name)))
    return approved, trials + ctgov


def _medicine_approved_parts(row: dict):
    """(own list, the other rows on the Approved tab), or None when this page draws none.

    A short page draws neither list. On a full page the own list is the main list.
    The wider box, the no-regulator box and the supporting box (ticket SAFE8) are also on the Approved tab.
    """
    if not row or row.get("page") != "full":
        return None
    from moonlight import medicine_page
    diseases = row.get("diseases") or {}
    extra = row.get("extra") or {}
    main, wide = medicine_page.split_approved(diseases, extra.get("wide_groups"))
    rest = (list(wide) + list(medicine_page.no_regulator_rows(diseases))
            + list(medicine_page.supporting_rows(diseases)))
    return main, rest


def medicine_tab_rows(row: dict) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    """(approved, in trials): this page's own lists. A short page draws neither.

    Approved is the main list only. The wider-group box and the no-regulator box
    are not this medicine's own Approved list. In trials is the tab's own rows.
    """
    parts = _medicine_approved_parts(row)
    if parts is None:
        return [], []
    from moonlight import medicine_page
    main, _rest = parts
    diseases = row.get("diseases") or {}
    approved = []
    seen = set()
    for entry in main:
        ident = entry.get("disease_id")
        name = disease_list_name(medicine_page._disease_shown(entry), ident or "")
        if ident and name and ident not in seen:
            seen.add(ident)
            approved.append((ident, name))
    trials = []
    seen = set()
    for entry in medicine_page.trial_rows(diseases, main):
        ident = entry.get("disease_id")
        name = disease_list_name(medicine_page._disease_shown(entry), ident or "")
        if ident and name and ident not in seen:
            seen.add(ident)
            trials.append((ident, name))
    return approved, trials


def disease_approved_tab_ids(facts: dict) -> set:
    """Ids still drawn on this disease's Approved tab.

    The own list, the narrower box and the wider box. A medicine in one of
    those is not "no longer listed as approved". The own list (facts["approved"])
    already holds the main list, the no-regulator box and the red box.
    """
    facts = facts or {}
    ids = set()
    for box in ("approved", "narrower", "wider_group"):
        for key, _name in _pairs(facts.get(box)):
            ids.add(key)
    return ids


def disease_approved_tab_extra(facts: dict) -> List[Tuple[str, str]]:
    """Medicines on this disease's Approved tab that are not in its own list.

    The narrower box and the wider box. Stored beside the own list so the next
    comparison does not call a move out of that box "newly listed as approved".
    """
    facts = facts or {}
    seen = {key for key, _name in _pairs(facts.get("approved"))}
    found = []
    for box in ("narrower", "wider_group"):
        for key, name in _medicine_pairs(facts.get(box)):
            if key not in seen:
                seen.add(key)
                found.append((key, name))
    return found


def medicine_approved_tab_ids(row: dict) -> set:
    """Disease ids still drawn on this medicine's Approved tab.

    The own list, the wider box and the no-regulator box. A disease in one of
    those is not "no longer listed as approved".
    """
    parts = _medicine_approved_parts(row)
    if parts is None:
        return set()
    main, rest = parts
    return {entry["disease_id"] for entry in list(main) + list(rest) if entry.get("disease_id")}


def medicine_approved_tab_extra(row: dict) -> List[Tuple[str, str]]:
    """Diseases on this medicine's Approved tab that are not in its own list.

    The wider box and the no-regulator box. The same rows medicine_approved_tab_ids
    counts, minus the own list, so "newly listed" uses the same idea as "no longer listed".
    """
    parts = _medicine_approved_parts(row)
    if parts is None:
        return []
    _main, rest = parts
    found = []
    seen = set()
    from moonlight import medicine_page
    for entry in rest:
        ident = entry.get("disease_id")
        name = disease_list_name(medicine_page._disease_shown(entry), ident or "")
        if ident and name and ident not in seen:
            seen.add(ident)
            found.append((ident, name))
    return found


def medicine_shows_lists(row: dict) -> bool:
    """True when this medicine page draws an Approved list or an In trials list.

    A short page draws neither. A full page with nothing on the Approved tab
    (its own list, the wider box or the no-regulator box) and nothing on In trials
    shows no lists, so it gets no change lines.
    """
    if _medicine_approved_parts(row) is None:
        return False
    approved, trials = medicine_tab_rows(row)
    return bool(approved or trials or medicine_approved_tab_ids(row))


@dataclass(frozen=True)
class Line:
    day: datetime.date
    rank: int
    id_number: int
    text: str
    entry_id: str
    href: str
    page_path: str

    @property
    def sort_key(self):
        return (-self.day.toordinal(), self.rank, -self.id_number, self.text, self.entry_id)

    @property
    def updated(self) -> str:
        return self.day.isoformat() + "T00:00:00Z"


def _ot_lines(info: dict, from_release: str, to_release: str, copy_built: str, kind: str,
              page_id: str, page_path: str) -> List[Line]:
    """Open Targets lines carry no date. copy_built only orders them against a hand line."""
    day = day_of(copy_built)
    if day is None or not from_release or not to_release:
        return []
    show = disease_list_name if kind == "medicine" else medicine_list_name
    phrases = _MEDICINE_KINDS if kind == "medicine" else _DISEASE_KINDS
    lines = []
    for rank, key, phrase in phrases:
        names = [show(name) for name in (info.get(key) or []) if isinstance(name, str)]
        if not any(name.strip() for name in names):
            continue
        text = f"Open Targets {to_release} compared with {from_release}: {phrase}: {join_names(names)}."
        lines.append(Line(day, rank, 0, text, f"ot:{to_release}:{key}:{kind}:{page_id}", "", page_path))
    return lines


def _hand_line(entry: dict, page_path: str) -> Optional[Line]:
    note = entry.get("note")
    if not isinstance(note, str) or not note.strip():
        return None
    day = day_of(entry.get("date") or "")
    day_text = shown_day(entry.get("date") or "")
    label = medicine_label(entry.get("medicine_id") or "")
    if day is None or not day_text or not label:
        return None
    correction_id = entry.get("id") if isinstance(entry.get("id"), str) else ""
    number = int(_ID_NUMBER.search(correction_id).group(1)) if correction_id and _ID_NUMBER.search(correction_id) else 0
    text = f"{day_text} · Changed by hand: {label}. {note.strip()}"
    return Line(day, _HAND_RANK, number, text, "hand:" + (correction_id or f"{entry.get('medicine_id')}:{entry.get('disease_id')}:{entry.get('date')}"),
                "/corrections", page_path)


def _sort(lines: Iterable[Line]) -> List[Line]:
    return sorted(lines, key=lambda line: line.sort_key)


def lines_for_disease(disease_id: str, document: Optional[dict] = None,
                      corrections: Optional[list] = None) -> List[Line]:
    """Every line for this disease, newest first. The box keeps the first five."""
    document = load_document() if document is None else document
    info = (document.get("diseases") or {}).get(disease_id) or {}
    slug = info.get("slug") or ""
    page_path = f"/disease/{slug}" if slug else ""
    lines = _ot_lines(info, document.get("from_release") or "", document.get("to_release") or "",
                      document.get("copy_built") or "", "disease", disease_id, page_path)
    from moonlight import hand_list_moves
    for entry in load_corrections() if corrections is None else corrections:
        if not isinstance(entry, dict):
            continue
        if disease_id not in hand_list_moves.applies_to(entry.get("disease_id") or ""):
            continue
        line = _hand_line(entry, page_path)
        if line is not None:
            lines.append(line)
    return _sort(lines)


def lines_for_medicine(medicine_ids: Sequence[str], document: Optional[dict] = None,
                       corrections: Optional[list] = None, slug: str = "") -> List[Line]:
    """Every line for this medicine (its own id and its forms), newest first."""
    document = load_document() if document is None else document
    ids = [i for i in medicine_ids if i]
    info = {}
    page_id = ids[0] if ids else ""
    for one in ids:
        found = (document.get("medicines") or {}).get(one)
        if found:
            info = found
            page_id = one
            break
    slug = slug or info.get("slug") or ""
    page_path = f"/medicine/{slug}" if slug else ""
    lines = _ot_lines(info, document.get("from_release") or "", document.get("to_release") or "",
                      document.get("copy_built") or "", "medicine", page_id, page_path)
    wanted = set(ids)
    for entry in load_corrections() if corrections is None else corrections:
        if not isinstance(entry, dict) or entry.get("medicine_id") not in wanted:
            continue
        line = _hand_line(entry, page_path)
        if line is not None:
            lines.append(line)
    return _sort(lines)


def line_html(line: Line) -> str:
    text = esc_text(line.text)
    if line.href:
        return f'<p><a href="{esc_attr(line.href)}">{text}</a></p>'
    return f"<p>{text}</p>"


def reader_href(feed_href: str) -> str:
    """The page a person opens from All changes. The feed keeps its .xml address."""
    if feed_href.endswith(".xml"):
        return feed_href[:-4]
    return feed_href


def box_html(lines: Sequence[Line], feed_href: str, triangle: str) -> str:
    """The closed box, or "" when there is nothing to say. At most five lines, then All changes."""
    if not lines:
        return ""
    body = "".join(line_html(line) for line in lines[:BOX_LINES])
    more = (f'<p><a href="{esc_attr(reader_href(feed_href))}" style="{ALL_CHANGES_STYLE}">'
            f"{esc_text(ALL_CHANGES)}</a></p>")
    return (f'<details class="wider-box" id="what-changed"><summary>{triangle}{esc_text(TITLE)}</summary>'
            f"<p>{esc_text(SENTENCE)}</p><p>{esc_text(CAUTION)}</p>{body}{more}</details>")


def place_box(main: str, box: str) -> str:
    """The box at the foot of the page, still inside the results, above the footer."""
    if not box:
        return main
    before, sep, after = main.rpartition("</section>")
    if not sep:
        return main + box
    return before + box + "\n" + sep + after


def _atom_time(iso: str) -> str:
    text = (iso or "").strip()
    if text.endswith("Z") and "T" in text and "+" not in text:
        return text
    day = day_of(text)
    if day is None:
        return ""
    return day.isoformat() + "T00:00:00Z"


def feed_updated(lines: Sequence[Line], copy_built: str) -> str:
    if lines:
        return max(line.updated for line in lines)
    return _atom_time(copy_built) or "2026-01-01T00:00:00Z"


def feed_subtitle() -> str:
    """The two sentences under the box title, for a feed reader who never opens the page."""
    return SENTENCE + " " + CAUTION


def atom_feed(feed_url: str, page_url: str, lines: Sequence[Line], updated: str) -> str:
    """One Atom 1.0 feed. The subtitle is the box's two sentences, even when there is no entry."""
    rows = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<feed xmlns="{ATOM}">',
        f"<id>{esc_text(feed_url)}</id>",
        f"<title>{esc_text(TITLE)}</title>",
        f"<subtitle>{esc_text(feed_subtitle())}</subtitle>",
        f"<updated>{esc_text(updated)}</updated>",
        "<author><name>Moonlight</name></author>",
        f'<link rel="self" href="{esc_attr(feed_url)}"/>',
    ]
    if page_url:
        rows.append(f'<link rel="alternate" href="{esc_attr(page_url)}"/>')
    for line in lines:
        href = line.href or line.page_path
        rows.append("<entry>")
        rows.append(f"<id>{esc_text(feed_url + '#' + line.entry_id)}</id>")
        rows.append(f"<title>{esc_text(line.text)}</title>")
        rows.append(f"<updated>{esc_text(line.updated)}</updated>")
        if href:
            absolute = href if href.startswith("http") else SITE + href
            rows.append(f'<link rel="alternate" href="{esc_attr(absolute)}"/>')
        rows.append("</entry>")
    rows.append("</feed>")
    return "\n".join(rows) + "\n"


def disease_lines(row: dict) -> List[Line]:
    """Every line of this disease's feed, newest first."""
    slug = row["slug"]
    # The page path on a hand line is empty when the build file has no row for this
    # disease. The feed still knows the page.
    return [_with_page(line, f"/disease/{slug}") for line in lines_for_disease(row["id"])]


def disease_feed(row: dict) -> str:
    slug = row["slug"]
    lines = disease_lines(row)
    url = f"{SITE}/disease/{slug}/changes.xml"
    return atom_feed(url, f"{SITE}/disease/{slug}", lines, feed_updated(lines, load_document().get("copy_built") or ""))


def medicine_lines(row: dict, medicine_ids: Sequence[str]) -> List[Line]:
    """Every line of this medicine's feed, newest first."""
    slug = row["slug"]
    return [_with_page(line, f"/medicine/{slug}") for line in lines_for_medicine(medicine_ids, slug=slug)]


def medicine_feed(row: dict, medicine_ids: Sequence[str]) -> str:
    slug = row["slug"]
    lines = medicine_lines(row, medicine_ids)
    url = f"{SITE}/medicine/{slug}/changes.xml"
    return atom_feed(url, f"{SITE}/medicine/{slug}", lines, feed_updated(lines, load_document().get("copy_built") or ""))


def _with_page(line: Line, page_path: str) -> Line:
    if line.page_path:
        return line
    return Line(line.day, line.rank, line.id_number, line.text, line.entry_id, line.href, page_path)


def _live_lookups() -> Tuple[Callable[[str], Optional[Tuple[str, str]]], Callable[[str], Optional[Tuple[str, str]]]]:
    """disease id -> (slug, name) when that page is listed, else None. The same for a medicine."""
    from moonlight import api, disease_page, medicine_page

    def disease_of(disease_id: str) -> Optional[Tuple[str, str]]:
        pages = api._pages
        if pages is None or disease_id not in pages.listed_ids([disease_id]):
            return None
        slug = pages.slug_of(disease_id)
        if not slug:
            return None
        return slug, pages.names_of([disease_id]).get(disease_id, "")

    def medicine_of(medicine_id: str) -> Optional[Tuple[str, str]]:
        medicines = api._medicines
        if medicines is None:
            return None
        row = medicines.by_id(medicine_id)
        if row is None or not medicine_page.is_listed(row):
            found = medicines.listed_page_for_form(medicine_id)
            return found
        return row["slug"], row["name"]

    return disease_of, medicine_of


def site_lines(document: Optional[dict] = None, corrections: Optional[list] = None,
               disease_of: Optional[Callable[[str], Optional[Tuple[str, str]]]] = None,
               medicine_of: Optional[Callable[[str], Optional[Tuple[str, str]]]] = None) -> List[Line]:
    """The whole site, the newest 100 lines. The same lines as the site feed."""
    document = load_document() if document is None else document
    return _site_lines_once(document, corrections, disease_of, medicine_of)[:SITE_CAP]


def site_feed(document: Optional[dict] = None, corrections: Optional[list] = None,
              disease_of: Optional[Callable[[str], Optional[Tuple[str, str]]]] = None,
              medicine_of: Optional[Callable[[str], Optional[Tuple[str, str]]]] = None) -> str:
    """The whole site, the newest 100 lines. Cached when it reads the build file itself."""
    global _site_xml
    custom = document is not None or corrections is not None or disease_of is not None or medicine_of is not None
    if not custom and _site_xml is not None:
        return _site_xml
    document = load_document() if document is None else document
    lines = site_lines(document, corrections, disease_of, medicine_of)
    xml = atom_feed(f"{SITE}/changes.xml", SITE + "/", lines,
                    feed_updated(lines, document.get("copy_built") or ""))
    if not custom:
        _site_xml = xml
    return xml


def _site_lines_once(document, corrections, disease_of, medicine_of) -> List[Line]:
    """Like site_lines, but a hand line remembers whether it was filed under a disease or a medicine.

    The page path is not shown (the line links to /corrections). It is kept so a feed
    reader can still point at the page when the line has no href. Hand lines do have a href.
    """
    document = document or empty_document()
    corrections = load_corrections() if corrections is None else corrections
    if disease_of is None or medicine_of is None:
        live_disease, live_medicine = _live_lookups()
        disease_of = disease_of or live_disease
        medicine_of = medicine_of or live_medicine
    release = document.get("to_release") or ""
    copy_built = document.get("copy_built") or ""
    lines: List[Line] = []
    for disease_id, info in (document.get("diseases") or {}).items():
        if not info.get("listed") or not info.get("slug"):
            continue
        lines.extend(_ot_lines(info, document.get("from_release") or "", release, copy_built,
                               "disease", disease_id, f"/disease/{info['slug']}"))
    for medicine_id, info in (document.get("medicines") or {}).items():
        if not info.get("listed") or not info.get("slug"):
            continue
        lines.extend(_ot_lines(info, document.get("from_release") or "", release, copy_built,
                               "medicine", medicine_id, f"/medicine/{info['slug']}"))
    from moonlight import hand_list_moves
    seen = set()
    for entry in corrections:
        if not isinstance(entry, dict):
            continue
        correction_id = entry.get("id") if isinstance(entry.get("id"), str) else ""
        key = correction_id or f"{entry.get('medicine_id')}:{entry.get('disease_id')}:{entry.get('date')}"
        if key in seen:
            continue
        page_path = ""
        for disease_id in hand_list_moves.applies_to(entry.get("disease_id") or ""):
            found = disease_of(disease_id)
            if found:
                page_path = f"/disease/{found[0]}"
                break
        if not page_path:
            found = medicine_of(entry.get("medicine_id") or "")
            if found:
                page_path = f"/medicine/{found[0]}"
        if not page_path:
            continue
        line = _hand_line(entry, page_path)
        if line is None:
            continue
        seen.add(key)
        lines.append(line)
    return _sort(lines)


def _shown_line(line: Line, link_pages: bool) -> str:
    """One line, as the box shows it. A hand line keeps its link. On the site page an
    Open Targets line links to its own page, as the feed's entry does."""
    text = esc_text(line.text)
    href = line.href or (line.page_path if link_pages else "")
    if href:
        return f'<p class="about-text"><a class="report-link" href="{esc_attr(href)}">{text}</a></p>'
    return f'<p class="about-text">{text}</p>'


def changes_html(lines: Sequence[Line], *, canonical_path: str, feed_href: str, back_href: str = "",
                 back_name: str = "", link_pages: bool = False, robots: str = "index",
                 fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """The readable page. Its words are the box's: the title, the two sentences and the lines."""
    from moonlight import disease_page
    name = ""
    if back_href and back_name.strip():
        name = (f'<p class="about-text"><a class="report-link" href="{esc_attr(back_href)}">'
                f"{esc_text(back_name.strip())}</a></p>")
    body = name + (f'<p class="about-text">{esc_text(SENTENCE)}</p>'
                   f'<p class="about-text">{esc_text(CAUTION)}</p>'
                   + "".join(_shown_line(line, link_pages) for line in lines))
    main = (f'<section id="results" class="results"><div class="intro"><h1>{esc_text(ALL_CHANGES)}</h1></div>'
            f"{body}</section>")
    head = disease_page._head(f"{ALL_CHANGES} | {disease_page.BRAND}", feed_subtitle(),
                              f"{SITE}{canonical_path}", robots, feed_href=feed_href)
    return disease_page._shell(head, main, disease_page._footer(fingerprint, paper_url, release),
                               ' data-page="changes"', disease_page._umami_only())


def disease_changes_html(row: dict, *, fingerprint: str = "", paper_url: str = "", release: str = "") -> str:
    """One disease's All changes page. The same lines as its feed."""
    from moonlight import disease_page
    slug = row["slug"]
    facts = row.get("facts") or {}
    disease = facts.get("disease") if isinstance(facts.get("disease"), dict) else {}
    raw = disease.get("name") if isinstance(disease.get("name"), str) else ""
    if not raw.strip() and isinstance(row.get("name"), str):
        raw = row["name"]
    disease_id = disease.get("id") if isinstance(disease.get("id"), str) else (row.get("id") or "")
    shown = disease_page.display_name(disease_id, raw) if raw.strip() else ""
    return changes_html(disease_lines(row), canonical_path=f"/disease/{slug}/changes",
                        feed_href=f"/disease/{slug}/changes.xml",
                        back_href=f"/disease/{slug}" if shown else "", back_name=shown,
                        robots="noindex" if disease_page.serves_noindex(row) else "index",
                        fingerprint=fingerprint, paper_url=paper_url,
                        release=release or (row.get("release") or ""))


def medicine_changes_html(row: dict, medicine_ids: Sequence[str], *, fingerprint: str = "",
                          paper_url: str = "", release: str = "") -> str:
    """One medicine's All changes page. The same lines as its feed."""
    from moonlight import medicine_page
    slug = row["slug"]
    name = row.get("name") if isinstance(row.get("name"), str) else ""
    return changes_html(medicine_lines(row, medicine_ids), canonical_path=f"/medicine/{slug}/changes",
                        feed_href=f"/medicine/{slug}/changes.xml",
                        back_href=f"/medicine/{slug}" if name.strip() else "", back_name=name,
                        robots="noindex" if not medicine_page.is_listed(row) else "index",
                        fingerprint=fingerprint, paper_url=paper_url,
                        release=release or "")


def site_changes_html(lines: Sequence[Line], *, fingerprint: str = "", paper_url: str = "",
                      release: str = "") -> str:
    """The site's All changes page. The same lines as /changes.xml."""
    return changes_html(lines, canonical_path="/changes", feed_href="/changes.xml", link_pages=True,
                        fingerprint=fingerprint, paper_url=paper_url, release=release)
