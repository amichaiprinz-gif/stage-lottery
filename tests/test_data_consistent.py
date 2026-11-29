#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checks that each year in DATA (inside index.html) agrees with itself:
  * every row of profile sums to n (each student put each hospital in exactly one range),
  * every column b of profile sums to bucket[b] * n,
  * names, profile, places and firstRate have the same length,
  * every name in names has coordinates in COORD (nearness needs them).
It also checks itself: one number changed in memory must make it fail and name the year and the hospital.

    python3 tests/test_data_consistent.py [path to html]
"""
import copy
import json
import re
import sys


def read_var(src, name):
    m = re.search(r"\bvar\s+%s\s*=\s*" % re.escape(name), src)
    if not m:
        raise ValueError("המשתנה %s לא נמצא" % name)
    value, _ = json.JSONDecoder().raw_decode(src, m.end())
    return value


def problems(data, coord):
    out = []
    for year in sorted(data):
        D = data[year]
        names, profile, n, bucket = D.get("names", []), D.get("profile", []), D.get("n"), D.get("bucket", [])
        lengths = {k: len(D.get(k, [])) for k in ("names", "profile", "places", "firstRate")}
        if len(set(lengths.values())) != 1:
            out.append("שנה %s: האורכים לא שווים: %s" % (year, ", ".join("%s=%d" % kv for kv in lengths.items())))
        for name in names:
            if name not in coord:
                out.append("שנה %s: אין קואורדינטות ב COORD לבית החולים %s" % (year, name))
        for i, row in enumerate(profile):
            name = names[i] if i < len(names) else "שורה %d" % (i + 1)
            if len(row) != len(bucket):
                out.append("שנה %s, %s: בשורה %d טווחים ולא %d" % (year, name, len(row), len(bucket)))
            if sum(row) != n:
                out.append("שנה %s, %s: סכום השורה ב profile הוא %d ולא n=%s" % (year, name, sum(row), n))
        for b, size in enumerate(bucket):
            col = sum(row[b] for row in profile if b < len(row))
            if col != size * n:
                out.append("שנה %s, טווח %d: סכום העמודה ב profile הוא %d ולא %d כפול %s" % (year, b + 1, col, size, n))
    return out


def self_check(data, coord):
    """A changed number must be caught, with the year and the hospital in the message."""
    year = sorted(data)[0]
    broken = copy.deepcopy(data)
    broken[year]["profile"][0][0] += 1
    found = problems(broken, coord)
    name = broken[year]["names"][0]
    return any(year in p and name in p for p in found)


def main(path="index.html"):
    with open(path, encoding="utf-8") as f:
        src = f.read()
    try:
        data, coord = read_var(src, "DATA"), read_var(src, "COORD")
    except ValueError as e:
        print("נכשל: לא הצלחתי לקרוא את הנתונים מתוך %s (%s)" % (path, e))
        return 1
    found = problems(data, coord)
    for p in found:
        print("נכשל: " + p)
    if found:
        return 1
    if not self_check(data, coord):
        print("נכשל: הבדיקה לא תופסת מספר ששונה ב profile")
        return 1
    print("עבר: הנתונים של %d שנים עקביים בתוך עצמם ב %s" % (len(data), path))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(*sys.argv[1:2]))
