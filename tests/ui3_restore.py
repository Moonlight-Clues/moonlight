"""Ticket UI3. Undo UI3 on a drawn protein page, so older "taking X out gives the old hash" proofs still hold.

UI3 (Kashish, 9 Dec) put a foot row on protein pages (Print this page, Share, New search; ids page-actions-foot,
print-page-foot, share-page-foot) and made the page's print script reach it. restore(page) takes both out:
the foot row (its own line, as protein_page.render draws it) and the print script as it was before.
A page without the foot row (a disease page, a medicine page, a page drawn before UI3) is returned as it is.

It is the newest change's undo, so it is applied first, before FIRST1's, LBL1's and the older ones.
UI3 also changed Share's own bytes on every page that draws it: Share's CSS lines up left (flex-start, not
center) and its CSS rule and script name the foot's Share button. restore(page) puts those two pieces back as
SHARE1 drew them, so the pins that keep Share in their hash (and test_share_share1.without_share, which takes
all of Share out) hold as before.
"""

from moonlight import disease_page, protein_page

PRINT_NEW = ('var prints=document.querySelectorAll("#print-page,#print-page-foot");\n'
             'for(var pb=0;pb<prints.length;pb++){prints[pb].hidden=false;'
             'prints[pb].addEventListener("click",function(){window.print()})}')
PRINT_OLD = ('var print=byId("print-page");\n'
             'if(print){print.hidden=false;print.addEventListener("click",function(){window.print()})}')

FOOT_ID = ",#share-page-foot"
NEW_CSS = disease_page.SHARE_CSS
OLD_CSS = NEW_CSS.replace(FOOT_ID, "", 1).replace("justify-content:flex-start", "justify-content:center", 1)
NEW_SCRIPT = disease_page.share_script()
OLD_SCRIPT = NEW_SCRIPT.replace(FOOT_ID, "", 1)
assert OLD_CSS != NEW_CSS and OLD_SCRIPT != NEW_SCRIPT


def restore(page: str) -> str:
    """The page as before UI3: no foot row, the old print script, Share's CSS and script as SHARE1 drew them."""
    foot = "    " + protein_page._foot_actions() + "\n"
    assert page.count(foot) <= 1
    page = page.replace(foot, "", 1).replace(PRINT_NEW, PRINT_OLD, 1)
    return page.replace(NEW_CSS, OLD_CSS, 1).replace(NEW_SCRIPT, OLD_SCRIPT, 1)
