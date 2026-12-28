# Moonlight in a box: the page and the API, ready for Google Cloud Run.
#
# No key lives in this file or in the image. The Gemini key is handed to
# the running container as the environment variable GEMINI_API_KEY.

FROM python:3.13-slim

# PORT: Cloud Run sets this itself. 8080 is used when nobody sets it.
# MOONLIGHT_CACHE_DIR: the cache notebook goes under /tmp, which the app
# is allowed to write.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    MOONLIGHT_CACHE_DIR=/tmp/moonlight-cache

WORKDIR /app

COPY requirements.txt constraints.txt ./
# Ticket HF1. After installing: no broken requirements, and exactly the packages
# in constraints.txt at exactly those versions (nothing extra, nothing different).
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt \
    && pip check \
    && pip freeze | tr 'A-Z_' 'a-z-' | sort > /tmp/frozen.txt \
    && grep -v -e '^#' -e '^$' constraints.txt | tr 'A-Z_' 'a-z-' | sort > /tmp/pinned.txt \
    && comm -3 /tmp/frozen.txt /tmp/pinned.txt > /tmp/pin_diff.txt \
    && { [ ! -s /tmp/pin_diff.txt ] || { echo 'Installed set differs from constraints.txt (left: installed only, right: pinned only):'; cat /tmp/pin_diff.txt; exit 1; }; }

COPY moonlight/ moonlight/

# Ticket SCI3f. The 968 committed backbone files stay in git. The other
# backbones are one pinned archive. Download it, check bytes and sha256, and
# unpack it beside the committed files. Any mismatch fails the build, so the
# live site stays as it is.
RUN python -m moonlight.protein_shapes_fetch

# Ticket R7b. moonlight/trials.sqlite is not in git. Download the exact file
# named in moonlight/trials_pin.json from the public bucket and check it
# (size, sha256, opens). If anything is wrong this fails, so the build fails
# and the live site stays as it is.
RUN python -m moonlight.trials_fetch

# Ticket P3. moonlight/moonlight_ot.sqlite, Moonlight's own Open Targets copy,
# is not in git either. Download the exact file named in moonlight/ot_pin.json
# and check it (size, sha256, opens, the release inside equals the pin). Any
# failure fails the build, so the live site stays as it is.
RUN python -m moonlight.ot_fetch

# Ticket P6 (the lines ticket P4 took out). moonlight/pages.sqlite: every
# disease page's server facts, built from the copy, the trials file and the
# hand lists just downloaded. Nothing is asked over the network. Any failure
# fails the build, so the live site stays as it is.
COPY web/ web/
COPY scripts/build_pages.py scripts/build_pages.py
# Ticket MED3. MOONLIGHT_CLUE_LINKS is set for the build steps only (an ARG is
# not in the running image). With it, the pages build also writes each page's
# New clue link rows to that file, never into pages.sqlite.
ARG MOONLIGHT_CLUE_LINKS=/tmp/clue_links.jsonl
# Ticket DEPLOY2. Cloud Run switches reach the running app, not this build step,
# so the two switches that are on live are set here for the page build too.
ARG CORRECTIONS_KEEP_TRIALS_ENABLED=1
ARG TRIALS_SYNONYMS_ENABLED=1
# Ticket DEPLOY3. Same reason: these two are read when the disease pages are built.
ARG NARROWER_HAND_LIST_ENABLED=1
ARG TRIALS_FAMILY_FIX_ENABLED=1
RUN python scripts/build_pages.py build --out moonlight/pages.sqlite
# Ticket MED3. The medicine pages' file, read backwards from the disease pages
# just built and from that clue file. Served only when MEDICINE_PAGES_ENABLED
# is on.
COPY scripts/build_addresses.py scripts/build_addresses.py
COPY scripts/build_medicines.py scripts/build_medicines.py
RUN python scripts/build_medicines.py build --out moonlight/medicines.sqlite --clue-links "$MOONLIGHT_CLUE_LINKS"

# Ticket PP-1. The protein pages' file, read from the disease pages and the
# medicine pages just built (and the copy, for each protein's name and
# UniProt's sentence), so a protein page never disagrees with them. Addresses
# come from moonlight/protein_addresses.json. The check then reads all three
# files back, both ways, and fails the build on any difference.
COPY scripts/build_proteins.py scripts/build_proteins.py
RUN python scripts/build_proteins.py build --out moonlight/proteins.sqlite \
    && python scripts/build_proteins.py check --proteins moonlight/proteins.sqlite

# Ticket DEPLOY1. This block runs AFTER the steps that check the hand-lists
# fingerprint (build_medicines.py, build_proteins.py): it writes new moonlight/*.json
# files, which would change that fingerprint.
# Ticket CHG1. Compare this build's own Approved list and its own In trials list
# with the previous release's row ids (gzipped) and write moonlight/what_changed.json.
# The pin checks only the gzipped 26.09 file. A mismatch fails the build.
# The lines are computed from these pages. Nothing is written empty in their place.
COPY scripts/build_changes.py scripts/build_changes.py
RUN python scripts/build_changes.py \
    --pages moonlight/pages.sqlite --medicines moonlight/medicines.sqlite \
    --previous moonlight/release_rows_26_09.json.gz \
    --previous-pin moonlight/release_rows_26_09_pin.json \
    --changes-out moonlight/what_changed.json \
    --current-out moonlight/release_rows_26_12.json

# Ticket HP-7. Every row in moonlight/everyday_words.json must point at a page in
# the three files just built (diseases in pages.sqlite, medicines in
# medicines.sqlite, proteins in proteins.sqlite). A missing page id fails the
# build, so the live site stays as it is.
COPY scripts/check_everyday_words.py scripts/check_everyday_words.py
RUN python scripts/check_everyday_words.py --words moonlight/everyday_words.json \
        --pages moonlight/pages.sqlite --medicines moonlight/medicines.sqlite \
        --proteins moonlight/proteins.sqlite

# Ticket 3D1. The protein page's 3D view loads AlphaFold DB's model files from
# alphafold.ebi.ac.uk at the address pinned in moonlight/shape3d/pin.json (v6).
# For a sample of proteins this asks AlphaFold DB's API: the latest version must
# still be the pinned one, and both file addresses must answer. It also checks the
# pinned 3Dmol.js file. If AlphaFold DB moves past v6, or any address moved, the
# build fails loudly instead of shipping broken links. If AlphaFold DB does not
# answer (timeout, 403, 5xx after two retries) it only warns, so an outage never
# blocks a deploy; .github/workflows/alphafold-check.yml runs the strict check daily.
COPY scripts/check_alphafold.py scripts/check_alphafold.py
RUN python scripts/check_alphafold.py

# Ticket G10. The sitemap files, written from the pages.sqlite just built, so
# they ship in the image (moonlight/sitemap). The sitemap stays OFF until
# SITEMAP_ENABLED is set on the running service; building the files does not
# turn it on. Any failure fails the build, so the live site stays as it is.
COPY scripts/build_sitemap.py scripts/build_sitemap.py
RUN python scripts/build_sitemap.py --pages moonlight/pages.sqlite --out moonlight/sitemap

# Ticket IX1. The disease index's rows (moonlight/disease_index/diseases.json),
# from the same pages.sqlite and the sitemap's own list. The sitemap above
# also holds /diseases and its letter pages. This step reads the sitemap back
# and fails unless its /disease/ addresses are exactly the index's (none
# missing, none extra). Nothing is asked over the network.
COPY scripts/build_disease_index.py scripts/build_disease_index.py
RUN python scripts/build_disease_index.py --pages moonlight/pages.sqlite --sitemap moonlight/sitemap \
        --out moonlight/disease_index/diseases.json

# Ticket CL2. The build fingerprint (moonlight/version.py) also reads these two
# files, so they ship at the same paths as in git. Copied last so editing them
# does not throw away the cached pip and data layers above.
COPY Dockerfile .dockerignore ./

# Ticket AG7. server.json is the MCP registry file. The agents page reads the
# address from it. Copying the file does not turn the page on, and nothing
# here publishes it.
COPY server.json server.json

# Ticket ZEN1. CITATION.cff is where llms.txt reads the release version and date.
COPY CITATION.cff CITATION.cff

# Run as an ordinary user, not root.
RUN useradd --no-create-home --uid 10001 moonlight
USER moonlight

EXPOSE 8080

# "exec" lets uvicorn hear Cloud Run's stop signal and shut down cleanly.
CMD ["sh", "-c", "exec uvicorn moonlight.api:app --no-access-log --host 0.0.0.0 --port ${PORT:-8080}"]
