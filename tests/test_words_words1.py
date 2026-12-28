"""Ticket WORDS1: moonlight/words.json lists every public word on a live page or MCP answer.

Fails when (a) a live word's text differs from words.json, (b) a live word in the code is missing from
words.json, or (c) a row added or changed after 2026-12-14 has signed_by other than "Shreshth" or "Kashish".
Rows on the 2026-12-14 baseline are pinned below by a short hash of their text. A row that is not pinned
(new, or its text changed) must be signed by Shreshth or Kashish (Kashish, 15 Dec 2026), with a date on or after the
baseline.
WORDS2: a new or changed row may instead be signed_by "Pending V2.0", with its date and a "log" field naming
its entry in MAIN's word log (L1, L2, ...). test_words_words2_freeze.py fails while any such row is left (V2_FREEZE=1).
No network. The module list below is the live set: add a module here when a new live page module appears.
"""
import ast
import hashlib
import importlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORDS = ROOT / "moonlight" / "words.json"
BASELINE = "2026-12-14"
PENDING = "Pending V2.0"  # WORDS2: a new or changed row waiting for MAIN's word log (log field: L1, L2, ...)
BASE_KEYS = {"key", "file", "text", "signed_by", "signed_on"}
SENTENCE = "New public words need Shreshth's signature: add signed_by Shreshth and the date in words.json."

PY = ("department_pages alerts alerts_privacy home_v3 site_chrome disease_page disease_index corrections_page r2_style "
      "medicine_page one_search protein_page guide_page home_page add_page trials_page privacy_page engine "
      "data_json description_credits what_changed expanded_access_page expanded_access_box_words "
      "expanded_access_mcp science_box protein_science_mcp investors "  # EA3; SCI1c; SCI1f's two L14 lines; INV1
      "trial_lines "  # INT1
      "clingen_dosage "  # INT6
      "orphanet_facts "  # INT8
      "paid_tier "  # HOME7
      "medicine_action "  # MED1
      "clingen_validity hpa_tissue").split()  # INT9; INT10, signed Kashish 2026-12-28
JSONS = ["departments.json", "mcp_words.json", "mcp_shape_words.json", "mcp_shape_image_words.json",
         "shape3d_words.json", "protein_shape_words.json",
         # ticket APP6: the MCP app's words, signed by Shreshth on 2026-12-14 (drawing_words.json stays out)
         "app/words/claim.json", "app/words/disease.json", "app/words/frame.json", "app/words/medicine.json",
         "app/words/protein.json", "app/words/science.json", "app/words/trials.json"]
SKIP_NAME = re.compile(r"(^|_)(JS|SCRIPT|CSS|STYLE|QUERY|QUERIES|SVG|MAGNIFIER|ROTATE|SHARE|FILE|TOOLS|PROMPTS|"
                       r"PROMPT|DOT|TRIALS_TOOL|CACHE_CONTROL)(_|$)")
SKIP_JSON_KEY = {"_about", "signed", "ticket", "note", "key", "n", "element", "id"}


def _esc(k):
    return str(k).replace("~", "~0").replace("/", "~1")


def _unesc(part):
    return part.replace("~1", "/").replace("~0", "~")


def _is_word(t):
    s = t.strip()
    if not re.search(r"[A-Za-z]{3}", s):
        return False
    if s.startswith(("http", "/", "#", "@", ".", "<script", "<svg")):
        return False
    if "function(" in s or "=>" in s or ";}" in s:
        return False
    if " " not in s and (not s[0].isupper() or re.fullmatch(r"[A-Z0-9_]+", s)):
        return False
    return True


def _flat(ptr, v, jsonmode=False):
    if isinstance(v, str):
        yield ptr, v
    elif isinstance(v, (list, tuple)):
        for i, x in enumerate(v):
            yield from _flat(f"{ptr}/{i}", x, jsonmode)
    elif isinstance(v, dict):
        for k, x in v.items():
            if isinstance(k, str) and not (jsonmode and k in SKIP_JSON_KEY):
                yield from _flat(f"{ptr}/{_esc(k)}", x, jsonmode)


def live_words():
    """key -> text for every public word constant in the live modules and word files."""
    found = {}
    for m in PY:
        src = (ROOT / "moonlight" / f"{m}.py").read_text(encoding="utf-8")
        mod = importlib.import_module(f"moonlight.{m}")
        for node in ast.parse(src).body:
            if isinstance(node, ast.Assign):
                names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names = [node.target.id]
            else:
                continue
            if isinstance(node.value, ast.Constant) and node.value.value is None:
                continue  # a cache that is empty until first use: data, not words
            for n in names:
                # _HAND: data_json's rows built from the hand lists (corrections), not words; its content changes with the lists loaded
                if not re.fullmatch(r"_?[A-Z][A-Z0-9_]*", n) or SKIP_NAME.search(n) or n == "_HAND" or not hasattr(mod, n):
                    continue
                for ptr, t in _flat("", getattr(mod, n)):
                    if _is_word(t):
                        found[f"{m}.{n}{ptr}"] = t
    for f in JSONS:
        data = json.loads((ROOT / "moonlight" / f).read_text(encoding="utf-8"))
        for ptr, t in _flat("", data, True):
            if f == "departments.json" and not re.fullmatch(r"/departments/\d+/name", ptr):
                continue
            if _is_word(t):
                found[f"{f}{ptr}"] = t
    return found


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def test_live_words_are_listed_exactly_and_new_ones_are_signed_by_shreshth():
    rows = json.loads(WORDS.read_text(encoding="utf-8"))
    by_key = {r["key"]: r for r in rows}
    assert len(by_key) == len(rows), "a key is listed twice in words.json"
    live = live_words()
    problems = []
    differs = [k for k, t in live.items() if k in by_key and by_key[k]["text"] != t]
    missing = [k for k in live if k not in by_key]
    stale = [k for k in by_key if k not in live]
    if differs:
        problems.append("Word text differs from words.json:\n" + "\n".join(differs))
    if missing:
        problems.append("Live word missing from words.json:\n" + "\n".join(missing))
    if stale:
        problems.append("words.json row is not a live word in the code:\n" + "\n".join(stale))
    bad_rows = []
    unsigned = []
    for r in rows:
        if r.get("signed_by") == PENDING:
            if set(r) != BASE_KEYS | {"log"} or not re.fullmatch(r"L\d+", str(r["log"])) or not r["signed_on"]:
                bad_rows.append(r["key"])
        elif (set(r) - {"log"} != BASE_KEYS or r["signed_by"] not in ("Shreshth", "Kashish", "baseline")
              or ("log" in r and not re.fullmatch(r"L\d+", str(r["log"])))):
            # Ticket HOME4: a signed row may keep the "log" entry its word has in MAIN's word log (L34).
            bad_rows.append(r["key"])
        elif r["signed_by"] == "baseline" and r["signed_on"] != BASELINE:
            bad_rows.append(r["key"])
        elif r["signed_by"] != "Kashish" and not r["signed_on"]:
            bad_rows.append(r["key"])
        if PINS.get(r["key"]) != _digest(r["text"]):  # added, or its text changed, since the baseline
            if r["signed_by"] not in ("Shreshth", "Kashish", PENDING) or r["signed_on"] < BASELINE:
                unsigned.append(r["key"])
    if bad_rows:
        problems.append("Row with a wrong signature shape:\n" + "\n".join(bad_rows))
    if unsigned:
        problems.append("Added or changed after " + BASELINE + " and not signed by Shreshth or Kashish:\n" + "\n".join(unsigned))
    assert not problems, SENTENCE + "\n\n" + "\n\n".join(problems)


# Baseline pins: key, a tab, then the first 12 hex digits of sha256 of the text, as of 2026-12-14.
# SRC4 (MAIN 18, 26 Dec 2026): the FDA, EMA and PMDA rows' keys moved from SOURCES/6-8 to 8-10; every hash is as it was.
PINS = dict(line.split("\t") for line in """
department_pages.BRAND	79191631cbf1
department_pages.BETA	6e34167f7646
department_pages.KIND	b38d0a27bcf4
department_pages.INDEX_TITLE	5f9494c4d217
department_pages.INDEX_LINE	73d2b5c3dfa2
department_pages.A_LABEL	3abfe41e42bb
department_pages.T_LABEL	ff9cb38148fd
department_pages.A_COL	bea794c22e4e
department_pages.T_COL	ab1ce9f12b5f
department_pages.NAME_COL	7bce5b949512
department_pages.NOT_TITLE	6a130f618514
department_pages.STRIP_KEY	74e03cb99e0d
department_pages.STRIP_LABEL	0d17703b975f
department_pages.LETTERS_LABEL	24a9defacb5c
department_pages.CHIPS_LABEL	0df6f1cad36c
department_pages.CHIPS/0/1	a52ace420f21
department_pages.CHIPS/1/1	2bcd2fb236a3
department_pages.CHIPS/2/1	2de2c4c22c49
department_pages.CHIPS/3/1	b6c1d862f9f7
department_pages.CHIPS/4/1	9957d09c21eb
department_pages.ORDER	6be090825c99
department_pages.ORDERS/1/1	bea794c22e4e
department_pages.ORDERS/2/1	ab1ce9f12b5f
department_pages.SHOWING	9e6d82122cc7
department_pages.CHIP_WORDS/approved	3abfe41e42bb
department_pages.CHIP_WORDS/recruiting	ff9cb38148fd
department_pages.CHIP_WORDS/both	ec80b62fa80f
department_pages.CHIP_WORDS/neither	c80709ed80df
department_pages.GAP	bcef21b88341
department_pages.GAP_LINK	8dc87897084c
department_pages.INDEX_GAP	d8978a61c84b
department_pages.MEDICINES_SOURCE	68f810843082
department_pages.CRUMB_HOME	79191631cbf1
department_pages.PLAIN/cardiology	48af6c509018
department_pages.PLAIN/neurology	5c638c4123d3
department_pages.PLAIN/psychiatry	cc7755300955
department_pages.PLAIN/nephrology-urology	eb47a913fe65
department_pages.PLAIN/haematology	39ad0433e19b
department_pages.PLAIN/immunology	3788c50a48d4
department_pages.PLAIN/endocrinology-metabolism	74201bfdbec1
department_pages.PLAIN/gastroenterology-hepatology	3b0edec07052
department_pages.PLAIN/pulmonology	d5eb783e914a
department_pages.PLAIN/dermatology	e105eb6ca647
department_pages.PLAIN/oncology	484522aa2fe9
department_pages.PLAIN/infectious-diseases	3d8ec124edd3
department_pages.PLAIN/ophthalmology	656db58446b9
department_pages.PLAIN/rheumatology-orthopaedics	e27f856ce58f
department_pages.PLAIN/obstetrics-gynaecology	2b09dd5458a7
department_pages.PLAIN/ear-nose-throat	4ca21bb60066
department_pages.NOT_FIRST	3e010c717b25
department_pages.NOT_LINES/0	3e010c717b25
department_pages.NOT_LINES/1	9fe89e3c8a31
department_pages.NOT_LINES/2	e24fbca31375
department_pages.INDEX_DESCRIPTION	a8819abec867
department_pages.DEPARTMENT_DESCRIPTION	471a2c31fdf1
department_pages.HOME_ROW	648e5521c4c5
department_pages._HOME_ROWS	2146c7986257
department_pages.DISEASES_LINE	4a068134291b
department_pages.TRIALS_LINE	9d40f5f768cb
alerts.SAFETY	1c7f15849c83
alerts.FORM_TITLE	9edd91dbd92d
alerts.FORM_LINE	8bad11024e55
alerts.FORM_LABEL	3fa7c5ef191f
alerts.FORM_BUTTON	5e2b8e96503d
alerts.FORM_SMALL	3720d6a09039
alerts.FORM_PRIVACY	781064c619a2
alerts.SENT_TITLE	4ee2c02184f0
alerts.SENT_LINE	a783244cd0c2
alerts.BAD_EMAIL_TITLE	7d25edc46101
alerts.BAD_EMAIL_LINE	ae1776a4fc19
alerts.SLOW_TITLE	89ebf32e8e0e
alerts.SLOW_LINE	363a00b59b20
alerts.DOWN_TITLE	84d006c24a1e
alerts.DOWN_LINE	386b9144ee22
alerts.NOT_WORKING_TITLE	47d3f435edce
alerts.NOT_WORKING_LINE	b1d48585b501
alerts.CONFIRM_TITLE	23d0e3887a1b
alerts.CONFIRM_LINE	6684bf177d39
alerts.CONFIRM_BUTTON	eebdd24a77d9
alerts.CONFIRMED_TITLE	5f18a8b9a578
alerts.CONFIRMED_LINE	4c379fe24f02
alerts.STOP_TITLE	e0fca57d0166
alerts.STOP_LINE	98e7394efdeb
alerts.STOP_BUTTON	cae7d57bc067
alerts.STOPPED_TITLE	1acbc93c4b2f
alerts.STOPPED_LINE	18d6beb7ffb5
alerts.DEAD_TITLE	9b5318fcc8ea
alerts.DEAD_CONFIRM_LINE	b20105e36a9d
alerts.DEAD_STOP_LINE	3786d841bb2d
alerts.CONFIRM_SUBJECT	22946a665d0a
alerts.CONFIRM_MAIL_LINES/0	836f9c1c29fa
alerts.CONFIRM_MAIL_LINES/1	d9a0c2d559ae
alerts.CONFIRM_MAIL_IGNORE	4c4f26e8347f
alerts.WEEKLY_SUBJECT	2d11cd8c7ff2
alerts.WEEKLY_INTRO	1ad954844c3f
alerts.APPROVED_HEAD	f71a8e63a395
alerts.APPROVED_ITEM	19073c3ec4f7
alerts.APPROVED_NOTE	0dced978487b
alerts.TRIALS_HEAD	e84791451442
alerts.TRIALS_ITEM	da3549ab04eb
alerts.MORE	b0e25e7b9632
alerts.DEPARTMENT_LINK	ea31fafe9991
alerts.WHY_YOU_GET_THIS	9ba5d44568f1
alerts.STOP_LINK	bc1897d0b96f
alerts.TRIAL_LINES/0	9fe89e3c8a31
alerts.TRIAL_LINES/1	e24fbca31375
alerts_privacy.HEADING	f62e9267d196
alerts_privacy.LINE	e8d1c0fae96c
home_v3.MOON	0cc7d4610bd6
home_v3.TRY	85d6c0718cfe
home_v3.EXAMPLE	f85c1f8a053b
home_v3.ON_ITS_PAGE	1fa26957cb13
home_v3.NEW_CLUES	c4b493318e1c
home_v3.NEW_CLUES_LINE	b8808cdb59d8
home_v3.BROWSE	a5ea537acf28
home_v3.PAGES	21c46558c7dd
home_v3.SPECIALTIES	d47c0e03ff1e
home_v3.RECRUITING	53d0c36d6650
home_v3.PAGE_ONE	784d9ee0484a
home_v3.KINDS/0/1	b851ccaba2df
home_v3.KINDS/1/1	42dce2871e48
home_v3.KINDS/2/1	e8d988c8004c
home_v3.KINDS/3/1	5f9494c4d217
home_v3.KINDS/4/1	81cf799c8057
site_chrome.SEARCH_WORD	49c266baaaa7
site_chrome.GUIDE_LINK	e281e65df9d9
site_chrome.SOURCES_LINK	ab1568e74d35
site_chrome.SEARCH_LINK	b417aa710b99
site_chrome.RELEASE_LINE	f5ed9b69a6e0
disease_page.RECRUITING_US	49dca65f362f
disease_page.DISEASE_LINE	8fdbc14858cd
disease_page.APPROVED_WORDS	d2625049caca
disease_page.OLD_ORDER_WORDS	f24e4508601f
disease_page.DOCTOR_LINE	0f2399b5341f
disease_page.CAUTION_LINE	77a64c4a9aa0
disease_page.APPROVED_EMPTY	46d4db0dde58
disease_page.NARROWER_TITLE	ac76c2649158
disease_page.WIDER_TITLE	aa0bd1318a8c
disease_page.NO_REGULATOR_TITLE	5493daa8624e
disease_page.WRONG_TITLE	7c8a5b156276
disease_page.ORDER_NOTE	3c83cf66ee37
disease_page.FIRST_APPROVED	3c9c5012b268
disease_page.TRIALS_HEADING	49cb0ad972f3
disease_page.TRIALS_WORDS	92921c7214a2
disease_page.FINISHED_NOTE	f03334608d0c
disease_page.NOT_STUDIED	ed9b9d49a250
disease_page.MORE_TRIALS_TITLE	cb9151052dd7
disease_page.NEW_TRIALS_TITLE	92ea30a19bb1
disease_page.CTGOV_ONLY_TITLE	9d3530c6e29e
disease_page.TRIAL_ROWS_HEAD	4926668bc228
disease_page.NO_DETAILS	41831de1f29b
disease_page.NO_SOURCE	5bebcfb26162
disease_page.NO_STUDY	f84c4fbe0210
disease_page.NO_PATH	691c71c1af74
disease_page.MACHINE	deceb85ba6a0
disease_page.W212	99ec3e89e482
disease_page.LEFT_OUT_TITLE	99ec3e89e482
disease_page.LEFT_OUT_WORDS	37850b166c0e
disease_page.W213	c88ad871b43f
disease_page.NEW_SEARCH	4587eb457003
disease_page.CARD_HELP	9a686a8579b8
disease_page.PRINT	951b8b4ad180
disease_page.LINK_COPIED	d12860c21e78
disease_page.SHOW_MORE	f5c9bd131486
disease_page.ALSO_CALLED	8e180b104d19
disease_page.DESCRIPTION_SOURCE	3dbc11a67b4e
disease_page.TAB_NAMES/approved	87b42e40c2a2
disease_page.TAB_NAMES/trials	3398392a2413
disease_page.TAB_NAMES/clues	c8d31916b077
disease_page.TABS_LABEL	d5f44ac59766
disease_page.PROBLEM	a935844a62af
disease_page.PROBLEM_TEXT	2bad24a41b11
disease_page.DID_YOU_MEAN	79f023b6989d
disease_page.RELEASE_LINE	f5ed9b69a6e0
disease_page.TRIALS_CHECKED	f0e47c2885c8
disease_page.RECRUITING_CAUTION	e24fbca31375
disease_page.MONTHS/0	37082e68df85
disease_page.MONTHS/1	c877c6ff405e
disease_page.MONTHS/2	9d95a2cf0d71
disease_page.MONTHS/3	4afe6ea150d5
disease_page.MONTHS/4	8c78fe5b9936
disease_page.MONTHS/5	d5808c0e0a47
disease_page.MONTHS/6	e9cf7a1ca4a7
disease_page.MONTHS/7	a66d8970e569
disease_page.MONTHS/8	cd559ea0abca
disease_page.MONTHS/9	fdd791787b64
disease_page.MONTHS/10	9de6fe1d7265
disease_page.MONTHS/11	8fb204ca4609
disease_page.THE_COUNTRIES/0	49dca65f362f
disease_page.THE_COUNTRIES/1	8d23a6e37e0a
disease_page.THE_COUNTRIES/2	3a386c13d283
disease_page.THE_COUNTRIES/3	c3782c86d809
disease_page.W41	b5658fc8edda
disease_page.W50/0	1570ba97248e
disease_page.W50/1	06d5905d4f00
disease_page.W51	d589b3f4d6d7
disease_page.W96	bb7a89ccc7b1
disease_page.W104	b851ccaba2df
disease_page.W105	c19a4b5cc4e1
disease_page.W106	7bce5b949512
disease_page.W107	2ba9cf04782d
disease_page.W108	5ee0743e6287
disease_page.W109	ce515e086e21
disease_page.W107_ONE	97e9bcb5c9e1
disease_page.W108_ONE	9cf75d87feab
disease_page.W109_ONE	90dab56db897
disease_page.W111	484fc8218b0f
disease_page.W121	1ce03bbfd190
disease_page.W137	7b5dbccf5541
disease_page.W138	636e929674bc
disease_page.W201	44c67eb3ca6c
disease_page.W202	ddfcd8ff1b64
disease_page.W_LIST1	68ea86ac2e7f
disease_page.W203	4334c9a1cd69
disease_page.W203_WIDER	ff0883904fe2
disease_page.W203_END	f2c79ca09ed2
disease_page.W203_TRIALS	f4a9830f1709
disease_page.W203_TRIALS_ONE	ff2fb0d9fac3
disease_page.W203_NAMED	6830e3469c32
disease_page.W203_WIDER_STOP	7daf9a15be62
disease_page.W203_ADVICE	62eb6654262d
disease_page.W204	c2696a37ccfe
disease_page.W205	6000a2ded1cb
disease_page.SEO4_A_T_R	a8945faf1359
disease_page.SEO4_A_T	7782e2a760bd
disease_page.SEO4_A_R	a167e9a9e80b
disease_page.SEO4_A	d324a6466508
disease_page.SEO4_T_R	5b257b21644f
disease_page.SEO4_T	57188255b9d5
disease_page.SEO4_R	e6d5ab608813
disease_page.SEO4_NONE	bc03e01c987e
disease_page.W_FIRST1	40224fdb6046
disease_page.W_FIRST1_ONE	3fbbf9b056c2
disease_page.W209	25e2872d49c3
disease_page.W209_ONE	5cc6edba4846
disease_page.W206	3799a9fc1432
disease_page.W207	2bd873d6c734
disease_page.W208/0	1570ba97248e
disease_page.W208/1	fbbfa9dc02af
disease_page.BRAND	79191631cbf1
disease_page.TRIALS_LINK	a9afc306ce6d
disease_page._SITE_SUFFIX	9fe3dff24c3a
disease_page._TITLE_CHUNKS/0/0	3a574c708797
disease_page._TITLE_CHUNKS/0/1	48b0d2eec250
disease_page._TITLE_CHUNKS/0/2	9fe3dff24c3a
disease_page._TITLE_CHUNKS/1/0	af0001d01655
disease_page._TITLE_CHUNKS/1/1	d5155fe0722f
disease_page._TITLE_CHUNKS/1/2	9fe3dff24c3a
disease_page._TITLE_CHUNKS/2/1	286dc13663e1
disease_page._TITLE_CHUNKS/2/2	9e750f6ee5bb
disease_page._TITLE_CHUNKS/2/3	9fe3dff24c3a
disease_page._TITLE_CHUNKS/3/0	9fe3dff24c3a
disease_page.QUIET_PARTS	cfa8415f6e08
disease_page.W_GONE	39e34e207263
disease_page.W_GONE_SEARCH	97cdc0a425f1
disease_index.X1	01e4b7168bcb
disease_index.X2	baca27537d3e
disease_index.X4	6d877eecf1b7
disease_index.X5	417392f4b792
disease_index.X6	ab6aabfee09b
disease_index.X7	e75310ec0b91
disease_index.X8	facac29ddfe5
disease_index.X9_MANY	4bdfb2e1cd38
disease_index.X9_ONE	238a448d6700
disease_index.X9_DIGITS	4052cd9ebcd0
disease_index.X9_DIGITS_ONE	cd8a6790704a
disease_index.X10	da7b17bfa93c
disease_index.X11	d5cdfcf7ff75
disease_index.X12	550fde3e7d4c
disease_index.X14	9c4659033d2d
disease_index.X15	7369b4b53fff
disease_index.X16	7e6e9937f804
disease_index.X17	ab23051a0f01
disease_index.X17_DIGITS	2842f8fba060
disease_index.X18	ea97912eac76
disease_index.X18_ONE	9f4087f65a9a
disease_index.X18_DIGITS	baaf3289a82e
disease_index.X18_DIGITS_ONE	402f6efe322d
disease_index.S_LABEL	7ba30c005f12
disease_index.S_BUTTON	49c266baaaa7
disease_index.S_H1	b2ad64672f2a
disease_index.S_FOUND	711ac2089c8c
disease_index.S_COUNT_MANY	0a34db77dd9b
disease_index.S_COUNT_ONE	c1b37ccc18fc
disease_index.S_COUNT_CAPPED	3940eebc2364
disease_index.S_ALSO	6e476d76eac3
disease_index.S_NONE	85a8c3a2d581
disease_index.S_BACK	1d7dddd982cd
disease_index.S_TITLE	f17222b8965e
disease_index.BROWSE_DISEASES	2767f9a570ef
disease_index.BROWSE_MEDICINES	30cbc3dbd47f
corrections_page.HEADING	40333b6ae8ff
corrections_page.CONFIRMED_LINE	9473b221adc5
corrections_page.SOURCE_CHANGED_LINE	8a6e257250ba
corrections_page.NOTE_ADDED_LINE	365b48032008
corrections_page.TRIAL_REMAP_LINE	4d2c3f2e846c
corrections_page.TRIAL_REMAP_REASON	1d557ce7a784
corrections_page.TRIAL_DROP_LINE	8238f28fbab4
corrections_page.ALL_PAGES	903542125c00
corrections_page.SAFETY_LINE	1c7f15849c83
corrections_page.SOURCE_LINK	812187a5a064
corrections_page.CORRECTION_LABEL	ca2f55c8e850
corrections_page.REPORT_LABEL	f04a8a52f652
corrections_page.TAGLINE	d79d964f578b
corrections_page.COLUMNS/0	99c40ab40592
corrections_page.COLUMNS/1	7bce5b949512
corrections_page.COLUMNS/2	c4d3d42ed3a4
corrections_page.COLUMNS/3	be3702e3f1af
corrections_page.COLUMNS/4	0e570ca6fabe
corrections_page.DESCRIPTION	9ac5eb54860c
medicine_page.PROTEIN_KINDS/0	c5ca4e9efd18
medicine_page.PROTEIN_KINDS/1	92a31f1de3df
medicine_page.PROTEIN_KINDS/2	9b60b3c72212
medicine_page.PROTEIN_KINDS/3	f3f25488a555
medicine_page.W40	42dce2871e48
medicine_page.W47	c4d3d42ed3a4
medicine_page.W52	007909e92e12
medicine_page.M1	eef5b4ba4d7a
medicine_page.W53	75fd6addf98b
medicine_page.M2	a093d550b15f
medicine_page.W54	b6c1cc492c4b
medicine_page.M3	69f1ec9c9406
medicine_page.W56	2971bcb8764c
medicine_page.M5	53f9a64780b8
medicine_page.M6_NOT_DRAWN	0be5670495bf
medicine_page.M7	7f964ded5897
medicine_page.M8	1c88e36a8412
medicine_page.M9	2b1055535108
medicine_page.W66	50f2c5af988b
medicine_page.W113	a5b4cb102afd
medicine_page.W77	2698efcc9dd9
medicine_page.W160	b88af04229ab
medicine_page.W161	467e8e010720
medicine_page.M10	c65927bacf64
medicine_page.W44	93576ea28d25
medicine_page.W68	4727175af368
medicine_page.W69	afbcf0f48434
medicine_page.W70	9fe8c5714453
medicine_page.W114	ea44bc108d64
medicine_page.W_NP1	a48fb67dff74
medicine_page.W_NP1_PART	d68757286c8b
medicine_page.M12	827ab9506d94
medicine_page.NAME1_DATABASE_NAME	d5dad9aec266
medicine_page.W162	0670c8eaa18c
medicine_page.W162_NO_YEAR	6143d3982be1
medicine_page.W163	949b2bad4e06
medicine_page.W131	6ad9d658b8b5
medicine_page.W_OT2_GONE	a8df7a183fe3
medicine_page.W132	4a27e2d58088
medicine_page.W133	137f68d1df16
medicine_page.W134	7500416e8c89
medicine_page.M13	281a93f8f7c4
medicine_page.M14	171e2fa73c5a
medicine_page.M15	e02b01a6bd33
medicine_page.M16	4283dd89927d
medicine_page.IX_LANDING_DESCRIPTION	daf151c07b1a
medicine_page.IX_LETTER_H1	95f4adafcd14
medicine_page.IX_COUNT_MANY	e64d08244cea
medicine_page.IX_COUNT_ONE	234cba0383d4
medicine_page.IX_COUNT_DIGITS	6c7cc3ddd4e8
medicine_page.IX_COUNT_DIGITS_ONE	217be337d126
medicine_page.IX_SEARCH_LABEL	ce3b25f6d34f
medicine_page.IX_SEARCH_H1	966e256b154a
medicine_page.IX_SEARCH_FOUND	e40ec660b00f
medicine_page.IX_SEARCH_NONE	17763df170da
medicine_page.IX_SEARCH_BACK	0fe43ae9ab02
medicine_page.IX_SEARCH_TITLE	06141be7fe36
medicine_page.BOXED_WARNING_LINE	4fa439785f86
medicine_page.PROTEIN_MEDICINE	8822a5127133
medicine_page.WIDER_FIRST_LINE	2c58746a00fc
medicine_page.WIDER_TITLE	aa0bd1318a8c
medicine_page.MEDS2_A	32fdb130c252
medicine_page.MEDS2_A_TRIALS	e96080fb367a
medicine_page.MEDS2_B1	bc25f651d87d
medicine_page.MEDS2_TRIALS	a271c15c2db3
medicine_page.MEDS2_C	b44300a855f6
medicine_page.MEDS2_D	acaf779114cc
medicine_page.MEDS2_B1_DESCRIPTION	d85eafa00837
medicine_page.NO_REGULATOR_TITLE	5493daa8624e
medicine_page.WITHDRAWAL_LINE	035188a03ecc
medicine_page.TRIALS_LIVE_LINE	4375425c2486
medicine_page.SHOW_ALL	5dc0c2bcbf79
medicine_page.SOURCE_RECORD	812187a5a064
medicine_page.FORMS	8dd00bb8a6a2
medicine_page.PRINT	951b8b4ad180
medicine_page.DIRECTION_WORDS/down	b86d11af7918
medicine_page.DIRECTION_WORDS/mixed	f340b6d6edef
medicine_page.DIRECTION_WORDS/unknown	b764cdc0eab7
one_search.H14	6c1163778b9b
one_search.H15	ccee0283c9bb
one_search.H17	19477116d6dd
one_search.H18	e11bc39b0a61
one_search.H19	86e1a11070da
one_search.SEARCH	49c266baaaa7
one_search.ALSO	6e476d76eac3
one_search.DID_YOU_MEAN	79f023b6989d
one_search.GUIDE_LINE	41f1f86bd301
protein_page.W78	e8d988c8004c
protein_page.W80	05acce1011c2
protein_page.W81	960ccc9b76e5
protein_page.W83	92a31f1de3df
protein_page.W84	9264a6ad4cec
protein_page.W91	89a2bf2660cf
protein_page.W99	89ee9d897f5a
protein_page.W102	ff0f87c471d0
protein_page.W135	49e18ac5eeed
protein_page.W_OT2_GONE	3b05bc5714b1
protein_page.W161	467e8e010720
protein_page.P1	eb6756a8fd9f
protein_page.P2	e7cac91a2efb
protein_page.P3	96cbf6262c9a
protein_page.P4	4e92ba9b4420
protein_page.P9	109a7601dd55
protein_page.P10	67363bb3ec13
protein_page.P5	693a6c988fff
protein_page.P6	9e4931e9f8a9
protein_page.P7	11d06f2f5297
protein_page.P8	71c4fa6aff1d
protein_page.UNIPROT_CREDIT	cfa4baa60e90
protein_page.WIDER_TITLE	aa0bd1318a8c
protein_page.SHOW_MORE	f5c9bd131486
protein_page.PRINT	951b8b4ad180
protein_page.NEW_SEARCH	4587eb457003
protein_page.FORMS	8dd00bb8a6a2
protein_page.PX1	281c90ce5ead
protein_page.PX2	9f8650876051
protein_page.PX3	1c5a1cfe168b
protein_page.PX_LANDING_DESCRIPTION	1e8c494c5f60
protein_page.PX_LETTER_H1	72e8f1d9f4ec
protein_page.PX_COUNT_MANY	da6ad29f0e6c
protein_page.PX_COUNT_ONE	a5617b230716
protein_page.PX_COUNT_DIGITS	a0405093e4e6
protein_page.PX_COUNT_DIGITS_ONE	732543adddbe
protein_page.PX_SEARCH_LABEL	ad346c5c422f
protein_page.PX_SEARCH_H1	45dc60b91a1b
protein_page.PX_SEARCH_FOUND	ce4f23483f1e
protein_page.PX_SEARCH_NONE	23f2a663f79e
protein_page.PX_SEARCH_BACK	541f6e44e996
protein_page.PX_SEARCH_TITLE	71c590f73255
guide_page.H21	fde652c7da93
guide_page.TITLE	8ddcfd0a3270
guide_page.KINDS_TITLE	500d520869fa
guide_page.KINDS_THREE	b8ab0e638853
guide_page.KINDS_TWO	02ac0eb627b7
guide_page.NAMES/medicine	42dce2871e48
guide_page.NAMES/protein	e8d988c8004c
guide_page.NAMES/disease	b851ccaba2df
guide_page.FINDING_TITLE	42930beaf622
guide_page.FINDING_1	8d0d340f4ef1
guide_page.FINDING_2	dbeb6f21e950
guide_page.FINDING_KEPT/0	f90057d13ff6
guide_page.FINDING_KEPT/1	22d19386619d
guide_page.TABS_SAME	eb3754044c40
guide_page.DISEASE_TITLE	d6bfca0cafd4
guide_page.TILES_TITLE	9595c7d78164
guide_page.TILES_LINE	cbe149b4bf27
guide_page.BOXES_TITLE	65476b8fe3fc
guide_page.BOXES_LINE	f6f1af9e5446
guide_page.BOX_WIDER	12ee40940f0a
guide_page.BOX_NO_REGULATOR	ac02c7dd9ca0
guide_page.BOX_WRONG	2b26775b053b
guide_page.MEDICINE_TITLE	82575e60a623
guide_page.MEDICINE_LINE	5de0287194b9
guide_page.MEDICINE_EXAMPLE	346de98a6ca6
guide_page.MEDICINE_KEY/0/1	bf9bc74146d6
guide_page.MEDICINE_KEY/1/1	d40d4e662db2
guide_page.MEDICINE_KEY/2/1	2cc52fe443bf
guide_page.MEDICINE_WIDER	a66c1d709a1a
guide_page.MEDICINE_SHORT	172b830bec8f
guide_page.EXAMPLE_MEDICINE/1	5d3cffc09091
guide_page.PROTEIN_TITLE	7a860c17f3ac
guide_page.PROTEIN_LINES/0	4004de65b94f
guide_page.PROTEIN_LINES/1	06d97eda1115
guide_page.PROTEIN_LINES/2	cc3a6361443a
guide_page.MISSING_TITLE	6ba1de46c128
guide_page.MISSING_LINES/0/0	4a7b9aa4f830
guide_page.MISSING_LINES/0/1	31d27d89b4a4
guide_page.MISSING_LINES/1/0	9fc28aac8f49
guide_page.MISSING_LINES/1/1	e9e11fb25547
guide_page.MISSING_LINES/2/0	e0784578a6d9
guide_page.MISSING_LINES/2/1	9013aa717179
guide_page.MISSING_LINES/3/0	7e71be94a6bb
guide_page.MISSING_LINES/3/1	fc47c90b967c
guide_page.MISSING_LINES/4/0	38f8a97ce317
guide_page.MISSING_LINES/4/1	42afed2ef360
guide_page.SOURCES_TITLE	caf85b0888d7
guide_page.SOURCES/0/0	5116e6daece4
guide_page.SOURCES/0/1	97f8cc71359b
guide_page.SOURCES/1/0	46105bf48674
guide_page.SOURCES/1/1	c07b1663cd17
guide_page.SOURCES/1/2	1a8e8148aed2
guide_page.SOURCES/2/0	b60474f4c2b2
guide_page.SOURCES/2/1	de5c1d4d763d
guide_page.SOURCES/2/2	c7bd3b61bad9
guide_page.SOURCES/3/0	fe8cca38a87c
guide_page.SOURCES/3/1	dc591ce1216c
guide_page.SOURCES/3/2	cfa4baa60e90
guide_page.SOURCES/4/1	8e9ebc2f3878
guide_page.SOURCES/5/0	75d9690627eb
guide_page.SOURCES/5/1	f353c89bd7dc
guide_page.SOURCES/5/2	695757595f27
guide_page.SOURCES/8/1	c067b022de9a
guide_page.SOURCES/8/2	658821fe1919
guide_page.SOURCES/9/1	855a9fff0a06
guide_page.SOURCES/9/2	1d76c14300bf
guide_page.SOURCES/10/1	5f5dae840179
guide_page.SOURCES/10/2	d689705705f1
guide_page.PROTEIN_ONLY_SOURCES/1	75d9690627eb
guide_page.LICENCE_NAMES/3	f2701830acb0
guide_page.DESCRIPTION_SOURCES/0/0	7e337b108314
guide_page.DESCRIPTION_SOURCES/0/1	d86f23b718dc
guide_page.DESCRIPTION_SOURCES/0/2	0247b4191d03
guide_page.DESCRIPTION_SOURCES/1/0	f5893ab3f0cb
guide_page.DESCRIPTION_SOURCES/1/1	21e49f4bbd8c
guide_page.DESCRIPTION_SOURCES/1/2	ac4aed7578c5
guide_page.TYPED_TITLE	c5abdddb73cd
guide_page.TYPED_WORDS	e72cc94b39bc
guide_page.CORRECTIONS_TITLE	6d72143f40f6
guide_page.CORRECTIONS_LINES/0	8316eebe0ca8
guide_page.CORRECTIONS_LINES/1	28af3e9ef592
guide_page.CORRECTIONS_LINES/2	0acf6029f3f5
guide_page.CORRECTIONS_LINES/3	ce6096bdd2f6
guide_page._CARD_HELP	f97e0feb97a2
guide_page._SHORT_END	7dbff9f39a2e
guide_page._HOME_GUIDE	3c9dc4c34016
guide_page._HOME_CARD	f9e56b5d8cdd
home_page.H1	e6f70b260605
home_page.H1_NO_PROTEINS	58b541fea153
home_page.H2	765a0d9ec604
home_page.H2_NO_PROTEINS	93b3db08c7cb
home_page.H3	868c9a191374
home_page.H3_KEPT	58c067560af3
home_page.H4	dc37137527c9
home_page.H4_NO_PROTEINS	ed9de3dd2294
home_page.H5	81ffd73a789a
home_page.H6	49c266baaaa7
home_page.H8	cdb7d985117a
home_page.H9	c534e9d54691
home_page.H10	54f9589f59e5
home_page.H11	28af3e9ef592
home_page.H11_LINK	443b744e50f5
home_page.H12	79a22b9acfda
home_page.H12_LINK	f911e414cf6b
home_page.H13	832f69905804
home_page.H13_NO_PROTEINS	75a5dac6e07e
home_page.GUIDE_LINE	b0d43cb503fd
home_page.OLD_TAGLINE	4c6a33c8e716
home_page.OLD_SECTION_START	0c3abfc9784d
home_page.NIGHT_START	57deb141600d
home_page.SKY_START	e69185f1b892
home_page.SKY_END	0334ab63977d
add_page.TITLE	61c36bf122cf
add_page.HEADING	6025b69b8d61
add_page.DESCRIPTION	6c813d3d8687
add_page.INTRO	c5d4f8eb977b
add_page.ADDRESS_HEADING	56ef8f20955f
add_page.ADDRESS_NOTE	1d9dbd471376
add_page.REGISTRY_LABEL	6b0e4f4366f6
add_page.LISTING	0f867e397698
add_page.COPY_WORD	e21f935f11d7
add_page.COPIED_WORD	8d525e5f158b
add_page.COPY_ADDRESS_LABEL	da4a085a8e49
add_page.SETUP_HEADING	4da10f1fbb17
add_page.SETUP_NOTE	70b3b24aa1bc
add_page.STEPS_WORDS/Claude/1	25812f6c8165
add_page.STEPS_WORDS/Claude Code/1	bcab42c25d96
add_page.STEPS_WORDS/ChatGPT/1	745db54213be
add_page.STEPS_WORDS/VS Code/1	8f3c569dc11c
add_page.STEPS_WORDS/Cursor/1	a3e33f45ceb8
add_page.STEPS_WORDS/Any other assistant/1	db0580d12e2d
add_page.NOT_HEADING	9e0fc229a2fe
add_page.NOT_LINES/0	317a9ada6d57
add_page.NOT_LINES/1	3e711d8d49ee
add_page.NOT_LINES/2	4f3745b131ce
add_page.NOT_LINES/3	f50c3e8ad4cc
add_page.COUNT_HEADING	dd5f5ee14450
add_page.COUNT_LINE	dcf2c0a50626
add_page.COUNT_COPY	0e92a74f566d
add_page.PRIVACY_LINK	54a57c3147c4
add_page.SOURCES_HEADING	caf85b0888d7
add_page.SOURCES_LEAD	f97fe93780f0
add_page.INDEPENDENCE	638b2d5837ad
add_page.CITE_HEADING	ad8da4643ce2
add_page.CITE_LINES/0	ed836d2591ee
add_page.CITE_LINES/1	6d297322979d
add_page.CITE_LINK	9b9f76394a44
add_page.MISTAKE_HEADING	22f07967b11d
add_page.MISTAKE_LINES/0	b65e5385659f
add_page.MISTAKE_LINES/1	8afafbd75fff
add_page.SAFETY	1c7f15849c83
trials_page.TITLE	f3cf069563cb
trials_page.LANDING_TITLE	f6a4a9de07ef
trials_page.DESCRIPTION	8bf683a22e94
trials_page.H1	2a70912e7494
trials_page.H1_TEXT	f4b6894163ff
trials_page.LINE	c3595412caaa
trials_page.BOX_LABEL	7ba30c005f12
trials_page.BOX_HINT	20c64b545571
trials_page.BOX_BUTTON	af76d207567b
trials_page.CHIPS_LABEL	1d4d27f875ad
trials_page.COUNTRY_LABEL	701d021d08c5
trials_page.COUNTRY_GO	0df6f1cad36c
trials_page.ALL_COUNTRIES	cf7f7e1c9b91
trials_page.BIG_LINE	0fbf4000442a
trials_page.US_LINE	e05d6ead1c60
trials_page.CHECKED	f90a00d2f155
trials_page.STEPS_TITLE	40e0bca100aa
trials_page.STEPS/0/0	520519110dc6
trials_page.STEPS/0/1	68bdd99540b5
trials_page.STEPS/1/0	f5bc09640315
trials_page.STEPS/1/1	0a0b826092e8
trials_page.STEPS/2/0	1e925ca0d7d8
trials_page.STEPS/2/1	a9e721266e64
trials_page.SPONSORED_TITLE	5c81735f5d46
trials_page.SPONSORED_LINE	fc02f489edbc
trials_page.SOURCE_LINE	737c0ffca3d8
trials_page.BAND	39dce0385ca0
trials_page.BAND_TEXT	ab239188659c
trials_page.BAND_BUTTON	b79e4f973bbd
trials_page.LIST_TITLE	b72c9c73859b
trials_page.BACK_TO_LANDING	a5586407ae4b
trials_page.PICK_TITLE	711ac2089c8c
trials_page.PICK_COUNT	53d0c36d6650
trials_page.PICK_NONE	27aa344f827d
trials_page.CAUTION	e24fbca31375
trials_page.INVITE_ROW	026f40cb4e40
trials_page.WHERE	dcd04bb2bd56
trials_page.WHERE_INVITED	9c0958f0f4b8
trials_page.NO_PHASE	d15019fd6805
trials_page.STARTED	17729febe3d4
trials_page.CONTACTS	6a6f54f3ffbe
trials_page.ROW_CHECKED	b415febb46e0
trials_page.FOOT	9fe89e3c8a31
trials_page.EMPTY_TITLE	322e841a8585
trials_page.EMPTY_ALL	19caee34e3b4
trials_page.EMPTY_OTHER	bb8de18f9f2b
trials_page.EMPTY_PAGE	b32a04c43b74
trials_page.EMPTY_REGISTER	3ee27fa62b6a
trials_page.EMPTY_NOTE	8cdd99e7efb8
trials_page.NONE_FOR_DISEASE	d9fc26581901
trials_page.SHOWING	03d2e2491ec4
trials_page.BACK_LINK	3ac0b55f58cb
trials_page.CLEAR	55ba3e346750
trials_page.HOME_CARD_KIND	81cf799c8057
trials_page.HOME_CARD_REST	1d4ed3395d15
trials_page.PANEL_TITLE	af3c77cb6d3d
privacy_page.TITLE	9b68c4945ab7
privacy_page.DESCRIPTION	4799730db9ed
privacy_page.AGENT_HEADING	118fe8abef44
privacy_page.AGENT_RECORDS	3ca51d202958
privacy_page.AGENT_NOT_STORED	446d763ac441
privacy_page.RETENTION_LINE	eb53a438184b
privacy_page.RETENTION_LINK_TEXT	2b72811d5f06
privacy_page.SITE_HEADING	11a009a9cdf4
privacy_page.UMAMI_LINE	4d67c1001753
privacy_page.ADD_PAGE_LINE	f4774af22583
privacy_page.CONTACT_HEADING	2b5c3d26721a
privacy_page.CONTACT_LINE	ca3712d76ef6
privacy_page.CONTENTS_PRIVACY	54a57c3147c4
privacy_page.CONTENTS_TERMS	ede548996483
privacy_page.LAST_CHANGED	269e7460dc16
privacy_page.TERMS_HEADING	8c45a486e4b1
privacy_page.TERMS_1	a29f49141669
privacy_page.TERMS_2	78b4cb3fd39c
privacy_page.TERMS_3	e933529fbd12
privacy_page.TERMS_4	5d1993c65511
privacy_page.TERMS_4_LINK_TEXT	d1159a0e3a29
privacy_page.TERMS_5	1e0ec2cd8cde
privacy_page.TERMS_6	a4e3503d0736
engine.JAPAN_LINE	13ad74275440
engine.PMDA_LINE	ae11bf6ffe71
engine.NO_REGULATOR_LINE	1c9a2eaef945
engine.OPPOSITE_LINE	9764e294e519
engine.OPPOSITE_BOX_LABEL	b12e29ff2b30
engine.WRONG_APPROVALS_BOX_LABEL	7c8a5b156276
engine.NO_REGULATOR_BOX_LABEL	5493daa8624e
engine.WRONG_WARNING	1db834ab67cb
engine.CORRECTION_NOTE	2bbf871e2edb
engine.SECOND_NOTE	7607e87d117f
engine.THIRD_NOTE	a04420cc134a
engine.COMBINATION_NOTE	204c7fd98258
engine.RED_WORDS/A doctor confirmed this looks wrong.	1db834ab67cb
engine.RED_WORDS/This looks like a mistake in the database. The official label is for a different disease.	7607e87d117f
engine.RED_WORDS/A blood thinner cannot be a treatment for a bleeding disease.	a04420cc134a
engine.RED_WORDS/This looks like a mistake in the database. The official label is for a combination or kit, and another medicine in it treats this disease.	204c7fd98258
engine.CORRECTION_NOTES/0	2bbf871e2edb
engine.CORRECTION_NOTES/1	7607e87d117f
engine.CORRECTION_NOTES/2	a04420cc134a
engine.CORRECTION_NOTES/3	204c7fd98258
engine.MORE_IN_TRIALS_LABEL	cb9151052dd7
engine.MORE_IN_TRIALS_ENDING	77a64c4a9aa0
engine.NEW_IN_TRIALS_LABEL	92ea30a19bb1
engine.ADDED_LINE	c91a03e76af3
engine.WITHDRAWAL_LINE	035188a03ecc
engine.LIMITED_LINE	1fc0994cfbee
engine.WIDER_LABEL_LINE	ca2c55b315bc
engine.HAND_WITHDRAWAL_LINE	32dfdb18877f
engine.REGION_LINES/US	45aeed409dfd
engine.REGION_LINES/EU	c432d02640c3
engine.DISCONTINUED_LINE	bc1bc23e3ca0
engine.EVIDENCE_START	dfd09d376e45
engine.EVIDENCE_NAMES/genetic_association	24bc7c55f145
engine.EVIDENCE_NAMES/somatic_mutation	24dc56da578d
engine.EVIDENCE_NAMES/animal_model	2c330d28ba10
engine.EVIDENCE_NAMES/affected_pathway	806b670dcb4f
engine.EVIDENCE_NAMES/rna_expression	662588deb502
engine.EVIDENCE_NAMES/literature	9a433c9f97a8
engine.PMDA_TYPES/1	4503c521d0e3
engine.JAPAN_REGION	647294383b2c
engine.NOT_THIS_EXACT_DISEASE	69262174bad0
engine.TRIAL_DROP_SIGNER	d1835038b65e
engine.CTGOV_TRIAL_LINE	9a43efbc2d37
engine.TRIALS_SOURCES_LINE	9fd9ad570d9c
engine.CTGOV_ONLY_LINE	4adc7c105132
engine.CTGOV_ONLY_NOTE	113489664ab2
data_json.SAFETY_LINE	1c7f15849c83
data_json.RELEASE	6fce859f2636
data_json.NOT_FOUND	e3ebaa16dd9d
data_json.RESEARCH_LINE	87e870f94cb0
data_json.IN_FORCE	38863c3abd30
data_json.TOKEN_METHOD	0853593a92fa
data_json.BAD_SECTION	3f415844b2d7
data_json.BAD_CURSOR	c39ce41e3f61
data_json.BAD_DETAIL	ab8b564b7c74
data_json.SHOWN	0bb5089abc2d
data_json.CUT_SHORT	2e931712b880
data_json.CUT_SHORT_LAST	1ada4351ab99
data_json.CUT_SHORT_PAST	8e28aca01981
data_json.AGAIN_TAB	7851911f4970
data_json.DISEASE_COUNTS/approved	0a1cf89da889
data_json.DISEASE_COUNTS/approved_narrower	70d6cf25f473
data_json.DISEASE_COUNTS/approved_wider_group	1a0c9386e1bd
data_json.DISEASE_COUNTS/no_regulator_record	e574782db2cf
data_json.DISEASE_COUNTS/looks_like_a_mistake	f3e3dcd1fad7
data_json.DISEASE_COUNTS/in_trials	20644d739c38
data_json.DISEASE_COUNTS/new_clues	a970cf8039dd
data_json.DISEASE_COUNTS/left_out_not_approved	a8184253f330
data_json.DISEASE_COUNTS/left_out_no_test_in_people	358582e1670b
data_json.BOX_COUNT_WORDS	b12e29ff2b30
data_json.MEDICINE_COUNTS/approved	a08c241a4713
data_json.MEDICINE_COUNTS/approved_wider_group	69ebe9a8cd99
data_json.MEDICINE_COUNTS/no_regulator_record	a061e6917bdd
data_json.MEDICINE_COUNTS/in_trials	9eb19fdc4035
data_json.MEDICINE_COUNTS/proteins	5d214869f61c
data_json.PROTEIN_COUNTS/medicines	999d14f3d1ea
data_json.PROTEIN_COUNTS/diseases	f03e2c206859
data_json.PROTEIN_COUNTS/wide_groups	0cda2eecc0b7
data_json._CTGOV_TERMS	926f32106261
data_json.OPEN_TARGETS/name	5116e6daece4
data_json.OPEN_TARGETS/used_for	97f8cc71359b
data_json.CLINICAL_TRIALS/name	46105bf48674
data_json.CLINICAL_TRIALS/used_for	9d3e674e1c36
data_json.CLINICAL_TRIALS/licence	926f32106261
data_json.FDA/used_for	a6b6d26389e7
data_json.FDA/licence	658821fe1919
data_json.EMA/used_for	eb9c4ec04fec
data_json.EMA/licence	1d76c14300bf
data_json.PMDA/used_for	9a3bd4fb11f8
data_json.PMDA/licence	d689705705f1
data_json.REGULATORS/0/used_for	a6b6d26389e7
data_json.REGULATORS/0/licence	658821fe1919
data_json.REGULATORS/1/used_for	eb9c4ec04fec
data_json.REGULATORS/1/licence	1d76c14300bf
data_json.REGULATORS/2/used_for	9a3bd4fb11f8
data_json.REGULATORS/2/licence	d689705705f1
data_json.HGNC/used_for	8e9ebc2f3878
data_json.SOURCES/disease/0/name	5116e6daece4
data_json.SOURCES/disease/0/used_for	97f8cc71359b
data_json.SOURCES/disease/1/name	46105bf48674
data_json.SOURCES/disease/1/used_for	9d3e674e1c36
data_json.SOURCES/disease/1/licence	926f32106261
data_json.SOURCES/disease/2/used_for	a6b6d26389e7
data_json.SOURCES/disease/2/licence	658821fe1919
data_json.SOURCES/disease/3/used_for	eb9c4ec04fec
data_json.SOURCES/disease/3/licence	1d76c14300bf
data_json.SOURCES/disease/4/used_for	9a3bd4fb11f8
data_json.SOURCES/disease/4/licence	d689705705f1
data_json.SOURCES/medicine/0/name	5116e6daece4
data_json.SOURCES/medicine/0/used_for	97f8cc71359b
data_json.SOURCES/medicine/1/name	46105bf48674
data_json.SOURCES/medicine/1/used_for	9d3e674e1c36
data_json.SOURCES/medicine/1/licence	926f32106261
data_json.SOURCES/medicine/2/used_for	a6b6d26389e7
data_json.SOURCES/medicine/2/licence	658821fe1919
data_json.SOURCES/medicine/3/used_for	eb9c4ec04fec
data_json.SOURCES/medicine/3/licence	1d76c14300bf
data_json.SOURCES/medicine/4/used_for	9a3bd4fb11f8
data_json.SOURCES/medicine/4/licence	d689705705f1
data_json.SOURCES/protein/0/name	5116e6daece4
data_json.SOURCES/protein/0/used_for	97f8cc71359b
data_json.SOURCES/protein/1/used_for	8e9ebc2f3878
data_json.SOURCES/protein/2/used_for	a6b6d26389e7
data_json.SOURCES/protein/2/licence	658821fe1919
data_json.SOURCES/protein/3/used_for	eb9c4ec04fec
data_json.SOURCES/protein/3/licence	1d76c14300bf
data_json.SOURCES/protein/4/used_for	9a3bd4fb11f8
data_json.SOURCES/protein/4/licence	d689705705f1
description_credits.ORPHANET_LINE	0247b4191d03
description_credits.NCIT_LINE	ac4aed7578c5
description_credits.ORPHANET_AI	77e8a5c5cdd0
what_changed.TITLE	1bcbf1dcad4f
what_changed.SENTENCE	16e1f145e831
what_changed.CAUTION	55c41032cc1a
what_changed.ALL_CHANGES	a0a8c325dbff
what_changed._DISEASE_KINDS/0/2	fc92709be504
what_changed._DISEASE_KINDS/1/2	b7e62892fe5a
what_changed._DISEASE_KINDS/2/2	90083d5e5e78
what_changed._DISEASE_KINDS/3/2	a5f3c586cb6f
what_changed._DISEASE_KINDS/4/2	23da0a953d23
what_changed._MEDICINE_KINDS/0/2	d521e03048b3
what_changed._MEDICINE_KINDS/1/2	71ec0b22b3ff
what_changed._MEDICINE_KINDS/2/2	ff02cb7922b3
what_changed._MEDICINE_KINDS/3/2	51984ba9b747
what_changed._MEDICINE_KINDS/4/2	34580d29f90f
departments.json/departments/0/name	079dfcc04585
departments.json/departments/1/name	42cc74054169
departments.json/departments/2/name	9370d27b389d
departments.json/departments/3/name	5e3732c52448
departments.json/departments/4/name	818b1e51ea49
departments.json/departments/5/name	f993eaa68c56
departments.json/departments/6/name	25a136927eb1
departments.json/departments/7/name	f83d664dc8d2
departments.json/departments/8/name	e1d767307735
departments.json/departments/9/name	d9ed04b3a83f
departments.json/departments/10/name	fe3998e54621
departments.json/departments/11/name	cf2158077748
departments.json/departments/12/name	a7aaa5727ae8
departments.json/departments/13/name	627669872472
departments.json/departments/14/name	c18065475793
departments.json/departments/15/name	85752f942a20
mcp_words.json/instructions/0	e2151b2c407f
mcp_words.json/instructions/1	ab2ab0f72a57
mcp_words.json/instructions/2	17b0125f9970
mcp_words.json/research_only	8c0c7d111991
mcp_words.json/cite	f959e1d6fa14
mcp_words.json/clues	7d1771e1b65c
mcp_words.json/trials	e34f2294118c
mcp_words.json/arguments/q	3c1ccdc67e19
mcp_words.json/arguments/name_or_id	91c01b1569c0
mcp_words.json/arguments/name	3895e2aae9ae
mcp_words.json/arguments/symbol	e53a90c3214f
mcp_words.json/arguments/disease	f2c8b8b64a1b
mcp_words.json/arguments/medicine	f8ab538fe930
mcp_words.json/arguments/section	775ed27f4624
mcp_words.json/arguments/detail	83efba967ede
mcp_words.json/arguments/cursor	b6c4318d65fd
mcp_words.json/arguments/limit	0563eb687410
mcp_words.json/errors/empty/message	40cb433dba91
mcp_words.json/errors/empty/how_to_fix	615e6515f3aa
mcp_words.json/errors/no_match/message	be4922d1b08f
mcp_words.json/errors/no_match/how_to_fix	8179554549fd
mcp_words.json/errors/no_match_choices/message	01435c4639fa
mcp_words.json/errors/no_match_choices/how_to_fix	e1be392d88bd
mcp_words.json/errors/switched_off/message	0da932536a5c
mcp_words.json/errors/switched_off/how_to_fix	a65793ee55b2
mcp_words.json/errors/search_off/message	40bf5d09cbe1
mcp_words.json/errors/search_off/how_to_fix	1d87f43e2cb6
mcp_words.json/errors/both_filters/message	60511ce4adb6
mcp_words.json/errors/both_filters/how_to_fix	30125c9ad611
mcp_words.json/errors/bad_argument/how_to_fix	bb5f506a80db
mcp_words.json/errors/bad_cursor/message	258eec45d880
mcp_words.json/errors/bad_cursor/how_to_fix	e20e160f0119
mcp_words.json/errors/moved_no_page/message	7df2fd058c8b
mcp_words.json/errors/moved_no_page/how_to_fix	995bbdf7f5f7
mcp_words.json/errors/bad_limit/message	ee0b3e03dd21
mcp_words.json/errors/bad_limit/how_to_fix	ffff8166ea6b
mcp_words.json/notes/no_results	402582857662
mcp_words.json/notes/no_corrections	d7d8d18f06d2
mcp_words.json/reading_on/again_corrections	c9bee66c3a36
mcp_words.json/reading_on/cut_short_search	bc0eb528f1b9
mcp_words.json/tools/0/line	299b1bc87c74
mcp_words.json/tools/0/title	dc37137527c9
mcp_words.json/tools/0/sentences/0	4bc1323b2f4d
mcp_words.json/tools/0/sentences/1	6e379f92f751
mcp_words.json/tools/0/sentences/2	a3da7ff9fcc8
mcp_words.json/tools/0/sentences/3	0d8d5b7f828e
mcp_words.json/tools/0/sentences/4	aef4679cdf87
mcp_words.json/tools/0/sentences/5	f4e218b5b527
mcp_words.json/tools/0/sentences/6	4d4bde80208e
mcp_words.json/tools/0/example	aef4679cdf87
mcp_words.json/tools/0/ag3d/0	19fce4920db4
mcp_words.json/tools/0/ag3e/0	aef4679cdf87
mcp_words.json/tools/0/output/safety	1019e26a2681
mcp_words.json/tools/0/output/query	1e77e3009a4c
mcp_words.json/tools/0/output/url	befd1f22f3fe
mcp_words.json/tools/0/output/goes_to	daaa35adc404
mcp_words.json/tools/0/output/results	8e8c9f661dd8
mcp_words.json/tools/0/output/more	897fdf810c7d
mcp_words.json/tools/0/output/sections	19fce4920db4
mcp_words.json/tools/0/output/sources	675557f03d02
mcp_words.json/tools/0/output/tokens	d65d45d8c863
mcp_words.json/tools/0/output/token_method	6f6cb11d3be3
mcp_words.json/tools/0/output/error	e15bf0d9dd63
mcp_words.json/tools/1/line	b226e31ca55f
mcp_words.json/tools/1/title	dff2600b543d
mcp_words.json/tools/1/sentences/0	beb83b3d05fc
mcp_words.json/tools/1/sentences/1	1a1f82d5faf6
mcp_words.json/tools/1/sentences/2	84ac6c62f4df
mcp_words.json/tools/1/sentences/3	cce4472ddc85
mcp_words.json/tools/1/sentences/4	19cdd7dc7572
mcp_words.json/tools/1/sentences/5	cba21fda76f1
mcp_words.json/tools/1/sentences/6	d43b063fbdf2
mcp_words.json/tools/1/sentences/7	4d4bde80208e
mcp_words.json/tools/1/example	19cdd7dc7572
mcp_words.json/tools/1/ag3d/0	dc74ca35f65c
mcp_words.json/tools/1/ag3d/1	04e267dfb6f2
mcp_words.json/tools/1/ag3e/0	092e94137335
mcp_words.json/tools/1/ag3e/1	eaf2d8d30d19
mcp_words.json/tools/1/ag3e/2	19cdd7dc7572
mcp_words.json/tools/1/output/safety	1019e26a2681
mcp_words.json/tools/1/output/name	b58e86846621
mcp_words.json/tools/1/output/url	ed43c7984f8f
mcp_words.json/tools/1/output/counts	aa5c914ac56a
mcp_words.json/tools/1/output/sources	54558d33df81
mcp_words.json/tools/1/output/tabs	c5157e747e8a
mcp_words.json/tools/1/output/moved_from	11021a024e95
mcp_words.json/tools/1/output/tokens	d65d45d8c863
mcp_words.json/tools/1/output/token_method	6f6cb11d3be3
mcp_words.json/tools/1/output/error	eaf2d8d30d19
mcp_words.json/tools/2/line	50dc2fd9d252
mcp_words.json/tools/2/title	59616a07eca3
mcp_words.json/tools/2/sentences/0	90d72d5ee1f4
mcp_words.json/tools/2/sentences/1	5667336f4247
mcp_words.json/tools/2/sentences/2	84ac6c62f4df
mcp_words.json/tools/2/sentences/3	243ad08382c8
mcp_words.json/tools/2/sentences/4	2c723f24c496
mcp_words.json/tools/2/sentences/5	cba21fda76f1
mcp_words.json/tools/2/sentences/6	d43b063fbdf2
mcp_words.json/tools/2/sentences/7	4d4bde80208e
mcp_words.json/tools/2/example	2c723f24c496
mcp_words.json/tools/2/ag3d/0	dc74ca35f65c
mcp_words.json/tools/2/ag3d/1	04e267dfb6f2
mcp_words.json/tools/2/ag3e/0	092e94137335
mcp_words.json/tools/2/ag3e/1	0db387fb3bcd
mcp_words.json/tools/2/ag3e/2	2c723f24c496
mcp_words.json/tools/2/output/safety	1019e26a2681
mcp_words.json/tools/2/output/name	b58e86846621
mcp_words.json/tools/2/output/url	ed43c7984f8f
mcp_words.json/tools/2/output/counts	84f9029f5c8d
mcp_words.json/tools/2/output/withdrawal	0dfe21aa58d6
mcp_words.json/tools/2/output/boxed_warning	8114e51a3cd4
mcp_words.json/tools/2/output/sources	54558d33df81
mcp_words.json/tools/2/output/tabs	c5157e747e8a
mcp_words.json/tools/2/output/tokens	d65d45d8c863
mcp_words.json/tools/2/output/token_method	6f6cb11d3be3
mcp_words.json/tools/2/output/error	0db387fb3bcd
mcp_words.json/tools/3/line	b0922a0a98d0
mcp_words.json/tools/3/title	cfe4ba2dd9b8
mcp_words.json/tools/3/sentences/0	c16b6b13a549
mcp_words.json/tools/3/sentences/1	1a2e28c5ace7
mcp_words.json/tools/3/sentences/2	5691a4e4b312
mcp_words.json/tools/3/sentences/3	f2514c386dd4
mcp_words.json/tools/3/sentences/4	9dcf0210e2ad
mcp_words.json/tools/3/sentences/5	cba21fda76f1
mcp_words.json/tools/3/sentences/6	d43b063fbdf2
mcp_words.json/tools/3/sentences/7	4d4bde80208e
mcp_words.json/tools/3/example	9dcf0210e2ad
mcp_words.json/tools/3/ag3d/0	04e267dfb6f2
mcp_words.json/tools/3/ag3e/0	092e94137335
mcp_words.json/tools/3/ag3e/1	0db387fb3bcd
mcp_words.json/tools/3/ag3e/2	9dcf0210e2ad
mcp_words.json/tools/3/output/safety	1019e26a2681
mcp_words.json/tools/3/output/name	5d46abc8744b
mcp_words.json/tools/3/output/full_name	ce646d19b8c5
mcp_words.json/tools/3/output/url	ed43c7984f8f
mcp_words.json/tools/3/output/counts	4f0a4824ea29
mcp_words.json/tools/3/output/sources	54558d33df81
mcp_words.json/tools/3/output/tabs	36c8d15342b2
mcp_words.json/tools/3/output/tokens	d65d45d8c863
mcp_words.json/tools/3/output/token_method	6f6cb11d3be3
mcp_words.json/tools/3/output/error	0db387fb3bcd
mcp_words.json/tools/4/line	9c9e4ff75e79
mcp_words.json/tools/4/title	0a8c35c9d54f
mcp_words.json/tools/4/sentences/0	f3f84d9771b5
mcp_words.json/tools/4/sentences/1	d504cea7c0fe
mcp_words.json/tools/4/sentences/2	ae7d1058b2df
mcp_words.json/tools/4/sentences/3	9feed3173e09
mcp_words.json/tools/4/sentences/4	b37f2826b9b4
mcp_words.json/tools/4/sentences/5	cba21fda76f1
mcp_words.json/tools/4/sentences/6	4d4bde80208e
mcp_words.json/tools/4/example	b37f2826b9b4
mcp_words.json/tools/4/ag3d/0	3db9c65ee330
mcp_words.json/tools/4/ag3e/0	4dfac3308295
mcp_words.json/tools/4/ag3e/1	b37f2826b9b4
mcp_words.json/tools/4/output/safety	1019e26a2681
mcp_words.json/tools/4/output/rows	233cd8615a70
mcp_words.json/tools/4/output/rows_total	082e6b7715b3
mcp_words.json/tools/4/output/next_cursor	0da32a7a54bd
mcp_words.json/tools/4/output/shown	c450e74a50e2
mcp_words.json/tools/4/output/url	a484690a0387
mcp_words.json/tools/4/output/sources	0fc5face5301
mcp_words.json/tools/4/output/tokens	d65d45d8c863
mcp_words.json/tools/4/output/token_method	6f6cb11d3be3
mcp_words.json/tools/4/output/error	e15bf0d9dd63
mcp_words.json/status_tool/line	88053b8f7c20
mcp_words.json/status_tool/title	ef14533df4bf
mcp_words.json/status_tool/description/0	82e73ae47631
mcp_words.json/status_tool/description/1	5137e150c89d
mcp_words.json/status_tool/description/2	3387d70963e6
mcp_words.json/status_tool/description/3	f3eefdf7d5c8
mcp_words.json/status_tool/description/4	38d2a7392144
mcp_words.json/status_tool/description/5	4d4bde80208e
mcp_words.json/optional_tools/0/line	34919355ac1b
mcp_words.json/optional_tools/0/title	abf57761e552
mcp_words.json/optional_tools/0/sentences/0	d40d4eba6ee4
mcp_words.json/optional_tools/0/sentences/1	93450be53d38
mcp_words.json/optional_tools/0/sentences/2	2ab2a352c84f
mcp_words.json/optional_tools/0/sentences/3	90f9af06125d
mcp_words.json/optional_tools/0/sentences/4	f643b0702529
mcp_words.json/optional_tools/0/sentences/5	fd9f0eb86fef
mcp_words.json/optional_tools/0/sentences/6	4d4bde80208e
mcp_words.json/optional_tools/0/sibling	ada666ed5576
mcp_words.json/optional_tools/0/example	f643b0702529
mcp_words.json/optional_tools/0/output/safety	1019e26a2681
mcp_words.json/optional_tools/0/output/trials	9d5200a5bc78
mcp_words.json/optional_tools/0/output/count	aac7b6770a13
mcp_words.json/optional_tools/0/output/shown	399664e13786
mcp_words.json/optional_tools/0/output/checked_on	ea9d7fb60f59
mcp_words.json/optional_tools/0/output/page_after	656c79e003ae
mcp_words.json/optional_tools/0/output/disease	c4763856c172
mcp_words.json/optional_tools/0/output/country	950779126cda
mcp_words.json/optional_tools/0/output/url	29d89ad7e3ec
mcp_words.json/optional_tools/0/output/sources	0fc5face5301
mcp_words.json/optional_tools/0/output/caution	be12ae09966d
mcp_words.json/optional_tools/0/output/tokens	d65d45d8c863
mcp_words.json/optional_tools/0/output/token_method	6f6cb11d3be3
mcp_words.json/optional_tools/0/output/error	e15bf0d9dd63
mcp_words.json/optional_arguments/trials_disease	91c01b1569c0
mcp_words.json/optional_arguments/trials_country	74525407b5e3
mcp_words.json/optional_arguments/trials_page	9b7010b1e130
mcp_words.json/optional_errors/bad_page/message	01cadd63b186
mcp_words.json/optional_errors/bad_page/how_to_fix	4fa59e5d80cf
mcp_words.json/optional_errors/trials_unavailable/message	a246df30a4e0
mcp_words.json/optional_errors/trials_unavailable/how_to_fix	7a3cab79af64
mcp_words.json/optional_notes/no_trials	d9fc26581901
mcp_words.json/optional_notes/no_trials_in_country	756a71343315
mcp_words.json/optional_notes/unknown_country	75c71fec14d8
mcp_words.json/optional_notes/caution	f1f9f8b48d2e
mcp_words.json/optional_reading_on/again_trials	65fa64a71019
mcp_words.json/trial_detail/title	03a132bc278e
mcp_words.json/trial_detail/line	26b402d0a456
mcp_words.json/trial_detail/description	c8af7801bfd3
mcp_words.json/trial_detail/who_can_join	6f383e0a2d34
mcp_words.json/trial_detail/nct_id	e7a8917e3a94
mcp_words.json/trial_detail/cursor	dd20f86ec457
mcp_words.json/trial_detail/bad_cursor_fix	8347db1adde8
mcp_words.json/trial_detail/again	d07d643c8148
mcp_words.json/claim_check/title	de4ca7555b93
mcp_words.json/claim_check/sentences/0	80f2497770a4
mcp_words.json/claim_check/sentences/1	26a9490212f9
mcp_words.json/claim_check/sentences/2	7003d78ae636
mcp_words.json/claim_check/sentences/3	49a76b91b53c
mcp_words.json/claim_check/sentences/4	8720448b9ae0
mcp_words.json/claim_check/sentences/5	701cdb4651a2
mcp_words.json/claim_check/sentences/6	d43b063fbdf2
mcp_words.json/claim_check/sentences/7	4d4bde80208e
mcp_words.json/claim_check/sibling	a337f6f9a9a9
mcp_words.json/claim_check/sibling_sentence	c5e8114f9c7b
mcp_words.json/claim_check/sibling_replaces	cce4472ddc85
mcp_words.json/claim_check/medicine	46a7a2670415
mcp_words.json/claim_check/disease	e825bb879bc5
mcp_words.json/claim_check/means/left_out	de44b8e265a8
mcp_words.json/claim_check/means/not_on_page	9b3d5be3af5d
mcp_words.json/claim_check/no_hand_check	346251a94f1f
mcp_words.json/claim_check/quote_left_out	2e5f02fcfc03
mcp_words.json/claim_check/errors/check_off/message	4b4f3535180f
mcp_words.json/claim_check/errors/check_off/how_to_fix	57be67bb3f33
mcp_words.json/claim_check/errors/clues_unavailable/message	e7dff4c528dc
mcp_words.json/claim_check/errors/clues_unavailable/how_to_fix	351fc33f0849
mcp_words.json/claim_check/output/safety	1019e26a2681
mcp_words.json/claim_check/output/medicine	c2d0108d7b73
mcp_words.json/claim_check/output/disease	62ec814d42d0
mcp_words.json/claim_check/output/moved_from	93261e1a7e6e
mcp_words.json/claim_check/output/standing	82f923c0ecfb
mcp_words.json/claim_check/output/evidence	e40b0f555583
mcp_words.json/claim_check/output/hand_checks	b9ce0e96c45d
mcp_words.json/claim_check/output/hand_checks_note	5acd48dd9641
mcp_words.json/claim_check/output/sources	54558d33df81
mcp_words.json/claim_check/output/tokens	d65d45d8c863
mcp_words.json/claim_check/output/token_method	6f6cb11d3be3
mcp_words.json/claim_check/output/error	00e1e2c00f14
mcp_words.json/shape_tool/title	c07cd875c39c
mcp_words.json/shape_tool/line	ae7c9af26922
mcp_words.json/shape_tool/description/0	c95867449beb
mcp_words.json/shape_tool/description/1	59df8ebb71ca
mcp_words.json/shape_tool/description/2	8e2f5cc04af6
mcp_words.json/shape_tool/description/3	c02fe8cbbb70
mcp_words.json/shape_tool/description/4	0beb380f4603
mcp_words.json/shape_tool/description/5	8b96b9c8f05d
mcp_words.json/shape_tool/description/6	978561e2c449
mcp_words.json/shape_tool/description/7	6d7499eb8db5
mcp_words.json/shape_tool/description/8	4d4bde80208e
mcp_words.json/shape_tool/example	deac5edeb3c3
mcp_words.json/shape_tool/errors/no_shape/message	cb1d7e9b4521
mcp_words.json/shape_tool/errors/no_shape/how_to_fix	523673214d3f
mcp_words.json/shape_tool/source/name	186539097feb
mcp_words.json/shape_tool/source/used_for	85a81da08dc6
mcp_words.json/prompts/0	48fcaa1abba1
mcp_words.json/prompts/1	aa0c60c3e5f3
mcp_words.json/prompts/2	23e0a44537d7
mcp_words.json/prompts/3	11a667da2ad4
mcp_words.json/prompts/4	213cf46fc183
mcp_words.json/prompts/5	a6381b50cefb
mcp_shape_words.json/words/0/text	6f22dbbaa932
mcp_shape_words.json/words/1/text	a6d64a90cd62
mcp_shape_image_words.json/credit/text	93f5aaed3d2c
shape3d_words.json/words/0/text	ca01e42a32ef
shape3d_words.json/words/1/text	2300bc9527f0
shape3d_words.json/words/2/text	6a50ce64c0d9
shape3d_words.json/words/3/text	dd00787fc995
shape3d_words.json/words/4/text	42794b500c00
shape3d_words.json/words/5/text	c6db4a4d10ed
shape3d_words.json/words/6/text	5b5111b6360f
shape3d_words.json/words/7/text	8a1fd065afa7
shape3d_words.json/words/8/text	58dd4028ce88
shape3d_words.json/words/9/text	a63bddac8d23
shape3d_words.json/words/10/text	16c7f7151dc5
protein_shape_words.json/words/0/text	2aac3677c3e6
protein_shape_words.json/words/1/text	caf23d2d2876
protein_shape_words.json/words/2/text	695757595f27
protein_shape_words.json/words/3/text	2780c26fca39
protein_shape_words.json/words/4/text	7d9eb7acb13e
""".strip().splitlines())
