"""Steps 2 to 5: the regulator's earliest approval for each row, and one verdict.

  python -I scripts/study_3_45/check.py <fda_dir> <ema_xlsx>
US rows: Drugs@FDA data files (Products, Applications, Submissions). An application counts when one of
its products has, as its whole active ingredient, the medicine's name or one of its salt-form names
(rows.json), or the name followed only by salt or hydrate words. Combination products do not count.
The year is that of the earliest ORIG submission with status AP among those applications.
EU rows: the EMA medicines file, human medicines whose INN or active substance is one of those names;
the year is the earliest "Marketing authorisation date" (any status: authorised, withdrawn, expired).
No year is taken from ChEMBL. ChEMBL's year is used only to flag rows sold before formal approval.
Writes fixtures/year_check_3_45/checked.json.
"""
import csv, collections, datetime, difflib, json, pathlib, re, sys
import openpyxl
REPO = pathlib.Path(__file__).resolve().parents[2]
OUT = REPO / "fixtures" / "year_check_3_45"
fda, ema_file = pathlib.Path(sys.argv[1]), sys.argv[2]
rows = json.loads((OUT / "rows.json").read_text())["rows"]
pb = json.loads((OUT / "purple_book_attempt.json").read_text())
assert not pb["is_csv"], "the Purple Book file came back: read it before running this"
PB_WHY = (f"a biologic the file sourced from the Purple Book (CBER); not in the Drugs@FDA files, and the Purple Book data file "
          f"could not be downloaded (status {pb['status']}, the FDA site answered with {pb['final_url'].rsplit('/', 1)[-1]})")

SALT_WORDS = set("""HYDROCHLORIDE HCL DIHYDROCHLORIDE SODIUM DISODIUM POTASSIUM CALCIUM MAGNESIUM ZINC SULFATE BISULFATE MESYLATE
DIMESYLATE MALEATE FUMARATE HEMIFUMARATE TARTRATE BITARTRATE CITRATE ACETATE SUCCINATE PHOSPHATE DIPHOSPHATE BROMIDE HYDROBROMIDE
CHLORIDE IODIDE BESYLATE TOSYLATE NITRATE LACTATE GLUCONATE HYCLATE PAMOATE MEGLUMINE TROMETHAMINE MONOHYDRATE DIHYDRATE TRIHYDRATE
SESQUIHYDRATE HEMIHYDRATE ANHYDROUS HYDRATE MALATE OXALATE SALICYLATE LYSINE ARGININE ERBUMINE CILEXETIL MEDOXOMIL""".split())


def tab(name):
    return list(csv.DictReader(open(fda / name, encoding="latin-1"), delimiter="\t"))


apps = {a["ApplNo"]: a for a in tab("Applications.txt")}
prod = collections.defaultdict(set)
for p in tab("Products.txt"):
    prod[p["ApplNo"]].add(" ".join(p["ActiveIngredient"].upper().split()))
orig = {}
for s in tab("Submissions.txt"):
    if s["SubmissionType"] == "ORIG" and s["SubmissionStatus"] == "AP" and s["SubmissionStatusDate"]:
        d = s["SubmissionStatusDate"][:10]
        if s["ApplNo"] not in orig or d < orig[s["ApplNo"]]:
            orig[s["ApplNo"]] = d


def norm(text):
    """Capitals, hyphens and commas as spaces, single spaces, a trailing KIT dropped (radiopharmaceutical kits)."""
    t = " ".join(re.sub(r"[-,]", " ", text.upper()).split())
    return t[:-4] if t.endswith(" KIT") else t


def base_of(name):
    """The name without trailing salt or hydrate words: HEPARIN CALCIUM -> HEPARIN."""
    words = name.split()
    while len(words) > 1 and words[-1] in SALT_WORDS:
        words = words[:-1]
    # never reduce to a bare salt word: CALCIUM CHLORIDE must not become CALCIUM (and then match CALCIUM ACETATE)
    return name if words[0] in SALT_WORDS else " ".join(words)


def matches(ingredient, names):
    if ";" in ingredient:
        return None
    ing = norm(ingredient)
    if ing in names:
        return names[ing]
    for n in names:
        if n not in SALT_WORDS and n.split()[0] not in SALT_WORDS and ing.startswith(n + " ") and set(ing[len(n) + 1:].split()) <= SALT_WORDS:
            return "name followed only by salt or hydrate words"
    return None


def fda_earliest(names):
    found, combos = [], []
    for appl, ings in prod.items():
        how = None
        names = names
        for ing in ings:
            how = how or matches(ing, names)
            if ";" in ing and any(norm(x) in names or base_of(norm(x)) in names for x in ing.split(";")) and orig.get(appl):
                combos.append((orig[appl], appl, ing))
        if how:
            found.append((orig.get(appl), appl, apps.get(appl, {}).get("ApplType", "?"), sorted(ings), how))
    dated = sorted(f for f in found if f[0])
    return dated, [f for f in found if not f[0]], sorted(combos)


wb = openpyxl.load_workbook(ema_file, read_only=True)
ema = []
head = None
for r in wb.worksheets[0].iter_rows(values_only=True):
    if head is None:
        if r and r[0] == "Category":
            head = [str(h).split("\n")[0] if h else "" for h in r]
        continue
    if r[0] == "Human":
        ema.append(dict(zip(head, r)))


def ema_earliest(names):
    """Single-substance products only; a product with several substances is returned separately."""
    hits, combos = [], []
    for m in ema:
        if not m.get("Marketing authorisation date"):
            continue
        d = datetime.datetime.strptime(m["Marketing authorisation date"], "%d/%m/%Y").date().isoformat()
        for field in ("International non-proprietary name (INN)", "Active substance"):
            parts = [norm(x) for x in re.split(r"\s*/\s*|;", m.get(field) or "") if x.strip()]
            # a part one or two letters away from a name counts too (EMA spells Vocabria's salt "cabotegavir sodium")
            hit = [x for x in parts if x in names or base_of(x) in names
                   or any(difflib.SequenceMatcher(None, base_of(x), n).ratio() >= 0.9 for n in names)]
            if hit and len(hit) == len(parts):  # one substance (EMA sometimes lists the salt and the base, e.g. Vocabria)
                hits.append((d, m["EMA product number"], m["Name of medicine"], m["Medicine status"]))
                break
            if hit:
                combos.append((d, m["EMA product number"], m.get(field)))
                break
    return sorted(set(hits)), sorted(set(combos))


def file_appl(src):
    m = re.search(r"ApplNo=(\d+)", src or "")
    return m.group(1).zfill(6) if m else None


GAP = 15  # years
out = []
for r in rows:
    names = {norm(k): v for k, v in r["names"].items()}
    for k in list(names):
        names.setdefault(base_of(k), "the name without its salt word")
    fa0 = file_appl(r["file_source"])
    for ing in prod.get(fa0, []) if fa0 else []:
        if ";" not in ing:
            names.setdefault(norm(ing), f"ingredient of the application the file cites ({fa0})")
    region = r["region"]
    res = {k: r[k] for k in ("kind", "chembl_id", "name", "region", "file_year", "chembl_year", "on_card", "card_diseases", "file_source")}
    res["names_used"] = sorted(names)
    us, undated, combos = fda_earliest(names)
    res["names_used"] = sorted(names)
    eu, eu_combos = ema_earliest(names)
    res["fda_applications_found"] = len(us) + len(undated)
    res["fda_combination_products_skipped"] = len(combos)
    if combos:
        res["earliest_combination"] = {"date": combos[0][0], "application": combos[0][1], "ingredients": combos[0][2]}
    fa = file_appl(r["file_source"])
    if fa:
        res["file_application"] = fa
        res["file_application_orig_date"] = orig.get(fa)
        res["file_application_ingredients"] = sorted(prod.get(fa, []))
    if r["kind"] == "no entry":
        region = "US" if us else ("EU" if eu else None)
        res["region"] = region
    if region == "US":
        if us:
            d, appl, typ, ings, how = us[0]
            res.update(regulator_year=int(d[:4]), regulator_date=d, source_id=f"{typ} {appl}", regulator_ingredients=ings, matched_by=how)
        else:
            if "purplebook" in (r["file_source"] or ""):
                why = PB_WHY
            elif combos:
                why = f"approved in the US only inside combination products (earliest: {combos[0][2]}, application {combos[0][1]}, {combos[0][0]})"
            else:
                why = "no single-ingredient application with an approved ORIG submission under these names in Drugs@FDA"
            res.update(regulator_year=None, source_id="", why=why)
    elif region == "EU":
        if eu:
            d, num, med, status = eu[0]
            res.update(regulator_year=int(d[:4]), regulator_date=d, source_id=num, regulator_product=f"{med} ({status})")
        else:
            why = (f"centrally authorised only inside combination products (earliest: {eu_combos[0][2]}, {eu_combos[0][1]}, {eu_combos[0][0]})"
                   if eu_combos else "no central authorisation for this substance in the EMA medicines file (it may be authorised nationally)")
            res.update(regulator_year=None, source_id="", why=why)
    else:
        why = (f"approved in the US only inside combination products (earliest: {combos[0][2]}, application {combos[0][1]}, {combos[0][0]})"
               if combos else "found in neither Drugs@FDA nor the EMA medicines file (not a US or EU-central medicine under these names)")
        res.update(regulator_year=None, source_id="", why=why)
    ry = res["regulator_year"]
    pre = r["chembl_year"] is not None and r["chembl_year"] < 1938 and (ry is None or ry >= 1938)
    combo_only = ry is None and combos and "combination" in res.get("why", "")
    if combo_only:
        verdict = "COMBINATION-ONLY"
        d, appl, ing = combos[0]
        res.update(regulator_year=int(d[:4]), regulator_date=d, source_id=f"{apps.get(appl, {}).get('ApplType', '?')} {appl}",
                   combination=ing, region=res["region"] or "US")
        res["why"] = ""
    elif ry is None:
        verdict = "UNSURE"
    elif r["kind"] == "no entry":
        verdict = "ADD"
    elif pre:
        verdict = "PRE-1938"
    elif ry == r["file_year"] and region == "US" and r["chembl_year"] is not None and r["chembl_year"] <= ry - GAP:
        # ChEMBL (the pointer) knows an approval or sale far earlier than the first formal US approval: flag for
        # Kashish. The formal year stays. Colchicine and caffeine are the ticket's own examples.
        verdict = "PRE-1938"
        res["gap"] = ry - r["chembl_year"]
    elif ry == r["file_year"]:
        verdict = "KEEP"
    elif region == "US" and ry > r["file_year"] and not res.get("file_application_orig_date"):
        verdict = "UNSURE"
        res["why"] = (f"Drugs@FDA's earliest is {ry}, later than the file's {r['file_year']}, but the record the file cites "
                      f"({r['file_source']}) is not in the Drugs@FDA files, so the earlier year cannot be checked")
    else:
        verdict = "CORRECT"
    if ry is not None and region == "US" and res["regulator_date"] < "1939-01-01":
        verdict, res["why"] = "UNSURE", f"earliest ORIG date {res['regulator_date']} is before the 1938 Act: probably a placeholder in the data"
    res["verdict"] = verdict
    out.append(res)
summary = collections.Counter(o["verdict"] for o in out)
(OUT / "checked.json").write_text(json.dumps({"summary": dict(summary), "fda_files_dated": "see fda_file_dates.json", "rows": out}, indent=1))
print(dict(summary))
