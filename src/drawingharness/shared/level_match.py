"""Matching the same things drawn on two levels (a floor plan and its roof plan) to find how one is moved from the
other (CHG-055). Pure.

    marks(references, patterns)           -> [(id, (x, y), tag)]: the centres of the block references whose name matches
    match(lower, upper, nominal, reach)   -> Match: each lower mark paired with its upper one, its own shift, the median

A roof plan is rarely the floor plan moved by an exact offset: the same riser may stand some decimetres away from where
the nominal offset puts it. So each mark is paired with the nearest mark of the same tag within `reach` of where the
nominal offset puts it, and keeps its own shift; a mark with no partner takes the median shift of the others.
"""
import math
import re
import statistics
from dataclasses import dataclass


@dataclass(frozen=True)
class Match:
    pairs: tuple  # (lower id, upper id, (dx, dy) beyond the nominal offset)
    unmatched: tuple  # lower ids with no partner within reach
    median: tuple  # (dx, dy) beyond the nominal offset, of the pairs found; (0, 0) when none

    def shift(self, ident):
        """Where a lower mark stands on the upper level, beyond the nominal offset."""
        return next((s for a, _, s in self.pairs if a == ident), self.median)


def marks(references, patterns):
    """(id, centre, tag) of every reference whose name matches a pattern; the tag is the pattern's first group, or the
    name, so marks of different sizes never pair."""
    found = []
    for i, r in enumerate(references):
        for pattern in patterns:
            hit = re.search(pattern, r.name, re.IGNORECASE)
            if hit and r.outline:
                xs, ys = [p[0] for p in r.outline], [p[1] for p in r.outline]
                tag = hit.group(1) if hit.groups() else r.name
                found.append((f"{r.name}#{i + 1}", ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), tag))
                break
    return found


def match(lower, upper, nominal, reach):
    """Pair every lower mark with the nearest free upper mark of its tag within `reach` of lower + `nominal`."""
    pairs = []
    options = sorted(((math.dist((a[1][0] + nominal[0], a[1][1] + nominal[1]), b[1]), a, b)
                      for a in lower for b in upper if a[2] == b[2]), key=lambda t: t[0])
    used_a, used_b = set(), set()
    for d, a, b in options:
        if d > reach or a[0] in used_a or b[0] in used_b:
            continue
        used_a.add(a[0])
        used_b.add(b[0])
        pairs.append((a[0], b[0], (b[1][0] - a[1][0] - nominal[0], b[1][1] - a[1][1] - nominal[1])))
    unmatched = [a[0] for a in lower if a[0] not in used_a]
    median = (statistics.median(s[0] for _, _, s in pairs), statistics.median(s[1] for _, _, s in pairs)) if pairs else (0.0, 0.0)
    return Match(tuple(sorted(pairs)), tuple(unmatched), median)
