"""Ticket 3.45, change 2: try the Purple Book's downloadable data file once, with a plain request.

  python -I scripts/study_3_45/purple_book_attempt.py [<url>]
Writes fixtures/year_check_3_45/purple_book_attempt.json (status, content type, where it ended up, the
first bytes). check.py reads it: if no CSV came back, the biologic rows stay UNSURE with that reason.
"""
import json, pathlib, sys
import requests
OUT = pathlib.Path(__file__).resolve().parents[2] / "fixtures" / "year_check_3_45"
url = sys.argv[1] if len(sys.argv) > 1 else "https://purplebooksearch.fda.gov/files/2026/purplebook-search-november-data-download.csv"
r = requests.get(url, timeout=60, allow_redirects=True)
res = {"url": url, "status": r.status_code, "content_type": r.headers.get("Content-Type"), "final_url": r.url,
       "bytes": len(r.content), "first_bytes": r.text[:200], "is_csv": "csv" in (r.headers.get("Content-Type") or "") and r.status_code == 200}
(OUT / "purple_book_attempt.json").write_text(json.dumps(res, indent=1))
print(res)
