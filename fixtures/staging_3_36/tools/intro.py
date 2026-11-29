import json, pathlib, sys, time, requests
OUT = pathlib.Path("/home/user/moonlight/fixtures/staging_3_36/extra_introspection")
S = {"live":"https://api.platform.opentargets.org/api/v4/graphql","staging":"https://api.staging.platform.opentargets.xyz/api/v4/graphql"}
Q = 'query($n:String!){ __type(name:$n){ name kind fields{ name type{ name kind ofType{ name kind ofType{ name kind ofType{ name kind }}}} args{ name } } } }'
for n in ("DrugWarningPage","DrugWarning","TargetAssociation","Version","Drug"):
    for side,u in S.items():
        p = OUT/side/f"{n}.json"
        if p.exists(): continue
        body={"query":Q,"variables":{"n":n}}
        r=requests.post(u,json=body,timeout=60,headers={"User-Agent":"moonlight-staging-check"})
        rec={"side":side,"kind":"extra_introspection","url":u,"request":body,"http_status":r.status_code,"answer":r.json()}
        p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(rec,separators=(",",":")))
        t=((rec["answer"].get("data") or {}).get("__type") or {})
        print(side,n,r.status_code,[f["name"] for f in (t.get("fields") or [])])
        time.sleep(1.5)
