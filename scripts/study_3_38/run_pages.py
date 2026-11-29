"""Step 4: build the 11 pages with Moonlight's own engine (api._build_clues),
once from live Open Targets answers and once from the local files.

  python -I scripts/study_3_38/run_pages.py live  <out_dir> [<live_answers_dir>]
  python -I scripts/study_3_38/run_pages.py local <out_dir>
  python -I scripts/study_3_38/run_pages.py livepatch <out_dir> <live_answers_dir> <targets.json>
      (diagnostic: the live pages again, but the proteins named in targets.json
       are answered from the local files. Shows which differences those
       proteins explain.)

Nothing in moonlight/ is changed. The one door fetch._send is replaced, as
the tests do. In "live" mode the door forwards to the real API and keeps each
answer in <live_answers_dir>, one file per ask (so a second run asks nobody). In "local" mode the
door is LocalOT and every network connection is refused, to show it is offline.
Env: OT_LOCAL (downloads), S36 (3.36 fixtures), MOONLIGHT_CACHE_DIR is set here.
"""
import hashlib, json, os, pathlib, socket, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
mode, out_dir = sys.argv[1], pathlib.Path(sys.argv[2])
live_dir = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else out_dir / "_live_answers"
out_dir.mkdir(parents=True, exist_ok=True)
os.environ["MOONLIGHT_CACHE_DIR"] = tempfile.mkdtemp(prefix=f"cache_{mode}_")
os.environ["MOONLIGHT_FIRESTORE_CACHE"] = "0"
from common import REPO, LOCAL, S36
sys.path.insert(0, str(REPO))

import requests
from moonlight import fetch, engine, api, disease_search, trials

diseases = json.loads((S36 / "diseases.json").read_text())
calls = {"n": 0, "new": 0}

if mode in ("live", "livepatch"):
    live_dir.mkdir(parents=True, exist_ok=True)
    engine.AT_ONCE = 3  # gentle: the proxy refuses many connections at once
    session = requests.Session()

    patch = set(json.loads(pathlib.Path(sys.argv[4]).read_text())) if mode == "livepatch" else set()
    if patch:
        from local_ot import LocalOT
        patch_door = LocalOT(str(LOCAL))
    asked = {}  # how many times this run has sent each question (Moonlight asks the
    # two "which medicines?" questions two or three times; each ask is kept apart)

    def send(body):
        calls["n"] += 1
        if patch and body.get("variables", {}).get("targetId") in patch:
            return patch_door.send(body)
        key = hashlib.sha1(json.dumps(body, sort_keys=True).encode()).hexdigest()
        asked[key] = asked.get(key, 0) + 1
        saved = live_dir / f"{key}.{asked[key]}.json"
        if saved.exists():
            return json.loads(saved.read_text())
        for attempt in range(6):
            try:
                r = session.post(fetch.URL, json=body, timeout=60)
                r.raise_for_status()
                answer = r.json()
                break
            except requests.RequestException:
                time.sleep(5 * (attempt + 1))
        else:
            raise
        calls["new"] += 1
        saved.write_text(json.dumps(answer))
        return answer
else:
    from local_ot import LocalOT
    local = LocalOT(str(LOCAL), association=os.environ.get("ASSOC", "otf"))  # ASSOC=output: the precomputed output/ datasets
    engine.AT_ONCE = 1  # DuckDB is not thread-safe on one connection

    def refuse(*a, **k):
        raise AssertionError("network used in local mode")
    socket.socket.connect = refuse

    def send(body):
        calls["n"] += 1
        return local.send(body)

fetch._send = send
api._search = disease_search.SearchFile.open()
api._trials = trials.Trials.open()

timing = {}
only = (sys.argv[5:] if mode == "livepatch" else sys.argv[4:]) or [d["id"] for d in diseases]
for d in diseases:
    if d["id"] not in only:
        continue
    start = time.time()
    fetch.forget_version()
    page = api._with_recruiting(api._build_clues(d["id"]), d["id"])
    (out_dir / f"{d['id']}.json").write_text(json.dumps(page, indent=1, sort_keys=False))
    timing[d["id"]] = round(time.time() - start, 2)
    (out_dir / "_timing.json").write_text(json.dumps(timing, indent=1))
    print(d["id"], d["name"], f"{time.time()-start:.0f}s", calls, flush=True)
