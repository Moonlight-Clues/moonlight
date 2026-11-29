"""The ChEMBL side: the seven extracted tables, indexed. Reads $WORK/chembl37_extract.sqlite."""
import sqlite3, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import DB, OT_LOCAL


class Chembl:
    def __init__(self):
        c = sqlite3.connect(DB)
        self.mol = {}          # chembl_id -> dict
        self.by_reg = {}       # molregno -> dict
        for reg, name, cid, phase, first, wflag, mtype, avail, bbox in c.execute(
                "select molregno, pref_name, chembl_id, max_phase, first_approval, withdrawn_flag, molecule_type, availability_type, black_box_warning "
                "from molecule_dictionary"):
            d = {"molregno": reg, "name": name, "id": cid, "max_phase": phase, "first_approval": first,
                 "withdrawn_flag": wflag, "type": mtype, "availability": avail, "black_box": bbox}
            self.mol[cid] = d
            self.by_reg[reg] = d
        self.parent = {}       # molregno -> parent molregno
        self.children = {}     # parent molregno -> [molregno, ...] (not itself)
        for reg, par in c.execute("select molregno, parent_molregno from molecule_hierarchy"):
            self.parent[reg] = par
            if par is not None and par != reg:
                self.children.setdefault(par, []).append(reg)
        self.ind = {}          # molregno -> [(drugind_id, phase, mesh_id, efo_id, efo_term)]
        for did, reg, phase, mesh, efo, term in c.execute(
                "select drugind_id, molregno, max_phase_for_ind, mesh_id, efo_id, efo_term from drug_indication"):
            self.ind.setdefault(reg, []).append((did, phase, mesh, efo, term))
        self.ind_refs = {}     # drugind_id -> [(ref_type, ref_id, ref_url)]
        for did, rt, rid, url in c.execute("select drugind_id, ref_type, ref_id, ref_url from indication_refs"):
            self.ind_refs.setdefault(did, []).append((rt, rid, url))
        self.warn = {}         # molregno -> [dict]
        self.warn_by_id = {}
        for wid, reg, wt, wc, wd, country, year in c.execute(
                "select warning_id, molregno, warning_type, warning_class, warning_description, warning_country, warning_year from drug_warning"):
            d = {"id": wid, "type": wt, "class": wc, "description": wd, "country": country, "year": year}
            self.warn.setdefault(reg, []).append(d)
            self.warn_by_id[wid] = d
        self.warn_refs = {}
        for wid, rt, rid, url in c.execute("select warning_id, ref_type, ref_id, ref_url from warning_refs"):
            self.warn_refs.setdefault(wid, []).append((rt, rid, url))
        self.syn = {}          # molregno -> [(syn_type, text)]
        for reg, st, text in c.execute("select molregno, syn_type, synonyms from molecule_synonyms"):
            self.syn.setdefault(reg, []).append((st, text))

    def reg(self, chembl_id):
        d = self.mol.get(chembl_id)
        return d["molregno"] if d else None

    def family_regs(self, chembl_id):
        """The molecule, its parent, and every molecule ChEMBL files under that parent."""
        reg = self.reg(chembl_id)
        if reg is None:
            return set()
        par = self.parent.get(reg, reg) or reg
        return {par, reg} | set(self.children.get(par, []))

    def parent_id(self, chembl_id):
        reg = self.reg(chembl_id)
        if reg is None:
            return None
        par = self.parent.get(reg)
        return self.by_reg[par]["id"] if par in self.by_reg else None


def disease_keys():
    """Every id an Open Targets disease is known by, in ChEMBL's spelling:
    its own id (underscore -> colon) and its MESH:/EFO:/MONDO: cross-references."""
    import duckdb
    out = {}
    for did, x, o in duckdb.sql(f"select id, dbXRefs, obsoleteXRefs from read_parquet('{OT_LOCAL}/output/disease/*.parquet')").fetchall():
        keys = {did.replace("_", ":")}
        for ref in list(x or []) + list(o or []):
            head = ref.split(":", 1)[0].upper()
            if head in ("MESH", "EFO", "MONDO"):
                keys.add(head + ":" + ref.split(":", 1)[1])
        out[did] = keys
    return out
