"""Ticket LINK1. Put a .json route back to the bytes it had before this ticket.

LINK1 stopped a page linking a noindex medicine, and stopped a medicine page's disease
row naming ?tab=. The .json routes say the same addresses the page links, so their bytes
changed. A route is cut to stay under its token cap, and the cut moves when an address
gets shorter, so putting the old address back into the bytes that were sent is not enough:
the old route held a different number of rows. restore_bytes draws the route again with the
old addresses (every medicine that has a page, and ?tab= on a trial or a clue row). The
pins then match. It is the newest change's undo, so it is applied first.
"""

from moonlight import api, data_json, medicine_page


def _old_disease_url(entry: dict, tab: str = ""):
    """The address a medicine page used to give a disease row: the slug, and the tab."""
    slug = entry.get("disease_slug")
    if not slug:
        return None
    return data_json._disease_url(slug, tab)


def _old_medicine_tabs(row: dict) -> dict:
    """medicine_tabs as it was before LINK1."""
    page = f"/medicine/{row['slug']}"
    main, wide = medicine_page.split_approved(row["diseases"], row["extra"].get("wide_groups"))
    approved = []
    boxes = ([(e, "main") for e in main] + [(e, "wider_group") for e in wide]
             + [(e, "no_regulator_record") for e in medicine_page.no_regulator_rows(row["diseases"])])
    for entry, box in boxes:
        item = data_json.medicine_disease_row(entry, row["id"], box)
        item["url"] = _old_disease_url(entry)
        approved.append(item)
    trials = [data_json._row(medicine_page._disease_shown(e), e["disease_id"], _old_disease_url(e, "trials"),
                             [], None, [], data_json.hand_entries(row["id"], e["disease_id"]), box="main",
                             phase=e["card"].get("trial_phase") or None)
              for e in medicine_page.trial_rows(row["diseases"], main)]
    answer = medicine_page.clues_answer(row)
    clue_rows = [c for c in row.get("clues") or [] if c.get("disease_slug")]
    clues = [data_json._row(r["disease"], c["disease_id"], _old_disease_url(c, "clues"), [], None, [],
                            data_json.hand_entries(row["id"], c["disease_id"]), box="main",
                            proteins=data_json._directions(r["proteins"]))
             for r, c in zip(answer["rows"], clue_rows)]
    clues.sort(key=lambda r: (r["name"].casefold(), r["id"]))
    clue_tab = data_json._tab(clues, page, "clues")
    clue_tab["ending"] = answer["ending"] if clues else None
    return {"approved": data_json._tab(approved, page),
            "in_trials": data_json._tab(trials, page, "trials"), "new_clues": clue_tab}


def _asked(answer: dict):
    """The section, detail and cursor this answer was asked with, read from the answer itself."""
    tabs = answer.get("tabs") or {}
    if not isinstance(tabs, dict) or not tabs:
        return "", "", ""
    rows = []
    if len(tabs) == 1:
        section, tab = next(iter(tabs.items()))
        tab = tab or {}
        cursor = str(tab.get("cursor") or "")
        if cursor == "0":
            cursor = ""
        rows = tab.get("rows") or []
    else:
        section, cursor = "", ""
        for tab in tabs.values():
            if isinstance(tab, dict) and tab.get("rows"):
                rows = tab["rows"]
                break
    detail = "full" if rows and ("grey" in rows[0] or "red" in rows[0]) else ""
    return section, detail, cursor


def _slug(answer: dict) -> str:
    return str(answer.get("url") or "").rstrip("/").rsplit("/", 1)[-1]


def restore_bytes(body: bytes) -> bytes:
    """The route's bytes as they were before LINK1. Anything this ticket did not change is returned as sent."""
    if not body.startswith(b'{"safety":') or api._medicines is None:
        return body
    import json
    answer = json.loads(body.decode("utf-8"))
    if not isinstance(answer, dict):
        return body
    kind = answer.get("kind")
    section, detail, cursor = _asked(answer)
    slug = _slug(answer)
    if kind == "disease" and api._pages is not None and slug:
        saved = api._page_medicine_links
        api._page_medicine_links = lambda: api._medicines.links()
        try:
            return api.disease_json(slug, section, detail, cursor).body
        finally:
            api._page_medicine_links = saved
    if kind == "medicine" and slug:
        saved = data_json.medicine_tabs
        data_json.medicine_tabs = _old_medicine_tabs
        try:
            return api.medicine_json(slug, section, detail, cursor).body
        finally:
            data_json.medicine_tabs = saved
    if kind == "protein" and slug and api._proteins is not None:
        saved_links = api._page_medicine_links
        saved_pdu = data_json._protein_disease_url
        api._page_medicine_links = lambda: api._medicines.links() if api._medicines is not None else None

        def _old_protein_disease_url(pages, slug, tab: str = ""):
            return data_json._disease_url(slug, tab)

        data_json._protein_disease_url = _old_protein_disease_url
        try:
            return api.protein_json(slug, section, detail, cursor).body
        finally:
            api._page_medicine_links = saved_links
            data_json._protein_disease_url = saved_pdu
    return body
