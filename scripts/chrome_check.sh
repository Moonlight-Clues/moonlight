#!/usr/bin/env bash
# Ticket CHROME1. Run this before opening a pull request that changes the header
# or the footer (the chrome on every page). It runs tests/test_chrome.py, every
# test file that imports tests/chrome.py, and every test file that reaches the
# header or footer through their class names (site-header, site-footer), so it
# catches what the full suite would catch for a chrome change, in a few minutes.
#
#   scripts/chrome_check.sh            # all of them, split over the machine's cores
#   scripts/chrome_check.sh --list     # only print the files it would run
#   CHROME_CHECK_PARTS=2 scripts/chrome_check.sh
set -uo pipefail
cd "$(dirname "$0")/.."

# The list lives in tests/chrome.py (chrome_check_files), where test_chrome.py checks it.
mapfile -t files < <(python3 -c 'import sys; sys.path.insert(0, "tests"); import chrome; print("\n".join(chrome.chrome_check_files()))')

if [ "${1:-}" = "--list" ]; then printf '%s\n' "${files[@]}"; exit 0; fi

# One and a half parts a core: the browser tests wait on Chromium, so a core is
# rarely idle (on 4 cores, 6 parts took 261 s and 4 parts 283 s, 8 Dec 2026).
cores=$(nproc 2>/dev/null || echo 2)
parts=${CHROME_CHECK_PARTS:-$((cores + cores / 2))}
[ "$parts" -gt "${#files[@]}" ] && parts=${#files[@]}
logs=$(mktemp -d)
start=$SECONDS
echo "chrome-check: ${#files[@]} test files in $parts parts"

# Seconds each slow file took on one core (8 Dec 2026). The slowest files go
# first, each to the part with the least work so far, so the parts end together.
# A file not listed counts as 5 seconds; a wrong number only makes it slower.
weight() {
  case "$1" in
    tests/test_medicine_pages_med3.py) echo 212 ;;
    tests/test_protein_index_pp3.py) echo 144 ;;
    tests/test_disease_page_p6.py) echo 71 ;;
    tests/test_chrome.py) echo 70 ;;
    tests/test_name1_pages_proof.py) echo 48 ;;
    tests/test_leak_cl3b.py) echo 41 ;;
    tests/test_umami.py) echo 23 ;;
    tests/test_clean_print_prt3.py|tests/test_api.py|tests/test_night_view_nv1.py) echo 40 ;;
    tests/test_search_is_the_only_change_srch1_pins.py|tests/test_shape3d_3d1.py) echo 28 ;;
    tests/test_header_footer_hp1.py|tests/test_wordmark_is_the_only_change_prt1.py) echo 24 ;;
    tests/test_clean_print_is_the_only_change_prt3.py|tests/test_search_srch1.py) echo 23 ;;
    tests/test_search_is_the_only_change_srch1.py|tests/test_preview_prv1.py|tests/test_ot2_pinned_pages_26_12.py) echo 20 ;;
    *) echo 5 ;;
  esac
}
mapfile -t files < <(for f in "${files[@]}"; do echo "$(weight "$f") $f"; done | sort -k1,1nr -k2 | cut -d' ' -f2)
declare -a load part_files
for ((i = 0; i < parts; i++)); do load[i]=0; part_files[i]=""; done
for f in "${files[@]}"; do
  least=0
  for ((i = 1; i < parts; i++)); do [ "${load[i]}" -lt "${load[least]}" ] && least=$i; done
  load[least]=$((load[least] + $(weight "$f")))
  part_files[least]+="$f "
done
pids=()
for ((i = 0; i < parts; i++)); do
  read -r -a part <<< "${part_files[i]}"
  python3 -m pytest -q -p no:cacheprovider --timeout=300 "${part[@]}" > "$logs/part$i.log" 2>&1 &
  pids+=($!)
done
status=0
for ((i = 0; i < parts; i++)); do
  if wait "${pids[i]}"; then :; else
    code=$?
    # 5 means "no tests collected", which is fine for a part.
    [ "$code" -eq 5 ] || status=1
  fi
done
grep -h -E '^(FAILED|ERROR) ' "$logs"/part*.log
for ((i = 0; i < parts; i++)); do echo "part $i: $(tail -n 1 "$logs/part$i.log")"; done
echo "chrome-check: $((SECONDS - start)) s, logs in $logs"
if [ "$status" -ne 0 ]; then echo "chrome-check: FAILED"; else echo "chrome-check: passed"; fi
exit "$status"
