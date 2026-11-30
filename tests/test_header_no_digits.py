#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Checks that the text inside <header> of index.html has no digits (issue #7).
The cohort size changes by year, so a fixed number in the header is wrong for most years.
The right number for each year is shown above the results (reshint, built from D.n).

    python3 tests/test_header_no_digits.py [path to html]
"""
import re
import sys
from html.parser import HTMLParser


class HeaderText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.found = False
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "header":
            self.depth += 1
            self.found = True

    def handle_endtag(self, tag):
        if tag == "header" and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.text.append(data)


def main(path="index.html"):
    with open(path, encoding="utf-8") as f:
        p = HeaderText()
        p.feed(f.read())
    if not p.found:
        print("נכשל: אין <header> ב %s" % path)
        return 1
    text = " ".join("".join(p.text).split())
    digits = re.findall(r"\d+", text)
    if digits:
        print("נכשל: בכותרת של %s יש ספרות: %s" % (path, ", ".join(digits)))
        return 1
    print("עבר: אין ספרות בכותרת של %s" % path)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(*sys.argv[1:2]))
