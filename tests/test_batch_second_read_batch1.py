"""Ticket BATCH1: scripts/batch_second_read.py — gather, submit, collect. No network, no keys."""

import importlib.util
import json
import pathlib
import sqlite3

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "batch_second_read", ROOT / "scripts" / "batch_second_read.py")
bsr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bsr)

_spec_lc = importlib.util.spec_from_file_location("label_check", ROOT / "scripts" / "label_check.py")
lc = importlib.util.module_from_spec(_spec_lc)
_spec_lc.loader.exec_module(lc)

SET_ID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
LINK = f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={SET_ID}"


def _pages(path: pathlib.Path, facts: dict, disease_id="MONDO_TEST", name="Test Disease") -> None:
    con = sqlite3.connect(path)
    con.execute(
        "create table page (id text, slug text, name text, facts text, level text)")
    con.execute(
        "insert into page values (?, ?, ?, ?, ?)",
        (disease_id, "test-disease", name, json.dumps(facts), "listed"),
    )
    con.commit()
    con.close()


def _facts(approved=None, narrower=None, wider=None):
    return {
        "approved": approved or [],
        "narrower": narrower or [],
        "wider_group": wider or [],
        "no_regulator_box": [],
        "wrong_approvals_box": [],
    }


def test_prompt_and_custom_id_exact_wording():
    p = bsr.prompt_for("Asthma", "DrugA", "for asthma")
    assert p.startswith("Disease: Asthma. Medicine: DrugA. Label indications: for asthma.")
    assert 'Answer only JSON: {"verdict":"match|narrower|wider|not_covered|unclear","quote":"' in p
    assert bsr.custom_id("MONDO_1", "CHEMBL_2", "main") == "MONDO_1__CHEMBL_2__main"
    assert bsr.parse_custom_id("MONDO_1__CHEMBL_2__main") == ("MONDO_1", "CHEMBL_2", "main")


def test_batch_request_uses_max_tokens_300():
    row = bsr.batch_request("D", "M", "text", "claude-sonnet-5-5", "MONDO_1", "CHEMBL_2", "narrower")
    assert row["params"]["max_tokens"] == 300
    assert row["custom_id"] == "MONDO_1__CHEMBL_2__narrower"


def test_gather_writes_requests_and_index(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    batch = tmp_path / "batch"
    pages = tmp_path / "pages.sqlite"
    card = {"id": "CHEMBL9", "medicine": "Examplamine", "source": LINK, "forms": []}
    _pages(pages, _facts(approved=[card]))
    cache.mkdir()
    (cache / f"{SET_ID}.json").write_text(json.dumps({
        "status": "found", "indications": ["indicated for asthma"],
    }))
    monkeypatch.setattr(bsr, "BATCH_DIR", batch)
    monkeypatch.setattr(bsr, "REQUESTS", batch / "requests.jsonl")
    monkeypatch.setattr(bsr, "INDEX", batch / "index.jsonl")
    code = bsr.cmd_gather(["--pages", str(pages), "--cache", str(cache), "--cache-only"])
    assert code == 0
    reqs = bsr.read_jsonl(batch / "requests.jsonl")
    assert len(reqs) == 1
    user = reqs[0]["params"]["messages"][0]["content"]
    assert "Label indications: indicated for asthma" in user
    idx = bsr.read_jsonl(batch / "index.jsonl")
    assert idx[0]["medicine"] == "Examplamine" and idx[0]["box"] == "main"


def test_gather_skips_non_dailymed_and_not_found(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    batch = tmp_path / "batch"
    pages = tmp_path / "pages.sqlite"
    cards = [
        {"id": "CHEMBL1", "medicine": "A", "source": "https://www.ema.europa.eu/x", "forms": []},
        {"id": "CHEMBL2", "medicine": "B", "source": LINK, "forms": []},
    ]
    _pages(pages, _facts(approved=cards))
    cache.mkdir()
    (cache / f"{SET_ID}.json").write_text(json.dumps({"status": "not_found", "set_id": SET_ID}))
    monkeypatch.setattr(bsr, "BATCH_DIR", batch)
    monkeypatch.setattr(bsr, "REQUESTS", batch / "requests.jsonl")
    monkeypatch.setattr(bsr, "INDEX", batch / "index.jsonl")
    assert bsr.cmd_gather(["--pages", str(pages), "--cache", str(cache), "--cache-only"]) == 0
    assert bsr.read_jsonl(batch / "requests.jsonl") == []


def test_submit_refuses_without_yes(tmp_path, monkeypatch):
    batch = tmp_path / "batch"
    batch.mkdir()
    path = batch / "requests.jsonl"
    path.write_text(json.dumps({"custom_id": "x", "params": {"model": "m", "max_tokens": 300,
                                                              "messages": [{"role": "user", "content": "hi"}]}})
                    + "\n")
    monkeypatch.setattr(bsr, "REQUESTS", path)
    assert bsr.cmd_submit([]) == 1


def test_submit_prints_batch_id(tmp_path, monkeypatch, capsys):
    batch = tmp_path / "batch"
    batch.mkdir()
    path = batch / "requests.jsonl"
    path.write_text(json.dumps({"custom_id": "MONDO_1__CHEMBL_2__main",
                                "params": {"model": "claude-sonnet-5-5", "max_tokens": 300,
                                           "messages": [{"role": "user", "content": "hi"}]}}) + "\n")
    monkeypatch.setattr(bsr, "REQUESTS", path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-not-printed")
    monkeypatch.setattr(bsr, "anthropic_http", lambda method, url, body=None, raw=False: {"id": "msgbatch_test123"})

    assert bsr.cmd_submit(["--yes"]) == 0
    assert capsys.readouterr().out.strip() == "msgbatch_test123"


def test_collect_writes_disagreements_only(tmp_path, monkeypatch):
    batch = tmp_path / "batch"
    batch.mkdir()
    out = tmp_path / "disagreements.csv"
    index = batch / "index.jsonl"
    index.write_text(
        json.dumps({"custom_id": "MONDO_1__CHEMBL_2__main", "disease": "Asthma", "medicine": "DrugA",
                    "box": "main", "label_link": LINK}) + "\n"
        + json.dumps({"custom_id": "MONDO_1__CHEMBL_3__narrower", "disease": "Asthma", "medicine": "DrugB",
                      "box": "narrower", "label_link": LINK}) + "\n"
    )
    results = (
        json.dumps({"custom_id": "MONDO_1__CHEMBL_2__main",
                    "result": {"type": "succeeded", "message": {"content": [
                        {"type": "text", "text": '{"verdict":"match","quote":"for asthma"}'}]}}}) + "\n"
        + json.dumps({"custom_id": "MONDO_1__CHEMBL_3__narrower",
                      "result": {"type": "succeeded", "message": {"content": [
                          {"type": "text", "text": '{"verdict":"wider","quote":"covers all lung disease"}'}]}}}) + "\n"
    )
    monkeypatch.setattr(bsr, "INDEX", index)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret")

    def fake_http(method, url, body=None, raw=False):
        if method == "GET" and raw:
            return results.encode()
        if method == "GET":
            return {"processing_status": "ended", "results_url": "https://example.test/results"}
        raise AssertionError((method, url, raw))

    monkeypatch.setattr(bsr, "anthropic_http", fake_http)
    assert bsr.cmd_collect(["msgbatch_x", "--index", str(index), "--out", str(out)]) == 0
    lines = out.read_text().strip().splitlines()
    assert lines[0] == "disease,medicine,box,verdict,quote,label link"
    assert "DrugB" in lines[1] and "wider" in lines[1]
    assert sum(1 for line in lines if line.startswith("Asthma")) == 1


def test_disagrees_empty_quote_always():
    assert bsr.disagrees("main", "match", "")


def test_custom_id_pattern_and_length_limit():
    assert bsr.CUSTOM_ID_PATTERN.fullmatch("MONDO_1__CHEMBL_2__main")
    assert not bsr.CUSTOM_ID_PATTERN.fullmatch("MONDO_1|CHEMBL_2|main")
    assert not bsr.CUSTOM_ID_PATTERN.fullmatch("")
    too_long = "A" * 65
    assert not bsr.CUSTOM_ID_PATTERN.fullmatch(too_long)
    assert len(bsr.custom_id("MONDO_1", "CHEMBL_2", "main")) <= 64
    with pytest.raises(bsr.CustomIdError, match="at most 64"):
        bsr.validate_custom_id("A" * 65)
    with pytest.raises(bsr.CustomIdError, match=r"\^\[a-zA-Z0-9_-\]"):
        bsr.validate_custom_id("bad.id__CHEMBL__main")


def test_gather_fails_on_custom_id_that_breaks_anthropic_rules(tmp_path, monkeypatch, capsys):
    cache = tmp_path / "cache"
    batch = tmp_path / "batch"
    pages = tmp_path / "pages.sqlite"
    card = {"id": "CHEMBL9", "medicine": "Examplamine", "source": LINK, "forms": []}
    _pages(pages, _facts(approved=[card]), disease_id="MONDO.bad")
    cache.mkdir()
    (cache / f"{SET_ID}.json").write_text(json.dumps({"status": "found", "indications": ["x"]}))
    monkeypatch.setattr(bsr, "BATCH_DIR", batch)
    monkeypatch.setattr(bsr, "REQUESTS", batch / "requests.jsonl")
    monkeypatch.setattr(bsr, "INDEX", batch / "index.jsonl")
    assert bsr.cmd_gather(["--pages", str(pages), "--cache", str(cache), "--cache-only"]) == 2
    captured = capsys.readouterr()
    assert "custom_id" in (captured.out + captured.err).lower()
    assert not (batch / "requests.jsonl").exists()


def test_batch_directory_is_gitignored():
    lines = (ROOT / ".gitignore").read_text().splitlines()
    assert ".batch/" in lines


def test_parse_model_json_takes_last_object():
    text = 'Note: {"verdict":"unclear","quote":""} final {"verdict":"not_covered","quote":"x"}'
    assert bsr.parse_model_json({"type": "succeeded", "message": {"content": [{"type": "text", "text": text}]}}) == (
        "not_covered", "x")