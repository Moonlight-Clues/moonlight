"""Step 2b: download the 26.09 datasets the study needs, into $OT_LOCAL.

Usage: python -I scripts/study_3_38/download.py <group/dataset> [...]
Skips files already present with the right size. Writes
fixtures/local_copy_3_38/downloaded_sizes.json (bytes on disk, per dataset).
"""
import json, re, subprocess, sys, time, pathlib
import requests
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import BASE, LOCAL, EXTRACTS

def retry(fn, tries=8):
    """Run fn(); on a connection error wait and try again (the proxy sometimes resets)."""
    for n in range(tries):
        try:
            return fn()
        except requests.RequestException:
            if n == tries - 1:
                raise
            time.sleep(10 * (n + 1))

def files(url):
    html = retry(lambda: requests.get(url, timeout=60)).text
    return [h for h in re.findall(r'<a href="([^"?/][^"?/]*)">', html) if h != "Parent Directory"]

record_file = EXTRACTS / "downloaded_sizes.json"
record = json.loads(record_file.read_text()) if record_file.exists() else {}
for ds in sys.argv[1:]:
    url = f"{BASE}/{ds}/"
    dest = LOCAL / ds
    dest.mkdir(parents=True, exist_ok=True)
    for f in files(url):
        if f == "_SUCCESS":
            continue
        target = dest / f
        want = int(retry(lambda: requests.head(url + f, timeout=60, allow_redirects=True)).headers["Content-Length"])
        if target.exists() and target.stat().st_size == want:
            continue
        part = dest / (f + ".part")  # a half-finished file never has the real name
        # curl resumes (-C -) and retries by itself; one stream at a time, because
        # the egress proxy resets connections when several run at once.
        subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "30", "--retry-delay", "15",
                        "--retry-all-errors", "-C", "-", "-o", str(part), url + f], check=True)
        assert part.stat().st_size == want, (f, want)
        part.rename(target)
    parts = sorted(p for p in dest.iterdir())
    record[ds] = {"files": len(parts), "bytes_on_disk": sum(p.stat().st_size for p in parts)}
    print(ds, record[ds], flush=True)
    record_file.write_text(json.dumps(record, indent=1))
