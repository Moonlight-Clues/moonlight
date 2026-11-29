"""Read rows out of a mysqldump stream without loading anything else.

rows(line)  -> (table, [tuple, ...]) for one `INSERT INTO `t` VALUES (...),(...);` line
Strings are unescaped the way MySQL writes them; NULL becomes None; numbers
become int or float. Tested on a synthetic line in test_mysql_dump() below.
"""
import re

_TOKEN = re.compile(r"""'((?:[^'\\]|\\.|'')*)'|(NULL)|(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)|([(),;])""", re.S)
_ESC = {"n": "\n", "r": "\r", "t": "\t", "0": "\0", "Z": "\x1a", "b": "\b"}
_UNESC = re.compile(r"\\(.)|''", re.S)
_HEAD = re.compile(r"INSERT INTO `([^`]+)` VALUES ")


def _unescape(s):
    if "\\" not in s and "''" not in s:
        return s
    return _UNESC.sub(lambda m: "'" if m.group(0) == "''" else _ESC.get(m.group(1), m.group(1)), s)


def rows(line):
    head = _HEAD.match(line)
    if not head:
        raise ValueError("not an INSERT line")
    out, row = [], None
    for m in _TOKEN.finditer(line, head.end()):
        s, null, num, punct = m.groups()
        if punct == "(":
            row = []
        elif punct == ")":
            out.append(tuple(row))
            row = None
        elif punct in (",", ";"):
            pass
        elif row is not None:
            if s is not None:
                row.append(_unescape(s))
            elif null:
                row.append(None)
            else:
                row.append(float(num) if any(c in num for c in ".eE") else int(num))
    return head.group(1), out


def test_mysql_dump():
    t, r = rows("INSERT INTO `x` VALUES (1,'a\\'b',NULL,2.5),(2,'it''s, (ok);',-3,1e2);\n")
    assert t == "x"
    assert r == [(1, "a'b", None, 2.5), (2, "it's, (ok);", -3, 100.0)], r


if __name__ == "__main__":
    test_mysql_dump()
    print("ok")
