"""Extract wall geometry and annotations from the vector floor-plan PDF.

Usage:
    python extract_plan.py <floor_plan.pdf> [data/plan_extract.json]

The floor plan is a 1:100 vector drawing. This script reads its primitives
(not a raster), converts them to millimetres in the model's local coordinate
system and writes the subset the model builder needs:

* black filled polygons  -> brick wall leaves (gaps in them are openings)
* brick-coloured fills   -> face-brick piers
* "HxW" opening labels    -> window / door sizes (H in brick courses, W in mm)
* quarter-circle arcs     -> hinged door swings

Local coordinates: origin at the front-left outer corner of the building
(zero-lot garage wall / front face), +X across the lot, +Y from the street
towards the rear, millimetres.  No names, addresses or other identifiers from
the title block are exported.
"""
import json
import math
import re
import sys

import pymupdf
from shapely.geometry import Polygon

PT_TO_MM = 25.4 / 72 * 100  # 1 pt on a 1:100 sheet = 35.28 mm real
# Page position of the local origin (front-left outer corner), in real mm.
ORIGIN_X = 15244.4
ORIGIN_Y = 39995.2
# Only keep geometry within this local window (house + a margin).
WINDOW = (-1500, -1500, 11000, 30000)


def to_local(p):
    return (round(p.x * PT_TO_MM - ORIGIN_X, 1), round(ORIGIN_Y - p.y * PT_TO_MM, 1))


def inside(pt):
    return WINDOW[0] < pt[0] < WINDOW[2] and WINDOW[1] < pt[1] < WINDOW[3]


def path_points(items):
    pts = []
    for it in items:
        if it[0] == "l":
            a, b = to_local(it[1]), to_local(it[2])
            if not pts:
                pts.append(a)
            pts.append(b)
        elif it[0] == "re":
            r = it[1]
            pts = [to_local(pymupdf.Point(x, y)) for x, y in
                   ((r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1))]
    return pts


def main(pdf, out):
    page = pymupdf.open(pdf)[0]
    walls, piers = [], []
    arcs = []
    for d in page.get_drawings():
        # ---- filled polygons -------------------------------------------
        if d["type"] in ("f", "fs") and d["fill"] is not None:
            fill = tuple(round(c, 2) for c in d["fill"])
            pts = path_points(d["items"])
            if len(pts) >= 4 and all(inside(p) for p in pts):
                poly = Polygon(pts).buffer(0)
                if poly.is_empty or poly.geom_type != "Polygon":
                    continue
                coords = [list(c) for c in poly.exterior.coords[:-1]]
                if fill == (0.0, 0.0, 0.0):
                    # dimension dots / octagon markers are small and round
                    if poly.area < 40000 and len(coords) >= 7:
                        continue
                    # bulkhead / fan-coil hatching is drawn as large solid blocks
                    if poly.area > 1.0e6:
                        continue
                    walls.append(coords)
                elif fill == (0.64, 0.53, 0.45):
                    piers.append(coords)
        # ---- door swing arcs ------------------------------------------
        curves = [it for it in d["items"] if it[0] == "c"]
        if curves and d["type"] == "s":
            a = to_local(curves[0][1])
            b = to_local(curves[-1][4])
            chord = math.dist(a, b)
            if inside(a) and 900 < chord < 1600 and abs(abs(a[0] - b[0]) - abs(a[1] - b[1])) < 15:
                arcs.append({"a": list(a), "b": list(b), "radius": round(chord / math.sqrt(2))})

    words = [((w[0] + w[2]) / 2, (w[1] + w[3]) / 2, w[4]) for w in page.get_text("words")]
    labels = []
    for x, y, t in words:
        m = re.match(r"^(\d+)x(\d+)$", t)
        if not m:
            continue
        X, Y = to_local(pymupdf.Point(x, y))
        if not inside((X, Y)):
            continue
        # nearest type code (SD, F, A, AL...) within ~0.8 m
        code = ""
        best = 1e9
        for x2, y2, t2 in words:
            if re.match(r"^(SD|F|A|AL|CSD)$", t2):
                X2, Y2 = to_local(pymupdf.Point(x2, y2))
                dd = math.hypot(X2 - X, Y2 - Y)
                if dd < 800 and dd < best:
                    best, code = dd, t2
        labels.append({"text": t, "courses": int(m.group(1)), "width": int(m.group(2)),
                       "x": X, "y": Y, "type": code})

    json.dump({"units": "mm", "walls": walls, "piers": piers, "door_arcs": arcs,
               "opening_labels": labels}, open(out, "w"), indent=1)
    print(f"walls={len(walls)} piers={len(piers)} arcs={len(arcs)} labels={len(labels)} -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "data/plan_extract.json")
