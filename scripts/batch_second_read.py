"""Ticket BATCH1 (parts 1 and 2). Report tooling: a second read of Approved-tab labels via Anthropic batches.

    python3 scripts/batch_second_read.py gather [--limit N]
    python3 scripts/batch_second_read.py submit [--model MODEL] --yes
    python3 scripts/batch_second_read.py collect BATCH_ID

Reuses scripts/label_check.py for Approved-tab rows, the openFDA fetcher and
.label_check_cache/. Indications text stays in the cache and in .batch/ only;
nothing commits label text. The disagreements CSV has no label text.

It changes no page, no .json, no MCP answer and no test. Nothing in moonlight/ imports it.
"""

import argparse
import csv
import importlib.util
import json
import os
import pathlib
import re
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
BATCH_DIR = ROOT / ".batch"
REQUESTS = BATCH_DIR / "requests.jsonl"
INDEX = BATCH_DIR / "index.jsonl"
OUT_CSV = ROOT / "docs" / "reports" / "batch1_disagreements.csv"

PAGES = ROOT / "moonlight" / "pages.sqlite"
CACHE_DIR = ROOT / ".label_check_cache"

ANTHROPIC_BASE = "https://api.anthropic.com"
ANTHROPIC_VERSION = "2026-10-21"
DEFAULT_MODEL = "claude-sonnet-5-5"

VERDICTS = frozenset({"match", "narrower", "wider", "not_covered", "unclear"})
EXPECTED = {"main": "match", "narrower": "narrower", "wider": "wider"}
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


def prompt_for(disease: str, medicine: str, indications: str) -> str:
    return (
        f"Disease: {disease}. Medicine: {medicine}. Label indications: {indications}. "
        "Does this label's indication cover this disease? Answer only JSON: "
        '{"verdict":"match|narrower|wider|not_covered|unclear","quote":"<the exact sentence from the label, or empty>"}'
    )


def batch_request(disease: str, medicine: str, indications: str, model: str, disease_id: str,
                  medicine_id: str, box: str) -> dict:
    cid = custom_id(disease_id, medicine_id, box)
    validate_custom_id(cid)
    return {
        "custom_id": cid,
        "params": {
            "model": model,
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt_for(disease, medicine, indications)}],
        },
    }


def indications_text(record: dict) -> str:
    return " ".join(record.get("indications") or [])


def index_row(page: dict, box: str, card: dict) -> dict:
    return {
        "custom_id": custom_id(page["id"], card["id"], box),
        "disease": page["name"],
        "medicine": card["medicine"],
        "box": box,
        "label_link": card.get("source") or "",
    }


def gather_cards(pages: Sequence[dict], fetcher: lc.Fetcher, model: str,
                 log=print) -> Tuple[List[dict], List[dict], Optional[lc.Stop]]:
    """(batch requests, index rows, stop reason). One request per DailyMed card with a readable label."""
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
            requests.append(batch_request(page["name"], card["medicine"], text, model,
                                          page["id"], card["id"], box))
            index.append(index_row(page, box, card))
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
    print(f"{len(requests)} requests on {len(pages)} pages -> {REQUESTS}")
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


def disagrees(box: str, verdict: Optional[str], quote: str) -> bool:
    if not quote:
        return True
    expected = EXPECTED.get(box)
    if expected is None:
        return True
    return verdict != expected


def cmd_collect(argv: Sequence[str]) -> int:
    ap = argparse.ArgumentParser(description="Fetch batch results and write disagreement rows.")
    ap.add_argument("batch_id", help="Anthropic Message Batches id")
    ap.add_argument("--index", type=pathlib.Path, default=INDEX)
    ap.add_argument("--out", type=pathlib.Path, default=OUT_CSV)
    args = ap.parse_args(argv)
    if not args.index.exists():
        print(f"missing {args.index}: run gather first (or pass --index)")
        return 2
    meta = index_by_id(args.index)
    batch = anthropic_http("GET", f"{ANTHROPIC_BASE}/v1/messages/batches/{args.batch_id}")
    if batch.get("processing_status") != "ended":
        print(f"batch not finished: {batch.get('processing_status')}")
        return 2
    url = batch.get("results_url") or f"{ANTHROPIC_BASE}/v1/messages/batches/{args.batch_id}/results"
    raw = anthropic_http("GET", url, raw=True)
    rows_out = []
    for line in raw.decode().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        cid = row.get("custom_id")
        info = meta.get(cid)
        if info is None:
            continue
        verdict, quote = parse_model_json(row.get("result") or {})
        if disagrees(info["box"], verdict, quote):
            rows_out.append({
                "disease": info["disease"],
                "medicine": info["medicine"],
                "box": info["box"],
                "verdict": verdict or "",
                "quote": quote,
                "label link": info["label_link"],
            })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["disease", "medicine", "box", "verdict", "quote", "label link"])
        writer.writeheader()
        writer.writerows(rows_out)
    print(f"{len(rows_out)} disagreements -> {args.out}")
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