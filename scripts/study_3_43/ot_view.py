"""The Open Targets side of the study: what the saved live answers say.

Sources, all saved answers of the live API (Open Targets 26.09):
  * $S36/live/disease_drugs/*.ask1.json   each disease's own medicine list (ticket 3.36)
  * $LIVE_ANSWERS/*.json                  every answer recorded when 3.38 built the 11 pages
                                          (medicine lists of the neighbouring diseases, medicines on proteins)
Nothing here talks to the network.
"""
import glob, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import S36, LIVE_ANSWERS, REPO, PAGES
sys.path.insert(0, str(REPO))
from moonlight.records import stronger_stage
from moonlight import fetch

SECTIONS = ("approved", "being_studied", "narrower", "wider_group", "more_in_trials", "new_in_trials", "new_clues")


def _answers():
    paths = sorted(glob.glob(str(S36 / "live/disease_drugs/*.json"))) + sorted(glob.glob(str(LIVE_ANSWERS / "*.json")))
    for p in paths:
        j = json.loads(open(p).read())
        yield j["answer"] if "answer" in j else j


def load():
    """drugs: id -> drug object (as asked: warnings, parent, children);
    rows: disease id -> drug id -> {"stage", "reports": [(url, stage, source)]} (fullest answer kept)."""
    drugs, rows = {}, {}
    for a in _answers():
        data = a.get("data") or {}
        disease = data.get("disease")
        if disease and "drugAndClinicalCandidates" in (disease or {}):
            for r in disease["drugAndClinicalCandidates"]["rows"]:
                d = r["drug"]
                drugs.setdefault(d["id"], d)
                reports = [(c["url"], c.get("clinicalStage"), c.get("source")) for c in r["clinicalReports"]]
                old = rows.setdefault(disease["id"], {}).get(d["id"])
                if old is None or len(reports) > len(old["reports"]):
                    rows[disease["id"]][d["id"]] = {"stage": r["maxClinicalStage"], "reports": reports}
        target = data.get("target")
        if target and "drugAndClinicalCandidates" in (target or {}):
            for r in target["drugAndClinicalCandidates"]["rows"]:
                drugs.setdefault(r["drug"]["id"], r["drug"])
    return drugs, rows


def family_ids(drugs, family):
    """Every drug id of the family as Open Targets gives it: the parent, its listed
    tablet forms, and any drug that names the parent as its parent."""
    ids = {family}
    d = drugs.get(family)
    if d:
        ids |= {c["id"] for c in d.get("childMolecules") or []}
    ids |= {i for i, x in drugs.items() if (x.get("parentMolecule") or {}).get("id") == family}
    return ids


def page_cards():
    """Every card on the 11 pages: (disease id, section, family id, name)."""
    out = []
    for p in sorted(glob.glob(str(PAGES / "MONDO_*.json"))):
        page = json.loads(open(p).read())
        did = page["disease"]["id"]
        for s in SECTIONS:
            for c in page.get(s, []):
                out.append((did, s, c["id"], c["medicine"]))
    return out


def was_withdrawn(drug):
    return fetch._was_withdrawn(drug)


def stage_of_family(rows_for_disease, ids):
    stage = None
    reports = []
    for i in ids:
        r = rows_for_disease.get(i)
        if r:
            stage = stronger_stage(stage, r["stage"])
            reports += r["reports"]
    return stage, reports
