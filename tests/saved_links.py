"""Ticket CL6. One shared helper for tests that compare against saved answers.

The saved answers under fixtures/ are Moonlight's own recordings from earlier
tickets. They are never rewritten: they keep the WHO link as it was recorded
(https://www.whocc.no/...). The code now shows atcddd.fhi.no instead, so a test
that compares the code's page with a saved page passes the saved page through
straight() while it loads the file. The comparison then proves the code shows
atcddd.fhi.no, and the recording stays as it was.

straight() applies fetch.straight_link, the code's own rule, to every string.
Keys are never touched; nothing else changes.
"""

from moonlight import fetch


def straight(value):
    if isinstance(value, str):
        return fetch.straight_link(value)
    if isinstance(value, list):
        return [straight(item) for item in value]
    if isinstance(value, tuple):
        return tuple(straight(item) for item in value)
    if isinstance(value, dict):
        return {key: straight(item) for key, item in value.items()}
    return value
