"""Ticket 3.36, section 7 re-run with drugWarnings paged at 100. Offline. Adds approved_w100 etc. to analysis.json."""
import copy, json, os, pathlib, sys, tempfile, time
from unittest import mock
os.environ["MOONLIGHT_FIRESTORE_CACHE"]="0"
sys.path.insert(0,"/home/user/moonlight")
from moonlight import cache, fetch
from moonlight.records import Disease
FX=pathlib.Path("/home/user/moonlight/fixtures/staging_3_36"); SC=pathlib.Path(sys.argv[1])
A=json.loads((SC/"analysis.json").read_text())
diseases=json.loads((FX/"diseases.json").read_text())
def to_old(node):
    if isinstance(node,dict):
        return {k:([to_old(x) for x in v["rows"]] if k=="drugWarnings" and isinstance(v,dict) and "rows" in v else to_old(v)) for k,v in node.items()}
    if isinstance(node,list): return [to_old(x) for x in node]
    return node
def run(fn,answer,disease):
    cache.forget_memory(); os.environ[cache.FOLDER_VARIABLE]=tempfile.mkdtemp(prefix="a2_"); fetch.forget_version()
    fetch._version="26.12"; fetch._version_read_at=time.monotonic()
    with mock.patch.object(fetch,"_send",lambda body: copy.deepcopy(answer)): return fn(disease)
def listed(L): return {x.name:[x.id]+sorted(f[0] for f in x.forms) for x in L}
def assemble(i):
    pages=sorted((FX/"extra_paged/staging/disease_drugs_warnings100").glob(f"{i}.page*.json"),key=lambda p:int(p.stem.split("page")[1]))
    rows=[];count=None
    for p in pages:
        rec=json.loads(p.read_text()); assert rec["http_status"]==200 and not rec["answer"].get("errors")
        c=rec["answer"]["data"]["disease"]["drugAndClinicalCandidates"]; rows+=c["rows"]; count=c["count"]
    return {"data":{"disease":{"id":i,"drugAndClinicalCandidates":{"count":count,"rows":rows}}}},len(pages)
def warn_nodes(row):
    d=row["drug"]; out=[("drug",d)]
    if d.get("parentMolecule"): out.append(("parent",d["parentMolecule"]))
    out+= [("child",c) for c in d.get("childMolecules") or []]
    return out
res=[];checks=[];moved=[]
for d in diseases:
    i=d["id"]; disease=Disease(id=i,name=d["name"])
    new,npages=assemble(i)
    oldrec=json.loads((FX/"extra_paged/staging/disease_drugs"/f"{i}.json").read_text())["answer"]
    ids=lambda a: sorted(r["drug"]["id"] for r in a["data"]["disease"]["drugAndClinicalCandidates"]["rows"])
    over=[];hidden={}
    for r in new["data"]["disease"]["drugAndClinicalCandidates"]["rows"]:
        for role,n in warn_nodes(r):
            w=n["drugWarnings"]
            if w["count"]!=len(w["rows"]) or w["count"]>100: over.append((n["id"],w["count"],len(w["rows"])))
            if w["count"]>10: hidden[n["id"]]=(role,n["name"],w["count"])
    checks.append({"disease":i,"pages":npages,"same_medicine_ids_as_old_paged":ids(new)==ids(oldrec),
                   "rows":len(ids(new)),"count":new["data"]["disease"]["drugAndClinicalCandidates"]["count"],
                   "warning_lists_not_complete":over,"nodes_with_more_than_10_warnings":len(hidden),
                   "hidden_nodes":sorted([k,v[0],v[1],v[2]] for k,v in hidden.items())})
    live=json.loads((FX/"live/disease_drugs"/f"{i}.ask1.json").read_text())["answer"]
    L=listed(run(fetch.fetch_approved,live,disease))
    O=listed(run(fetch.fetch_approved,to_old(oldrec),disease))
    N=listed(run(fetch.fetch_approved,to_old(new),disease))
    Wo={x.name for x in run(fetch.fetch_withdrawn,to_old(oldrec),disease)}
    Wn={x.name for x in run(fetch.fetch_withdrawn,to_old(new),disease)}
    res.append({"disease":i,"name":d["name"],"live_count":len(L),"staging_default_warnings_count":len(O),"staging_count":len(N),
        "gained":sorted([n,v] for n,v in N.items() if n not in L),"lost":sorted([n,v] for n,v in L.items() if n not in N),
        "same_name_different_forms":sorted([n,L[n],N[n]] for n in L if n in N and L[n]!=N[n])})
    checks[-1]["withdrawn_list_same_before_and_after"]=(Wo==Wn); checks[-1]["withdrawn_families_before"]=len(Wo); checks[-1]["withdrawn_families_after"]=len(Wn)
    checks[-1]["approved_list_same_before_and_after"]=(O==N)
    # moved between Approved and left out because of the change
    for n in sorted(set(O)-set(N)):
        # which nodes of this family now show a withdrawal that the default page did not
        why=[]
        for r in new["data"]["disease"]["drugAndClinicalCandidates"]["rows"]:
            if (r["drug"].get("parentMolecule") or r["drug"])["name"]==n or r["drug"]["name"]==n:
                for role,node in warn_nodes(r):
                    ws=node["drugWarnings"]["rows"]
                    if any((x.get("warningType") or "").lower()==fetch.WITHDRAWN for x in ws[10:]) and not any((x.get("warningType") or "").lower()==fetch.WITHDRAWN for x in ws[:10]):
                        why.append((role,node["id"],node["name"],node["drugWarnings"]["count"]))
        moved.append({"disease":i,"name":d["name"],"medicine":n,"ids":O[n],"direction":"Approved -> left out","withdrawn_list_after":n in Wn,"withdrawn_list_before":n in Wo,"first_withdrawal_seen_beyond_row_10":sorted(set(why))})
    for n in sorted(set(N)-set(O)):
        moved.append({"disease":i,"name":d["name"],"medicine":n,"ids":N[n],"direction":"left out -> Approved","withdrawn_list_after":n in Wn,"withdrawn_list_before":n in Wo,"first_withdrawal_seen_beyond_row_10":[]})
A["approved_w100"]=res; A["w100_checks"]=checks; A["w100_moved"]=moved
(SC/"analysis.json").write_text(json.dumps(A,indent=1,default=list))
for c in checks: print(c["disease"],c["pages"],c["rows"],c["count"],c["same_medicine_ids_as_old_paged"],c["warning_lists_not_complete"],c["hidden_nodes"],c["withdrawn_families_before"],c["withdrawn_families_after"],c["withdrawn_list_same_before_and_after"],c["approved_list_same_before_and_after"])
print("MOVED",moved)
for x in res: print(x["name"],x["live_count"],x["staging_default_warnings_count"],x["staging_count"],len(x["gained"]),len(x["lost"]))
