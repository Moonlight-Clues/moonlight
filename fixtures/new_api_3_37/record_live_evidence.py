"""Ticket 3.37, step 1b. Saves LIVE answers (never staging): Open Targets' own
list of sources and kinds, and for each of the 11 diseases the top-25 proteins
with BOTH datatypeScores and datasourceScores. One request at a time."""
import json, pathlib, time, requests

URL = "https://api.platform.opentargets.org/api/v4/graphql"
HERE = pathlib.Path(__file__).resolve().parent / "live_evidence"
SOURCES = "query Sources { associationDatasources { datasource datatype } }"
BOTH = """
query BothScores($diseaseId: String!, $size: Int!) {
  disease(efoId: $diseaseId) {
    id
    therapeuticAreas { id }
    associatedTargets(page: {index: 0, size: $size}) {
      count
      rows { score datatypeScores { id score } datasourceScores { id score } target { id approvedSymbol } }
    }
  }
}
"""
DISEASES = ["MONDO_0002050", "MONDO_0004979", "MONDO_0005027", "MONDO_0005148", "MONDO_0005180",
            "MONDO_0008383", "MONDO_0011996", "MONDO_0018874", "MONDO_0018912", "MONDO_0015924",
            "MONDO_0005249"]

def ask(name, query, variables):
    body = {"query": query, "variables": variables}
    r = requests.post(URL, json=body, timeout=60)
    (HERE / name).write_text(json.dumps(
        {"side": "live", "url": URL, "request": body, "http_status": r.status_code,
         "answer": r.json()}, indent=1))
    time.sleep(1.5)

if __name__ == "__main__":
    ask("association_datasources.json", SOURCES, {})
    for d in DISEASES:
        ask(f"{d}.json", BOTH, {"diseaseId": d, "size": 25})
