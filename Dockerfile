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

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY moonlight/ moonlight/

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

# Ticket P4. moonlight/pages.sqlite, every disease page's server facts (the
# Approved and In trials tabs, counts, level), made here from the copy just
# fetched, the trials file and every hand list in moonlight/*.json, through
# the same code /api/clues runs. It never asks live Open Targets. Made in the
# image so it always matches the hand lists and files it ships with. Any page
# that fails stops the build, so the live site stays as it is.
COPY scripts/build_pages.py scripts/build_pages.py
RUN python scripts/build_pages.py build --out moonlight/pages.sqlite

COPY web/ web/

# Run as an ordinary user, not root.
RUN useradd --no-create-home --uid 10001 moonlight
USER moonlight

EXPOSE 8080

# "exec" lets uvicorn hear Cloud Run's stop signal and shut down cleanly.
CMD ["sh", "-c", "exec uvicorn moonlight.api:app --host 0.0.0.0 --port ${PORT:-8080}"]
