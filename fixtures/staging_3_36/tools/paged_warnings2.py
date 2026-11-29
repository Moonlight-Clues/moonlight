import json, math, pathlib, sys, time, requests
sys.path.insert(0,"/home/user/moonlight")
from moonlight import fetch
FX=pathlib.Path("/home/user/moonlight/fixtures/staging_3_36"); OUT=FX/"extra_paged/staging/disease_drugs_warnings100"
U="https://api.staging.platform.opentargets.xyz/api/v4/graphql"
SIZE=100
def adapt(q,size,index,wsize=100):
    q=q.replace("drugWarnings { warningType }","drugWarnings(page: {index: 0, size: %d}) { count rows { warningType } }"%wsize)
    return q.replace("drugAndClinicalCandidates {","drugAndClinicalCandidates(page: {index: %d, size: %d}) {"%(index,size))
refused=0
for d in json.load(open(FX/"diseases.json")):
    i=d["id"]; index=0; count=None
    while count is None or index*SIZE<count:
        p=OUT/f"{i}.page{index}.json"
        if p.exists():
            a=json.loads(p.read_text())["answer"]
        else:
            body={"query":adapt(fetch.DISEASE_DRUGS_QUERY,SIZE,index),"variables":{"diseaseId":i}}
            r=requests.post(U,json=body,timeout=180,headers={"User-Agent":"moonlight-staging-check"})
            try:a=r.json()
            except ValueError:a=None
            rec={"side":"staging","kind":"disease_drugs_PAGED_WARNINGS100_VARIANT","url":U,"page_size":SIZE,"page_index":index,"warnings_page_size":100,"http_status":r.status_code,"request":body,"answer":a}
            p.write_text(json.dumps(rec,separators=(",",":")))
            time.sleep(1.5)
            if r.status_code!=200 or (a or {}).get("errors") or not (a or {}).get("data"):
                refused+=1; print(i,index,"REFUSED",r.status_code,[e["message"] for e in (a or {}).get("errors",[])][:1],flush=True)
                if refused>=2: print("STOP: two refusals"); sys.exit(3)
                break
            refused=0
        c=a["data"]["disease"]["drugAndClinicalCandidates"]; count=c["count"]
        print(i,"page",index,"rows",len(c["rows"]),"count",count,flush=True)
        index+=1
print("DONE")
