import json, pathlib, sys, time, requests
sys.path.insert(0,"/home/user/moonlight")
from moonlight import fetch
FX=pathlib.Path("/home/user/moonlight/fixtures/staging_3_36"); OUT=FX/"extra_paged"
U="https://api.staging.platform.opentargets.xyz/api/v4/graphql"
def adapt(q,size):
    q=q.replace("drugWarnings { warningType }","drugWarnings { rows { warningType } }")
    return q.replace("drugAndClinicalCandidates {","drugAndClinicalCandidates(page: {index: 0, size: %d}) {"%size)
def go(kind,name,query,variables,size):
    p=OUT/"staging"/kind/f"{name}.json"
    if p.exists(): return json.loads(p.read_text())
    body={"query":adapt(query,size),"variables":variables}
    r=requests.post(U,json=body,timeout=120,headers={"User-Agent":"moonlight-staging-check"})
    try: a=r.json()
    except ValueError: a=None
    rec={"side":"staging","kind":kind+"_PAGED_VARIANT","url":U,"page_size":size,"http_status":r.status_code,"request":body,"answer":a}
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(rec,separators=(",",":")))
    d=((a or {}).get("data") or {}); x=d.get("disease") or d.get("target") or {}
    c=x.get("drugAndClinicalCandidates") or {}
    print(kind,name,size,r.status_code,"count",c.get("count"),"rows",len(c.get("rows") or []),[e["message"][:100] for e in (a or {}).get("errors",[])][:2],flush=True)
    time.sleep(1.5); return rec
# one oversize probe, to see whether staging has a size limit
go("size_probe","MONDO_0005148_size100000",fetch.DISEASE_DRUGS_QUERY,{"diseaseId":"MONDO_0005148"},100000)
for d in json.load(open(FX/"diseases.json")):
    go("disease_drugs",d["id"],fetch.DISEASE_DRUGS_QUERY,{"diseaseId":d["id"]},1000)
for t in sorted(p.stem for p in (FX/"staging"/"target_drugs").glob("*.json")):
    go("target_drugs",t,fetch.TARGET_DRUGS_QUERY,{"targetId":t},1000)
