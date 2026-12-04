# Twinmotion workflow

## 1. Import

Import **`out/house.glb`** (Import → file, keep hierarchy).

* glTF is always metres / Y-up, so leave unit conversion and up-axis on
  **Auto**. Check: the house is 9.35 m wide, 28.58 m long and the highest
  ridge is ~5.1 m above the main floor.
* Fallback: `out/house.obj` (metres, Z-up). OBJ carries no units, so if you
  use it set unit conversion manually (metres) and the up axis to Z. If it
  arrives 100x small or lying on its side, re-import with other settings.
* Don't use `house.dae`. Twinmotion 2026.2 dropped `.dae` import.

Every surface type has its own material and the model is split into groups,
so in the scene tree you can hide e.g. `Roof` + `Ceilings` (plan view) or
`Walkthrough_Markers` (once the camera path is set).

## 2. Materials

Drag a Twinmotion library material onto each placeholder (dropping on one
face replaces that material everywhere). Suggested replacements:

| Placeholder | Use | Notes from the plans |
|---|---|---|
| `Brick` | Face brick, light/cream | "Selected 1c face brick" + 2c face brick to sides |
| `Cladding` | Painted weatherboard / fibre cement | Front gable: Scyon Axon 133 mm smooth, painted |
| `Roof` | Corrugated metal, light grey | Custom Orb Colorbond, "Southerly" |
| `Fascia`, `Steel` | Painted metal, matching roof | Alfresco posts: 90 SHS |
| `Soffit`, `Ceiling` | White paint / plaster | |
| `Plaster` | White/off-white paint | Internal walls |
| `Floor_Timber` | Hybrid / vinyl plank | Living, kitchen, halls (plank lines on plan) |
| `Carpet` | Carpet | Bedrooms, office, WIR |
| `Tile` | Floor tile, large format | Wet areas, laundry |
| `Concrete` | Polished/grano concrete | Garage (grano) and slab edges |
| `Pavers` | Brick/concrete pavers | Driveway, paths, alfresco, porch (B'paved) |
| `Glass` | Clear window glass | |
| `Frame` | Black or dark aluminium | |
| `Front_Door` | Timber or painted door | |
| `Door` | White painted door | |
| `Garage_Door` | Painted metal panel | Steel-Line powermesh sectional |
| `Cabinet`, `Robe` | Matt laminate | |
| `Benchtop` | Stone / engineered stone | |
| `Appliance`, `Sanitary` | Stainless steel, white ceramic | |
| `Grass`, `Soil` | Lawn, garden soil / sand | `Soil` = neighbouring lots |
| `Limestone` | Limestone block | Retaining walls |
| `Fence`, `Tank` | Colorbond fence, tank | |
| `Bitumen` | Asphalt | Road |

## 3. Location and sun

* Location: Perth, WA (southern hemisphere: north sun).
* **North** is model +X rotated ~10° towards the rear (read from the plan's
  north arrow). Standing in the street looking at the garage, north is to
  your right and slightly behind you. The street faces roughly east, the
  rear yard west, and the zero-lot garage wall south.
* In Twinmotion, turn the north direction so the midday sun comes over the
  right-hand (2.7 m setback) side of the house.

## 4. Walkthrough video

The orange arrows in `Walkthrough_Markers` mark suggested camera keyframes,
pointing the way the camera should look. The poles get taller along the
sequence. Eye height ~1.6 m.

| # | Where | Look towards |
|---|---|---|
| 1 | Street, in front of the crossover | The house |
| 2 | Driveway | Porch path |
| 3 | Side path | Porch |
| 4 | Porch | Front door |
| 5 | Entry | Turn into the hall |
| 6 | Hall | Down its length |
| 7 | Foot of the steps | Up into the living area |
| 8 | Top of the steps | Living / dining |
| 9 | Living | Kitchen |
| 10 | Beside the island | Kitchen bench & window |
| 11 | Dining | Through the sliding doors |
| 12 | Alfresco | Back garden |

Tips: move slowly (~0.6–0.8 m/s), keep keyframes at eye height, and allow
extra time at 8 and 9, where the 3.35 m living ceiling opens up. Hide
`Walkthrough_Markers` before rendering.

Internal doors are modelled open, as drawn on the plan, so the route through
the house is clear.
