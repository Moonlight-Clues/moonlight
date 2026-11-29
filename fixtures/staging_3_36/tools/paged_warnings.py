import json, pathlib, sys, time, requests
sys.path.insert(0,"/home/user/moonlight")
from moonlight import fetch
FX=pathlib.Path("/home/user/moonlight/fixtures/staging_3_36"); OUT=FX/"extra_paged/staging/disease_drugs_warnings100"
U="https://api.staging.platform.opentargets.xyz/api/v4/graphql"
def adapt(q,size=1000,wsize=100):
    q=q.replace("drugWarnings { warningType }","drugWarnings(page: {index: 0, size: %d}) { count rows { warningType } }"%wsize)
    return q.replace("drugAndClinicalCandidates {","drugAndClinicalCandidates(page: {index: 0, size: %d}) {"%size)
fails=0
for d in json.load(open(FX/"diseases.json")):
    p=OUT/f"{d['id']}.json"
    if p.exists(): continue
    body={"query":adapt(fetch.DISEASE_DRUGS_QUERY),"variables":{"diseaseId":d["id"]}}
    r=requests.post(U,json=body,timeout=180,headers={"User-Agent":"moonlight-staging-check"})
    try:a=r.json()
    except ValueError:a=None
    rec={"side":"staging","kind":"disease_drugs_PAGED_WARNINGS100_VARIANT","url":U,"page_size":1000,"warnings_page_size":100,"http_status":r.status_code,"request":body,"answer":a}
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(rec,separators=(",",":")))
    c=(((a or {}).get("data") or {}).get("disease") or {}).get("drugAndClinicalCandidates") or {}
    print(d["id"],r.status_code,"count",c.get("count"),"rows",len(c.get("rows") or []),[e["message"] for e in (a or {}).get("errors",[])][:1],flush=True)
    if (a or {}).get("errors"):
        fails+=1
        if fails>=2: print("STOP: two refusals"); break
    time.sleep(1.5)
