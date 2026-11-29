"""A local stand-in for the Open Targets GraphQL door (fetch._send), built only
from the 26.09 Parquet downloads. Ticket 3.38, study only.

LocalOT.send(body) takes the same {"query": ..., "variables": ...} body that
moonlight/fetch.py sends and returns the same {"data": ...} shape, for the
questions Moonlight asks: DataVersion, DiseaseSearch (NOT answered: see the
report), DiseaseRecord, DiseaseFamily, AssociatedTargets, TargetDrugs,
DiseaseDrugs, and the batched Drugs question.

Row order: the API lists clinical_indication and clinical_target rows in
ascending order of their own "id" column (found by comparing with the saved
live answers: 11 of 11 diseases match), so that is the order used here.
"""
import glob
import math
import re
import duckdb

# Datasource weights for the overall score. Fitted to the saved live answers
# (fit_weights.py, otf_check.py); every datasource not named here counts 1.0.
WEIGHTS = {"europepmc": 0.2, "expression_atlas": 0.2, "impc": 0.2, "cancer_biomarkers": 0.5}
MAXHS = math.pi ** 2 / 6


class NotAnswerable(Exception):
    """A question the downloads cannot answer."""


class LocalOT:
    def __init__(self, local_dir, assoc_overall=None, assoc_datatype=None, version="26.09", association="otf"):
        """association: "otf" adds up view/association_otf the way the API does
        (what a build would use); "output" reads the precomputed
        output/association_*_indirect datasets (does NOT match live)."""
        self.association = association
        self.V = f"{local_dir}/view/"
        self.O = f"{local_dir}/output/"
        self.version = version
        self.assoc_overall = assoc_overall or self.O + "association_overall_indirect/*.parquet"
        self.assoc_datatype = assoc_datatype or self.O + "association_by_datatype_indirect/*.parquet"
        self.con = duckdb.connect()
        q = self.q
        # --- small tables held in memory --------------------------------
        self.disease = {r[0]: r for r in q(
            "select id,name,description,synonyms,parents,children,therapeuticAreas "
            f"from read_parquet('{self.O}disease/*.parquet')")}
        self.target = {r[0]: r for r in q(
            "select id,approvedSymbol,approvedName,functionDescriptions "
            f"from read_parquet('{self.O}target/*.parquet')")}
        self.drug = {r[0]: r for r in q(
            "select id,name,maximumClinicalStage,parentId,childChemblIds "
            f"from read_parquet('{self.O}drug_molecule/*.parquet')")}
        self.warn = {}
        for ids, wtype in q(f"select chemblIds,warningType from read_parquet('{self.O}drug_warning/*.parquet')"):
            for i in ids or []:
                self.warn.setdefault(i, []).append(wtype)
        self.moa = {}
        for ids, action, targets in q(
                f"select chemblIds,actionType,targets from read_parquet('{self.O}drug_mechanism_of_action/*.parquet')"):
            for i in ids or []:
                self.moa.setdefault(i, []).append((action, list(targets or [])))
        self.ind_by_drug, self.ind_by_disease = {}, {}
        for drug_id, disease_id, stage, reports in q(
                "select drugId,diseaseId,maxClinicalStage,clinicalReportIds "
                f"from read_parquet('{self.O}clinical_indication/*.parquet') order by id"):
            self.ind_by_drug.setdefault(drug_id, []).append((disease_id, stage))
            self.ind_by_disease.setdefault(disease_id, []).append((drug_id, stage, list(reports or [])))
        self.tgt_rows = {}
        for drug_id, target_id, reports in q(
                f"select drugId,targetId,clinicalReportIds from read_parquet('{self.O}clinical_target/*.parquet') order by id"):
            self.tgt_rows.setdefault(target_id, []).append((drug_id, list(reports or [])))
        self.report = {r[0]: r for r in q(
            f"select id,url,clinicalStage,source from read_parquet('{self.O}clinical_report/*.parquet')")}

    def q(self, sql):
        return self.con.execute(sql).fetchall()

    # ------------------------------------------------------------------
    def send(self, body):
        text, v = body["query"], body.get("variables") or {}
        if "DataVersion" in text:
            year, month = self.version.split(".")
            return {"data": {"meta": {"dataVersion": {"year": year, "month": month, "iteration": None}}}}
        if "DiseaseSearch" in text:
            raise NotAnswerable("search")
        if "DiseaseRecord" in text:
            return {"data": {"disease": self._disease_record(v["diseaseId"])}}
        if "DiseaseFamily" in text:
            return {"data": {"disease": self._family(v["diseaseId"])}}
        if "AssociatedTargets" in text:
            return {"data": {"disease": self._targets(v["diseaseId"], v["size"])}}
        if "query TargetDrugs" in text:
            return {"data": {"target": self._target_drugs(v["targetId"])}}
        if "query DiseaseDrugs" in text:
            return {"data": {"disease": self._disease_drugs(v["diseaseId"])}}
        if re.match(r"\s*query Drugs\(", text):
            return {"data": {key: self._drug(val) for key, val in v.items()}}
        raise NotAnswerable(text[:60])

    # ------------------------------------------------------------------
    def _synonyms(self, s):
        # disease.synonyms is a struct of four lists. The API lists all four
        # groups, in this order, empty ones too (checked against live).
        return [{"relation": relation, "terms": list((s or {}).get(relation) or [])}
                for relation in ("hasExactSynonym", "hasRelatedSynonym",
                                 "hasNarrowSynonym", "hasBroadSynonym")]

    def _disease_record(self, disease_id):
        r = self.disease.get(disease_id)
        if r is None:
            return None
        return {"id": r[0], "name": r[1], "description": r[2], "synonyms": self._synonyms(r[3])}

    def _family(self, disease_id):
        r = self.disease.get(disease_id)
        if r is None:
            return None
        def entries(ids):
            return [{"id": i, "name": self.disease[i][1]} for i in ids or [] if i in self.disease]
        return {"id": r[0], "name": r[1], "parents": entries(r[4]), "children": entries(r[5])}

    def _targets_otf(self, disease_id, size):
        """Top proteins from the evidence rows, as view/association_otf adds them up:
        the disease's rows and the rows of every disease in its descendants list;
        datasource score = sum(rowScore_i / i^2) / (pi^2/6); overall = same sum over
        the datasource scores times their weights; evidence kind = same sum over
        the unweighted datasource scores / sum(1/i^2, i=1..sources in the kind)."""
        r = self.disease.get(disease_id)
        ids = ",".join(repr(i) for i in [disease_id] + list(self.q(
            f"select descendants from read_parquet('{self.O}disease/*.parquet') where id='{disease_id}'")[0][0] or []))
        weights = "values " + ",".join(f"('{k}',{v})" for k, v in WEIGHTS.items())
        self.con.execute(f"""create or replace temp table ds as
          select targetId, datasourceId, datatypeId, sum(rowScore / (rn * rn)) / {MAXHS} as score
          from (select targetId, datasourceId, datatypeId, rowScore,
                       row_number() over (partition by targetId, datasourceId order by rowScore desc) rn
                from read_parquet('{self.V}association_otf/*.parquet') where diseaseId in ({ids}))
          group by all""")
        self.con.execute(f"""create or replace temp table overall as
          select targetId, sum(w / (rn * rn)) / {MAXHS} as score
          from (select ds.targetId, ds.score * coalesce(w.weight, 1.0) as w,
                       row_number() over (partition by ds.targetId order by ds.score * coalesce(w.weight, 1.0) desc) rn
                from ds left join ({weights}) w(datasourceId, weight) using (datasourceId))
          group by all""")
        count = self.q("select count(*) from overall")[0][0]
        top = self.q(f"select targetId, score from overall order by score desc, targetId limit {int(size)}")
        kinds = {}
        for t, kind, score in self.q(f"""
            select targetId, datatypeId, sum(score / (rn * rn)) / (select sum(1.0 / (i * i)) from range(1, 1 + max(n)) x(i))
            from (select *, row_number() over (partition by targetId, datatypeId order by score desc) rn,
                         count(*) over (partition by targetId, datatypeId) n from ds)
            where targetId in ({','.join(repr(t) for t, _ in top)}) group by all order by targetId, datatypeId"""):
            kinds.setdefault(t, []).append({"id": kind, "score": score})
        rows = []
        for target_id, score in top:
            t = self.target[target_id]
            rows.append({"score": score, "datatypeScores": kinds.get(target_id, []),
                         "target": {"id": t[0], "approvedSymbol": t[1], "approvedName": t[2],
                                    "functionDescriptions": list(t[3] or [])}})
        return {"id": r[0], "therapeuticAreas": [{"id": a} for a in r[6] or []],
                "associatedTargets": {"count": count, "rows": rows}}

    def _targets(self, disease_id, size):
        r = self.disease.get(disease_id)
        if r is None:
            return None
        if self.association == "otf":
            return self._targets_otf(disease_id, size)
        count = self.q(f"select count(*) from read_parquet('{self.assoc_overall}') where diseaseId='{disease_id}'")[0][0]
        top = self.q(
            f"select targetId,associationScore from read_parquet('{self.assoc_overall}') "
            f"where diseaseId='{disease_id}' order by associationScore desc, targetId limit {int(size)}")
        kinds = {}
        for target_id, kind, score in self.q(
                f"select targetId,aggregationValue,associationScore from read_parquet('{self.assoc_datatype}') "
                f"where diseaseId='{disease_id}' and targetId in ({','.join(repr(t) for t, _ in top)})"):
            kinds.setdefault(target_id, []).append({"id": kind, "score": score})
        rows = []
        for target_id, score in top:
            t = self.target[target_id]
            rows.append({"score": score, "datatypeScores": kinds.get(target_id, []),
                         "target": {"id": t[0], "approvedSymbol": t[1], "approvedName": t[2],
                                    "functionDescriptions": list(t[3] or [])}})
        return {"id": r[0], "therapeuticAreas": [{"id": a} for a in r[6] or []],
                "associatedTargets": {"count": count, "rows": rows}}

    # --- medicines -----------------------------------------------------
    def _warnings(self, drug_id):
        return [{"warningType": w} for w in self.warn.get(drug_id, [])]

    def _drug_core(self, drug_id):
        d = self.drug[drug_id]
        parent = self.drug.get(d[3]) if d[3] else None
        children = [self.drug[c] for c in d[4] or [] if c in self.drug]
        return {
            "id": d[0], "name": d[1], "maximumClinicalStage": d[2],
            "drugWarnings": self._warnings(d[0]),
            "parentMolecule": ({"id": parent[0], "name": parent[1], "drugWarnings": self._warnings(parent[0])}
                               if parent else None),
            "childMolecules": [{"id": c[0], "name": c[1], "drugWarnings": self._warnings(c[0])} for c in children],
        }

    def _drug(self, drug_id):
        return self._drug_core(drug_id) if drug_id in self.drug else None

    def _reports(self, ids, full):
        out = []
        for rid in ids:
            r = self.report.get(rid)
            if r is None:
                continue
            item = {"url": r[1]}
            if full:
                item.update({"clinicalStage": r[2], "source": r[3]})
            out.append(item)
        return out

    def _target_drugs(self, target_id):
        if target_id not in self.target:
            return None
        rows = []
        for drug_id, report_ids in self.tgt_rows.get(target_id, []):
            if drug_id not in self.drug:
                continue
            drug = self._drug_core(drug_id)
            drug["mechanismsOfAction"] = {"rows": [
                {"actionType": a, "targets": [{"id": t} for t in ts]} for a, ts in self.moa.get(drug_id, [])]}
            drug["indications"] = {"rows": [
                {"maxClinicalStage": s, "disease": {"id": d}} for d, s in self.ind_by_drug.get(drug_id, [])]}
            rows.append({"drug": drug, "clinicalReports": self._reports(report_ids, False)})
        return {"id": target_id, "drugAndClinicalCandidates": {"count": len(rows), "rows": rows}}

    def _disease_drugs(self, disease_id):
        if disease_id not in self.disease:
            return None
        rows = []
        for drug_id, stage, report_ids in self.ind_by_disease.get(disease_id, []):
            if drug_id not in self.drug:
                continue
            rows.append({"maxClinicalStage": stage, "drug": self._drug_core(drug_id),
                         "clinicalReports": self._reports(report_ids, True)})
        return {"id": disease_id, "drugAndClinicalCandidates": {"count": len(rows), "rows": rows}}
