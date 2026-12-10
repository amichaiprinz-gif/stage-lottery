#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checks the two lines that sit right under the "unofficial" line in index.html:
1. "הנתונים נכונים ל <date>": visible, and the date is the latest source_date in data/**/*.csv (shown as D.M.YYYY,
   with a <time datetime="YYYY-MM-DD"> of the same date). Nothing typed by hand can drift from the data files.
2. "מצאתם טעות?": visible, with a link that opens a new issue in this public repo (free, no server, no private
   address). The page holds no mailto:, no tel: and no email address.
Both lines are visible <p> elements, come after the "unofficial" line and hold no hyphen characters. The test also proves it fails on a page
with a wrong date or without the link.

    python3 tests/test_footer_lines.py [path to html] [repo root]
"""
import csv, datetime, glob, os, re, sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_unofficial_line import LINE, Visible, VOID  # noqa: E402

DATE_PREFIX = "הנתונים נכונים ל "
REPORT_PREFIX = "מצאתם טעות?"
ISSUE_URL = "https://github.com/amichaiprinz-gif/stage-lottery/issues/new"
HYPHENS = "-־‐‑‒–—−"


class Lines(Visible):
    """Visible text, plus the visible <a href> and <time datetime> elements with the text inside them."""

    def __init__(self):
        super().__init__()
        self.links, self.times, self.paras, self.open = [], [], [], []

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag in VOID or any(self.stack):
            return
        if tag in ("a", "time", "p"):
            self.open.append((tag, dict(attrs), len(self.stack), len("".join(self.text))))

    def handle_endtag(self, tag):
        if self.open and self.open[-1][0] == tag and self.open[-1][2] == len(self.stack):
            t, a, _, start = self.open.pop()
            inner = " ".join("".join(self.text)[start:].split())
            {"a": self.links, "time": self.times, "p": self.paras}[t].append((a, inner))
        super().handle_endtag(tag)


def latest_source_date(root):
    dates = []
    for path in sorted(glob.glob(os.path.join(root, "data", "**", "*.csv"), recursive=True)):
        with open(path, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                d = (r.get("source_date") or "").strip()
                if d:
                    dates.append(datetime.date.fromisoformat(d))
    if not dates:
        raise ValueError("אין אף source_date בקבצים שב data")
    return max(dates)


def check(html, latest):
    problems = []
    p = Lines()
    p.feed(html)
    text = " ".join("".join(p.text).split())
    at = text.find(LINE)
    if at < 0:
        return ["השורה \"לא רשמי\" לא גלויה"]
    shown = "%d.%d.%d" % (latest.day, latest.month, latest.year)
    date_at = text.find(DATE_PREFIX + shown)
    if date_at < 0:
        problems.append("אין שורה גלויה \"%s%s\" (התאריך המאוחר ביותר ב data)" % (DATE_PREFIX, shown))
    elif date_at < at:
        problems.append("שורת התאריך מופיעה לפני שורת \"לא רשמי\"")
    if not any(a.get("datetime") == latest.isoformat() and inner == shown for a, inner in p.times):
        problems.append("אין <time datetime=\"%s\"> גלוי עם %s" % (latest.isoformat(), shown))
    report_at = text.find(REPORT_PREFIX)
    if report_at < 0:
        problems.append("אין שורה גלויה \"%s\"" % REPORT_PREFIX)
    elif report_at < at:
        problems.append("שורת הדיווח מופיעה לפני שורת \"לא רשמי\"")
    good = [a for a, inner in p.links
            if (a.get("href") or "").split("?")[0] == ISSUE_URL and inner and urlsplit(a["href"]).scheme == "https"]
    if not good:
        problems.append("אין קישור גלוי לפתיחת פנייה ב %s" % ISSUE_URL)
    for _, para in p.paras:
        if (para.startswith(DATE_PREFIX) or para.startswith(REPORT_PREFIX)) and any(h in para for h in HYPHENS):
            problems.append("יש מקף בשורה: %s" % para)
    low = html.lower()
    if "mailto:" in low or "tel:" in low:
        problems.append("יש בדף קישור mailto או tel")
    if re.search(r"[\w.+]+@[\w-]+\.[\w.]+", html):
        problems.append("יש בדף כתובת מייל")
    return problems


def main(path="index.html", root="."):
    try:
        latest = latest_source_date(root)
        with open(path, encoding="utf-8") as f:
            html = f.read()
    except (OSError, ValueError) as e:
        print("נכשל: %s" % e)
        return 1
    problems = check(html, latest)
    # The check itself must catch a wrong date and a missing link.
    wrong = latest + datetime.timedelta(days=1)
    if not check(html, wrong):
        problems.append("הבדיקה לא נכשלה מול תאריך אחר (%s)" % wrong.isoformat())
    if not check(html.replace(ISSUE_URL, "https://example.invalid/x"), latest):
        problems.append("הבדיקה לא נכשלה כשהקישור לדיווח חסר")
    for p in problems:
        print("נכשל: " + p)
    if problems:
        return 1
    print("עבר: שורת התאריך (%s) ושורת הדיווח גלויות ב %s" % (latest.isoformat(), path))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(*sys.argv[1:3]))
