import json, pathlib, sys, time, requests
sys.path.insert(0,"/home/user/moonlight")
from moonlight import fetch
FX=pathlib.Path("/home/user/moonlight/fixtures/staging_3_36"); OUT=FX/"extra_notfound"
S={"live":"https://api.platform.opentargets.org/api/v4/graphql","staging":"https://api.staging.platform.opentargets.xyz/api/v4/graphql"}
def adapt(q): return q.replace("drugWarnings { warningType }","drugWarnings { rows { warningType } }").replace("datatypeScores { id score }","datasourceScores { id score }")
real=json.load(open(FX/"staging/batched_drugs/batch_000.json"))["request"]["variables"]["id0"]
cases=[("disease_drugs","unknown_disease",fetch.DISEASE_DRUGS_QUERY,{"diseaseId":"MONDO_9999999"}),
 ("disease","unknown_disease",fetch.DISEASE_QUERY,{"diseaseId":"MONDO_9999999"}),
 ("target_drugs","unknown_target",fetch.TARGET_DRUGS_QUERY,{"targetId":"ENSG00000000000"}),
 ("target_drugs","target_without_drugs_ENSG00000000003",fetch.TARGET_DRUGS_QUERY,{"targetId":"ENSG00000000003"})]
# batched with one real and one unknown medicine, built by fetch.py's own code
from unittest import mock
seen=[]
with mock.patch.object(fetch,"_ask",lambda q,v:(seen.append((q,v)) or {})): fetch.fetch_drug_facts([real,"CHEMBL0"])
cases.append(("batched_drugs","one_real_one_unknown",seen[0][0],seen[0][1]))
for kind,name,q,v in cases:
  for side,u in S.items():
    p=OUT/side/kind/f"{name}.json"
    if p.exists(): continue
    query=q if side=="live" else adapt(q)
    body={"query":query,"variables":v}
    r=requests.post(u,json=body,timeout=60,headers={"User-Agent":"moonlight-staging-check"})
    try: a=r.json()
    except ValueError: a=None
    rec={"side":side,"kind":kind+"_NOTFOUND","url":u,"request":body,"http_status":r.status_code,"answer":a}
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(rec,separators=(",",":")))
    print(side,kind,name,r.status_code,json.dumps(a)[:300],flush=True); time.sleep(1.5)
