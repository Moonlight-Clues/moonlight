import json, pathlib, sys, time, requests
sys.path.insert(0,"/home/user/moonlight")
from moonlight import fetch
FX=pathlib.Path("/home/user/moonlight/fixtures/staging_3_36")
OUT=FX/"extra_variants"
U="https://api.staging.platform.opentargets.xyz/api/v4/graphql"
def adapt(q):
    q=q.replace("drugWarnings { warningType }","drugWarnings { rows { warningType } }")
    q=q.replace("datatypeScores { id score }","datasourceScores { id score }")
    return q
n=0
def go(kind,name,query,variables):
    global n
    p=OUT/"staging"/kind/f"{name}.json"
    if p.exists(): return
    body={"query":adapt(query),"variables":variables}
    r=requests.post(U,json=body,timeout=60,headers={"User-Agent":"moonlight-staging-check"})
    rec={"side":"staging","kind":kind+"_VARIANT","url":U,"request":body,"original_query_text_unchanged_in":"moonlight/fetch.py","http_status":r.status_code,"answer":r.json()}
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(rec,separators=(",",":")))
    a=rec["answer"]; print(kind,name,r.status_code,"data" if a.get("data") else "NODATA",[e["message"][:90] for e in a.get("errors",[])][:2],flush=True)
    time.sleep(1.5)
diseases=json.load(open(FX/"diseases.json"))
tops=json.load(open(FX/"proteins_used.json"))
# one protein per disease page: the same ones the probe asked
asked=sorted(p.stem for p in (FX/"staging"/"target_drugs").glob("*.json"))
for d in diseases:
    go("disease_drugs",d["id"],fetch.DISEASE_DRUGS_QUERY,{"diseaseId":d["id"]})
    go("targets",d["id"],fetch.TARGETS_QUERY,{"diseaseId":d["id"],"size":25})
for t in asked:
    go("target_drugs",t,fetch.TARGET_DRUGS_QUERY,{"targetId":t})
for b in ("batch_000","batch_062"):
    rec=json.load(open(FX/"staging"/"batched_drugs"/f"{b}.json"))
    go("batched_drugs",b,rec["request"]["query"],rec["request"]["variables"])
