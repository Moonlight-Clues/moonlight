"""Ticket SCI1f. moonlight_get_protein's science section, behind SCIENTIST_VIEW_ENABLED (off).

Only when the call asks for section "science" by name. The section is the protein's science row
(protein_science.row_for_slug) plus the two L14 source lines, each with its link. A protein page
with no row answers an empty section and the L15 line. The lines are the rows already in
words.json (log L14, twice, and log L15). No new words. With the switch off, none of this is called.
If those rows are not in words.json, the section raises WordsMissing rather than writing a line.
"""

import json
import pathlib
import re

from moonlight import data_json, guide_page, protein_science

SECTION = "science"
HEAD_KEYS = ("kind", "id", "name", "url", "listed", "release", "release_read_on", "build")
WORDS = pathlib.Path(__file__).resolve().parent / "words.json"
_ANCHOR = re.compile(r'<a href="([^"]+)">')
_URL = re.compile(r"https?://[^\s)\"<>]+")


class WordsMissing(RuntimeError):
    """words.json has no L14 or L15 row for this section to reuse."""


def enabled() -> bool:
    return protein_science.enabled()


def _word_rows():
    return json.loads(WORDS.read_text(encoding="utf-8"))


def _plain(text: str) -> str:
    text = text.strip()
    if "<a " in text or "<" in text:
        return guide_page.credit_plain(text).strip()
    return text


def _with_link(text: str) -> dict:
    """One source line and the address it links. The line keeps Moonlight's plain-text link
    (the words, then the address in brackets) when the row was written as an anchor."""
    raw = text.strip()
    hrefs = _ANCHOR.findall(raw)
    line = _plain(raw)
    urls = hrefs or _URL.findall(line)
    url = urls[0].rstrip(".,;") if urls else ""
    return {"line": line, "url": url}


def _l14_texts():
    found = [row for row in _word_rows() if row.get("log") == "L14"]
    if len(found) == 1:
        text = found[0]["text"].strip()
        if text.startswith("["):
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                data = None
            if isinstance(data, list):
                return [item if isinstance(item, str) else json.dumps(item) for item in data]
        if "\n" in text:
            return [line.strip() for line in text.splitlines() if line.strip()]
    return [row["text"].strip() for row in found]


def source_lines() -> list:
    """The two L14 source lines, in words.json order, each with its link."""
    texts = _l14_texts()
    if len(texts) != 2:
        raise WordsMissing("SCI1f reuses the two L14 source lines (words.json, log L14). "
                           f"Found {len(texts)}.")
    lines = []
    for text in texts:
        one = _with_link(text)
        if not one["line"] or not one["url"]:
            raise WordsMissing("An L14 source line needs its words and a link. Got " + json.dumps(one))
        lines.append({"log": "L14", **one})
    return lines


def empty_line() -> dict:
    """The L15 line, for a protein page that has no science row."""
    found = [row for row in _word_rows() if row.get("log") == "L15"]
    if len(found) != 1 or not found[0]["text"].strip():
        raise WordsMissing("SCI1f reuses the L15 line (words.json, log L15). "
                           f"Found {len(found)}.")
    return {"log": "L15", "line": _plain(found[0]["text"])}


def answer(head: dict, slug: str) -> dict:
    """The page head, then the science section. The head is the one _page_answer already gave."""
    row = protein_science.row_for_slug(slug)
    base = {key: head[key] for key in HEAD_KEYS if key in head}
    if row is None:
        section = {"line": empty_line()["line"]}
    else:
        section = {"row": row,
                   "sources": [{"line": line["line"], "url": line["url"]} for line in source_lines()]}
    return data_json.with_tokens({"safety": data_json.SAFETY_LINE, **base, SECTION: section})
