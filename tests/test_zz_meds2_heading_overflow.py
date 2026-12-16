"""Ticket MEDS2 (Kashish, MAIN 11). A long one-word medicine name must not run under the molecule drawing.

AMINO(DIPHENYLHYDANTOIN) VALERIC ACID (CHEMBL3707389, /medicine/amino-diphenylhydantoin-valeric-acid, the pp2
site's worked long name) at 1440 wide: its first word is wider than the heading's column, so the text ran past
the box and under the drawing. The fix is one rule on every medicine page, .med-title h1{overflow-wrap:anywhere}
(it was only inside the 540 px media query). The box's own edge never crossed the drawing, so the check measures
where the heading's TEXT ends (a Range over it), at 1440 and 390, day and night, in a real browser.

The disease and protein headings have no drawing beside them (their heading is a block, not .med-head), so they
share nothing with this layout and are not touched. No network: the page is drawn from the row, the drawing is
the saved file moonlight/drawings/CHEMBL3707389.svg.
"""

import json
import shutil
import subprocess

import pytest

import meds2_restore
from moonlight import medicine_page as mp

RECORD = {"release": "26.12", "copy_built": "2026-12-05T00:00:00Z", "trials_checked": "2026-12-07"}
NAME = "AMINO(DIPHENYLHYDANTOIN) VALERIC ACID"

SCRIPT = r"""
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const html = fs.readFileSync(process.argv[1], 'utf8'); const out = [];
  const b = await chromium.launch();
  for (const w of [1440, 390]) for (const scheme of ['light', 'dark']) {
    const pg = await b.newPage({ viewport: { width: w, height: 900 }, colorScheme: scheme });
    await pg.route('**/*', r => r.abort());
    await pg.setContent(html);
    out.push(await pg.evaluate(([w, scheme]) => {
      const h = document.getElementById('medicine-title'), range = document.createRange();
      range.selectNodeContents(h);
      return { w, scheme, text_right: range.getBoundingClientRect().right,
               drawing_left: document.getElementById('drawing').getBoundingClientRect().left,
               svg: !!document.querySelector('#drawing svg') };
    }, [w, scheme]));
    await pg.close();
  }
  await b.close(); console.log(JSON.stringify(out));
})();
"""


def _node():
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    return node


def _page(name=NAME):
    row = mp.row_for_tests(
        id="CHEMBL3707389", slug="amino-diphenylhydantoin-valeric-acid", name=name, forms=[name],
        diseases={"approved": [{"disease_id": "MONDO_1", "disease_slug": "d1", "disease_name": "d1", "card": {}}]},
        extra={"drug_type": "Small molecule", "has_smiles": True})
    return mp.render(row, RECORD)


def _measure(tmp_path, html):
    path = tmp_path / "page.html"
    path.write_text(html, encoding="utf-8")
    done = subprocess.run([_node(), "-e", SCRIPT, str(path)], capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_rule_is_on_every_medicine_page_and_on_no_other_kind():
    assert meds2_restore.HEADING_RULE in _page()
    assert meds2_restore.HEADING_RULE in mp.render(mp.row_for_tests(page=mp.SHORT), RECORD)  # the shared sheet
    from moonlight import disease_page
    assert meds2_restore.HEADING_RULE not in disease_page.NEW_CSS  # the disease sheet is untouched
    # protein pages and the guide draw MED_CSS too: the rule is not in it, so their pins and bytes do not move
    assert meds2_restore.HEADING_RULE not in mp.MED_CSS  # (the 540 px media rule is indented, a different line)


def test_the_heading_text_stays_left_of_the_drawing_at_1440_and_390_day_and_night(tmp_path):
    found = _measure(tmp_path, _page())
    assert [(m["w"], m["scheme"]) for m in found] == [(1440, "light"), (1440, "dark"), (390, "light"), (390, "dark")]
    for m in found:
        assert m["svg"], m  # the real drawing is on the page
        assert m["text_right"] <= m["drawing_left"], m


def test_without_the_rule_the_name_runs_under_the_drawing_at_1440(tmp_path):
    """The check can see the bug: with the rule taken out, 1440 overflows (390 never did, its media rule).
    R2-MEDICINE: the heading now has the name's whole row beside an 88 px drawing, so the real name fits there even
    without the rule; a first word twice as long shows the check still sees a name running under the drawing."""
    longer = "AMINO(DIPHENYLHYDANTOIN)AMINO(DIPHENYLHYDANTOIN) VALERIC ACID"
    found = {(m["w"], m["scheme"]): m
             for m in _measure(tmp_path, _page(longer).replace(meds2_restore.HEADING_RULE, ""))}
    for scheme in ("light", "dark"):
        m = found[(1440, scheme)]
        assert m["text_right"] > m["drawing_left"], m
        assert found[(390, scheme)]["text_right"] <= found[(390, scheme)]["drawing_left"]
