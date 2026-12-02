#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checks that the demand numbers in index.html (names and profile in DATA) are the same as data/demand.csv,
number by number, in the same order. Also checks that every row of the file has a source and a date.

    python3 tests/test_demand_data.py [path to html] [path to csv]
"""
import csv, json, re, sys

RANKS = ["rank_1", "rank_2_5", "rank_6_10", "rank_11_20", "rank_21_25"]


def load_html(path):
    with open(path, encoding="utf-8") as f:
        m = re.search(r"^var DATA=(\{.*\});\s*$", f.read(), re.M)
    if not m:
        raise ValueError("לא נמצאה השורה var DATA= ב %s" % path)
    data = json.loads(m.group(1))
    rows = []
    for year in sorted(data):
        names, profile = data[year]["names"], data[year]["profile"]
        if len(names) != len(profile):
            raise ValueError("%s: מספר השמות שונה ממספר השורות ב profile" % year)
        for name, p in zip(names, profile):
            rows.append((year, name, [int(v) for v in p]))
    return rows


def load_csv(path):
    rows, problems = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            if not (r.get("source_url") or "").startswith("https://") or not (r.get("source_date") or "").strip():
                problems.append("%s שורה %d: חסר מקור או תאריך" % (path, i))
            if not re.fullmatch(r"%s-(0[1-9]|1[0-2])" % re.escape(r["year"]), r.get("lottery_month") or ""):
                problems.append("%s שורה %d: חודש ההגרלה לא בצורה YYYY-MM של אותה שנה" % (path, i))
            rows.append((r["year"], r["hospital"], [int(r[k]) for k in RANKS]))
    return rows, problems


def main(html="index.html", data="data/demand.csv"):
    try:
        a = load_html(html)
        b, problems = load_csv(data)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("נכשל: %s" % e)
        return 1
    if len(a) != len(b):
        problems.append("ב %s יש %d שורות וב %s יש %d" % (html, len(a), data, len(b)))
    for i, (x, y) in enumerate(zip(a, b), start=2):
        if x != y:
            problems.append("%s שורה %d: %s %s %s, וב %s: %s %s %s" % (data, i, y[0], y[1], y[2], html, x[0], x[1], x[2]))
    for p in problems:
        print("נכשל: " + p)
    if problems:
        return 1
    print("עבר: %d שורות ב %s זהות לנתונים ב %s" % (len(a), data, html))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(*sys.argv[1:3]))
