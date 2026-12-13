"""Ticket BATCH1 (parts 1 and 2), BATCH1b and BATCH1c (MAIN 13). Report tooling: a second read of Approved-tab labels via Anthropic batches.

    python3 scripts/batch_second_read.py gather [--limit N]
    python3 scripts/batch_second_read.py submit [--model MODEL] --yes
    python3 scripts/batch_second_read.py collect [BATCH_ID] [--results RESULTS.jsonl]

    BATCH1c: collect can re-sort saved index and results offline (--results); no extra HTTP when that file is used.

Reuses scripts/label_check.py for Approved-tab rows, the openFDA fetcher and
.label_check_cache/. Indications text stays in the cache and in .batch/ only;
nothing commits label text. The disagreements CSV has no label text.
"""

import argparse
import csv
import importlib.util
import json
import os
import pathlib
import re
import sys
from collections import Counter
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
BATCH_DIR = ROOT / ".batch"
REQUESTS = BATCH_DIR / "requests.jsonl"
INDEX = BATCH_DIR / "index.jsonl"
RESULTS = BATCH_DIR / "results.jsonl"
OUT_CSV = ROOT / "docs" / "reports" / "batch1_disagreements.csv"
OUT_REPORT = ROOT / "docs" / "reports" / "batch1_report.json"

PAGES = ROOT / "moonlight" / "pages.sqlite"
CACHE_DIR = ROOT / ".label_check_cache"

ANTHROPIC_BASE = "https://api.anthropic.com"
ANTHROPIC_VERSION = "2026-10-21"
DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 1024

VERDICTS = frozenset({"match", "narrower", "wider", "not_covered", "unclear"})
AGREEMENTS = frozenset({
    ("main", "match"),
    ("narrower", "narrower"),
    ("wider", "wider"),
    ("wider", "match"),
})
RANK_ORDER = ("A", "B", "C", "D", "E", "rest")
RANK_SORT_KEY = {name: index for index, name in enumerate(RANK_ORDER)}
BOX_MEANINGS = {
    "main": "approved for this disease",
    "narrower": "approved for part of this disease",
    "wider": "approved for a broader disease that includes this disease",
}
NO_QUOTE_VERDICT = "unclear (no quote)"
CUSTOM_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
ID_SEP = "__"


class CustomIdError(Exception):
    """A disease_id, medicine_id and box cannot form a valid Anthropic batch custom_id."""


_spec = importlib.util.spec_from_file_location("label_check", ROOT / "scripts" / "label_check.py")
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


def custom_id(disease_id: str, medicine_id: str, box: str) -> str:
    return f"{disease_id}{ID_SEP}{medicine_id}{ID_SEP}{box}"


def validate_custom_id(cid: str) -> None:
    if len(cid) > 64:
        raise CustomIdError(
            f"custom_id is {len(cid)} characters; Anthropic allows at most 64 "
            f"(disease_id__medicine_id__box): {cid[:48]}..."
        )
    if not CUSTOM_ID_PATTERN.fullmatch(cid):
        raise CustomIdError(
            f"custom_id must match ^[a-zA-Z0-9_-]{{1,64}}$ (disease_id__medicine_id__box): {cid!r}"
        )


def parse_custom_id(cid: str) -> Tuple[str, str, str]:
    parts = cid.split(ID_SEP)
    if len(parts) != 3:
        raise ValueError(f"bad custom_id: {cid!r}")
    return parts[0], parts[1], parts[2]


def thinking_off(model: str) -> dict:
    """Thinking tokens counted against max_tokens in the pilot; turn up-front thinking off."""
    if "sonnet-5-5" in model:
        return {"type": "between_tools"}
    return {"type": "disabled"}


def prompt_for(disease: str, medicine: str, box: str, indications: str) -> str:
    meaning = BOX_MEANINGS.get(box, box)
    return (
        f"Disease: {disease}. Medicine: {medicine}. "
        f"Moonlight's box for this card: {box} ({meaning}). "
        f"Label indications: {indications}. "
        "Does this label support that box? A label for a close synonym or the usual clinical name counts as support. "
        "Answer only JSON: "
        '{"verdict":"match|narrower|wider|not_covered|unclear","quote":"<the exact sentence from the label, or empty>"}'
    )


def batch_request(disease: str, medicine: str, box: str, indications: str, model: str, disease_id: str,
                  medicine_id: str) -> dict:
    cid = custom_id(disease_id, medicine_id, box)
    validate_custom_id(cid)
    return {
        "custom_id": cid,
        "params": {
            "model": model,
            "max_tokens": MAX_TOKENS,
            "thinking": thinking_off(model),
            "messages": [{"role": "user", "content": prompt_for(disease, medicine, box, indications)}],
        },
    }


def collapse_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def indications_text(record: dict) -> str:
    return " ".join(record.get("indications") or [])


def index_row(page: dict, box: str, card: dict, status: str, label_text: str = "") -> dict:
    row = {
        "custom_id": custom_id(page["id"], card["id"], box),
        "disease": page["name"],
        "medicine": card["medicine"],
        "box": box,
        "label_link": card.get("source") or "",
        "status": status,
    }
    if label_text:
        row["label_text"] = label_text
    return row


def gather_cards(pages: Sequence[dict], fetcher: lc.Fetcher, model: str,
                 log=print) -> Tuple[List[dict], List[dict], Optional[lc.Stop]]:
    """(batch requests, index rows, stop reason). One request per DailyMed card with readable label text."""
    stopped: Optional[lc.Stop] = None
    requests: List[dict] = []
    index: List[dict] = []
    for page in pages:
        for box, card in lc.approved_rows(page["facts"]):
            _kind, set_id = lc.source_kind(card.get("source"))
            if set_id is None:
                continue
            if stopped is not None:
                continue
            try:
                record = fetcher.read(set_id)
            except lc.Stop as stop:
                if stop.reason != "cache":
                    stopped = stop
                    log(f"stopped: {stop.detail}")
                continue
            if record.get("status") == "not_found":
                continue
            text = indications_text(record)
            if not collapse_spaces(text):
                index.append(index_row(page, box, card, "no_label"))
                continue
            requests.append(batch_request(page["name"], card["medicine"], box, text, model,
                                          page["id"], card["id"]))
            index.append(index_row(page, box, card, "sent", text))
    return requests, index, stopped


def write_jsonl(path: pathlib.Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: pathlib.Path) -> List[dict]:
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def cmd_gather(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(description="Write .batch/requests.jsonl from Approved-tab DailyMed cards.")
    ap.add_argument("--limit", type=int, help="read only the first N pages")
    ap.add_argument("--pages", type=pathlib.Path, default=PAGES)
    ap.add_argument("--cache", type=pathlib.Path, default=CACHE_DIR)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--cache-only", action="store_true",
                    help="make no openFDA requests: use the saved cache only")
    args = ap.parse_args(argv)
    if not args.pages.exists():
        print(f"missing {args.pages.name}: build it first (see scripts/label_check.py)")
        return 2
    key = os.environ.get("OPENFDA_API_KEY") or None
    print("OPENFDA_API_KEY is set" if key else "no OPENFDA_API_KEY: the daily cap applies")
    pages = lc.load_pages(args.pages, [], args.limit)
    fetcher = lc.Fetcher(args.cache, key, **({"get": lc._no_request, "spl": lc._no_request}
                                               if args.cache_only else {}))
    try:
        requests, index, stopped = gather_cards(pages, fetcher, args.model)
    except CustomIdError as problem:
        print(problem)
        return 2
    write_jsonl(REQUESTS, requests)
    write_jsonl(INDEX, index)
    no_label = sum(1 for row in index if row.get("status") == "no_label")
    print(f"{len(requests)} requests, {no_label} no_label, {len(index)} index rows on {len(pages)} pages -> {REQUESTS}")
    if stopped and stopped.reason == "network":
        print(f"network blocked or refused: {stopped.detail}")
        return 2
    return 0


def _api_key() -> str:
    key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not key:
        raise SystemExit("ANTHROPIC_API_KEY is not set. Nothing was sent.")
    return key


def anthropic_http(method: str, url: str, body: Optional[dict] = None, raw: bool = False):
    """The one function that touches the Anthropic API. Tests replace this."""
    import urllib.error
    import urllib.request
    headers = {"x-api-key": _api_key(), "anthropic-version": ANTHROPIC_VERSION,
               "content-type": "application/json"}
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            payload = resp.read()
    except urllib.error.HTTPError as err:
        raise SystemExit(
            f"HTTP {err.code}: {err.read()[:500].decode(errors='replace')}") from None
    return payload if raw else json.loads(payload)


def cmd_submit(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(description="Submit .batch/requests.jsonl to the Message Batches API.")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="default model when a line has none")
    ap.add_argument("--yes", action="store_true", help="required to send the batch")
    ap.add_argument("--requests", type=pathlib.Path, default=REQUESTS)
    args = ap.parse_args(argv)
    if not args.yes:
        print("Refusing to submit without --yes.")
        return 1
    if not args.requests.exists():
        print(f"missing {args.requests}: run gather first")
        return 2
    reqs = read_jsonl(args.requests)
    if not reqs:
        print("no requests in file")
        return 2
    for row in reqs:
        if args.model and row.get("params", {}).get("model") in (None, ""):
            row["params"]["model"] = args.model
    batch = anthropic_http("POST", f"{ANTHROPIC_BASE}/v1/messages/batches", {"requests": reqs})
    print(batch["id"])
    return 0


def parse_model_json(result: dict) -> Tuple[Optional[str], str]:
    """(verdict, quote) from one batch result row."""
    if result.get("type") != "succeeded":
        return None, ""
    message = result.get("message") or {}
    content = message.get("content") or []
    text = "".join(block.get("text", "") for block in content if block.get("type") == "text")
    decoder = json.JSONDecoder()
    data = None
    index = 0
    while index < len(text):
        if text[index] != "{":
            index += 1
            continue
        try:
            data, end = decoder.raw_decode(text, index)
            index = end
        except ValueError:
            index += 1
    if not isinstance(data, dict):
        return None, ""
    verdict = (data.get("verdict") or "").strip().lower()
    if verdict not in VERDICTS:
        return None, ""
    quote = data.get("quote") if isinstance(data.get("quote"), str) else ""
    return verdict, quote


def index_by_id(path: pathlib.Path) -> Dict[str, dict]:
    return {row["custom_id"]: row for row in read_jsonl(path)}


def quote_in_label(quote: str, label_text: str) -> bool:
    q = collapse_spaces(quote)
    if not q:
        return False
    return q in collapse_spaces(label_text)


def effective_verdict(verdict: Optional[str], quote: str, label_text: str) -> Optional[str]:
    if verdict is None or verdict == "unclear":
        return verdict
    if verdict == "not_covered":
        return verdict
    if not quote_in_label(quote, label_text):
        return NO_QUOTE_VERDICT
    return verdict


def is_truncated(result: dict) -> bool:
    if result.get("type") != "succeeded":
        return False
    message = result.get("message") or {}
    return message.get("stop_reason") == "max_tokens"


def disagrees(box: str, verdict: Optional[str], quote: str, label_text: str) -> bool:
    final = effective_verdict(verdict, quote, label_text)
    if final is None or final == NO_QUOTE_VERDICT:
        return False
    return (box, final) not in AGREEMENTS


def disagreement_rank(box: str, verdict: str) -> str:
    if verdict == "not_covered":
        if box == "main":
            return "A"
        if box == "narrower":
            return "B"
        if box == "wider":
            return "C"
    if verdict == "narrower":
        if box == "main":
            return "D"
        if box == "wider":
            return "E"
    return "rest"


def sort_disagreement_rows(rows: List[dict]) -> List[dict]:
    return sorted(
        rows,
        key=lambda row: (
            RANK_SORT_KEY.get(row.get("rank") or "rest", len(RANK_ORDER)),
            row.get("disease") or "",
            row.get("medicine") or "",
            row.get("box") or "",
        ),
    )


def results_by_id_from_jsonl(path: pathlib.Path) -> Dict[str, dict]:
    results_by_id: Dict[str, dict] = {}
    for row in read_jsonl(path):
        cid = row.get("custom_id")
        if cid:
            results_by_id[cid] = row.get("result") or {}
    return results_by_id


def fetch_batch_results(batch_id: str) -> Dict[str, dict]:
    batch = anthropic_http("GET", f"{ANTHROPIC_BASE}/v1/messages/batches/{batch_id}")
    if batch.get("processing_status") != "ended":
        raise SystemExit(f"batch not finished: {batch.get('processing_status')}")
    url = batch.get("results_url") or f"{ANTHROPIC_BASE}/v1/messages/batches/{batch_id}/results"
    raw = anthropic_http("GET", url, raw=True)
    results_by_id: Dict[str, dict] = {}
    for line in raw.decode().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        cid = row.get("custom_id")
        if cid:
            results_by_id[cid] = row.get("result") or {}
    return results_by_id


def collect_disagreements(meta: Dict[str, dict], results_by_id: Dict[str, dict]) -> List[dict]:
    rows_out: List[dict] = []
    for info in meta.values():
        if info.get("status") == "no_label":
            continue
        cid = info["custom_id"]
        result = results_by_id.get(cid, {})
        verdict, quote = parse_model_json(result)
        label_text = info.get("label_text") or ""
        final = effective_verdict(verdict, quote, label_text)
        if not disagrees(info["box"], verdict, quote, label_text):
            continue
        shown = final or verdict or ""
        rows_out.append({
            "rank": disagreement_rank(info["box"], shown),
            "disease": info["disease"],
            "medicine": info["medicine"],
            "box": info["box"],
            "verdict": shown,
            "quote": quote,
            "label link": info["label_link"],
        })
    return sort_disagreement_rows(rows_out)


def build_collect_report(meta: Dict[str, dict], results_by_id: Dict[str, dict]) -> dict:
    verdict_by_box: Dict[str, Counter] = {box: Counter() for box in BOX_MEANINGS}
    no_label = 0
    no_quote = 0
    truncated = 0
    for info in meta.values():
        status = info.get("status", "sent")
        if status == "no_label":
            no_label += 1
            continue
        box = info.get("box", "")
        if box not in verdict_by_box:
            verdict_by_box[box] = Counter()
        result = results_by_id.get(info["custom_id"])
        if result is None:
            verdict_by_box[box]["missing"] += 1
            continue
        if is_truncated(result):
            truncated += 1
        raw_verdict, quote = parse_model_json(result)
        label_text = info.get("label_text") or ""
        final = effective_verdict(raw_verdict, quote, label_text)
        if final is None:
            final = "unparsed"
        elif final == NO_QUOTE_VERDICT:
            no_quote += 1
        verdict_by_box[box][final] += 1
    disagreements = collect_disagreements(meta, results_by_id)
    rank_counts = Counter(row["rank"] for row in disagreements)
    return {
        "verdict_counts_by_box": {box: dict(counts) for box, counts in verdict_by_box.items()},
        "no_label": no_label,
        "unclear_no_quote": no_quote,
        "truncated": truncated,
        "disagreement_ranks": {name: rank_counts.get(name, 0) for name in RANK_ORDER},
    }


def cmd_collect(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(description="Sort batch results into ranked disagreement rows.")
    ap.add_argument("batch_id", nargs="?", default=None, help="Anthropic Message Batches id (omit with --results)")
    ap.add_argument("--results", type=pathlib.Path, default=None,
                    help="saved results.jsonl (offline re-sort; no Anthropic requests)")
    ap.add_argument("--index", type=pathlib.Path, default=INDEX)
    ap.add_argument("--out", type=pathlib.Path, default=OUT_CSV)
    ap.add_argument("--report", type=pathlib.Path, default=OUT_REPORT)
    args = ap.parse_args(argv)
    if not args.index.exists():
        print(f"missing {args.index}: run gather first (or pass --index)")
        return 2
    meta = index_by_id(args.index)
    results_path = args.results
    if results_path is None and args.batch_id is None:
        results_path = RESULTS
    if results_path is not None:
        if not results_path.exists():
            print(f"missing {results_path}: pass --results or collect after downloading a batch")
            return 2
        results_by_id = results_by_id_from_jsonl(results_path)
    elif args.batch_id:
        results_by_id = fetch_batch_results(args.batch_id)
    else:
        print("pass a batch id or --results")
        return 2
    rows_out = collect_disagreements(meta, results_by_id)
    csv_fields = ["rank", "disease", "medicine", "box", "verdict", "quote", "label link"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_fields)
        writer.writeheader()
        writer.writerows(rows_out)
    report = build_collect_report(meta, results_by_id)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(rows_out)} disagreements -> {args.out}")
    print(json.dumps(report, sort_keys=True))
    return 0


def main(argv: Sequence[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if not argv else 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "gather":
        return cmd_gather(rest)
    if cmd == "submit":
        return cmd_submit(rest)
    if cmd == "collect":
        return cmd_collect(rest)
    print(f"unknown command {cmd!r}; use gather, submit, or collect")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))