"""Ticket HOME4. web/index.html as a served disease page carries r2_style's shared "Show {k} more" list.

disease_page.py serves the page with body data-page="disease", r2_style.CSS last in the style and r2_style.script()
(it moves a step's rows into the list and focuses the first of them). Browser tests that open web/index.html by
itself and check the trial boxes or Recruiting now take this page, so they see what a reader sees.
"""

import pathlib

from moonlight import r2_style

PAGE_FILE = pathlib.Path(__file__).resolve().parent.parent / "web" / "index.html"


def page_text() -> str:
    text = PAGE_FILE.read_text(encoding="utf-8")
    assert text.count("<body>") == 1 and text.count("</head>") == 1 and text.count("</body>") == 1
    return (text.replace("</head>", "<style>" + r2_style.CSS + "</style>\n</head>")
                .replace("<body>", '<body data-page="disease">')
                .replace("</body>", r2_style.script() + "</body>"))


def page_file(folder: pathlib.Path) -> pathlib.Path:
    path = folder / "index.html"
    path.write_text(page_text(), encoding="utf-8")
    return path
