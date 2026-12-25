"""Ticket LABEL1. Report only: which Approved-tab Source records open a label worth a second look.

    python3 scripts/label_check.py --limit 50
    python3 scripts/label_check.py --first first_pages.txt        # the full run

It changes no page, no .json, no MCP answer and no test. Nothing in moonlight/ imports it.

What it reads
    pages.sqlite   the built disease pages (scripts/build_pages.py makes it; --pages FILE).
                   Every listed page, every card on the Approved tab: the main list
                   (without the no-regulator box and the red box) and the narrower and
                   wider-group boxes. Each row is one card with its "Source record" link.
    moonlight_ot.sqlite   Moonlight's Open Targets copy (--ot FILE), for the disease's exact
                   synonyms, its parents and its narrower diseases (names only).
    openFDA's drug label API, by set_id, for DailyMed links. One request per set_id, ever:
                   the answer is kept (trimmed) in .label_check_cache/, which is gitignored.
                   At most 4 requests a second. OPENFDA_API_KEY is used if it is set, sent as
                   basic-auth, and never printed. Without a key the run stops at the daily cap
                   (HTTP 429) and the next run continues from the cache. If the network is
                   blocked the run stops and says so.
    DailyMed's own SPL file (dailymed.nlm.nih.gov/dailymed/services/v2/spls/<set_id>.xml), asked
                   only where openFDA gives no ingredient names. Only the active ingredient names
                   are kept (<set_id>.spl.json in the same cache), same pacing, same stop rules.
    EMA and PMDA links, and every link that is not a DailyMed set_id, are marked "not checked".

What it writes (never any label text; ingredient names and disease names only)
    docs/reports/label_check.csv
    docs/reports/label_check_summary.md

Flags, "yes" or "no" (blank where the label was not read). A flag is a lead, not a finding.
    COMBINATION       the label has more than one active ingredient
    SALT              none of the label's ingredients is the card's medicine or one of its forms
    DISEASE_NOT_NAMED the indications never name the disease, its exact synonyms or its wider group
    NARROWER_TYPE     main-list rows only: the indications name a narrower disease (a descendant in the database)
    OTHER_TYPE        main-list rows only: the indications name a sibling type (another child of this
                      disease's parent) that is neither this disease nor one of its narrower types
    NOT_IN_OPENFDA    the set_id was not found in openFDA (says nothing about archiving)
    LINK_DEAD         one request to the card's own Source record address answered 404 or 410, or ended
                      on the site's front page, which is recorded as 410 ("" where it answered something
                      unclear, such as a time-out or a block)
Narrower-box rows: DISEASE_NOT_NAMED looks for the narrower disease's own name and synonyms.
Counted but not a flag: "DailyMed 404", rows where DailyMed's SPL file answered 404.

--first FILE is a list of page slugs, one per line (anything after the first word is ignored).
Those pages' flagged rows come first in the summary. The file stays out of git and the summary
shows no numbers from it. --limit N reads the first N pages (the --first pages come first).
"""

import argparse
import csv
import datetime
import hashlib
import json
import os
import pathlib
import re
import sqlite3
import sys
import time
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ROOT / "moonlight" / "pages.sqlite"
OT_COPY = ROOT / "moonlight" / "moonlight_ot.sqlite"
ABBREVIATIONS = ROOT / "moonlight" / "abbreviations.json"
CACHE_DIR = ROOT / ".label_check_cache"
OUT_DIR = ROOT / "docs" / "reports"

OPENFDA_URL = "https://api.fda.gov/drug/label.json"
MIN_GAP = 0.26  # seconds between requests: under 4 a second
SAFETY_FLAGS = ("COMBINATION", "SALT", "DISEASE_NOT_NAMED", "NARROWER_TYPE", "OTHER_TYPE", "NOT_IN_OPENFDA",
                "LINK_DEAD")
OPENING_LINE = "Flags are leads for a person to read. A flag is not a finding."

SETID = re.compile(r"setid=([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", re.I)

# Words that make a salt or a water form of the same medicine.
SALT_WORDS = frozenset("""hydrochloride hcl dihydrochloride hydrobromide bromide chloride sodium disodium potassium
calcium magnesium sulfate sulphate bisulfate phosphate diphosphate mesylate maleate tartrate bitartrate besylate
acetate citrate succinate fumarate nitrate lactate gluconate oxalate napsylate tosylate malate stearate
palmitate pamoate hemisulfate dipropionate propionate valerate decanoate enanthate cypionate""".split())
WATER_WORDS = frozenset("anhydrous hydrate monohydrate dihydrate trihydrate hemihydrate sesquihydrate".split())
NOISE_WORDS = frozenset("usp nf bp ph eur".split())
GENERIC_TERMS = frozenset("disease disorder disorders syndrome condition illness".split())
MAX_NGRAM = 8
MAX_DESCENDANTS = 4000


# ------------------------------------------------------------ matching logic (pure)

def tokens(text: str) -> List[str]:
    return re.findall(r"[^\W_]+", (text or "").lower())


def norm(name: str) -> str:
    """A medicine name for comparing: lower case, no punctuation, no water-form or USP words."""
    return " ".join(t for t in tokens(name) if t not in WATER_WORDS and t not in NOISE_WORDS)


def stem(name: str) -> str:
    """norm() without the salt words: two salts of one medicine share a stem."""
    return " ".join(t for t in tokens(name) if t not in WATER_WORDS and t not in NOISE_WORDS
                    and t not in SALT_WORDS)


def _plain(token: str) -> str:
    return token[:-1] if len(token) > 3 and token.endswith("s") and not token.endswith("ss") else token


def phrase(text: str) -> str:
    """A disease phrase for comparing: lower case, no punctuation, plural endings dropped."""
    return " ".join(_plain(t) for t in tokens(text))


def phrase_set(text: str) -> frozenset:
    """Every run of 1 to MAX_NGRAM words of the text, as phrases."""
    words = [_plain(t) for t in tokens(text)]
    found = set()
    for start in range(len(words)):
        for end in range(start + 1, min(len(words), start + MAX_NGRAM) + 1):
            found.add(" ".join(words[start:end]))
    return frozenset(found)


def usable_terms(terms: Iterable[str]) -> List[str]:
    """Disease terms worth looking for: 4+ letters, not one generic word on its own."""
    kept = []
    for term in terms:
        p = phrase(term)
        if len(p.replace(" ", "")) >= 3 and p not in GENERIC_TERMS and p not in kept:
            kept.append(p)
    return kept


def named_in(text_phrases: frozenset, terms: Iterable[str]) -> List[str]:
    """Which of the (already phrase()d) terms the text names."""
    return [t for t in terms if t in text_phrases]


def _split_names(text: str) -> List[str]:
    parts = re.split(r",|;|\band\b|/|\+", text or "", flags=re.I)
    return [p.strip() for p in parts if p.strip()]


def ingredients_of(record: dict) -> Tuple[List[str], str]:
    """(distinct ingredient names, where they came from) for a trimmed label record.
    Order of choice: openFDA's substance_name, its generic_name, then the active ingredient names
    from DailyMed's SPL file (record["spl_active"]). Source "none" when there are none. The
    free-text product line is not read: its shape varies too much to trust."""
    candidates = (("substance_name", record.get("substance_name") or []),
                  ("generic_name", [n for g in record.get("generic_name") or [] for n in _split_names(g)]),
                  ("dailymed_spl", record.get("spl_active") or []))
    for source, names in candidates:
        seen, kept = set(), []
        for name in names:
            key = norm(name)
            if key and key not in seen:
                seen.add(key)
                kept.append(name.strip())
        if kept:
            return kept, source
    return [], "none"


def spl_actives(xml_text: str) -> List[str]:
    """Active ingredient names from a DailyMed SPL file: the active ingredients (ACTIB) of every
    product, or if there are none the active ingredient (ACTIR) or moiety (ACTIM) names."""
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    found: Dict[str, List[str]] = {"ACTIB": [], "ACTIR": [], "ACTIM": []}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "ingredient" or node.get("classCode") not in found:
            continue
        for child in node.iter():
            if child.tag.rsplit("}", 1)[-1] == "name" and (child.text or "").strip():
                name = child.text.strip()
                if name not in found[node.get("classCode")]:
                    found[node.get("classCode")].append(name)
                break
    return found["ACTIB"] or found["ACTIR"] or found["ACTIM"]


def is_combination(ingredients: Sequence[str]) -> bool:
    return len({stem(i) for i in ingredients if stem(i)}) > 1


def match_card(ingredients: Sequence[str], medicine: str, forms: Sequence[str]) -> Tuple[List[str], List[str]]:
    """(label ingredients that are the card's medicine or one of its forms, the others)."""
    card = {norm(medicine)} | {norm(f) for f in forms}
    card.discard("")
    matched = [i for i in ingredients if norm(i) in card]
    return matched, [i for i in ingredients if i not in matched]


def is_salt(ingredients: Sequence[str], medicine: str, forms: Sequence[str]) -> bool:
    """The label's ingredient differs from the card's medicine: none of them matches."""
    return bool(ingredients) and not match_card(ingredients, medicine, forms)[0]


def disease_terms(name: str, synonyms: Iterable[str], wider: Iterable[str],
                  abbreviations: Iterable[str] = ()) -> Tuple[List[str], List[str]]:
    """(the disease's own terms, its wider group's terms), ready for named_in()."""
    return usable_terms([name, *synonyms, *abbreviations]), usable_terms(wider)


def flags_for(record: Optional[dict], medicine: str, forms: Sequence[str], own: Sequence[str],
              wider: Sequence[str], narrower: Sequence[str], spl_active: Sequence[str] = (),
              siblings: Sequence[str] = (), box: str = "main") -> dict:
    """The label flags for one card. record is the trimmed label or None (not in openFDA).
    spl_active: DailyMed SPL ingredient names, used where openFDA gives none.
    NARROWER_TYPE and OTHER_TYPE are looked at on main-list rows only (box == "main").
    A flag is "yes", "no", or "" where the label's words were not there to read."""
    out = {f: "" for f in SAFETY_FLAGS}
    out.update(matched="", others="", ingredients_from="none", narrower_names="", other_type_names="")
    out["NOT_IN_OPENFDA"] = "yes" if record is None else "no"
    ingredients, where = ingredients_of({**(record or {}), "spl_active": list(spl_active)})
    if record is None and not ingredients:
        out["ingredients_from"] = ""
        return out
    out["ingredients_from"] = where
    if ingredients:
        matched, others = match_card(ingredients, medicine, forms)
        out["COMBINATION"] = "yes" if is_combination(ingredients) else "no"
        out["SALT"] = "yes" if not matched else "no"
        out["matched"], out["others"] = "; ".join(matched), "; ".join(others)
    if record is None:
        return out
    text = " ".join(record.get("indications") or [])
    if tokens(text):
        seen = phrase_set(text)
        out["DISEASE_NOT_NAMED"] = "no" if named_in(seen, [*own, *wider]) else "yes"
        if box == "main":
            hits = named_in(seen, [n for n in narrower if n not in own])
            out["NARROWER_TYPE"] = "yes" if hits else "no"
            out["narrower_names"] = "; ".join(hits[:3])
            skip = set(own) | set(narrower)
            other = named_in(seen, [n for n in siblings if n not in skip])
            out["OTHER_TYPE"] = "yes" if other else "no"
            out["other_type_names"] = "; ".join(other[:3])
    return out


def link_flag(status) -> str:
    """LINK_DEAD from the answer to one request: 404 or 410 is yes, a working answer is no, the rest blank."""
    if status in (404, 410):
        return "yes"
    if isinstance(status, int) and status < 400:
        return "no"
    return ""


def source_kind(link: Optional[str]) -> Tuple[str, Optional[str]]:
    """(kind, set_id). Kind is dailymed (a set_id link), ema, pmda, ttd, none or other:<host>."""
    if not link:
        return "none", None
    host = re.sub(r"^https?://([^/]+).*", r"\1", link).lower()
    found = SETID.search(link)
    if host.endswith("dailymed.nlm.nih.gov") and found:
        return "dailymed", found.group(1).lower()
    if host.endswith("ema.europa.eu"):
        return "ema", None
    if host.endswith("pmda.go.jp"):
        return "pmda", None
    if host.endswith("ttd.idrblab.cn"):
        return "ttd", None
    return "other:" + host, None


# ----------------------------------------------------------------- openFDA and cache

class Stop(Exception):
    """The run cannot go on: reason is "cap" (daily limit) or "network"."""

    def __init__(self, reason: str, detail: str):
        super().__init__(detail)
        self.reason, self.detail = reason, detail


def http_get(set_id: str, key: Optional[str]):
    """The one place that touches the network. Tests would replace this."""
    import requests
    return requests.get(OPENFDA_URL, params={"search": f'set_id:"{set_id}"', "limit": 1},
                        auth=(key, "") if key else None, timeout=30)


SPL_URL = "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{}.xml"


def spl_get(set_id: str):
    """The other place that touches the network: DailyMed's SPL file for one set_id."""
    import requests
    return requests.get(SPL_URL.format(set_id), timeout=60)


def _no_request(*_args, **_kwargs):
    raise Stop("cache", "--cache-only: this answer is not in the saved cache")


def sent_to_front_page(asked: str, got: str) -> bool:
    """True when a request for a page ended on the site's front page (DailyMed answers a missing
    set_id that way, with a 200)."""
    from urllib.parse import urlparse
    a, g = urlparse(asked), urlparse(got)
    front = lambda path: path.rstrip("/") == "" or re.search(r"/index\.(cfm|html?|php)$", path) is not None
    return asked != got and front(g.path) and not front(a.path)


def http_status(url: str) -> int:
    """The third place that touches the network: one GET to a Source record address, body not read.
    410 is also returned when the address ended on the site's front page."""
    import requests
    with requests.get(url, timeout=30, stream=True, allow_redirects=True,
                      headers={"User-Agent": "label-check/1.0"}) as response:
        return 410 if sent_to_front_page(url, response.url) else response.status_code


def trim(label: dict) -> dict:
    fda = label.get("openfda") or {}
    return {"status": "found", "set_id": label.get("set_id"), "version": label.get("version"),
            "effective_time": label.get("effective_time"),
            "substance_name": fda.get("substance_name") or [], "generic_name": fda.get("generic_name") or [],
            "indications": label.get("indications_and_usage") or []}


class Fetcher:
    def __init__(self, cache_dir: pathlib.Path, key: Optional[str], get=http_get, sleep=time.sleep,
                 clock=time.monotonic, spl=spl_get, link_get=None):
        self.dir, self.key, self.get, self.sleep, self.clock, self.spl = cache_dir, key, get, sleep, clock, spl
        self.link_get = link_get or http_status
        self.silent = 0
        self.last = None
        self.requests = 0
        self.dir.mkdir(parents=True, exist_ok=True)

    def path(self, set_id: str) -> pathlib.Path:
        return self.dir / f"{set_id}.json"

    def cached(self, set_id: str) -> Optional[dict]:
        try:
            return json.loads(self.path(set_id).read_text())
        except (OSError, ValueError):
            return None

    def pace(self) -> None:
        if self.last is not None and self.clock() - self.last < MIN_GAP:
            self.sleep(MIN_GAP - (self.clock() - self.last))
        self.last = self.clock()
        self.requests += 1

    def read_spl(self, set_id: str) -> Tuple[List[str], Optional[int]]:
        """(active ingredient names, the HTTP status) from DailyMed's SPL file: the cache or one request.
        A saved answer from before statuses were kept, with no names, is asked for again."""
        path = self.dir / f"{set_id}.spl.json"
        try:
            have = json.loads(path.read_text())
            if "status" in have or have["active"]:
                return have["active"], have.get("status", 200)
        except (OSError, ValueError, KeyError):
            pass
        self.pace()
        try:
            response = self.spl(set_id)
        except Stop:
            raise
        except Exception as problem:
            raise Stop("network", f"the request failed ({type(problem).__name__})")
        if response.status_code == 429:
            raise Stop("cap", "DailyMed's request limit was reached")
        if response.status_code not in (200, 404):
            raise Stop("network", f"DailyMed answered with status {response.status_code}")
        active = spl_actives(response.text) if response.status_code == 200 else []
        path.write_text(json.dumps({"active": active, "status": response.status_code,
                                    "fetched": datetime.date.today().isoformat()}))
        return active, response.status_code

    def read_link(self, url: str):
        """The HTTP status of one request to a card's own Source record address (an int), or
        "unclear" when it did not answer. From the cache or one request. Raises Stop("cache") in
        --cache-only mode and Stop("network") after 25 addresses in a row did not answer."""
        path = self.dir / "links" / (hashlib.sha1(url.encode()).hexdigest() + ".json")
        try:
            return json.loads(path.read_text())["status"]
        except (OSError, ValueError, KeyError):
            pass
        self.pace()
        try:
            status = self.link_get(url)
            self.silent = 0
        except Stop:
            raise
        except Exception:
            self.silent += 1
            if self.silent >= 25:
                raise Stop("network", "25 addresses in a row did not answer")
            status = "unclear"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"status": status, "fetched": datetime.date.today().isoformat()}))
        return status

    def read(self, set_id: str) -> dict:
        """The trimmed record, from the cache or from one request. Raises Stop."""
        have = self.cached(set_id)
        if have is not None:
            return have
        self.pace()
        try:
            response = self.get(set_id, self.key)
        except Stop:
            raise
        except Exception as problem:  # the message can hold the address: name the kind only
            raise Stop("network", f"the request failed ({type(problem).__name__})")
        code = response.status_code
        if code == 429:
            raise Stop("cap", "openFDA's request limit was reached")
        if code == 404:
            record = {"status": "not_found", "set_id": set_id}
        elif code == 200:
            results = response.json().get("results") or []
            record = trim(results[0]) if results else {"status": "not_found", "set_id": set_id}
        else:
            raise Stop("network", f"openFDA answered with status {code}")
        record["fetched"] = datetime.date.today().isoformat()
        self.path(set_id).write_text(json.dumps(record))
        return record


# ------------------------------------------------------------------------- the rows

def read_first(path: Optional[pathlib.Path]) -> List[str]:
    if not path:
        return []
    slugs = []
    for line in pathlib.Path(path).read_text().splitlines():
        words = line.replace(",", " ").split()
        if words and not words[0].startswith("#"):
            slug = words[0].strip("/").split("/")[-1]
            if slug not in slugs:
                slugs.append(slug)
    return slugs


def approved_rows(facts: dict) -> List[Tuple[str, dict]]:
    """(box, card) for the Approved tab: main list, narrower box, wider-group box."""
    boxed = set(facts.get("no_regulator_box", [])) | set(facts.get("wrong_approvals_box", []))
    boxed |= set(facts.get("supporting_box", []))  # ticket SAFE8
    return ([("main", c) for c in facts.get("approved", []) if c["id"] not in boxed]
            + [("narrower", c) for c in facts.get("narrower", [])]
            + [("wider", c) for c in facts.get("wider_group", [])])


def wider_names(facts: dict) -> List[str]:
    found = []
    for card in facts.get("wider_group", []):
        m = re.search(r"approved for (.+?), a wider group", card.get("label") or "")
        if m and m.group(1) not in found:
            found.append(m.group(1))
    return found


class Ontology:
    """Exact synonyms, parents and descendants from Moonlight's Open Targets copy (names only)."""

    def __init__(self, path: pathlib.Path):
        self.con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        self._row: Dict[str, tuple] = {}

    def row(self, disease_id: str):
        if disease_id not in self._row:
            self._row[disease_id] = self.con.execute(
                "select name, exact, parents, children from disease where id = ?", (disease_id,)).fetchone()
        return self._row[disease_id]

    def synonyms(self, disease_id: str) -> List[str]:
        row = self.row(disease_id)
        return json.loads(row[1] or "[]") if row else []

    def parents(self, disease_id: str) -> List[str]:
        row = self.row(disease_id)
        return [self.row(p)[0] for p in json.loads(row[2] or "[]") if self.row(p)] if row else []

    def by_name(self, name: str) -> List[str]:
        return [r[0] for r in self.con.execute("select id from disease where lower(name) = lower(?)", (name,))]

    def siblings(self, disease_id: str) -> List[str]:
        """Names of the other children of this disease's parents."""
        row = self.row(disease_id)
        names = []
        for parent in json.loads(row[2] or "[]") if row else []:
            for child in json.loads((self.row(parent) or ("", "", "", "[]"))[3] or "[]"):
                if child != disease_id and self.row(child) and self.row(child)[0] not in names:
                    names.append(self.row(child)[0])
        return names

    def descendants(self, disease_id: str) -> List[str]:
        row = self.row(disease_id)
        names, seen, queue = [], {disease_id}, json.loads(row[3] or "[]") if row else []
        while queue and len(seen) < MAX_DESCENDANTS:
            one = queue.pop(0)
            if one in seen or not self.row(one):
                continue
            seen.add(one)
            names.append(self.row(one)[0])
            queue.extend(json.loads(self.row(one)[3] or "[]"))
        return names


def load_pages(pages: pathlib.Path, first: Sequence[str], limit: Optional[int]) -> List[dict]:
    con = sqlite3.connect(f"{pages.resolve().as_uri()}?mode=ro", uri=True)
    rows = con.execute("select id, slug, name, facts from page where level = 'listed' order by slug").fetchall()
    order = {slug: i for i, slug in enumerate(first)}
    rows.sort(key=lambda r: (order.get(r[1], len(order)), r[1]))
    if limit:
        rows = rows[:limit]
    return [{"id": r[0], "slug": r[1], "name": r[2], "facts": json.loads(r[3]), "priority": r[1] in order}
            for r in rows]


NARROWER_BOX_NAME = re.compile(r"Approved for (.+?), which the database lists under this disease")


def narrower_box_terms(card: dict, ontology: "Ontology") -> List[str]:
    """The narrower disease's own name and exact synonyms, for a narrower-box card."""
    m = NARROWER_BOX_NAME.search(card.get("label") or "")
    if not m:
        return []
    synonyms = [syn for disease_id in ontology.by_name(m.group(1)) for syn in ontology.synonyms(disease_id)]
    return usable_terms([m.group(1), *synonyms])


def check(pages: List[dict], fetcher: Fetcher, ontology: Ontology, abbreviations: Dict[str, List[str]],
          log=print) -> Tuple[List[dict], Optional[Stop]]:
    """All rows with their flags. A cap or a block stops the label reading; later rows are marked not
    checked. Then every row's own Source record address is asked once (LINK_DEAD)."""
    stopped: Optional[Stop] = None
    out: List[dict] = []
    for page in pages:
        facts = page["facts"]
        own, wider = disease_terms(page["name"], ontology.synonyms(page["id"]),
                                   wider_names(facts) + ontology.parents(page["id"]),
                                   abbreviations.get(page["id"], []))
        own_set = set(own)
        narrower = [p for p in usable_terms(ontology.descendants(page["id"])) if len(p) >= 4 and p not in own_set]
        siblings = [p for p in usable_terms(ontology.siblings(page["id"])) if len(p) >= 4]
        for box, card in approved_rows(facts):
            link = card.get("source")
            kind, set_id = source_kind(link)
            row = {"disease_id": page["id"], "disease_name": page["name"], "disease_slug": page["slug"],
                   "medicine_id": card["id"], "medicine_name": card["medicine"], "box": box,
                   "label_link": link or "", "source_kind": kind, "priority": page["priority"],
                   "status": "not checked", "reason": "", "flags": {f: "" for f in SAFETY_FLAGS},
                   "matched": "", "others": "", "ingredients_from": "", "narrower_names": "",
                   "other_type_names": "", "spl_status": None}
            if set_id is None:
                row["reason"] = {"ema": "EMA link", "pmda": "PMDA link", "none": "no link",
                                 "ttd": "cannot be checked by label"}.get(kind, "not a DailyMed set_id link")
            elif stopped is not None:
                row["reason"] = f"run stopped ({stopped.reason})"
            else:
                try:
                    record = fetcher.read(set_id)
                except Stop as stop:
                    if stop.reason != "cache":
                        stopped = stop
                        log(f"stopped: {stop.detail}")
                    row["reason"] = "not in the saved cache" if stop.reason == "cache" else f"run stopped ({stop.reason})"
                    out.append(row)
                    continue
                spl = []
                if ingredients_of(record)[1] == "none":
                    try:
                        spl, row["spl_status"] = fetcher.read_spl(set_id)
                    except Stop as stop:
                        if stop.reason != "cache":
                            stopped = stop
                            log(f"stopped: {stop.detail}")
                row["status"] = "checked"
                own_here, wider_here = own, wider
                if box == "narrower":
                    own_here, wider_here = narrower_box_terms(card, ontology), []
                got = flags_for(None if record["status"] == "not_found" else record, card["medicine"],
                                card.get("forms") or [], own_here, wider_here, narrower, spl, siblings, box)
                for f in SAFETY_FLAGS:
                    if f != "LINK_DEAD":
                        row["flags"][f] = got[f]
                for k in ("matched", "others", "ingredients_from", "narrower_names", "other_type_names"):
                    row[k] = got[k]
            out.append(row)
    link_stop = check_links(out, fetcher, log)
    return out, stopped or link_stop


def check_links(rows: List[dict], fetcher: Fetcher, log=print) -> Optional[Stop]:
    """LINK_DEAD for every row: one request to each distinct address, in row order."""
    seen: Dict[str, object] = {}
    for row in rows:
        url = row["label_link"]
        if not url:
            continue
        if url not in seen:
            try:
                seen[url] = fetcher.read_link(url)
            except Stop as stop:
                if stop.reason == "cache":
                    seen[url] = "unclear"
                else:
                    log(f"stopped: {stop.detail}")
                    return stop
        row["flags"]["LINK_DEAD"] = link_flag(seen[url])
        row["link_status"] = seen[url]
    return None


# ---------------------------------------------------------------------------- output

CSV_COLUMNS = ["disease_id", "disease_name", "medicine_id", "medicine_name", "box", "label_link", "status",
               "reason", *SAFETY_FLAGS, "matched_ingredients", "other_ingredients", "ingredients_from",
               "narrower_names", "other_type_names", "link_status"]


def write_csv(rows: List[dict], path: pathlib.Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_COLUMNS)
        for r in rows:
            writer.writerow([r["disease_id"], r["disease_name"], r["medicine_id"], r["medicine_name"], r["box"],
                             r["label_link"], r["status"], r["reason"], *[r["flags"][f] for f in SAFETY_FLAGS],
                             r["matched"], r["others"], r["ingredients_from"], r["narrower_names"],
                             r["other_type_names"], r.get("link_status", "")])


def flagged(row: dict) -> List[str]:
    return [f for f in SAFETY_FLAGS if row["flags"][f] == "yes"]


BOXES = ("main", "narrower", "wider")


def summary(rows: List[dict], stopped: Optional[Stop], first_given: bool, listed_cap: int = 200) -> str:
    def by_box(test) -> List[int]:
        counts = [sum(1 for r in rows if r["box"] == b and test(r)) for b in BOXES]
        return counts + [sum(counts)]

    def line(label: str, test) -> str:
        return "| " + label + " | " + " | ".join(str(n) for n in by_box(test)) + " |"

    def read(r):  # the label was found in openFDA
        return r["status"] == "checked" and r["flags"]["NOT_IN_OPENFDA"] == "no"

    head = ["| | Main list | Narrower box | Wider-group box | All |", "|---|---|---|---|---|"]
    reasons = sorted({r["reason"] for r in rows if r["status"] == "not checked"})
    lines = [OPENING_LINE, "", f"Pages with rows: {len({r['disease_id'] for r in rows})}", "",
             "## Rows", ""] + head
    lines += [line("Rows on the Approved tab", lambda r: True),
              line("Rows checked", lambda r: r["status"] == "checked"),
              line("Rows not checked", lambda r: r["status"] == "not checked")]
    lines += [line(f"- {reason}", lambda r, q=reason: r["status"] == "not checked" and r["reason"] == q)
              for reason in reasons]
    lines += ["", "## Flags (rows with the flag)", ""] + head
    lines += [line(f, lambda r, f=f: r["flags"][f] == "yes") for f in SAFETY_FLAGS]
    lines += [line("Rows with at least one flag", lambda r: bool(flagged(r)))]
    lines += ["", "## Counts that are not flags", ""] + head
    lines += [line("DailyMed 404 (DailyMed's SPL file for the set_id answered 404)", lambda r: r.get("spl_status") == 404),
              line("Source record address gave no clear answer (LINK_DEAD blank)",
                   lambda r: bool(r["label_link"]) and r["flags"]["LINK_DEAD"] == "")]
    lines += ["", "NARROWER_TYPE and OTHER_TYPE are looked at on main-list rows only, so they are 0 in the "
              "other two boxes. In the narrower box, DISEASE_NOT_NAMED looks for the narrower disease's own "
              "name and synonyms."]
    lines += ["", "## Blank flags (counted, not guessed)", ""] + head
    lines += [line("Checked rows with no ingredient names to read",
                   lambda r: r["status"] == "checked" and r["ingredients_from"] in ("none", "")),
              line("Rows with ingredient names from openFDA",
                   lambda r: r["ingredients_from"] in ("substance_name", "generic_name")),
              line("Rows with ingredient names from DailyMed's SPL file", lambda r: r["ingredients_from"] == "dailymed_spl"),
              line("Rows read with no indications to read", lambda r: read(r) and r["flags"]["DISEASE_NOT_NAMED"] == "")]
    lines += ["", "A blank flag in the CSV means the label's words were not there to read (not found, "
              "not checked, or the section was missing). NOT_IN_OPENFDA says nothing about whether a label "
              "is archived."]
    if stopped:
        lines += ["", f"The run stopped early: {stopped.detail}. Run it again to continue from the saved answers."]
    flagged_rows = [r for r in rows if flagged(r)]
    pri = [r for r in flagged_rows if r["priority"]]
    rest = [r for r in flagged_rows if not r["priority"]]

    def table(items: List[dict]) -> List[str]:
        out = ["| Disease | Medicine | Box | Flags |", "|---|---|---|---|"]
        out += [f"| {r['disease_name']} | {r['medicine_name']} | {r['box']} | {', '.join(flagged(r))} |"
                for r in items]
        return out

    lines += ["", "## Flagged rows on the pages in the --first file", ""]
    lines += table(pri) if pri else ["None." if first_given else "No --first file was supplied."]
    lines += ["", "## Flagged rows on the other pages", ""]
    lines += table(rest[:listed_cap]) if rest else ["None."]
    if len(rest) > listed_cap:
        lines += ["", f"The first {listed_cap} of {len(rest)} are shown here. The rest are in label_check.csv."]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, help="read only the first N pages")
    ap.add_argument("--first", type=pathlib.Path, help="file of page slugs whose flagged rows come first")
    ap.add_argument("--cache-only", action="store_true",
                    help="make no requests: use the saved answers, mark the rest not checked")
    ap.add_argument("--pages", type=pathlib.Path, default=PAGES)
    ap.add_argument("--ot", type=pathlib.Path, default=OT_COPY)
    ap.add_argument("--cache", type=pathlib.Path, default=CACHE_DIR)
    ap.add_argument("--out", type=pathlib.Path, default=OUT_DIR)
    args = ap.parse_args(argv)
    for needed in (args.pages, args.ot):
        if not needed.exists():
            print(f"missing {needed.name}: build it first (see the top of this file)")
            return 2
    key = os.environ.get("OPENFDA_API_KEY") or None
    print("OPENFDA_API_KEY is set" if key else "no OPENFDA_API_KEY: the daily cap applies")
    first = read_first(args.first)
    pages = load_pages(args.pages, first, args.limit)
    abbreviations: Dict[str, List[str]] = {}
    for entry in json.loads(ABBREVIATIONS.read_text()):
        abbreviations.setdefault(entry["disease_id"], []).append(entry["abbreviation"])
    fetcher = Fetcher(args.cache, key, **({"get": _no_request, "spl": _no_request} if args.cache_only else {}))
    rows, stopped = check(pages, fetcher, Ontology(args.ot), abbreviations)
    if stopped and stopped.reason == "network":
        print(f"network blocked or refused: {stopped.detail}. Nothing was written.")
        return 2
    write_csv(rows, args.out / "label_check.csv")
    (args.out / "label_check_summary.md").write_text(summary(rows, stopped, bool(first)))
    print(f"{len(rows)} rows on {len(pages)} pages; {fetcher.requests} requests this run; "
          f"written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
