# CrownCheck
Review tree crowns predicted on overlapping imagery tiles. Version 0.2.1. MIT licensed.

## Windows quick start
Open PowerShell in the extracted directory containing pyproject.toml. Use Python 3.10 or newer. No GPU required.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe demo.py
Start-Process .\demo-review\report.html
```

The fictional nine-feature example has two candidate pairs, two small features, a sliver, an invalid ring and an area outlier. Pair 0/1 shows why coverage matters. The smaller prediction lies entirely inside the larger one, even though the overlap is only 19.5% of the union. Output folders must be new. Pass a fresh path on repeat runs, e.g. `python demo.py review-02`.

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
- review.gpkg retains all crowns. In QGIS filter with `"cc_review" = 1`. Match cc_id to the CSV. cc_hits counts candidate partners. cc_m2 is planar area in square metres. cc_small flags area strictly below min_area (default 0).

The default 80% coverage threshold is experimental. Review against imagery. Some genuine neighbors overlap. Pairs cannot be subtracted directly from a tree count. Disjoint fragments are missed. Tile edges are not verified. The low-level audit function still rejects invalid geometry. All data and matches must fit in memory.

## First contribution
Add a test for multiple overlapping crowns in a three-tile junction. Run the suite and explain the expected values in your pull request. Use synthetic fixtures only.

## Validation plan
On a separately labeled set of neighboring tiles, identify duplicates manually before inspecting model flags. Compare thresholds 0.6, 0.8 and 0.9 by counting correct flags, false flags and missed pairs. Reserve a different area for final evaluation.

## Geometry checks in 0.2.0

Use `report.features` for the annotated layer and `report.summary()` for counts. The original Crowns to review key counts paired crowns. Total flagged counts unique rows across all checks. The report shows the first 100 flagged rows and 100 pairs. quality.csv includes every row.

| Field | Interpretation |
|---|---|
| cc_issue | Invalid, missing, empty or nonpolygon features stay in the review layer. They skip measurements, pairing and statistics. |
| cc_circ | 4π × area / perimeter², including hole boundaries. A circle approaches 1. |
| cc_ratio | Long side divided by short side of the minimum rotated rectangle. |
| cc_solid | Area divided by convex hull area. Gaps and indentations reduce this score. |
| cc_sliver | Area ≤ 2 m² and aspect ratio ≥ 8 by default. Tune with sliver_area and sliver_ratio or --sliver-area and --sliver-ratio. |
| cc_outlier | Outside Q1 − 1.5 IQR through Q3 + 1.5 IQR across all usable rows. Skipped below four usable rows. |
| cc_review | At least one geometry, size, sliver, outlier or pair flag. |

Shape scores alone do not establish segmentation errors. Calibrate thresholds for local tree forms and image resolution. Check outlier flags within comparable stands. A zero IQR makes the limits coincide. This version never repairs or merges input polygons.

## Offline review in 0.2.1

Open example.html or your generated report.html. Filter geometry checks by reason and exact cc_id. A crown can match multiple reasons. Reset clears both controls. Filters apply only to the first 100 flagged rows. The pair table stays independent and the CSV files contain all rows.

## Controlled tile overlap benchmark

Source: Ball, Jackson, Hickman and Koay (2023), [crown data, version 2](https://doi.org/10.5281/zenodo.8136161). Use Danum.gpkg, the manual reference layer. The data is separate from this package.

From the project root with the editable install active, run in PowerShell with a fresh output directory.

```powershell
Invoke-WebRequest -Uri "https://zenodo.org/records/8136161/files/Danum.gpkg?download=1" -OutFile "H:\lib\Danum.gpkg"
python benchmark.py "H:\lib\Danum.gpkg" review-danum
```

The script clips each of 833 reference polygons into north-south strips on a 75 m pitch with 3 m overlap, starting at the western extent. Fragments from the same source row define a true pair. The 1,082 fragments yield 249 known pairs. The script prints three comparisons and exports the 80% review. In QGIS, source_id links fragments to their original zero-based row.

| Minimum coverage | True positives | False positives | Misses | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| 60% | 154 | 1 | 95 | 99.4% | 61.8% |
| 80% | 102 | 0 | 147 | 100% | 41.0% |
| 90% | 88 | 0 | 161 | 100% | 35.3% |

This measures recovery of simulated cuts in manual polygons. Even two fragments from the same tree can share only a narrow margin. Model errors, boundary jitter, different overlap widths and other sites may change the results. Evaluate independently labeled model predictions before selecting production thresholds.
