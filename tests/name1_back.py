"""Ticket NAME1. Put NAME1's plain names back, so a test can check that a page differs from the
page it pinned before NAME1 only by those names (the same way tag_back_to_before and the other
"back to before" helpers check one ticket's change at a time).

names_back_to_before(value): a copy of an API answer (any part of it) in which every card whose
"id" NAME1 renamed and whose "medicine" is the plain name gets its database name back, in the same
capitals, and a trials link naming the plain name names the database name again. Forms are not put
back (MAIN 9 takes the database name out of them; a page proof builds its site with every form kept).
"""

import importlib.util
import pathlib

_SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "name1_repin.py"
_spec = importlib.util.spec_from_file_location("name1_repin", _SCRIPT)
_repin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_repin)

RENAMED = _repin.RENAMED
names_back_to_before = _repin.put_back


def name_back(medicine_id, name):
    """One name: the database name when NAME1 renamed this id and name is its plain name."""
    change = RENAMED.get(medicine_id)
    if change and name.casefold() == change["name"].casefold():
        return _repin._same_case(name, change["database_name"])
    return name
