"""Ticket BOT3 (MAIN 14). A per-address limit on the entity pages.

/disease, /medicine, /protein and /trials, with their .json answers: at most MAX_AN_HOUR
requests an hour from one address. One more gets 429 with Retry-After and an empty body,
before any page or data work. Ticket ADDR1 adds the same limit to the plural entity
addresses /diseases/<slug>, /medicines/<slug> and /proteins/<slug> (a page slug, never a
letter page, /search, or the index). A close-address 301 is not a visit: it is not
counted and it is not answered 429. Never limited: everything else (robots.txt, Glama's
claim file, fonts and other assets, the home page, the indexes, the letter pages,
department addresses, /api) and user agents naming Googlebot, bingbot or DuckDuckBot.
Those visits are not counted either.

The address is the one Cloud Run's front door wrote in X-Forwarded-For: the entry
PROXIES_IN_FRONT from the end, read the same way api._visitor reads it; earlier entries
are whatever the visitor sent and are never trusted. No header: the direct caller.

Off unless RATE_LIMIT_ENABLED is 1, true, on or yes. Off, the middleware hands every
request straight on and counts nothing, so every answer is byte for byte as before.
Counts live in memory, one notepad per instance: no new service, no spend.
One log line per limited address per hour: the address and its count, no page text.
No words: the 429 has an empty body.
"""

import logging
import os
import re
import threading
import time
from typing import Dict, List, Optional

SETTING = "RATE_LIMIT_ENABLED"
MAX_AN_HOUR = 300
WINDOW_SECONDS = 3600
LOGGER_NAME = "moonlight.page_limit"
_log = logging.getLogger(LOGGER_NAME)

_LIMITED_ROOTS = ("/disease", "/medicine", "/protein", "/trials")
# Ticket ADDR1. The wrong address of one entity page. Not a letter (/diseases/a,
# /proteins/b, /medicines/0-9) and not the search.
_PLURAL_ROOTS = ("/diseases", "/medicines", "/proteins")
_LETTER_SEGMENT = re.compile(r"[A-Za-z]|0-9")
_ENTITY_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_EXEMPT_AGENTS = ("googlebot", "bingbot", "duckduckbot")
# api sets this to a path -> bool. True means the request 301s to a page that exists,
# so this visit is not counted. None until api has loaded.
redirects_away = None
FORWARDING_HEADER = b"x-forwarded-for"
_PROXIES_ALLOWED = range(1, 6)
SWEEP_SECONDS = 600


def _proxies_in_front(value: Optional[str]) -> int:
    """The setting as a number: a whole number from 1 to 5, else 1 (as api.py)."""
    value = (value or "").strip()
    if re.fullmatch(r"[0-9]{1,2}", value) and int(value) in _PROXIES_ALLOWED:
        return int(value)
    return 1


PROXIES_IN_FRONT = _proxies_in_front(os.environ.get("PROXIES_IN_FRONT"))


def enabled() -> bool:
    return os.environ.get(SETTING, "").strip().lower() in ("1", "true", "on", "yes")


def plural_entity_path(path: str) -> bool:
    """True for /diseases/<slug>, /medicines/<slug>, /proteins/<slug>: one entity slug.

    A letter page and /search are not entity pages, so they stay unlimited."""
    for root in _PLURAL_ROOTS:
        prefix = root + "/"
        if not path.startswith(prefix):
            continue
        rest = path[len(prefix):]
        if not rest or "/" in rest or rest == "search" or _LETTER_SEGMENT.fullmatch(rest):
            return False
        return _ENTITY_SLUG.fullmatch(rest) is not None
    return False


def limited_path(path: str) -> bool:
    """True for /disease, /medicine, /protein, /trials, their .json and anything under them,
    and for ADDR1's plural entity addresses."""
    if plural_entity_path(path):
        return True
    for root in _LIMITED_ROOTS:
        if path == root or path == root + ".json" or path.startswith(root + "/"):
            return True
    return False


def _unmetered(path: str) -> bool:
    """A close-address 301 is never counted or rate-limited (ticket ADDR1)."""
    checker = redirects_away
    return bool(plural_entity_path(path) and checker and checker(path))


def exempt_agent(agent: str) -> bool:
    agent = agent.lower()
    return any(name in agent for name in _EXEMPT_AGENTS)


def _now() -> float:
    """The limiter's clock, in seconds. Tests replace this."""
    return time.monotonic()


# address -> [window start, count in this window, logged this window]
_counts: Dict[str, list] = {}
_lock = threading.Lock()
_swept_at = 0.0


def forget() -> None:
    """Throw every count away."""
    global _swept_at
    with _lock:
        _counts.clear()
        _swept_at = 0.0


def count(address: str) -> int:
    """This address's count in its current window (0 if none)."""
    with _lock:
        entry = _counts.get(address)
        if entry is None or _now() - entry[0] >= WINDOW_SECONDS:
            return 0
        return entry[1]


def take(address: str) -> Optional[int]:
    """Count one request. None when it may go on; else the seconds to wait (Retry-After)."""
    global _swept_at
    now = _now()
    with _lock:
        if now - _swept_at >= SWEEP_SECONDS:  # throw away notepads whose hour is over
            for key in [k for k, e in _counts.items() if now - e[0] >= WINDOW_SECONDS]:
                del _counts[key]
            _swept_at = now
        entry = _counts.get(address)
        if entry is None or now - entry[0] >= WINDOW_SECONDS:
            entry = _counts[address] = [now, 0, False]
        entry[1] += 1
        if entry[1] <= MAX_AN_HOUR:
            return None
        if not entry[2]:
            entry[2] = True
            _log.warning("page limit: address=%s count=%d", address, entry[1])
        return max(1, int(entry[0] + WINDOW_SECONDS - now + 0.999))


def _headers(scope, name: bytes) -> List[str]:
    return [value.decode("latin-1") for key, value in scope.get("headers") or () if key.lower() == name]


def client_address(scope) -> str:
    entries = [entry.strip() for value in _headers(scope, FORWARDING_HEADER)
               for entry in value.split(",") if entry.strip()]
    if len(entries) >= PROXIES_IN_FRONT:
        return entries[-PROXIES_IN_FRONT]
    client = scope.get("client")
    return client[0] if client else "unknown"


class PageLimit:
    """ASGI middleware. Off, it hands every request straight on."""

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if (scope["type"] == "http" and enabled() and limited_path(path)
                and not exempt_agent(",".join(_headers(scope, b"user-agent")))
                and not _unmetered(path)):
            wait = take(client_address(scope))
            if wait is not None:
                await send({"type": "http.response.start", "status": 429,
                            "headers": [(b"content-length", b"0"), (b"retry-after", str(wait).encode())]})
                await send({"type": "http.response.body", "body": b""})
                return
        await self.inner(scope, receive, send)
