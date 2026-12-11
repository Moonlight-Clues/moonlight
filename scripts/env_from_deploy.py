"""Ticket DEPLOY4. Print a deploy file's switches as one line for gcloud's --update-env-vars.

    python3 scripts/env_from_deploy.py deploy/service.yaml
    MEDICINE_PAGES_ENABLED=on,ONE_SEARCH_ENABLED=on,...

Only names ending in _ENABLED, in the file's order, each as NAME=value. Nothing else in the
file is printed (no host, no proxy count, never a key). cloudbuild.yaml passes the line to
`gcloud run services update <service> --update-env-vars`, which adds or changes those names
and leaves every other setting on the service as it is.

Standard library only (PyYAML is not installed in CI or in the build step): it reads the
plain "- name: X" / "value: Y" pairs the two deploy files use. It refuses, and prints nothing,
when it cannot trust the answer: no switch at all, a switch listed twice, a switch with no
plain value (valueFrom), an empty value, or a value holding a comma (gcloud splits on commas).
"""
import re
import sys

NAME = re.compile(r"^(\s*)- name:\s*([A-Za-z0-9_]+)\s*$")
VALUE = re.compile(r"^\s*value:\s*(.*?)\s*$")


def _unquote(raw: str) -> str:
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def switches(text: str) -> list:
    """[(name, value)] for every *_ENABLED entry, in file order. ValueError if untrustworthy."""
    lines = text.splitlines()
    found = []
    seen = set()
    for i, line in enumerate(lines):
        match = NAME.match(line)
        if not match or not match.group(2).endswith("_ENABLED"):
            continue
        name = match.group(2)
        if name in seen:
            raise ValueError(f"{name} is listed twice")
        seen.add(name)
        following = lines[i + 1] if i + 1 < len(lines) else ""
        value_match = VALUE.match(following)
        if not value_match:
            raise ValueError(f"{name} has no plain value on the next line")
        value = _unquote(value_match.group(1))
        if not value:
            raise ValueError(f"{name} has an empty value")
        if "," in value:
            raise ValueError(f"{name}'s value holds a comma")
        found.append((name, value))
    if not found:
        raise ValueError("no *_ENABLED switch in the file")
    return found


def switches_line(text: str) -> str:
    return ",".join(f"{name}={value}" for name, value in switches(text))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: env_from_deploy.py DEPLOY_YAML", file=sys.stderr)
        return 2
    path = argv[0]
    try:
        with open(path, encoding="utf-8") as handle:
            line = switches_line(handle.read())
    except (OSError, ValueError) as err:
        print(f"env_from_deploy: {path}: {err}", file=sys.stderr)
        return 1
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
