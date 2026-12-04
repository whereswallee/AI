"""Build the 3D house model from data/plan_extract.json + spec.py.

Usage:
    python build_model.py            # writes out/house.dae, out/house.obj, out/house.mtl

* house.dae  - COLLADA, imports into SketchUp (including the free web
               version: Import > house.dae).  Units are millimetres, Z up.
* house.obj  - Wavefront OBJ + MTL in metres, for Twinmotion / Blender if you
               want to skip SketchUp.

Each top-level group (Walls, Floors, Roof, Windows, ...) becomes its own
group in SketchUp, and each surface type has its own material so it can be
swapped for a realistic one in Twinmotion.
"""
import json
import math
import os
from collections import defaultdict

import shapely
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

import spec as S

HERE = os.path.dirname(os.path.abspath(__file__))
MITRE = 2  # shapely join_style

# ---------------------------------------------------------------------------
# Materials (diffuse RGB 0-1).  Names are what you will see in SketchUp /
# Twinmotion; replace them there with realistic materials.
MATERIALS = {
    "Brick": (0.80, 0.78, 0.74),
    "Plaster": (0.95, 0.95, 0.93),
    "Ceiling": (0.98, 0.98, 0.98),
    "Cladding": (0.90, 0.90, 0.88),
    "Roof": (0.62, 0.64, 0.64),
    "Fascia": (0.55, 0.57, 0.57),
    "Soffit": (0.95, 0.95, 0.95),
    "Concrete": (0.70, 0.70, 0.68),
    "Floor_Timber": (0.66, 0.55, 0.42),
    "Carpet": (0.62, 0.60, 0.57),
    "Tile": (0.86, 0.86, 0.84),
    "Pavers": (0.72, 0.68, 0.62),
    "Frame": (0.15, 0.15, 0.15),
    "Glass": (0.60, 0.75, 0.85),
    "Door": (0.93, 0.93, 0.92),
    "Front_Door": (0.35, 0.25, 0.18),
    "Garage_Door": (0.35, 0.36, 0.37),
    "Cabinet": (0.92, 0.92, 0.90),
    "Benchtop": (0.30, 0.30, 0.30),
    "Appliance": (0.75, 0.76, 0.78),
    "Sanitary": (0.97, 0.97, 0.97),
    "Robe": (0.85, 0.84, 0.80),
    "Shelving": (0.80, 0.70, 0.55),
    "Steel": (0.65, 0.66, 0.68),
    "Tank": (0.55, 0.60, 0.58),
    "Grass": (0.42, 0.55, 0.30),
    "Soil": (0.62, 0.55, 0.45),
    "Bitumen": (0.25, 0.25, 0.26),
    "Fence": (0.30, 0.32, 0.32),
    "Limestone": (0.85, 0.80, 0.66),
    "Marker": (1.00, 0.45, 0.05),
}
TRANSPARENT = {"Glass": 0.35}


# ---------------------------------------------------------------------------
# Mesh container
class Mesh:
    def __init__(self):
        self.faces = defaultdict(list)  # material -> list of [(x,y,z), ...]

    def face(self, pts, mat):
        pts = [tuple(float(v) for v in p) for p in pts]
        # drop consecutive duplicates
        clean = [p for i, p in enumerate(pts) if p != pts[i - 1]]
        if len(clean) >= 3 and area3(clean) > 1.0:
            self.faces[mat].append(clean)

    def prism(self, poly, z0, z1, mat, side_mat=None):
        """Extrude a shapely (Multi)Polygon from z0 to z1. side_mat may be a callable
        (midpoint, outward normal) -> material."""
        if z1 - z0 < 0.5:
            return
        for p in polys_of(poly):
            p = orient(p, 1.0)
            for tri in cap_polys(p):
                self.face([(x, y, z1) for x, y in tri], mat)
                self.face([(x, y, z0) for x, y in reversed(tri)], mat)
            for ring in [p.exterior] + list(p.interiors):
                cs = list(ring.coords)
                for (x0, y0), (x1, y1) in zip(cs[:-1], cs[1:]):
                    sm = side_mat
                    if callable(side_mat):
                        n = norm2(y1 - y0, -(x1 - x0))
                        sm = side_mat(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), n)
                    self.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], sm or mat)

    def box(self, x0, y0, x1, y1, z0, z1, mat):
        self.prism(box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), min(z0, z1), max(z0, z1), mat)


def norm2(x, y):
    l = math.hypot(x, y) or 1
    return (x / l, y / l)


def area3(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % len(pts)]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    return 0.5 * math.sqrt(nx * nx + ny * ny + nz * nz)


def polys_of(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    out = []
    for gg in getattr(g, "geoms", []):
        out += polys_of(gg)
    return out


def cap_polys(p):
    """Polygons for a horizontal cap: the polygon itself if it has no holes,
    otherwise a constrained triangulation."""
    p = p.simplify(0.5)
    if p.is_empty:
        return []
    if not p.interiors:
        return [list(p.exterior.coords)[:-1]]
    tris = shapely.constrained_delaunay_triangles(p)
    out = []
    for t in tris.geoms:
        t = orient(t, 1.0)
        out.append(list(t.exterior.coords)[:-1])
    return out


def rect(r):
    return box(*r)


# ---------------------------------------------------------------------------
# Plan data
DATA = json.load(open(os.path.join(HERE, "data", "plan_extract.json")))
FOOT = Polygon(S.FOOTPRINT)
INNER = FOOT.buffer(-S.EXT_WALL, join_style=MITRE)
_zl = S.ZERO_LOT_GARAGE
RING = FOOT.difference(INNER).difference(box(_zl["x0"], _zl["y0"], _zl["x1"], _zl["y1"]))

FILL_POLYS = [Polygon(w).buffer(0) for w in DATA["walls"]]
# keep wall-like shapes only (drops annotation arrow heads etc.)
FILL_POLYS = [p for p in FILL_POLYS
              if p.area > 2000 and p.area / max(p.minimum_rotated_rectangle.area, 1) > 0.85]
# Internal walls = brick fills that are not part of the external ring.
ring_zone = RING.buffer(15, join_style=MITRE)
internal_raw = [p.difference(ring_zone) for p in FILL_POLYS]
internal_raw = [p for p in internal_raw if p.area > 3000 and FOOT.buffer(-50).contains(p.centroid)]
INTERNAL = unary_union(internal_raw)
# close the 50 mm cavities between double leaves
INTERNAL = INTERNAL.buffer(30, join_style=MITRE).buffer(-30, join_style=MITRE)
for x0, y0, x1, y1, z0, z1 in S.STUD_WALLS:
    INTERNAL = INTERNAL.union(box(x0, y0, x1, y1))
ALL_WALLS = unary_union([INTERNAL, RING])


def zone_at(x, y):
    p = Point(x, y)
    for name, r, fl, cl in S.FLOOR_ZONES:
        if rect(r).buffer(1).contains(p):
            return name, fl, cl
    return "bed_wing", S.BED_FL, S.BED_CL


LIVING_CEIL = unary_union([rect(r) for n, r, fl, cl in S.FLOOR_ZONES if cl == S.LIVING_CL])


# ---------------------------------------------------------------------------
# External openings: gaps in the brick outer leaf along each footprint edge
def edge_list():
    cs = list(FOOT.exterior.coords)
    return list(zip(cs[:-1], cs[1:]))


def find_gaps():
    gaps = []
    fills = unary_union(FILL_POLYS)
    for (x0, y0), (x1, y1) in edge_list():
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -uy, ux  # inward normal for a CCW polygon
        band = Polygon([(x0, y0), (x1, y1), (x1 + nx * S.EXT_WALL, y1 + ny * S.EXT_WALL),
                        (x0 + nx * S.EXT_WALL, y0 + ny * S.EXT_WALL)])
        cover = band.intersection(fills)
        ivs = []
        for p in polys_of(cover):
            ts = [(px - x0) * ux + (py - y0) * uy for px, py in p.exterior.coords]
            ivs.append((max(0, min(ts)), min(L, max(ts))))
        ivs.sort()
        merged = []
        for a, b in ivs:
            if merged and a <= merged[-1][1] + 20:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        cur = 0.0
        for a, b in merged + [[L, L]]:
            if a - cur > 300:
                gaps.append(dict(p0=(x0, y0), u=(ux, uy), n=(nx, ny), t0=cur, t1=a))
            cur = max(cur, b)
    return gaps


def classify_openings():
    gaps = find_gaps()
    labels = DATA["opening_labels"]
    ops = []
    for g in gaps:
        (x0, y0), (ux, uy), (nx, ny) = g["p0"], g["u"], g["n"]
        mid_t = (g["t0"] + g["t1"]) / 2
        mx, my = x0 + ux * mid_t + nx * 115, y0 + uy * mid_t + ny * 115
        best = None
        for lb in labels:
            t = (lb["x"] - x0) * ux + (lb["y"] - y0) * uy
            d = abs((lb["x"] - x0) * nx + (lb["y"] - y0) * ny)
            if g["t0"] - 400 < t < g["t1"] + 400 and d < 1100:
                score = abs((g["t1"] - g["t0"]) - lb["width"])
                if best is None or score < best[0]:
                    best = (score, lb)
        _, fl, cl = zone_at(mx, my)
        op = dict(g, fl=fl)
        if best:
            lb = best[1]
            if lb["courses"] >= 25:
                sill, head = fl, fl + S.c(lb["courses"])
            else:
                head = S.HEAD_OVERRIDES.get(lb["text"], S.DEFAULT_HEAD)
                sill = head - S.c(lb["courses"])
            kind = "sliding" if (lb["type"] == "SD" or lb["courses"] >= 25) else "window"
            op.update(sill=sill, head=head, kind=kind, label=lb["text"] + (" " + lb["type"] if lb["type"] else ""))
        else:
            op.update(kind=None)
        ops.append(op)
    # manual openings override any gap on the same edge segment
    out = []
    gd, ed = S.MANUAL_OPENINGS["garage_door"], S.MANUAL_OPENINGS["entry_door"]
    for op in ops:
        (x0, y0), (ux, uy) = op["p0"], op["u"]
        a = (x0 + ux * op["t0"], y0 + uy * op["t0"])
        b = (x0 + ux * op["t1"], y0 + uy * op["t1"])
        if abs(a[1] - gd["edge_y"]) < 1 and abs(b[1] - gd["edge_y"]) < 1 and min(a[0], b[0]) < gd["x1"]:
            t0 = (gd["x0"] - x0) * ux
            t1 = (gd["x1"] - x0) * ux
            op.update(t0=min(t0, t1), t1=max(t0, t1), sill=gd["sill"], head=gd["head"], kind="garage", label="garage door")
        elif abs(a[0] - ed["edge_x"]) < 1 and abs(b[0] - ed["edge_x"]) < 1:
            op.update(sill=ed["sill"], head=ed["head"], kind="entry", label="entry door + sidelight", door=ed)
        if op["kind"] is None:
            print("WARNING: unlabelled gap left open:", op)
            continue
        key = (op["label"], round(op["t0"]), round(op["t1"]), op["p0"])
        if any(key == (o["label"], round(o["t0"]), round(o["t1"]), o["p0"]) for o in out):
            continue
        out.append(op)
    return out


def opening_poly(op, extra=20):
    (x0, y0), (ux, uy), (nx, ny) = op["p0"], op["u"], op["n"]
    a = (x0 + ux * op["t0"], y0 + uy * op["t0"])
    b = (x0 + ux * op["t1"], y0 + uy * op["t1"])
    d0, d1 = -extra, S.EXT_WALL + extra
    return Polygon([(a[0] + nx * d0, a[1] + ny * d0), (b[0] + nx * d0, b[1] + ny * d0),
                    (b[0] + nx * d1, b[1] + ny * d1), (a[0] + nx * d1, a[1] + ny * d1)])


# ---------------------------------------------------------------------------
# Internal door openings: headers over gaps between wall leaves
def leaf_rects():
    out = []
    for p in FILL_POLYS:
        if len(p.exterior.coords) == 5 and abs(p.area - p.envelope.area) < 50:
            x0, y0, x1, y1 = p.bounds
            if min(x1 - x0, y1 - y0) < 130:
                out.append((x0, y0, x1, y1))
    return out


def find_headers():
    rects = leaf_rects()
    obstacles = ALL_WALLS.buffer(-5, join_style=MITRE)
    headers = []
    for x0, y0, x1, y1 in rects:
        horiz = (x1 - x0) > (y1 - y0)
        ends = []
        if horiz:
            ends = [(x1, +1), (x0, -1)]
        else:
            ends = [(y1, +1), (y0, -1)]
        for e, sgn in ends:
            for reach in (1300,):
                lo, hi = sorted([e + sgn * 5, e + sgn * reach])
                if horiz:
                    probe = box(lo, y0 + 10, hi, y1 - 10)
                else:
                    probe = box(x0 + 10, lo, x1 - 10, hi)
                hit = probe.intersection(obstacles)
                if hit.is_empty:
                    continue
                hb = hit.bounds
                if horiz:
                    d = (hb[0] - e) if sgn > 0 else (e - hb[2])
                else:
                    d = (hb[1] - e) if sgn > 0 else (e - hb[3])
                if 450 <= d <= 1300:
                    if horiz:
                        g = box(min(e, e + sgn * d), y0, max(e, e + sgn * d), y1)
                    else:
                        g = box(x0, min(e, e + sgn * d), x1, max(e, e + sgn * d))
                    headers.append(g)
    hdr = unary_union(headers).buffer(30, join_style=MITRE).buffer(-30, join_style=MITRE) if headers else Polygon()
    hdr = hdr.difference(ALL_WALLS)
    out = [p for p in polys_of(hdr) if p.area > 20000]
    # The probe also bridges open passages that happen to be door-width; the
    # plan shows no wall over these, so they are excluded explicitly.
    excl = [box(*r) for r in S.HEADER_EXCLUDE]
    out = [p for p in out if not any(e.contains(p) for e in excl)]
    # Doors whose wall has no brick leaf to probe from (e.g. between a hall wall
    # and a robe end) get a header from the door swing itself.
    for sw in door_swings():
        (hx, hy), (cx, cy), (ox, oy) = sw["hinge"], sw["closed"], sw["open"]
        seg = LineString([(hx, hy), (cx, cy)])
        if any(p.distance(seg.centroid) < 150 for p in out) or not FOOT.buffer(-300).contains(seg):
            continue
        horiz = abs(cy - hy) < 1
        if horiz:
            side = 1 if oy > hy else -1
            x0, x1 = sorted([hx, cx])
            y0, y1 = sorted([hy, hy - side * 90])
            g = box(x0 - 100, y0, x1 + 100, y1)
        else:
            side = 1 if ox > hx else -1
            y0, y1 = sorted([hy, cy])
            x0, x1 = sorted([hx, hx - side * 90])
            g = box(x0, y0 - 100, x1, y1 + 100)
        g = g.difference(ALL_WALLS)
        out += [p for p in polys_of(g) if p.area > 20000]
    return out


def door_swings():
    walls = ALL_WALLS.buffer(10)
    out = []
    for arc in DATA["door_arcs"]:
        a, b, r = arc["a"], arc["b"], arc["radius"]
        best = None
        for closed, opn in ((a, b), (b, a)):
            # hinge shares the wall line with the closed end and the leaf points at opn
            for hinge in ((opn[0], closed[1]), (closed[0], opn[1])):
                if abs(math.dist(hinge, closed) - r) > 30 or abs(math.dist(hinge, opn) - r) > 30:
                    continue
                d = norm2(closed[0] - hinge[0], closed[1] - hinge[1])
                p1 = Point(hinge[0] - d[0] * 80, hinge[1] - d[1] * 80)
                p2 = Point(closed[0] + d[0] * 80, closed[1] + d[1] * 80)
                score = walls.contains(p1) + walls.contains(p2)
                if best is None or score > best[0]:
                    best = (score, hinge, closed, opn)
        if best:
            out.append(dict(hinge=best[1], closed=best[2], open=best[3], r=r))
    return out


# ---------------------------------------------------------------------------
def wall_side_material(mid, n):
    x, y, z = mid
    probe = Point(x + n[0] * 60, y + n[1] * 60)
    if not FOOT.contains(probe):
        return "Brick"
    name, _, _ = zone_at(probe.x, probe.y)
    if name.startswith("garage") or name == "landing":
        return "Brick"
    return "Plaster"


def build_walls(groups, openings, headers):
    m = groups["Walls"]
    # split walls by the ceiling zone they serve: 39c in the living wing, 28c elsewhere
    living_area = LIVING_CEIL.buffer(1, join_style=MITRE)
    pieces = []  # (polygon, top)
    for poly, tag in ((RING, "ext"), (INTERNAL, "int")):
        hi = poly.intersection(living_area)
        lo = poly.difference(living_area)
        pieces.append((hi, S.LIVING_CL))
        pieces.append((lo, S.BED_CL))
    op_polys = [(opening_poly(o), o["sill"], o["head"]) for o in openings]
    hdr_polys = []
    for h in headers:
        c = h.centroid
        _, fl, _ = zone_at(c.x, c.y)
        hdr_polys.append((h, fl + S.INTERNAL_DOOR_HEAD))
    bottom = S.SLAB_BOTTOM
    for poly, top in pieces:
        if poly.is_empty:
            continue
        zs = {bottom, top}
        for op, s, hd in op_polys:
            if op.intersects(poly):
                zs.update(z for z in (s, hd) if bottom < z < top)
        zs = sorted(zs)
        for za, zb in zip(zs[:-1], zs[1:]):
            cut = [op for op, s, hd in op_polys if s <= za + 0.1 and hd >= zb - 0.1]
            shape = poly.difference(unary_union(cut)) if cut else poly
            m.prism(shape, za, zb, "Plaster", side_mat=wall_side_material)
    # headers over internal doorways
    for h, z0 in hdr_polys:
        top = S.LIVING_CL if LIVING_CEIL.contains(h.centroid) else S.BED_CL
        m.prism(h, z0, top, "Plaster")
    # front piers, headers and gable
    rr = roof_rects()
    for p in DATA["piers"]:
        pp = Polygon(p)
        if pp.area > 100000:
            zs = [roof_z(rr, x, y) for x, y in pp.exterior.coords]
            top = min([S.FRONT_PIERS_TOP] + [z - S.ROOF_THICK - 5 for z in zs if z is not None])
            m.prism(pp, bottom, top, "Brick")
    for x0, y0, x1, y1 in S.FRONT_HEADERS:
        m.box(x0, y0, x1, y1, S.DEFAULT_HEAD, S.FRONT_PIERS_TOP, "Brick")
    for x0, y0, x1, y1, z0, z1 in S.BULKHEADS:
        groups["Ceilings"].box(x0, y0, x1, y1, z0, z1, "Ceiling")


# ---------------------------------------------------------------------------
def build_floors_ceilings(groups):
    f, cg = groups["Floors"], groups["Ceilings"]
    remaining = FOOT
    for name, r, fl, cl in S.FLOOR_ZONES:
        z = remaining.intersection(rect(r))
        remaining = remaining.difference(rect(r))
        if z.is_empty:
            continue
        f.prism(z, S.SLAB_BOTTOM, fl, "Floor_Timber" if fl >= 0 else "Concrete",
                side_mat="Concrete")
        cg.prism(z, cl, cl + 10, "Ceiling")
    for spec_, mat in ((S.PORCH, "Pavers"), (S.ALFRESCO, "Pavers")):
        r = rect(spec_["rect"])
        f.prism(r, S.SLAB_BOTTOM, spec_["fl"], mat, side_mat="Concrete")
        cg.prism(r, spec_["cl"], spec_["cl"] + 10, "Soffit")
    for x0, y0, x1, y1, mat in S.FINISHES:
        fz = box(x0, y0, x1, y1).intersection(INNER).difference(ALL_WALLS)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        _, fl, _ = zone_at(cx, cy)
        f.prism(fz, fl, fl + 4, mat)
    # alfresco posts
    for x, y in S.ALFRESCO_POSTS:
        groups["Walls"].box(x, y, x + 90, y + 90, S.ALFRESCO["fl"], S.ALFRESCO["cl"], "Steel")


# ---------------------------------------------------------------------------
def build_openings(groups, openings, swings):
    w = groups["Windows"]
    d = groups["Doors"]
    FR, FD = 50, 60  # frame face width, frame depth
    for op in openings:
        (x0, y0), (ux, uy), (nx, ny) = op["p0"], op["u"], op["n"]
        depth = 115  # centre of the cavity wall

        def P(t, dd):
            return (x0 + ux * t + nx * dd, y0 + uy * t + ny * dd)

        def slab(t0, t1, z0, z1, dd0, dd1, mat, mesh):
            poly = Polygon([P(t0, dd0), P(t1, dd0), P(t1, dd1), P(t0, dd1)])
            mesh.prism(poly, z0, z1, mat)

        t0, t1, s, h = op["t0"], op["t1"], op["sill"], op["head"]
        if op["kind"] == "garage":
            slab(t0, t1, s, h, 10, 50, "Garage_Door", d)
            for k in range(1, 5):  # panel grooves
                z = s + (h - s) * k / 5
                slab(t0, t1, z - 8, z + 8, 0, 12, "Garage_Door", d)
            continue
        if op["kind"] == "entry":
            ed = op["door"]
            # sidelight between gap start and door
            ty = lambda yy: (yy - y0) * uy  # edge is vertical
            tsd0, tsd1 = sorted([ty(ed["door_y0"]), ty(ed["door_y1"])])
            frame_box(slab, t0, tsd0, s, h, depth, FR, FD, w, panes=1)
            slab(tsd0, tsd1, s, h, depth - FD / 2, depth - FD / 2 + 10, "Frame", w)
            slab(tsd0 + 20, tsd1 - 20, s, h - 20, depth - 20, depth + 20, "Front_Door", d)
            continue
        width = t1 - t0
        panes = max(1, math.ceil(width / (1250 if op["kind"] == "window" else 1300)))
        frame_box(slab, t0, t1, s, h, depth, FR, FD, w, panes)
        # brick sill under windows
        if op["kind"] == "window":
            slab(t0, t1, s - 60, s, -40, depth - FD / 2, "Brick", w)

    # internal hinged doors, drawn open as on the plan
    for sw in swings:
        hx, hy = sw["hinge"]
        ox, oy = sw["open"]
        _, fl, _ = zone_at(*sw["closed"])
        ln = LineString([(hx, hy), (ox, oy)])
        leaf = ln.buffer(19, cap_style=2)
        # pull back slightly from the hinge so the leaf clears the jamb
        d.prism(leaf, fl, fl + S.INTERNAL_DOOR_LEAF, "Front_Door" if sw["r"] > 950 else "Door")


def frame_box(slab, t0, t1, s, h, depth, FR, FD, mesh, panes):
    dd0, dd1 = depth - FD / 2, depth + FD / 2
    slab(t0, t1, h - FR, h, dd0, dd1, "Frame", mesh)
    slab(t0, t1, s, s + FR, dd0, dd1, "Frame", mesh)
    slab(t0, t0 + FR, s, h, dd0, dd1, "Frame", mesh)
    slab(t1 - FR, t1, s, h, dd0, dd1, "Frame", mesh)
    pw = (t1 - t0) / panes
    for k in range(1, panes):
        tm = t0 + pw * k
        slab(tm - FR / 2, tm + FR / 2, s, h, dd0, dd1, "Frame", mesh)
    slab(t0 + FR, t1 - FR, s + FR, h - FR, depth - 3, depth + 3, "Glass", mesh)


# ---------------------------------------------------------------------------
# Roof: upper envelope of hipped rectangles
def rect_planes(r, e, gables):
    x0, y0, x1, y1 = r
    t = S.SLOPE
    planes = {  # z = a*x + b*y + c
        "W": (t, 0, e - t * x0), "E": (-t, 0, e + t * x1),
        "S": (0, t, e - t * y0), "N": (0, -t, e + t * y1),
    }
    return {k: v for k, v in planes.items() if k not in gables}


BIG = box(-50000, -50000, 50000, 50000)


def halfplane_le(p1, p2):
    """Region where plane p1 <= plane p2 (both z = a x + b y + c), as a polygon."""
    a, b, c = p1[0] - p2[0], p1[1] - p2[1], p1[2] - p2[2]  # want a x + b y + c <= 0
    if abs(a) < 1e-12 and abs(b) < 1e-12:
        return BIG if c <= 0 else Polygon()
    # clip BIG by the line
    pts = list(BIG.exterior.coords)[:-1]
    out = []
    for i in range(len(pts)):
        P, Q = pts[i], pts[(i + 1) % len(pts)]
        fp, fq = a * P[0] + b * P[1] + c, a * Q[0] + b * Q[1] + c
        if fp <= 0:
            out.append(P)
        if (fp < 0 < fq) or (fq < 0 < fp):
            tt = fp / (fp - fq)
            out.append((P[0] + (Q[0] - P[0]) * tt, P[1] + (Q[1] - P[1]) * tt))
    return Polygon(out) if len(out) >= 3 else Polygon()


def build_roof(groups):
    rf = groups["Roof"]
    rects = []
    for name, r, e, gables in S.ROOF_RECTS:
        planes = rect_planes(r, e, gables)
        rp = rect(r)
        facets = []
        for k, pl in planes.items():
            reg = rp
            for k2, pl2 in planes.items():
                if k2 != k:
                    reg = reg.intersection(halfplane_le(pl, pl2))
            if not reg.is_empty:
                facets.append((pl, reg))
        rects.append(dict(name=name, rect=rp, planes=list(planes.values()), facets=facets, e=e))
    clip = box(S.ROOF_CLIP_X0, -50000, 50000, 50000)
    union_all = unary_union([r["rect"] for r in rects]).intersection(clip)
    for i, ri in enumerate(rects):
        for pl, reg in ri["facets"]:
            vis = reg.intersection(clip)
            for j, rj in enumerate(rects):
                if j == i:
                    continue
                # Region of rj where this facet lies under rj's surface.  Ties
                # (coplanar facets) go to the lower-index rectangle so shared
                # planes are drawn exactly once.
                eps = -1.0 if j < i else 1.0
                pl_t = (pl[0], pl[1], pl[2] + eps)
                below = rj["rect"]
                for pj in rj["planes"]:
                    below = below.intersection(halfplane_le(pl_t, pj))
                vis = vis.difference(below)
            for p in polys_of(vis):
                if p.area < 5000:
                    continue
                p = orient(p.simplify(0.5), 1.0)
                for cap in cap_polys(p):
                    top = [(x, y, pl[0] * x + pl[1] * y + pl[2]) for x, y in cap]
                    rf.face(top, "Roof")
                    rf.face([(x, y, z - S.ROOF_THICK) for x, y, z in reversed(top)], "Roof")

    # soffits and fascias
    L = unary_union([r["rect"] for r in rects if r["e"] != S.E_MAIN]).intersection(clip)
    M = unary_union([r["rect"] for r in rects if r["e"] == S.E_MAIN]).intersection(clip)
    covered = unary_union([FOOT, rect(S.ALFRESCO["rect"]), rect(S.PORCH["rect"])])
    sof_L = L.difference(covered)
    sof_M = M.difference(L).difference(covered)
    # soffit lining sits just under the roof sheet at the eave line
    groups["Roof"].prism(sof_L, S.E_LIVING - S.ROOF_THICK - 10, S.E_LIVING - S.ROOF_THICK, "Soffit")
    groups["Roof"].prism(sof_M, S.E_MAIN - S.ROOF_THICK - 10, S.E_MAIN - S.ROOF_THICK, "Soffit")
    # closer between the two soffit levels
    shared = sof_M.boundary.intersection(L.buffer(1).boundary.buffer(2))
    for seg in getattr(shared, "geoms", [shared]):
        if seg.is_empty or seg.length < 50 or seg.geom_type != "LineString":
            continue
        groups["Roof"].prism(seg.buffer(10, cap_style=2).intersection(L), S.E_MAIN, S.E_LIVING, "Fascia")
    for poly, e in ((L, None), (M.difference(L), S.E_MAIN)):
        for p in polys_of(poly):
            cs = list(p.exterior.coords)
            for a, b in zip(cs[:-1], cs[1:]):
                seg = LineString([a, b])
                if union_all.boundary.buffer(1).contains(seg) and not (abs(a[1] - b[1]) < 1 and abs(a[1] + 150) < 1):
                    band = seg.buffer(12, cap_style=2).intersection(union_all)
                    ee = e if e is not None else roof_z(rects, *seg.interpolate(0.5, normalized=True).coords[0])
                    zs = [roof_z(rects, *pt) for pt in seg.coords]
                    if ee is None or None in zs or max(zs) - min(zs) > 5:
                        continue  # sloping (gable) edge
                    groups["Roof"].prism(band, ee - S.FASCIA_H, ee, "Fascia")
    # front gable infill, following the roof profile at y0
    g = S.GABLE_FRONT
    xs = sorted({g["x0"], g["x1"], *[x for x in range(int(g["x0"]), int(g["x1"]) + 1, 50)]})
    prof = [(x, roof_z(rects, x, g["y0"] + 1)) for x in xs]
    prof = [(x, z) for x, z in prof if z is not None]
    pts = [(g["x0"], g["z0"])] + prof + [(g["x1"], g["z0"])]
    poly2d = Polygon(pts).simplify(2)
    # extrude the XZ profile along Y
    cs = list(orient(poly2d, 1.0).exterior.coords)[:-1]
    m = groups["Walls"]
    m.face([(x, g["y0"], z) for x, z in cs], "Cladding")
    m.face([(x, g["y1"], z) for x, z in reversed(cs)], "Cladding")
    for (xa, za), (xb, zb) in zip(cs, cs[1:] + cs[:1]):
        m.face([(xa, g["y0"], za), (xa, g["y1"], za), (xb, g["y1"], zb), (xb, g["y0"], zb)], "Cladding")


def roof_rects():
    return [dict(rect=rect(r), planes=list(rect_planes(r, e, g).values()), e=e)
            for name, r, e, g in S.ROOF_RECTS]


def roof_z(rects, x, y):
    best = None
    for r in rects:
        if r["rect"].contains(Point(x, y)) or r["rect"].boundary.distance(Point(x, y)) < 2:
            z = min(a * x + b * y + c for a, b, c in r["planes"])
            best = z if best is None else max(best, z)
    return best


# ---------------------------------------------------------------------------
def ground_z(y):
    G = S.GROUND
    if y <= G[0][0]:
        return G[0][1]
    for (ya, za), (yb, zb) in zip(G[:-1], G[1:]):
        if ya <= y <= yb:
            return za + (zb - za) * (y - ya) / (yb - ya)
    return G[-1][1]


def draped(mesh, poly, offset, mat, thickness=0):
    """Lay a polygon on the ground profile (planar within each profile strip)."""
    G = S.GROUND
    for (ya, za), (yb, zb) in zip(G[:-1], G[1:]):
        strip = poly.intersection(box(-60000, ya, 60000, yb))
        for p in polys_of(strip):
            p = orient(p.simplify(0.5), 1.0)
            for cap in cap_polys(p):
                top = [(x, y, ground_z(y) + offset) for x, y in cap]
                mesh.face(top, mat)
                if thickness:
                    mesh.face([(x, y, z - thickness) for x, y, z in reversed(top)], mat)


def build_site(groups):
    s = groups["Site"]
    lot = Polygon([(S.LOT["x0"], S.LOT["y_front"]), (S.LOT["x1"], S.LOT["y_front"]),
                   (S.LOT["x1"], S.LOT["y_rear_right"]), (S.LOT["x0"], S.LOT["y_rear_left"])])
    hard = unary_union([FOOT, rect(S.ALFRESCO["rect"]), rect(S.PORCH["rect"]),
                        Polygon(S.DRIVEWAY), Polygon(S.CROSSOVER)]
                       + [rect(p) for p in S.PATHS])
    surround = box(S.LOT["x0"] - 6000, S.VERGE_Y0, S.LOT["x1"] + 6000, S.LOT["y_rear_right"] + 4000)
    draped(s, lot.difference(hard), 0, "Grass")
    draped(s, surround.difference(lot).difference(hard), -5, "Soil")
    draped(s, Polygon(S.DRIVEWAY).difference(FOOT), 20, "Pavers")
    draped(s, Polygon(S.CROSSOVER), 20, "Pavers")
    for p in S.PATHS:
        draped(s, rect(p).difference(FOOT).difference(rect(S.PORCH["rect"])).difference(Polygon(S.DRIVEWAY)), 20, "Pavers")
    # road + kerb
    rx0, rx1 = S.LOT["x0"] - 6000, S.LOT["x1"] + 6000
    s.box(rx0, S.ROAD["y0"], rx1, S.ROAD["y1"], ground_z(S.ROAD["y1"]) - 200, ground_z(S.ROAD["y1"]) - 150, "Bitumen")
    s.box(rx0, S.ROAD["y1"], rx1, S.VERGE_Y0, ground_z(S.VERGE_Y0) - 200, ground_z(S.VERGE_Y0), "Concrete")
    for x0, y0, x1, y1, z0, z1 in S.RETAINING:
        s.box(x0, y0, x1, y1, z0, z1, "Limestone")
    for x0, y0, x1, y1, hgt in S.FENCES:
        poly = box(x0, y0, x1, y1)
        G = S.GROUND
        for (ya, za), (yb, zb) in zip(G[:-1], G[1:]):
            seg = poly.intersection(box(-60000, ya, 60000, yb))
            for p in polys_of(seg):
                bx0, by0, bx1, by1 = p.bounds
                # vertical panel with sloping base: build as faces
                pts_b = [(bx0, by0, ground_z(by0)), (bx1, by0, ground_z(by0)),
                         (bx1, by1, ground_z(by1)), (bx0, by1, ground_z(by1))]
                pts_t = [(x, y, z + hgt) for x, y, z in pts_b]
                s.face(list(reversed(pts_b)), "Fence")
                s.face(pts_t, "Fence")
                for i in range(4):
                    a, b = pts_b[i], pts_b[(i + 1) % 4]
                    s.face([a, b, pts_t[(i + 1) % 4], pts_t[i]], "Fence")
    for name, mat, x0, y0, x1, y1, hgt in S.SITE_OBJECTS:
        z0 = ground_z((y0 + y1) / 2)
        s.box(x0, y0, x1, y1, z0, z0 + hgt, mat)


# ---------------------------------------------------------------------------
def build_joinery(groups):
    for grp, mat, x0, y0, x1, y1, z0, z1 in S.JOINERY:
        _, fl, _ = zone_at((x0 + x1) / 2, (y0 + y1) / 2)
        groups["Joinery_" + grp].box(x0, y0, x1, y1, fl + z0, fl + z1, mat)


# ---------------------------------------------------------------------------
# Exporters
def triangulate_face(pts):
    if len(pts) == 3:
        return [pts]
    # project to the dominant plane
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % len(pts)]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    ax = max(range(3), key=lambda k: abs((nx, ny, nz)[k]))
    keep = [k for k in range(3) if k != ax]
    p2 = [(p[keep[0]], p[keep[1]]) for p in pts]
    poly = Polygon(p2)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if poly.convex_hull.area - poly.area < 1:
        return [[pts[0], pts[i], pts[i + 1]] for i in range(1, len(pts) - 1)]
    lookup = {(round(a, 3), round(b, 3)): p for (a, b), p in zip(p2, pts)}
    sign = (nx, ny, nz)[ax]
    out = []
    for t in shapely.constrained_delaunay_triangles(poly).geoms:
        cs = list(t.exterior.coords)[:-1]
        tri = [lookup.get((round(a, 3), round(b, 3))) for a, b in cs]
        if None in tri:
            continue
        # keep original winding
        tp = Polygon(cs)
        ccw = tp.exterior.is_ccw
        want_ccw = (sign > 0) if ax != 1 else (sign < 0)
        if ccw != want_ccw:
            tri = tri[::-1]
        out.append(tri)
    return out


def write_dae(groups, path):
    from xml.sax.saxutils import escape
    used = sorted({m for g in groups.values() for m in g.faces})
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">',
             '<asset><contributor><authoring_tool>house_model/build_model.py</authoring_tool></contributor>',
             '<unit name="millimeter" meter="0.001"/><up_axis>Z_UP</up_axis></asset>',
             '<library_effects>']
    for m in used:
        r, g_, b = MATERIALS[m]
        tr = TRANSPARENT.get(m)
        trans = f'<transparency><float>{1 - tr:.2f}</float></transparency>' if tr else ""
        lines.append(f'<effect id="{m}-fx"><profile_COMMON><technique sid="common"><lambert>'
                     f'<diffuse><color>{r} {g_} {b} 1</color></diffuse>{trans}'
                     f'</lambert></technique></profile_COMMON></effect>')
    lines.append('</library_effects><library_materials>')
    for m in used:
        lines.append(f'<material id="{m}" name="{m}"><instance_effect url="#{m}-fx"/></material>')
    lines.append('</library_materials><library_geometries>')
    for gname, mesh in groups.items():
        if not mesh.faces:
            continue
        verts, index = [], {}
        prims = []
        for mat, faces in mesh.faces.items():
            vc, ps = [], []
            for f in faces:
                # SketchUp copes with n-gons; triangulate only concave ones
                for poly in ([f] if is_convex(f) else triangulate_face(f)):
                    vc.append(str(len(poly)))
                    for p in poly:
                        key = (round(p[0], 1), round(p[1], 1), round(p[2], 1))
                        if key not in index:
                            index[key] = len(verts)
                            verts.append(key)
                        ps.append(str(index[key]))
            prims.append((mat, vc, ps))
        gid = gname.replace(" ", "_")
        fl = " ".join(f"{x} {y} {z}" for x, y, z in verts)
        lines.append(f'<geometry id="{gid}-geo" name="{escape(gname)}"><mesh>'
                     f'<source id="{gid}-pos"><float_array id="{gid}-pos-arr" count="{len(verts) * 3}">{fl}</float_array>'
                     f'<technique_common><accessor source="#{gid}-pos-arr" count="{len(verts)}" stride="3">'
                     f'<param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/>'
                     f'</accessor></technique_common></source>'
                     f'<vertices id="{gid}-vtx"><input semantic="POSITION" source="#{gid}-pos"/></vertices>')
        for mat, vc, ps in prims:
            lines.append(f'<polylist material="{mat}" count="{len(vc)}"><input semantic="VERTEX" source="#{gid}-vtx" offset="0"/>'
                         f'<vcount>{" ".join(vc)}</vcount><p>{" ".join(ps)}</p></polylist>')
        lines.append('</mesh></geometry>')
    lines.append('</library_geometries><library_visual_scenes><visual_scene id="scene" name="House">'
                 '<node id="House" name="House">')
    for gname, mesh in groups.items():
        if not mesh.faces:
            continue
        gid = gname.replace(" ", "_")
        binds = "".join(f'<instance_material symbol="{m}" target="#{m}"/>' for m in mesh.faces)
        lines.append(f'<node id="{gid}" name="{escape(gname)}"><instance_geometry url="#{gid}-geo">'
                     f'<bind_material><technique_common>{binds}</technique_common></bind_material>'
                     f'</instance_geometry></node>')
    lines.append('</node></visual_scene></library_visual_scenes>'
                 '<scene><instance_visual_scene url="#scene"/></scene></COLLADA>')
    open(path, "w").write("\n".join(lines))


def is_convex(f):
    if len(f) == 3:
        return True
    sign = 0
    n = len(f)
    # use Newell normal and check turn direction consistency
    nx = ny = nz = 0.0
    for i in range(n):
        x0, y0, z0 = f[i]
        x1, y1, z1 = f[(i + 1) % n]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    for i in range(n):
        a, b, cc = f[i], f[(i + 1) % n], f[(i + 2) % n]
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (cc[0] - b[0], cc[1] - b[1], cc[2] - b[2])
        cr = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        d = cr[0] * nx + cr[1] * ny + cr[2] * nz
        if abs(d) < 1e-6:
            continue
        s = 1 if d > 0 else -1
        if sign == 0:
            sign = s
        elif s != sign:
            return False
    return True


def write_obj(groups, path):
    mtl = os.path.splitext(path)[0] + ".mtl"
    used = sorted({m for g in groups.values() for m in g.faces})
    with open(mtl, "w") as f:
        for m in used:
            r, g, b = MATERIALS[m]
            f.write(f"newmtl {m}\nKd {r} {g} {b}\nKa 0 0 0\nd {TRANSPARENT.get(m, 1.0) if m in TRANSPARENT else 1.0}\n\n")
    with open(path, "w") as f:
        f.write(f"# house model, metres, Z up\nmtllib {os.path.basename(mtl)}\n")
        vi = 1
        for gname, mesh in groups.items():
            if not mesh.faces:
                continue
            f.write(f"o {gname.replace(' ', '_')}\n")
            for mat, faces in mesh.faces.items():
                f.write(f"usemtl {mat}\n")
                for face in faces:
                    for tri in ([face] if is_convex(face) else triangulate_face(face)):
                        for x, y, z in tri:
                            f.write(f"v {x / 1000:.4f} {y / 1000:.4f} {z / 1000:.4f}\n")
                        f.write("f " + " ".join(str(vi + k) for k in range(len(tri))) + "\n")
                        vi += len(tri)


# PBR hints for glTF: (metallic, roughness).  Twinmotion keeps the material
# names, so these only matter until the materials are swapped.
PBR = {"Glass": (0.0, 0.05), "Frame": (0.6, 0.4), "Steel": (0.8, 0.35), "Appliance": (0.8, 0.3),
       "Roof": (0.5, 0.45), "Fascia": (0.4, 0.5), "Benchtop": (0.0, 0.25), "Tile": (0.0, 0.3),
       "Sanitary": (0.0, 0.15), "Garage_Door": (0.4, 0.5), "Marker": (0.0, 0.6)}


def write_glb(groups, path):
    """Binary glTF 2.0: metres, Y up (model Z up -> glTF Y up)."""
    import struct
    used = sorted({m for g in groups.values() for m in g.faces})
    mat_index = {m: i for i, m in enumerate(used)}
    materials = []
    for m in used:
        r, g_, b = MATERIALS[m]
        met, rough = PBR.get(m, (0.0, 0.85))
        mat = {"name": m, "doubleSided": True,
               "pbrMetallicRoughness": {"baseColorFactor": [r, g_, b, 1.0 - TRANSPARENT.get(m, 0) if m in TRANSPARENT else 1.0],
                                        "metallicFactor": met, "roughnessFactor": rough}}
        if m in TRANSPARENT:
            mat["alphaMode"] = "BLEND"
            mat["pbrMetallicRoughness"]["baseColorFactor"][3] = TRANSPARENT[m]
        materials.append(mat)
    buf = bytearray()
    views, accessors, meshes, nodes = [], [], [], []

    def add_view(data, target):
        while len(buf) % 4:
            buf.append(0)
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": len(data), "target": target})
        buf.extend(data)
        return len(views) - 1

    for gname, mesh in groups.items():
        if not mesh.faces:
            continue
        prims = []
        for mat, faces in mesh.faces.items():
            pos, nrm = [], []
            for face in faces:
                for tri in triangulate_face(face) if not is_convex(face) else \
                        [[face[0], face[i], face[i + 1]] for i in range(1, len(face) - 1)]:
                    P = [(x / 1000, z / 1000, -y / 1000) for x, y, z in tri]
                    ux, uy, uz = (P[1][k] - P[0][k] for k in range(3))
                    vx, vy, vz = (P[2][k] - P[0][k] for k in range(3))
                    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
                    ln = math.sqrt(sum(c * c for c in n))
                    if ln < 1e-12:
                        continue
                    n = tuple(c / ln for c in n)
                    for p in P:
                        pos.extend(p)
                        nrm.extend(n)
            if not pos:
                continue
            cnt = len(pos) // 3
            xs, ys, zs = pos[0::3], pos[1::3], pos[2::3]
            pv = add_view(struct.pack(f"<{len(pos)}f", *pos), 34962)
            accessors.append({"bufferView": pv, "componentType": 5126, "count": cnt, "type": "VEC3",
                              "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]})
            pa = len(accessors) - 1
            nv = add_view(struct.pack(f"<{len(nrm)}f", *nrm), 34962)
            accessors.append({"bufferView": nv, "componentType": 5126, "count": cnt, "type": "VEC3"})
            prims.append({"attributes": {"POSITION": pa, "NORMAL": len(accessors) - 1}, "material": mat_index[mat]})
        meshes.append({"name": gname, "primitives": prims})
        nodes.append({"name": gname, "mesh": len(meshes) - 1})
    nodes.append({"name": "House", "children": list(range(len(nodes)))})
    gltf = {"asset": {"version": "2.0", "generator": "house_model/build_model.py"},
            "scene": 0, "scenes": [{"name": "House", "nodes": [len(nodes) - 1]}],
            "nodes": nodes, "meshes": meshes, "materials": materials,
            "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(buf)}]}
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    while len(buf) % 4:
        buf.append(0)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(buf), 0x004E4942) + bytes(buf))


def build_markers(groups):
    """Flat arrows on the floor marking suggested camera keyframes."""
    m = groups["Walkthrough_Markers"]
    for i, (x, y, tx, ty, label) in enumerate(S.WALKTHROUGH, 1):
        name, fl, _ = zone_at(x, y)
        if not FOOT.contains(Point(x, y)):
            fl = ground_z(y)
            if rect(S.PORCH["rect"]).contains(Point(x, y)):
                fl = S.PORCH["fl"]
            if rect(S.ALFRESCO["rect"]).contains(Point(x, y)):
                fl = S.ALFRESCO["fl"]
        ang = math.atan2(ty - y, tx - x)
        ca, sa = math.cos(ang), math.sin(ang)
        shape = [(-250, -60), (100, -60), (100, -150), (300, 0), (100, 150), (100, 60), (-250, 60)]
        pts = [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in shape]
        m.prism(Polygon(pts), fl + 30, fl + 50, "Marker")
        # a pole per marker, taller = later in the sequence, so the order is readable
        m.box(x - 25, y - 25, x + 25, y + 25, fl + 50, fl + 300 + 60 * i, "Marker")


# ---------------------------------------------------------------------------
def build():
    names = ["Walls", "Floors", "Ceilings", "Roof", "Windows", "Doors",
             "Joinery_Kitchen", "Joinery_Laundry", "Joinery_Ensuite", "Joinery_Bathroom",
             "Joinery_Robes", "Site", "Walkthrough_Markers"]
    groups = {n: Mesh() for n in names}
    openings = classify_openings()
    headers = find_headers()
    swings = door_swings()
    build_walls(groups, openings, headers)
    build_floors_ceilings(groups)
    build_openings(groups, openings, swings)
    build_roof(groups)
    build_joinery(groups)
    build_site(groups)
    build_markers(groups)
    return groups, openings, headers, swings


def report(groups, openings, headers, swings):
    print(f"footprint area {FOOT.area / 1e6:.2f} m2")
    print("external openings:")
    for o in openings:
        (x0, y0), (ux, uy) = o["p0"], o["u"]
        a = (x0 + ux * o["t0"], y0 + uy * o["t0"])
        b = (x0 + ux * o["t1"], y0 + uy * o["t1"])
        print(f"  {o['label']:<26} {round(a[0]):>5},{round(a[1]):>6} -> {round(b[0]):>5},{round(b[1]):>6}"
              f"  w={round(o['t1'] - o['t0']):>5}  sill={o['sill']:.0f} head={o['head']:.0f}")
    print(f"internal headers: {len(headers)}   hinged doors: {len(swings)}")
    for g, m in groups.items():
        print(f"  {g:<18} faces={sum(len(v) for v in m.faces.values())}")


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    groups, openings, headers, swings = build()
    report(groups, openings, headers, swings)
    write_dae(groups, os.path.join(HERE, "out", "house.dae"))
    write_obj(groups, os.path.join(HERE, "out", "house.obj"))
    write_glb(groups, os.path.join(HERE, "out", "house.glb"))
    print("wrote out/house.glb, out/house.obj, out/house.mtl, out/house.dae")
