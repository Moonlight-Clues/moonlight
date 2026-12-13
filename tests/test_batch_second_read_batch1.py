"""Tickets BATCH1, BATCH1b and BATCH1c: scripts/batch_second_read.py — gather, submit, collect. No network, no keys."""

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


def test_prompt_mentions_box_meaning_and_support_question():
    p = bsr.prompt_for("Asthma", "DrugA", "main", "for asthma")
    assert "Moonlight's box for this card: main (approved for this disease)" in p
    assert "Label indications: for asthma" in p
    assert "Does this label support that box?" in p
    assert "close synonym" in p
    assert 'Answer only JSON: {"verdict":"match|narrower|wider|not_covered|unclear","quote":"' in p
    p2 = bsr.prompt_for("X", "M", "narrower", "text")
    assert "approved for part of this disease" in p2
    p3 = bsr.prompt_for("X", "M", "wider", "text")
    assert "broader disease that includes this disease" in p3


def test_custom_id_round_trip():
    assert bsr.custom_id("MONDO_1", "CHEMBL_2", "main") == "MONDO_1__CHEMBL_2__main"
    assert bsr.parse_custom_id("MONDO_1__CHEMBL_2__main") == ("MONDO_1", "CHEMBL_2", "main")


def test_batch_request_uses_max_tokens_1024_and_turns_thinking_off():
    row = bsr.batch_request("D", "M", "narrower", "text", "claude-sonnet-5-5", "MONDO_1", "CHEMBL_2")
    assert row["params"]["max_tokens"] == 1024
    assert row["params"]["thinking"] == {"type": "between_tools"}
    assert row["custom_id"] == "MONDO_1__CHEMBL_2__narrower"


def test_thinking_disabled_for_non_sonnet_55():
    row = bsr.batch_request("D", "M", "main", "text", "claude-sonnet-5", "MONDO_1", "CHEMBL_2")
    assert row["params"]["thinking"] == {"type": "disabled"}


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
    assert "approved for this disease" in user
    idx = bsr.read_jsonl(batch / "index.jsonl")
    assert idx[0]["medicine"] == "Examplamine" and idx[0]["box"] == "main"
    assert idx[0]["status"] == "sent"
    assert "label_text" in idx[0]


def test_gather_no_label_in_index_not_in_requests(tmp_path, monkeypatch):
    cache = tmp_path / "cache"
    batch = tmp_path / "batch"
    pages = tmp_path / "pages.sqlite"
    card = {"id": "CHEMBL9", "medicine": "SodiumChloride", "source": LINK, "forms": []}
    _pages(pages, _facts(approved=[card]))
    cache.mkdir()
    (cache / f"{SET_ID}.json").write_text(json.dumps({"status": "found", "indications": []}))
    monkeypatch.setattr(bsr, "BATCH_DIR", batch)
    monkeypatch.setattr(bsr, "REQUESTS", batch / "requests.jsonl")
    monkeypatch.setattr(bsr, "INDEX", batch / "index.jsonl")
    assert bsr.cmd_gather(["--pages", str(pages), "--cache", str(cache), "--cache-only"]) == 0
    assert bsr.read_jsonl(batch / "requests.jsonl") == []
    idx = bsr.read_jsonl(batch / "index.jsonl")
    assert len(idx) == 1
    assert idx[0]["status"] == "no_label"
    assert "label_text" not in idx[0]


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
    path.write_text(json.dumps({"custom_id": "x", "params": {"model": "m", "max_tokens": 1024,
                                                              "messages": [{"role": "user", "content": "hi"}]}})
                    + "\n")
    monkeypatch.setattr(bsr, "REQUESTS", path)
    assert bsr.cmd_submit([]) == 1


def test_submit_prints_batch_id(tmp_path, monkeypatch, capsys):
    batch = tmp_path / "batch"
    batch.mkdir()
    path = batch / "requests.jsonl"
    path.write_text(json.dumps({"custom_id": "MONDO_1__CHEMBL_2__main",
                                "params": {"model": "claude-sonnet-5-5", "max_tokens": 1024,
                                           "messages": [{"role": "user", "content": "hi"}]}}) + "\n")
    monkeypatch.setattr(bsr, "REQUESTS", path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret-not-printed")
    monkeypatch.setattr(bsr, "anthropic_http", lambda method, url, body=None, raw=False: {"id": "msgbatch_test123"})

    assert bsr.cmd_submit(["--yes"]) == 0
    assert capsys.readouterr().out.strip() == "msgbatch_test123"


def test_quote_check_collapses_spaces():
    label = "Indicated   for\nasthma prophylaxis"
    assert bsr.quote_in_label("for asthma prophylaxis", label)
    assert bsr.effective_verdict("match", "for asthma prophylaxis", label) == "match"
    assert bsr.effective_verdict("match", "not in label", label) == bsr.NO_QUOTE_VERDICT
    assert bsr.effective_verdict("unclear", "", label) == "unclear"
    assert bsr.effective_verdict("not_covered", "", label) == "not_covered"
    assert bsr.effective_verdict("not_covered", "missing from label", label) == "not_covered"


def test_disagrees_no_quote_never_disagrees_but_unclear_on_main_can():
    label = "for asthma"
    assert not bsr.disagrees("main", "match", "missing quote", label)
    assert bsr.disagrees("main", "unclear", "", label)
    assert not bsr.disagrees("main", "match", "for asthma", label)
    assert not bsr.disagrees("wider", "match", "", label)
    assert not bsr.disagrees("narrower", "narrower", "synonym only", label)
    assert bsr.disagrees("main", "not_covered", "", label)


def test_collect_writes_disagreements_only(tmp_path, monkeypatch):
    batch = tmp_path / "batch"
    batch.mkdir()
    out = tmp_path / "disagreements.csv"
    report_path = tmp_path / "report.json"
    index = batch / "index.jsonl"
    label_a = "DrugA is for asthma"
    label_b = "DrugB treats narrow lung illness only"
    index.write_text(
        json.dumps({"custom_id": "MONDO_1__CHEMBL_2__main", "disease": "Asthma", "medicine": "DrugA",
                    "box": "main", "label_link": LINK, "status": "sent", "label_text": label_a}) + "\n"
        + json.dumps({"custom_id": "MONDO_1__CHEMBL_3__narrower", "disease": "Asthma", "medicine": "DrugB",
                      "box": "narrower", "label_link": LINK, "status": "sent", "label_text": label_b}) + "\n"
        + json.dumps({"custom_id": "MONDO_1__CHEMBL_4__main", "disease": "Asthma", "medicine": "DrugC",
                      "box": "main", "label_link": LINK, "status": "no_label"}) + "\n"
    )
    results = (
        json.dumps({"custom_id": "MONDO_1__CHEMBL_2__main",
                    "result": {"type": "succeeded", "message": {"stop_reason": "end_turn", "content": [
                        {"type": "text", "text": '{"verdict":"match","quote":"for asthma"}'}]}}}) + "\n"
        + json.dumps({"custom_id": "MONDO_1__CHEMBL_3__narrower",
                      "result": {"type": "succeeded", "message": {"stop_reason": "max_tokens", "content": [
                          {"type": "text", "text": '{"verdict":"wider","quote":"narrow lung illness only"}'}]}}}) + "\n"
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
    assert bsr.cmd_collect(["msgbatch_x", "--index", str(index), "--out", str(out),
                            "--report", str(report_path)]) == 0
    lines = out.read_text().strip().splitlines()
    assert lines[0] == "rank,disease,medicine,box,verdict,quote,label link"
    assert sum(1 for line in lines if "Asthma" in line) == 1
    assert "DrugB" in lines[1] and "wider" in lines[1]
    assert lines[1].startswith("rest,")
    report = json.loads(report_path.read_text())
    assert report["no_label"] == 1
    assert report["truncated"] == 1
    assert report["unclear_no_quote"] == 0
    assert report["verdict_counts_by_box"]["main"]["match"] == 1
    assert report["verdict_counts_by_box"]["narrower"]["wider"] == 1


def _pilot_index_row(custom_id, disease, medicine, box, label_text, status="sent"):
    return {"custom_id": custom_id, "disease": disease, "medicine": medicine, "box": box,
            "label_link": LINK, "status": status, "label_text": label_text}


def _pilot_result(custom_id, verdict, quote=""):
    return {"custom_id": custom_id,
            "result": {"type": "succeeded", "message": {"stop_reason": "end_turn", "content": [
                {"type": "text", "text": json.dumps({"verdict": verdict, "quote": quote})}]}}}


def test_collect_not_covered_without_quote_is_disagreement_not_unclear_no_quote(tmp_path):
    batch = tmp_path / "batch"
    batch.mkdir()
    out = tmp_path / "disagreements.csv"
    report_path = tmp_path / "report.json"
    index = batch / "index.jsonl"
    results_path = batch / "results.jsonl"
    index.write_text(json.dumps(_pilot_index_row(
        "MONDO_1__CHEMBL_2__main", "Asthma", "DrugA", "main", "only text on label")) + "\n")
    results_path.write_text(json.dumps(_pilot_result("MONDO_1__CHEMBL_2__main", "not_covered", "")) + "\n")
    assert bsr.cmd_collect(["--index", str(index), "--results", str(results_path),
                            "--out", str(out), "--report", str(report_path)]) == 0
    lines = out.read_text().strip().splitlines()
    assert len(lines) == 2
    assert lines[1].startswith("A,Asthma,DrugA,main,not_covered,")
    report = json.loads(report_path.read_text())
    assert report["unclear_no_quote"] == 0
    assert report["verdict_counts_by_box"]["main"]["not_covered"] == 1
    assert report["disagreement_ranks"]["A"] == 1


def test_collect_offline_ranks_disagreements_most_serious_first(tmp_path):
    batch = tmp_path / "batch"
    batch.mkdir()
    out = tmp_path / "disagreements.csv"
    report_path = tmp_path / "report.json"
    index = batch / "index.jsonl"
    results_path = batch / "results.jsonl"
    rows = [
        _pilot_index_row("MONDO_1__CHEMBL_A__main", "Zebra", "MedA", "main", "label a"),
        _pilot_index_row("MONDO_1__CHEMBL_B__narrower", "Alpha", "MedB", "narrower", "label b"),
        _pilot_index_row("MONDO_1__CHEMBL_C__wider", "Beta", "MedC", "wider", "label c"),
        _pilot_index_row("MONDO_1__CHEMBL_D__main", "Gamma", "MedD", "main", "only a narrower illness"),
        _pilot_index_row("MONDO_1__CHEMBL_E__wider", "Delta", "MedE", "wider", "also narrower illness"),
        _pilot_index_row("MONDO_1__CHEMBL_F__narrower", "Epsilon", "MedF", "narrower", "covers wider illness"),
        _pilot_index_row("MONDO_1__CHEMBL_G__wider", "Eta", "MedG", "wider", "covers broader illness"),
    ]
    index.write_text("".join(json.dumps(row) + "\n" for row in rows))
    results = [
        _pilot_result("MONDO_1__CHEMBL_A__main", "not_covered"),
        _pilot_result("MONDO_1__CHEMBL_B__narrower", "not_covered"),
        _pilot_result("MONDO_1__CHEMBL_C__wider", "not_covered"),
        _pilot_result("MONDO_1__CHEMBL_D__main", "narrower", "narrower illness"),
        _pilot_result("MONDO_1__CHEMBL_E__wider", "narrower", "narrower illness"),
        _pilot_result("MONDO_1__CHEMBL_F__narrower", "wider", "wider illness"),
        _pilot_result("MONDO_1__CHEMBL_G__wider", "match", "broader illness"),
    ]
    results_path.write_text("".join(json.dumps(row) + "\n" for row in results))
    assert bsr.cmd_collect(["--index", str(index), "--results", str(results_path),
                            "--out", str(out), "--report", str(report_path)]) == 0
    lines = out.read_text().strip().splitlines()[1:]
    ranks = [line.split(",", 1)[0] for line in lines]
    assert ranks == ["A", "B", "C", "D", "E", "rest"]
    assert "MedG" not in out.read_text()
    report = json.loads(report_path.read_text())
    assert report["disagreement_ranks"] == {"A": 1, "B": 1, "C": 1, "D": 1, "E": 1, "rest": 1}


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