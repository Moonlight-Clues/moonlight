"""Ticket P3. The local door: answers from Moonlight's own Open Targets copy.

Kashish's decision A, 3 Dec 2026: when the copy and live Open Targets
disagree, pages show the copy. Live is asked only when the copy is missing,
or the disease is not in it.

The copy is ONE SQLite file built by scripts/build_ot_copy.py (ticket P2) and
fetched at build time by moonlight/ot_fetch.py. It sits at
moonlight/moonlight_ot.sqlite (git-ignored); MOONLIGHT_OT_FILE names another
path. It is opened read-only, once, and never written.

It answers three of fetch.py's questions, in the same shape the live answer
has (the old API's shape, as fetch.py reads it), so every rule in fetch.py,
engine.py and filter.py runs on it unchanged:

    targets(disease_id, size)  AssociatedTargets: the disease's top proteins,
                               overall and evidence-kind scores (top 25)
    target_drugs(target_id)    TargetDrugs: the medicines acting on a protein
    disease_drugs(disease_id)  DiseaseDrugs: the disease's own medicine list

and, for ticket G17, one more:

    drug(drug_id)              one medicine form, as fetch_drug_facts asks for it
                               (a medicine asked for by id on a copy page)

Everything else (search, the disease record and its family) is asked live,
as before.

A disease is "in the copy" when the copy's disease table has its id. The
copy holds every disease of its release, and every disease's own list, so a
disease it does not have is new since that release.

Field names: the copy's tables are P2's (scripts/build_ot_copy.py SCHEMA);
the answer fields are the ones fetch.py's questions name.
"""

import json
import logging
import os
import pathlib
import sqlite3
import threading
from typing import Dict, Iterable, List, Optional, Tuple

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_FILE = HERE / "moonlight_ot.sqlite"
FILE_ENV = "MOONLIGHT_OT_FILE"
TOP = 25  # the copy holds each disease's top 25 proteins (P2)
GONE_LIVE_REMEMBERED = 10_000  # how many "not in the copy" diseases are remembered for the log

_log = logging.getLogger(__name__)


def file_path() -> pathlib.Path:
    """Where the copy is: MOONLIGHT_OT_FILE, or moonlight/moonlight_ot.sqlite."""
    named = os.environ.get(FILE_ENV)
    return pathlib.Path(named) if named else DEFAULT_FILE


def open_read_only(path: pathlib.Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{pathlib.Path(path).resolve().as_uri()}?mode=ro", uri=True,
                           check_same_thread=False)


class Copy:
    """The opened copy. One read-only connection per thread."""

    def __init__(self, path: pathlib.Path):
        self.path = pathlib.Path(path)
        self._local = threading.local()
        con = self._con()
        meta = dict(con.execute("select key, value from meta").fetchall())
        self.release: str = meta.get("release") or ""
        if not self.release:
            raise sqlite3.DatabaseError("the copy names no release")
        self.diseases = {row[0] for row in con.execute("select id from disease")}

    def _con(self) -> sqlite3.Connection:
        con = getattr(self._local, "con", None)
        if con is None:
            con = open_read_only(self.path)
            self._local.con = con
        return con

    def rows(self, sql: str, args=()) -> list:
        return self._con().execute(sql, args).fetchall()

    def one(self, sql: str, args=()):
        return self._con().execute(sql, args).fetchone()

    # ------------------------------------------------------------ diseases

    def disease_links(self, ids: Iterable[str]) -> Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]]:
        """Ticket SR1. id -> (its direct parents, its therapeutic areas), for
        each id the copy holds. The search reads these to order its results."""
        found = {}
        for disease_id in dict.fromkeys(ids):
            if disease_id not in self.diseases:
                continue
            row = self.one("select parents, therapeutic_areas from disease where id = ?", (disease_id,))
            if row:
                found[disease_id] = (tuple(json.loads(row[0] or "[]")), tuple(json.loads(row[1] or "[]")))
        return found

    # ------------------------------------------------------------ medicines

    def _warnings(self, drug_id: str) -> List[dict]:
        return [{"warningType": w} for (w,) in self.rows(
            "select warning_type from drug_warning where drug_id = ? order by seq", (drug_id,))]

    def _drug_core(self, drug_id: str) -> Optional[dict]:
        """A medicine form as both medicine questions ask for it."""
        row = self.one("select id, name, max_stage, parent_id, children from drug where id = ?",
                       (drug_id,))
        if row is None:
            return None
        parent = self.one("select id, name from drug where id = ?", (row[3],)) if row[3] else None
        children = []
        for child in json.loads(row[4] or "[]"):
            found = self.one("select id, name from drug where id = ?", (child,))
            if found:
                children.append({"id": found[0], "name": found[1],
                                 "drugWarnings": self._warnings(found[0])})
        return {"id": row[0], "name": row[1], "maximumClinicalStage": row[2],
                "drugWarnings": self._warnings(row[0]),
                "parentMolecule": ({"id": parent[0], "name": parent[1],
                                    "drugWarnings": self._warnings(parent[0])} if parent else None),
                "childMolecules": children}

    def drug(self, drug_id: str) -> Optional[dict]:
        """Ticket G17. One medicine asked for by id, in the shape live drug()
        sends it. None when the copy does not hold it."""
        return self._drug_core(drug_id)

    def disease_drugs(self, disease_id: str) -> dict:
        """The DiseaseDrugs answer's data. disease None when not in the copy."""
        if disease_id not in self.diseases:
            return {"disease": None}
        rows = []
        for seq, drug_id, stage in self.rows(
                "select seq, drug_id, stage from indication where disease_id = ? order by seq",
                (disease_id,)):
            drug = self._drug_core(drug_id)
            if drug is None:
                continue
            reports = [{"url": u, "clinicalStage": s, "source": src} for u, s, src in self.rows(
                "select r.url, r.stage, r.source from indication_report ir "
                "join report r on r.seq = ir.report_seq where ir.indication_seq = ? order by ir.pos",
                (seq,))]
            rows.append({"maxClinicalStage": stage, "drug": drug, "clinicalReports": reports})
        return {"disease": {"id": disease_id,
                            "drugAndClinicalCandidates": {"count": len(rows), "rows": rows}}}

    def target_drugs(self, target_id: str) -> dict:
        """The TargetDrugs answer's data. target None when the copy does not
        hold the protein (it holds the proteins of every top 25)."""
        if self.one("select 1 from target where id = ?", (target_id,)) is None:
            return {"target": None}
        rows = []
        for seq, drug_id in self.rows(
                "select seq, drug_id from target_drug where target_id = ? order by seq", (target_id,)):
            drug = self._drug_core(drug_id)
            if drug is None:
                continue
            drug["mechanismsOfAction"] = {"rows": [
                {"actionType": action, "targets": [{"id": t} for t in json.loads(targets or "[]")]}
                for action, targets in self.rows(
                    "select action_type, targets from moa where drug_id = ? order by seq", (drug_id,))]}
            drug["indications"] = {"rows": [
                {"maxClinicalStage": stage, "disease": {"id": disease}}
                for disease, stage in self.rows(
                    "select disease_id, stage from indication where drug_id = ? order by seq", (drug_id,))]}
            reports = [{"url": u} for (u,) in self.rows(
                "select r.url from target_drug_report tr join report r on r.seq = tr.report_seq "
                "where tr.target_drug_seq = ? order by tr.pos", (seq,))]
            rows.append({"drug": drug, "clinicalReports": reports})
        return {"target": {"id": target_id,
                           "drugAndClinicalCandidates": {"count": len(rows), "rows": rows}}}

    # ------------------------------------------------------------- proteins

    def targets(self, disease_id: str, size: int = TOP) -> dict:
        """The AssociatedTargets answer's data, highest score first."""
        if disease_id not in self.diseases:
            return {"disease": None}
        areas = self.one("select therapeutic_areas from disease where id = ?", (disease_id,))[0]
        counted = self.one("select n from association_count where disease_id = ?", (disease_id,))
        kinds: Dict[str, List[dict]] = {}
        for target_id, kind, score in self.rows(
                "select target_id, kind, score from top_target_kind where disease_id = ? "
                "order by target_id, kind", (disease_id,)):
            kinds.setdefault(target_id, []).append({"id": kind, "score": score})
        rows = []
        for target_id, score, symbol, name, texts in self.rows(
                "select t.target_id, t.score, g.symbol, g.name, g.function_texts "
                "from top_target t left join target g on g.id = t.target_id "
                "where t.disease_id = ? order by t.rank limit ?", (disease_id, int(size))):
            rows.append({"score": score, "datatypeScores": kinds.get(target_id, []),
                         "target": {"id": target_id, "approvedSymbol": symbol, "approvedName": name,
                                    "functionDescriptions": json.loads(texts) if texts else []}})
        return {"disease": {"id": disease_id,
                            "therapeuticAreas": [{"id": a} for a in json.loads(areas or "[]")],
                            "associatedTargets": {"count": counted[0] if counted else len(rows),
                                                  "rows": rows}}}


# ------------------------------------------------------------- the one copy

_lock = threading.Lock()
_copy: Optional[Copy] = None
_tried = False
_gone_live: set = set()


def current() -> Optional[Copy]:
    """The opened copy, or None when there is none (missing or unreadable).
    Tried once; a missing copy is written in the log once."""
    global _copy, _tried
    with _lock:
        if not _tried:
            _tried = True
            path = file_path()
            if not path.is_file():
                _log.warning("Moonlight's Open Targets copy is not at %s: every question is asked live.",
                             path)
            else:
                try:
                    _copy = Copy(path)
                except sqlite3.Error as error:
                    _log.warning("Moonlight's Open Targets copy at %s cannot be read (%s): every "
                                 "question is asked live.", path, error)
                    _copy = None
        return _copy


def release() -> Optional[str]:
    """The copy's Open Targets release, like "26.09". None with no copy."""
    found = current()
    return found.release if found else None


def holds(disease_id: str) -> bool:
    """Is this disease in the copy? A disease that is not is logged once."""
    found = current()
    if found is not None and disease_id in found.diseases:
        return True
    if found is not None:
        with _lock:
            if disease_id not in _gone_live and len(_gone_live) < GONE_LIVE_REMEMBERED:
                _gone_live.add(disease_id)
                _log.warning("%s is not in Moonlight's Open Targets copy %s: its page is asked live.",
                             disease_id, found.release)
    return False


def forget() -> None:
    """Close and forget the copy, so the next question opens it again (tests)."""
    global _copy, _tried
    with _lock:
        _copy, _tried = None, False
        _gone_live.clear()
