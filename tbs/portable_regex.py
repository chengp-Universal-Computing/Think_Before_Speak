"""Check that a regular expression means the same in Python ``re`` and JavaScript ``RegExp``.

Patterns shared with the browser extension must stay inside a common subset (ADR-0004, Risks;
``docs/protocol/tbs-0.2.md`` section 10). That covers the reference patterns now and the
elicitor's exported rule data later. Sessions cannot run JavaScript, so parity is checked by
syntax. The check is conservative: it rejects every construct that is spelled differently,
missing on one side, or known to match differently, and it assumes no flags on either side.

Accepted: literals, punctuation escapes such as ``\\[`` and ``\\.``, ``\\t \\n \\r \\f \\v``,
``\\xHH`` and ``\\uHHHH``, character classes with explicit members, ``(...)`` and ``(?:...)``,
``|``, ``^``, and the quantifiers ``* + ? {n} {n,} {n,m}``, greedy or lazy.
"""

from __future__ import annotations

import re
import warnings

_HEX2 = re.compile(r"[0-9A-Fa-f]{2}")
_HEX4 = re.compile(r"[0-9A-Fa-f]{4}")
_QUANT = re.compile(r"\{(\d+)(,(\d*))?\}")


def portability_issues(pattern: str) -> list[str]:
    """Problems that keep ``pattern`` from meaning the same in Python and JavaScript."""
    issues: list[str] = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            re.compile(pattern)
        except re.error as ex:
            return [f"not a valid Python pattern: {ex}"]
    issues += [f"Python warns: {w.message}" for w in caught if issubclass(w.category, FutureWarning)]
    i, n = 0, len(pattern)
    in_class = False
    prev_quant = False          # the previous token was a quantifier
    while i < n:
        c = pattern[i]
        if ord(c) > 0xFFFF:
            issues.append(f"U+{ord(c):X} at {i}: one code point in Python, two UTF-16 units in "
                          "JavaScript without the u flag")
        if c == "\\":
            esc = pattern[i + 1] if i + 1 < n else ""
            step = 2
            if esc in "dDwWsSbB":
                issues.append(f"\\{esc} at {i}: Unicode-dependent in Python, ASCII or different in "
                              "JavaScript; write the class out")
            elif esc in "AZzG":
                issues.append(f"\\{esc} at {i}: anchor that JavaScript lacks")
            elif esc == "x":
                if not _HEX2.match(pattern, i + 2):
                    issues.append(f"\\x at {i}: needs exactly two hex digits")
                step = 4
            elif esc == "u":
                if not _HEX4.match(pattern, i + 2):
                    issues.append(f"\\u at {i}: needs exactly four hex digits (no \\u{{...}})")
                step = 6
            elif esc.isdigit():
                issues.append(f"\\{esc} at {i}: backreferences and octal escapes differ")
            elif esc.isalpha() and esc not in "tnrfv":
                issues.append(f"\\{esc} at {i}: letter escape not shared by both")
            prev_quant = False
            i += step
            continue
        if in_class:
            if c == "]":
                in_class = False
            elif c == "[":
                issues.append(f"[ at {i}: unescaped inside a class (Python warns of nested sets)")
            elif pattern.startswith(("--", "&&", "~~", "||"), i):
                issues.append(f"{pattern[i:i + 2]} at {i}: set operation in Python's future syntax")
                i += 1
            i += 1
            continue
        if c == "[":
            in_class = True
            j = i + 1 + (pattern[i + 1:i + 2] == "^")
            if pattern[j:j + 1] == "]":
                issues.append(f"] at {j}: a literal first member in Python, ends the class in "
                              "JavaScript; escape it")
                j += 1
            prev_quant = False
            i = j
            continue
        if c == "(" and pattern[i + 1:i + 2] == "?":
            if pattern[i + 2:i + 3] != ":":
                issues.append(f"(?{pattern[i + 2:i + 3]} at {i}: only (?:...) is portable "
                              "(no named groups, lookaround, flags or comments)")
            prev_quant = False
            i += 3 if pattern[i + 2:i + 3] == ":" else 2
            continue
        if c == ".":
            issues.append(f". at {i}: Python excludes only \\n, JavaScript also \\r, \\u2028 and "
                          "\\u2029; write the class out")
        elif c == "$":
            issues.append(f"$ at {i}: Python also matches before a final newline")
        if c in "*+?":
            if prev_quant and c == "+":
                issues.append(f"+ at {i}: possessive quantifier (Python 3.11+ only)")
            prev_quant = c != "?" or not prev_quant   # a "?" after a quantifier makes it lazy
            i += 1
            continue
        if c == "{":
            m = _QUANT.match(pattern, i)
            if m:
                prev_quant = True
                i = m.end()
                continue
            if pattern.startswith("{,", i):
                issues.append(f"{{, at {i}: Python reads {{,n}} as a quantifier, JavaScript as text")
        prev_quant = False
        i += 1
    return issues
