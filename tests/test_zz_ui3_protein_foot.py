"""Ticket UI3, fix 2 gave a protein page a foot row (Print this page, Share, New search). Ticket R2-STYLE (MAIN 14):
Print, Share and New search appear once, under the summary, so the foot row is gone and the top row keeps its ids.
Share works in that row. Saved pages, no network."""

import re
import shutil
import subprocess

import pytest

from moonlight import disease_page, protein_page

from test_protein_pages_pp2 import built, site  # noqa: F401  (the small site)


def _row(page: str, row_id: str) -> str:
    return re.search(r'<div class="page-actions[^"]*" id="%s">.*?</div>' % row_id, page, re.S).group(0)


def test_the_foot_row_is_there_with_its_own_ids_and_the_top_row_stays(site):
    # R2-STYLE (MAIN 14): the foot row is gone; the one row is the top row, with its ids, under the title.
    page = site.get("/protein/nr3c1").text
    top = _row(page, "page-actions")
    assert 'id="print-page"' in top and 'id="share-page"' in top and "page-actions top" in top
    assert page.count('id="page-actions"') == 1 and 'id="page-actions-foot"' not in page
    for part in (f'id="print-page" hidden>{protein_page.PRINT}</button>',
                 f'id="share-page" hidden>{disease_page.SHARE}</button>',
                 f'<a class="ghost-btn new-search" href="/">{protein_page.NEW_SEARCH}</a>'):
        assert part in top
    assert top.index("print-page") < top.index("share-page") < top.index("new-search")
    assert page.count('class="ghost-btn new-search"') == 1
    assert page.index('id="protein-title"') < page.index('id="page-actions"') < page.index('id="tabs"')  # R2-PROTEIN
    ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids)), "ids are never repeated"


def test_share_and_print_scripts_reach_the_foot_buttons(site):
    # R2-STYLE (MAIN 14): no foot buttons; the scripts reach the one row's buttons.
    page = site.get("/protein/nr3c1").text
    assert '#share-page,#share-page-top,#share-page-foot' in page
    assert 'querySelectorAll("#print-page")' in page


def test_share_works_in_the_foot_in_a_real_browser(site, tmp_path):
    node = shutil.which("node")
    if not node or subprocess.run([node, "-e", "require('playwright')"], capture_output=True).returncode:
        pytest.skip("needs node with playwright to open a real browser")
    page = site.get("/protein/nr3c1").text
    html = tmp_path / "p.html"
    html.write_text(page, encoding="utf-8")
    js = tmp_path / "m.js"
    js.write_text(r"""
const fs=require("fs"),{chromium}=require("playwright");
(async()=>{const b=await chromium.launch();const c=await b.newContext({viewport:{width:390,height:800}});
await c.route("**/*",r=>{const u=r.request().url();
 if(u.startsWith("http://moonlight.test/page"))return r.fulfill({contentType:"text/html; charset=utf-8",body:fs.readFileSync(process.argv[2],"utf-8")});
 return r.abort()});
const p=await c.newPage();await p.goto("http://moonlight.test/page");
const out=await p.evaluate(async()=>{
 window.__shared=null;navigator.share=function(d){window.__shared=d;return Promise.resolve()};
 const s=document.querySelector("#share-page"),n=document.querySelector("#share-page ~ .new-search"),pr=document.querySelector("#print-page");
 const st=getComputedStyle(s),r=s.getBoundingClientRect();
 const res={shown:!s.hidden,printShown:!pr.hidden,justify:st.justifyContent,w:r.width,h:r.height,
   left:r.left,printLeft:pr.getBoundingClientRect().left};
 s.click();res.shared=window.__shared;return res});
console.log(JSON.stringify(out));await b.close()})();
""", encoding="utf-8")
    done = subprocess.run([node, str(js), str(html)], capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr
    import json
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["shown"] and out["printShown"]
    assert out["justify"] in ("flex-start", "start", "flow-start")
    assert out["w"] >= 44 and out["h"] >= 44
    assert out["shared"] and out["shared"]["url"].endswith("/protein/nr3c1") and "?" not in out["shared"]["url"]
