#!/usr/bin/env python3
"""Score the red marks from run.js: how many words got one, and how many of those were really off.

    python3 score.py RESULTS.json [--tol 0.3] [--list]

A word counts as "really off" when its auto-timed start is more than --tol seconds from the
truth, when it is not sung at all, or when it is the wrong word. --list prints every miss and
every needless mark.
"""
import argparse
import json

ap = argparse.ArgumentParser()
ap.add_argument("results")
ap.add_argument("--tol", type=float, default=0.3)
ap.add_argument("--list", action="store_true")
a = ap.parse_args()


def off(w):
    return w["t"] is None or w["tt"] is None or abs(w["t"] - w["tt"]) > a.tol or w["sub"]


tot = {}
for r in json.load(open(a.results)):
    d = tot.setdefault(r["kind"], dict(words=0, off=0, marked=0, right=0))
    for w in r["words"]:
        o, m = off(w), bool(w["mark"])
        d["words"] += 1; d["off"] += o; d["marked"] += m; d["right"] += o and m
        if a.list and o != m:
            print(f"{r['song']:16} {r['kind']:8} {'needless' if m else 'missed':8} {w['s']:14} at {w['t']} (truth {w['tt']})")

print(f"{'lyrics':8} {'words':>6} {'off':>5} {'marked':>7} {'marked and off':>15} {'off and marked':>15}")
for k, d in tot.items():
    prec = f"{d['right']}/{d['marked']}" if d["marked"] else "-"
    rec = f"{d['right']}/{d['off']}" if d["off"] else "-"
    print(f"{k:8} {d['words']:6} {d['off']:5} {d['marked']:7} {prec:>15} {rec:>15}")
