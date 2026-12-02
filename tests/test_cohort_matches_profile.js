#!/usr/bin/env node
// Checks the promise in index.html ("how it is computed"): the simulated cohort reproduces the official table exactly.
// For every year in DATA, with a fixed seed: build a cohort with makeCohort, count for each hospital how many students
// put it in each range (place 1, 2 to 5, 6 to 10, 11 to 20, 21 and on, sizes from D.bucket), and compare to D.profile.
// A second makeCohort call on the same year (which goes only through mixTable) is checked the same way.
// Then a self check: the same test on a copy where mixTable changes one student's range with no partner must fail.
// The page itself is not changed: the code is read from index.html up to its module.exports line and run in a sandbox.
//
//     node tests/test_cohort_matches_profile.js [path to html]
"use strict";
const fs = require("fs");
const vm = require("vm");

const SEED = 12345;
const SWAP = "B[s][h]=d;B[t][h]=a;B[s][g]=a;B[t][g]=d;";

function simulatorSource(html) {
  const start = html.indexOf("<script>");
  const exp = html.indexOf("if(typeof module!==\"undefined\")module.exports", start);
  if (start < 0 || exp < 0) throw new Error("לא נמצא קוד הסימולטור ב index.html");
  const end = html.indexOf("\n", exp);
  return html.slice(start + "<script>".length, end < 0 ? html.length : end);
}

// The code runs inside a function, so its variables stay local to it (and fast) and nothing leaks between loads.
function load(src) {
  const module = { exports: {} };
  vm.runInThisContext("(function(module){\n" + src + "\n;module.exports.DATA=DATA;\n})")(module);
  return module.exports;
}

// Returns a list of differences between the cohort and the official profile (empty when they match).
function differences(year, D, cohort) {
  const m = D.names.length, out = [];
  const rangeOf = [];
  D.bucket.forEach(function (size, b) { for (let k = 0; k < size; k++) rangeOf.push(b); });
  if (rangeOf.length !== m) out.push(year + ": סכום הטווחים " + rangeOf.length + " אינו מספר בתי החולים " + m);
  if (cohort.length !== D.n) out.push(year + ": " + cohort.length + " סטודנטים במקום " + D.n);
  const got = D.names.map(function () { return [0, 0, 0, 0, 0]; });
  cohort.forEach(function (list, s) {
    if (list.length !== m || new Set(list).size !== m) out.push(year + ": הרשימה של סטודנט " + s + " אינה כל בתי החולים פעם אחת");
    list.forEach(function (h, p) { if (got[h] && rangeOf[p] !== undefined) got[h][rangeOf[p]]++; });
  });
  for (let h = 0; h < m; h++) for (let b = 0; b < 5; b++)
    if (got[h][b] !== D.profile[h][b])
      out.push(year + " " + D.names[h] + " טווח " + (b + 1) + ": במחזור " + got[h][b] + ", בטבלה " + D.profile[h][b]);
  return out;
}

function check(sim, years) {
  const out = [];
  for (const year of years) {
    const D = sim.DATA[year];
    const rnd = sim.makeRng(SEED);
    out.push.apply(out, differences(year, D, sim.makeCohort(D, rnd)).map(function (x) { return "קריאה ראשונה, " + x; }));
    out.push.apply(out, differences(year, D, sim.makeCohort(D, rnd)).map(function (x) { return "קריאה שנייה, " + x; }));
  }
  return out;
}

function main(path) {
  const src = simulatorSource(fs.readFileSync(path || "index.html", "utf8"));
  const sim = load(src);
  const years = Object.keys(sim.DATA).sort();
  const problems = check(sim, years);
  if (problems.length) {
    problems.slice(0, 20).forEach(function (p) { console.log("נכשל: " + p); });
    console.log("נכשל: המחזור המדומה אינו משחזר את הטבלה הרשמית (" + problems.length + " הבדלים)");
    return 1;
  }
  // Self check: a mixTable that changes one student's range with no partner must be caught.
  if (src.split(SWAP).length !== 2) {
    console.log("נכשל: לא נמצאה שורת ההחלפה ב mixTable, אי אפשר לוודא שהבדיקה תופסת שבירה");
    return 1;
  }
  const broken = load(src.replace(SWAP, "B[s][h]=d;"));
  if (!check(broken, [years[years.length - 1]]).length) {
    console.log("נכשל: הבדיקה לא תופסת mixTable שמחליף טווח של סטודנט אחד בלי בן זוג");
    return 1;
  }
  console.log("עבר: המחזור המדומה משחזר את הטבלה הרשמית בכל " + years.length + " השנים, בשתי קריאות");
  return 0;
}

process.exitCode = main(process.argv[2]);
