"""Step 1: Moonlight's questions (the query texts in moonlight/fetch.py) mapped to
download datasets and columns. Every dataset and column named here is checked
against the real Parquet schema of the downloaded files; a missing one stops
the script. Writes fixtures/local_copy_3_38/question_map.json.

  python -I scripts/study_3_38/map_questions.py
"""
import json, sys, pathlib, glob
import duckdb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import LOCAL, REPO, EXTRACTS
sys.path.insert(0, str(REPO))
from moonlight import fetch

O = f"{LOCAL}/output"

# (question name, the query text from fetch.py, what is read, [(dataset, [columns])], how the answer is built)
MAP = [
    ("DataVersion", fetch.VERSION_QUERY, "meta.dataVersion.year/month/iteration", [],
     "Not a column in any Parquet file. The release is the folder name (26.09)."),
    ("DiseaseSearch", fetch.SEARCH_QUERY, "search(...) hits id/name/category, object.synonyms", [],
     "No dataset under output/ holds search. See step 5 (view/search_disease)."),
    ("DiseaseRecord", fetch.DISEASE_QUERY, "disease.id name description synonyms{relation terms}",
     [("disease", ["id", "name", "description", "synonyms"])],
     "synonyms is a struct: hasExactSynonym, hasRelatedSynonym, hasNarrowSynonym, hasBroadSynonym."),
    ("DiseaseFamily", fetch.FAMILY_QUERY, "disease.parents{id name}, children{id name}",
     [("disease", ["id", "name", "parents", "children"])],
     "parents and children hold ids; the names come from the same table (id -> name)."),
    ("AssociatedTargets", fetch.TARGETS_QUERY,
     "disease.therapeuticAreas{id}; associatedTargets count, rows score, datatypeScores{id score}, target{id approvedSymbol approvedName functionDescriptions}",
     [("disease", ["id", "therapeuticAreas"]),
      ("association_overall_indirect", ["diseaseId", "targetId", "associationScore"]),
      ("association_by_datatype_indirect", ["diseaseId", "targetId", "aggregationValue", "associationScore"]),
      ("target", ["id", "approvedSymbol", "approvedName", "functionDescriptions"])],
     "The API's default is the indirect association (count 7772 for asthma matches association_overall_indirect). Top 25 = order by associationScore desc."),
    ("TargetDrugs", fetch.TARGET_DRUGS_QUERY,
     "target.drugAndClinicalCandidates rows: drug{id name maximumClinicalStage drugWarnings parentMolecule childMolecules mechanismsOfAction indications}, clinicalReports{url}",
     [("clinical_target", ["id", "drugId", "targetId", "clinicalReportIds"]),
      ("drug_molecule", ["id", "name", "maximumClinicalStage", "parentId", "childChemblIds"]),
      ("drug_warning", ["chemblIds", "warningType"]),
      ("drug_mechanism_of_action", ["chemblIds", "actionType", "targets"]),
      ("clinical_indication", ["id", "drugId", "diseaseId", "maxClinicalStage"]),
      ("clinical_report", ["id", "url"])],
     "Rows are clinical_target rows for the protein, in ascending id order. A report's link is clinical_report.url, found through clinicalReportIds."),
    ("DiseaseDrugs", fetch.DISEASE_DRUGS_QUERY,
     "disease.drugAndClinicalCandidates rows: maxClinicalStage, drug{...as above without MoA/indications}, clinicalReports{url clinicalStage source}",
     [("clinical_indication", ["id", "drugId", "diseaseId", "maxClinicalStage", "clinicalReportIds"]),
      ("drug_molecule", ["id", "name", "maximumClinicalStage", "parentId", "childChemblIds"]),
      ("drug_warning", ["chemblIds", "warningType"]),
      ("clinical_report", ["id", "url", "clinicalStage", "source"])],
     "Rows are clinical_indication rows for the disease, in ascending id order."),
    ("Drugs (batched, fetch_drug_facts)", fetch._DRUG_FIELDS,
     "drug(chemblId) id name maximumClinicalStage drugWarnings parentMolecule childMolecules",
     [("drug_molecule", ["id", "name", "maximumClinicalStage", "parentId", "childChemblIds"]),
      ("drug_warning", ["chemblIds", "warningType"])],
     "A drug id that is not in drug_molecule is answered null, as the API does."),
]

out = []
for name, text, reads, datasets, how in MAP:
    checked = []
    for ds, cols in datasets:
        schema = {r[0]: r[1] for r in duckdb.sql(
            f"describe select * from read_parquet('{O}/{ds}/*.parquet')").fetchall()}
        missing = [c for c in cols if c not in schema]
        if missing:
            sys.exit(f"{ds} has no column {missing}")
        checked.append({"dataset": ds, "columns": {c: schema[c] for c in cols}})
    out.append({"question": name, "reads": reads, "datasets": checked, "how": how,
                "query_text_chars": len(text)})
    print(name, "->", [d["dataset"] for d in checked])
(EXTRACTS / "question_map.json").write_text(json.dumps(out, indent=1))
