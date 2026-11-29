import json, pathlib, time, requests
OUT = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36/extra_introspection")
S = {"live":"https://api.platform.opentargets.org/api/v4/graphql","staging":"https://api.staging.platform.opentargets.xyz/api/v4/graphql"}
Q='query($n:String!){ __type(name:$n){ name fields{ name args{ name type{ name kind ofType{ name kind } } defaultValue } } } }'
for n in ("Disease","Target","DrugAndClinicalCandidates","Pagination"):
  for side,u in S.items():
    p=OUT/side/f"args_{n}.json"
    if p.exists(): continue
    body={"query":Q,"variables":{"n":n}}
    r=requests.post(u,json=body,timeout=60,headers={"User-Agent":"moonlight-staging-check"})
    rec={"side":side,"kind":"extra_introspection","url":u,"request":body,"http_status":r.status_code,"answer":r.json()}
    p.write_text(json.dumps(rec,separators=(",",":")))
    t=(rec["answer"].get("data") or {}).get("__type") or {}
    for f in t.get("fields") or []:
        if f["name"] in("drugAndClinicalCandidates","associatedTargets","drugs"): print(side,n,f["name"],json.dumps(f["args"]))
    time.sleep(1.5)
