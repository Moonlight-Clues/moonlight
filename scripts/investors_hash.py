"""Ticket INV1. Prints the scrypt hash of the /investors password, for the INVESTORS_PASSWORD_HASH secret.

The password is asked for at a prompt that does not show what you type (twice, to catch a typo). It is never taken
as an argument, so it never lands in shell history, and it is never printed or saved. Only the hash is printed, on
one line, so it can be piped straight into Secret Manager:

    python3 scripts/investors_hash.py | gcloud secrets versions add INVESTORS_PASSWORD_HASH --data-file=-

Needs nothing but Python 3.
"""
import base64
import getpass
import hashlib
import os
import sys

N, R, P = 16384, 8, 1


def make_hash(password, salt=None):
    salt = salt if salt is not None else os.urandom(16)
    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=32)
    return "scrypt${}${}${}${}${}".format(N, R, P, base64.b64encode(salt).decode("ascii"),
                                          base64.b64encode(key).decode("ascii"))


def main(argv):
    if len(argv) > 1:
        sys.stderr.write("This takes no arguments. Run it and type the password at the prompt.\n")
        return 2
    first = getpass.getpass("New /investors password: ", stream=sys.stderr)
    again = getpass.getpass("Type it again: ", stream=sys.stderr)
    if first != again:
        sys.stderr.write("The two did not match. Nothing was printed.\n")
        return 1
    if len(first) < 12:
        sys.stderr.write("Please use at least 12 characters. Nothing was printed.\n")
        return 1
    sys.stdout.write(make_hash(first))
    sys.stdout.write("\n" if sys.stdout.isatty() else "")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
