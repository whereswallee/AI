# House model: plans → 3D

Generates a 3D model of a single-storey, split-level house from its vector
plan set, for a Twinmotion walkthrough.

| File | What it is |
|---|---|
| `out/house.obj` + `out/house.mtl` | Model in **metres**, Z up, one object per group, one material per surface type. Imports straight into Twinmotion / Blender. |
| `out/house.dae` | Same model in COLLADA (millimetres). Imports into SketchUp **Pro/Go** (not SketchUp Free, which only imports `.skp`). |
| `spec.py` | Everything transcribed by hand from the drawings: levels, ceilings, roof, joinery, site. |
| `data/plan_extract.json` | Wall leaves, piers, opening labels and door swings extracted from the floor-plan PDF's vector data. |
| `extract_plan.py` | Re-creates `plan_extract.json` from the floor-plan PDF (not in the repo). |
| `build_model.py` | Builds the geometry and writes `out/`. |

```bash
python extract_plan.py path/to/floor_plan.pdf data/plan_extract.json   # only if the plan changes
python build_model.py
```

Requires `pymupdf` (extraction only) and `shapely>=2.1`.

## Groups

`Walls`, `Floors`, `Ceilings`, `Roof`, `Windows`, `Doors`,
`Joinery_Kitchen`, `Joinery_Laundry`, `Joinery_Ensuite`, `Joinery_Bathroom`,
`Joinery_Robes`, `Site`. Hide `Roof` + `Ceilings` to see the plan in 3D.

Materials are flat placeholder colours named by surface (`Brick`, `Plaster`,
`Roof`, `Floor_Timber`, `Carpet`, `Tile`, `Glass`, `Benchtop`, `Grass`, …) so
each can be swapped in Twinmotion with one drag-and-drop.

## How it was built

* **Walls**: the brick leaves are filled polygons in the floor-plan PDF, so
  their coordinates are taken directly from the vector data rather than traced.
  Gaps in the outer leaf are the window/door openings; each is matched to its
  `HxW` label (H in brick courses, W in mm). All 15 labelled openings matched
  with exact widths.
* **Heights**: 1 course = 86 mm (confirmed from the site plan RLs). Floors:
  bedroom wing 0c, living/kitchen 8c, alfresco 7c, guest bed −3c, porch −1c,
  garage −4c, with the 4-riser step between the wing and the living area.
  Ceilings 28c (wing, garage), 39c (living zone, alfresco). Window heads 25c
  in the wing, 36c for the living-zone doors; the kitchen and scullery
  highlight windows are read off elevation 2.
* **Joinery**: kitchen, scullery, pantry, laundry, ensuite, bathroom and robes
  from the detail sheets (bench 943, overheads 1,643–2,370, vanity top 800…).
* **Site**: lot boundary, ground falling ~2.8 m from rear to street (from the
  survey contours), benched pad with retaining walls, driveway, crossover,
  paths, fences, rainwater tank, HWS, A/C unit, verge and road.

## Known approximations

* **Roof**: the plan only shows part of the roof, so the roof is built as
  hipped rectangles at 25°38′ with 500 eaves, plus the front gable. The
  massing and ridge height (≈58c) match the elevations; individual hip and
  valley positions are approximate.
* Internal door headers are detected automatically (gaps between wall
  leaves), with three open passages excluded by hand in `spec.py`.
* Robes, shelving and appliances are simple blocks. No furniture.
* The site is simplified: the ground slopes front to back only, and the
  retaining walls and fences are indicative.
* Internal doors are modelled open, as drawn on the plan.

## Twinmotion

1. Import `out/house.obj` (keep hierarchy, "collapse by material" off). The
   house should measure 9.35 m × 28.58 m. If it comes in 100× too small,
   rescale it on import.
2. Replace the placeholder materials (Brick, Roof = Colorbond, Glass, …).
3. Set the location (Perth, WA) and north so the sun is right.
4. Suggested walkthrough path: street → driveway → porch → entry → hall →
   steps up → living → kitchen → alfresco.
