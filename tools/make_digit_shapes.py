#!/usr/bin/env python3
"""Generate theme/mactahoe/components/DigitShapes.qml from tools/angka.svg.

angka.svg holds three rows of outlined digits 0-9 (traced from a variable-height
typeface). Only the tallest row is used. For each digit we find the vertical
bands whose outline is straight (hook tails, stems, diagonals); ShapedDigits.qml
stretches only those bands, so curves and stroke thickness never distort.

Usage: python3 tools/make_digit_shapes.py [angka.svg] [DigitShapes.qml]
Needs numpy. Run it again whenever angka.svg changes.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

PITCH = 23.0          # distance between digit cells in the SVG
CELL = 18.5           # width of one digit cell
BASE_STROKE = 4.5     # vertical stroke width of the design
MIN_ZONE_SCALE = 0.15  # zones never shrink below 15 % of their length
HERE = Path(__file__).resolve().parent


def parse(svg):
    text = Path(svg).read_text()
    d = re.search(r'\sd="([^"]+)"', text).group(1)
    tx, ty = map(float, re.search(r"translate\(([-\d.]+),([-\d.]+)\)", text).groups())
    toks = re.findall(r"[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?", d)
    i, cmd, cur, start, segs, out = 0, None, (0.0, 0.0), (0.0, 0.0), None, []

    def num():
        nonlocal i
        i += 1
        return float(toks[i - 1])

    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            if cmd in "zZ":
                if segs is not None:
                    if cur != start:
                        segs.append(("L", cur, start))
                    out.append(segs)
                    segs = None
                cur = start
                continue
        rel, c = cmd.islower(), cmd.lower()
        ox, oy = cur if rel else (0.0, 0.0)
        if c == "m":
            cur = start = (num() + ox, num() + oy)
            segs = []
            cmd = "l" if rel else "L"
        elif c == "l":
            e = (num() + ox, num() + oy)
            segs.append(("L", cur, e))
            cur = e
        elif c == "h":
            e = (num() + ox, cur[1])
            segs.append(("L", cur, e))
            cur = e
        elif c == "v":
            e = (cur[0], num() + oy)
            segs.append(("L", cur, e))
            cur = e
        elif c == "c":
            p = [num() for _ in range(6)]
            c1, c2, e = (p[0] + ox, p[1] + oy), (p[2] + ox, p[3] + oy), (p[4] + ox, p[5] + oy)
            segs.append(("C", cur, c1, c2, e))
            cur = e
        else:
            raise SystemExit("unsupported path command " + cmd)
    shift = lambda p: (p[0] + tx, p[1] + ty)
    return [[tuple(shift(p) if isinstance(p, tuple) else p for p in sg) for sg in c] for c in out]


def flatten(contour, n=24):
    pts = []
    for sg in contour:
        if sg[0] == "L":
            pts.append(sg[1])
        else:
            _, p0, p1, p2, p3 = sg
            for k in range(n):
                t = k / n
                u = 1 - t
                pts.append(tuple(u**3 * p0[j] + 3 * u * u * t * p1[j] + 3 * u * t * t * p2[j] + t**3 * p3[j]
                                 for j in (0, 1)))
    return pts


def tallest_row(contours):
    """Return ({digit: [contours]}, height) for the tallest row, digit tops at y = 0."""
    row = [c for c in contours if min(p[1] for p in flatten(c, 4)) > 70]
    y0 = min(p[1] for c in row for p in flatten(c, 4))
    y1 = max(p[1] for c in row for p in flatten(c, 4))
    glyphs = {}
    for c in row:
        xs = [p[0] for p in flatten(c, 4)]
        digit = int(((min(xs) + max(xs)) / 2) // PITCH)
        sh = lambda p, d=digit: (p[0] - d * PITCH, p[1] - y0)
        glyphs.setdefault(digit, []).append([tuple(sh(p) if isinstance(p, tuple) else p for p in sg) for sg in c])
    return glyphs, y1 - y0


def scan(polys, y):
    xs = []
    for pts in polys:
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return sorted(xs)


def straight_zones(contours, height, step=0.1, tol=2.5e-4, merge=0.45, margin=0.25):
    """Vertical bands in which every outline edge is a straight line."""
    polys = [flatten(c, 40) for c in contours]
    ys = np.arange(0.05, height, step)
    rows = [np.array(scan(polys, y)) for y in ys]
    ok = [False] * len(ys)
    for i in range(1, len(ys) - 1):
        if len(rows[i - 1]) == len(rows[i]) == len(rows[i + 1]) > 0:
            ok[i] = np.abs(rows[i - 1] - 2 * rows[i] + rows[i + 1]).max() < tol
    zones, i = [], 0
    while i < len(ys):
        if ok[i]:
            j = i
            while j + 1 < len(ys) and ok[j + 1]:
                j += 1
            zones.append([ys[i], ys[j]])
            i = j + 1
        else:
            i += 1
    merged = []
    for z in zones:
        if merged and z[0] - merged[-1][1] <= merge:
            merged[-1][1] = z[1]
        else:
            merged.append(z)
    return [(round(float(a + margin), 2), round(float(b - margin), 2)) for a, b in merged if b - a > 1.0]


def encode(contour):
    ops, pts = "", [round(contour[0][1][0], 3), round(contour[0][1][1], 3)]
    for sg in contour:
        if sg[0] == "L":
            ops += "L"
            pts += [round(sg[2][0], 3), round(sg[2][1], 3)]
        else:
            ops += "C"
            pts += [round(v, 3) for q in sg[2:] for v in q]
    return {"ops": ops, "pts": pts}


def main():
    svg = sys.argv[1] if len(sys.argv) > 1 else HERE / "angka.svg"
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "theme/mactahoe/components/DigitShapes.qml"
    glyphs, height = tallest_row(parse(svg))
    out, min_height = {}, 0.0
    for d in range(10):
        zones = straight_zones(glyphs[d], height)
        if d == 1:                       # keep the flag of the 1 as drawn; only its stem stretches
            zones = zones[-1:]
        length = sum(b - a for a, b in zones)
        min_height = max(min_height, height - (1 - MIN_ZONE_SCALE) * length)
        out[str(d)] = {"zones": zones, "contours": [encode(c) for c in glyphs[d]]}
    body = ",\n".join(
        f'        "{d}": {{"zones": {json.dumps(g["zones"])},\n            "contours": [\n'
        + ",\n".join("                " + json.dumps(c, separators=(",", ":")) for c in g["contours"])
        + "\n            ]}"
        for d, g in out.items())
    dest.write_text(f'''import QtQuick

// GENERATED by tools/make_digit_shapes.py from tools/angka.svg. Do not edit by hand.
// Digit outlines in design units (cell width {CELL}, tallest design {height:.2f} high).
// Each contour is a start point followed by line (L, 2 numbers) and cubic (C, 6 numbers)
// segments. "zones" are the straight vertical bands that may be stretched.
QtObject {{
    readonly property real cell: {CELL}
    readonly property real pitch: {PITCH}
    readonly property real baseStroke: {BASE_STROKE}
    readonly property real designHeight: {height:.3f}
    readonly property real minHeight: {np.ceil(min_height):.0f}
    readonly property real minZoneScale: {MIN_ZONE_SCALE}
    readonly property var glyphs: ({{
{body}
    }})
}}
''')
    print("wrote", dest, "min height", np.ceil(min_height))


if __name__ == "__main__":
    main()
