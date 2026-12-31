# CrownCheck
Review tree crowns predicted on overlapping imagery tiles. Development build 0.1.0.dev1. MIT licensed.

## Windows quick start
Open PowerShell in the extracted directory containing pyproject.toml. Use Python 3.10 or newer. No GPU required.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe demo.py
Start-Process .\demo-review\report.html
```

The fictional six-feature example has two candidate pairs and one small feature. Pair 0/1 shows why coverage matters. The smaller prediction lies entirely inside the larger one, even though the overlap is only 19.5% of the union. Output folders must be new. Rename demo-review before repeating the demo.

## Inspect your polygons
Use one acquisition and class, with valid polygons or multipolygons in a suitable local projected CRS. Each row needs the original source tile ID. Use predictions before dissolving or stitching. Keep a backup. Reserve the cc_ prefix for generated fields.

```powershell
.\.venv\Scripts\crowncheck.exe crowns.gpkg review-01 --tile-column tile_id --min-area 2 --coverage 0.8
```

Add --layer NAME for a specific GeoPackage layer. Shapefiles also work through GeoPandas.

```python
import geopandas as gpd
import crowncheck as cc

trees = gpd.read_file("crowns.gpkg")
report = cc.inspect(trees, tile_column="tile_id", min_area=2, overlap_threshold=0.8)
print(report.summary())
report.export("review-02")
```

- report.html sketches the first 100 pairs in row order, each scaled independently.
- pairs.csv records all cross-tile candidates. Coverage = intersection / smaller area. IoU = intersection / union.
- review.gpkg retains all crowns. In QGIS filter with `"cc_hits" > 0 OR "cc_small" = 1`. Match cc_id to the CSV. cc_hits counts candidate partners. cc_m2 is planar area in square metres. cc_small flags area strictly below min_area (default 0).

The default 80% coverage threshold is experimental. Review against imagery. Some genuine neighbors overlap. Pairs cannot be subtracted directly from a tree count. Disjoint fragments are missed. Tile edges are not verified. Invalid geometry stops the run. All data and matches must fit in memory.

## First contribution
Add a MultiPolygon test in test_crowncheck.py. Use two equal squares and a prediction covering one of them. Check coverage and IoU independently. Run the suite and explain the expected values in your pull request. Use synthetic fixtures only.

## Validation plan
On a separately labeled set of neighboring tiles, identify duplicates manually before inspecting model flags. Compare thresholds 0.6, 0.8 and 0.9 by counting correct flags, false flags and missed pairs. Reserve a different area for final evaluation.
