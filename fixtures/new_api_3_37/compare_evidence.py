"""Ticket 3.37, step 1b, items 2 and 3. "no_weights" runs fetch.kind_scores_from_sources, the rule
Moonlight uses on the new API; "documented_weights" is kept as the record of why weights are not applied. Offline. Reads only saved files:
  staging/probes/associationDatasources.json  (the API's own source -> kind list)
  live_evidence/MONDO_*.json                  (live: datatypeScores AND datasourceScores)
Rebuilds each kind's score from its sources, builds the "Linked to this disease by"
line both ways for every protein, and writes evidence_comparison.json.
Run from the repository root: python fixtures/new_api_3_37/compare_evidence.py"""
import glob, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from moonlight import engine, fetch  # noqa: E402
from moonlight.records import Target  # noqa: E402

LIST = json.loads((HERE / "staging/probes/associationDatasources.json").read_text())
KIND_OF = {row["datasource"]: row["datatype"] for row in LIST["answer"]["data"]["associationDatasources"]}
SOURCES_OF = {}
for source, kind in KIND_OF.items():
    SOURCES_OF.setdefault(kind, []).append(source)

# https://platform-docs.opentargets.org/associations ("Data source weights"): 0.2 for Europe PMC,
# Expression Atlas and IMPC, 0.5 for Cancer Biomarkers, 1 for all others. The page names them by
# display name; these are the same three-plus-one sources by id (not a source-to-kind table).
DOCUMENTED_WEIGHTS = {"europepmc": 0.2, "expression_atlas": 0.2, "impc": 0.2, "cancer_biomarkers": 0.5}


def kind_score(kind, source_scores, weights):
    """Harmonic sum of the kind's sources (those the answer lists, a listed 0 counts), each term
    score_i / i^2 with the scores sorted high to low, divided by the same sum for as many ones."""
    values = sorted((weights.get(s, 1) * source_scores[s] for s in SOURCES_OF[kind] if s in source_scores),
                    reverse=True)
    if not values:
        return None
    return sum(v / (i + 1) ** 2 for i, v in enumerate(values)) / sum(1 / (i + 1) ** 2 for i in range(len(values)))


def line_ids(scores, areas):
    return engine.evidence_ids(Target(id="x", symbol="x", name="x", score=1.0,
                                      evidence_scores=tuple(scores), disease_areas=tuple(areas)))


def main():
    out = {"source_to_kind_list": KIND_OF, "variants": {}}
    for name, weights in (("documented_weights", DOCUMENTED_WEIGHTS), ("no_weights", None)):
        exact = total = 0
        worst = 0.0
        differences = []
        proteins = 0
        for path in sorted(glob.glob(str(HERE / "live_evidence/MONDO_*.json"))):
            data = json.loads(pathlib.Path(path).read_text())["answer"]["data"]["disease"]
            areas = [a["id"] for a in data["therapeuticAreas"]]
            for row in data["associatedTargets"]["rows"]:
                sources = {s["id"]: s["score"] for s in row["datasourceScores"]}
                live = [(k["id"], k["score"]) for k in row["datatypeScores"]]
                rebuilt = []
                built = None if weights is not None else dict(
                    fetch.kind_scores_from_sources(sources, KIND_OF))  # the rule Moonlight uses
                for kind, score in live:
                    mine = kind_score(kind, sources, weights) if weights is not None else built[kind]
                    total += 1
                    error = abs(mine - score)
                    worst = max(worst, error)
                    exact += error < 1e-9
                    rebuilt.append((kind, mine))
                proteins += 1
                a, b = line_ids(live, areas), line_ids(rebuilt, areas)
                if a != b:
                    differences.append({"disease": pathlib.Path(path).stem, "protein": row["target"]["approvedSymbol"],
                                        "id": row["target"]["id"], "line_from_kinds": list(a),
                                        "line_from_sources": list(b)})
        out["variants"][name] = {"kind_scores": total, "equal_within_1e-9": exact, "largest_error": worst,
                                 "proteins": proteins, "lines_that_differ": len(differences),
                                 "differences": differences}
    (HERE / "evidence_comparison.json").write_text(json.dumps(out, indent=1))
    for name, v in out["variants"].items():
        print(name, {k: v[k] for k in v if k != "differences"})
    return out


if __name__ == "__main__":
    main()
