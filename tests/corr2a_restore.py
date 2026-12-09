"""Ticket CORR2a. Put the old Source record links back into a drawn page, so older "taking X out gives the old hash"
proofs still hold.

CORR2a swapped the dead Source record link of some Approved cards for the same product's current label (rows in
moonlight/source_overrides.json whose evidence_file is "corr2_dead_links.md"). Those pins were recorded with the old
link, and a page drawn now shows the new one. restore(page) is the undo: each new label's address goes back to the
dead address it replaced. The four new addresses appear on no other card of any pinned page, and nothing else on
a page is touched. It is the newest change's undo, so it is applied first, before FIRST1's, LBL1's and the older ones.
"""

DAILYMED = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="

# (new current label, the dead label it replaced), by DailyMed set id
SWAPPED = (
    ("5f6c3eed-2a5d-46ed-9a7c-59715f338a15", "09f08fe4-69ee-4f03-8663-62aa76b3ad97"),  # nevirapine tablets
    ("5cb9d285-1803-4a99-946a-d0b239b32df6", "03dc50f9-c7bd-4c0c-8bbb-c1216ec90c95"),  # busulfan injection
    ("d449d7e2-5c25-406d-87ab-30809d292476", "059323b0-1034-4cc3-96b8-31af3c0c6d22"),  # benzoyl peroxide + erythromycin gel
    ("d4f03a79-3d5e-4a39-8ab0-8ebd3d804e39", "21e4e0c0-18c7-480a-af4e-7b553fe8b68c"),  # halobetasol ointment
)


def restore(page: str) -> str:
    """The page with each new label's address changed back to the dead address it replaced."""
    for new, old in SWAPPED:
        page = page.replace(DAILYMED + new, DAILYMED + old)
    return page


def restore_bytes(body: bytes) -> bytes:
    """The same undo for a .json route's bytes, as the route sent them (UTF-8)."""
    return restore(body.decode("utf-8")).encode("utf-8")


def restore_object(value):
    """The same undo for a page's answer as saved data: every text inside it, however deep."""
    if isinstance(value, str):
        return restore(value)
    if isinstance(value, list):
        return [restore_object(item) for item in value]
    if isinstance(value, dict):
        return {key: restore_object(item) for key, item in value.items()}
    return value
