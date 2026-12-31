"""Pairwise checks on segmented crowns in a common projected CRS."""
from dataclasses import dataclass

from shapely import MultiPolygon, Polygon, STRtree


@dataclass(frozen=True)
class Match:
    left: int
    right: int
    iou: float
    coverage: float


def audit(polygons, tile_ids, *, min_coverage=0.8):
    """Yield cross-tile matches by zero-based input position.

    Coverage is intersection area divided by the smaller polygon's area.
    Use nonempty string tile IDs and projected coordinates.
    """
    if not 0 < min_coverage <= 1:
        raise ValueError("min_coverage must be in (0, 1]")
    shapes, tiles = list(polygons), list(tile_ids)
    if len(shapes) != len(tiles):
        raise ValueError("Provide one tile ID per polygon")
    for i, (shape, tile) in enumerate(zip(shapes, tiles)):
        if not isinstance(tile, str) or not tile.strip():
            raise ValueError(f"Missing or invalid tile ID at position {i}")
        if not isinstance(shape, (Polygon, MultiPolygon)) or shape.is_empty or not shape.is_valid:
            raise ValueError(f"Expected a valid nonempty polygon at position {i}")

    tree = STRtree(shapes)
    for i, a in enumerate(shapes):
        for j in sorted(map(int, tree.query(a))):
            if j <= i or tiles[i] == tiles[j]:
                continue
            b = shapes[j]
            overlap = a.intersection(b).area
            coverage = overlap / min(a.area, b.area)
            if coverage >= min_coverage:
                yield Match(i, j, overlap / (a.area + b.area - overlap), coverage)


@dataclass
class Report:
    features: object
    pairs: list[Match]
    threshold: float

    def summary(self):
        return {
            "Input crowns": len(self.features),
            "Candidate pairs": len(self.pairs),
            "Crowns to review": int((self.features.cc_hits > 0).sum()),
            "Small crowns": int(self.features.cc_small.sum()),
        }

    def export(self, directory):
        """Write a new directory. Refuse to overwrite any existing results."""
        import csv
        from pathlib import Path

        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=False)
        self.features.to_file(folder / "review.gpkg", layer="crowns", index=False)
        with (folder / "pairs.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["left_id", "right_id", "iou", "coverage"])
            for p in self.pairs:
                writer.writerow([p.left, p.right, p.iou, p.coverage])
        (folder / "report.html").write_text(self._html(), encoding="utf-8")

    def _html(self):
        stats = "".join(f"<div>{k}<strong>{v}</strong></div>" for k,v in self.summary().items())
        rows = []
        for p in self.pairs[:100]:
            a, b = self.features.geometry.iloc[[p.left, p.right]]
            x, y, X, Y = a.union(b).bounds
            size = max(X-x, Y-y)
            view = f"{x-size*.1} {-Y-size*.1} {X-x+size*.2} {Y-y+size*.2}"
            svg = (f'<svg width="130" height="95" viewBox="{view}"><g transform="scale(1,-1)">'
                   + a.svg(size/200, fill_color="#007c79")
                   + b.svg(size/200, fill_color="#f19a39") + "</g></svg>")
            rows.append(f"<tr><td>{svg}</td><td>{p.left} / {p.right}</td>"
                        f"<td>{p.coverage:.1%}</td><td>{p.iou:.1%}</td></tr>")
        return f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>CrownCheck | Review</title><style>
body{{font:16px/1.5 system-ui;color:#183938;background:#f6f8f5;max-width:900px;margin:5% auto;padding:16px}}
section{{display:flex;flex-wrap:wrap;gap:2em;background:#113e39;color:white;padding:24px}}
strong{{display:block;font-size:2em}}table{{width:100%;text-align:left;background:white;border-collapse:collapse}}
td,th{{border-bottom:1px solid #dde6e4;padding:8px}}small{{color:#086960;letter-spacing:2px}}
</style><small>CROWNCHECK / POLYGON QA</small><h1>Cross-tile review</h1><section>{stats}</section>
<p>Flagged when at least {self.threshold:.2%} of the smaller footprint overlaps.
IoU measures overlap relative to the union. Inspect each pair before editing.</p>
<p>Showing {len(rows)} of {len(self.pairs)} pairs. Match IDs to cc_id in review.gpkg.
Small crowns are counted separately. Each sketch has its own scale.</p>
<table><tr><th>Footprints</th><th>IDs</th><th>Coverage</th><th>IoU</th></tr>{''.join(rows)}</table>"""


def inspect(frame, tile_column="tile_id", *, min_area=0, overlap_threshold=0.8):
    """Flag cross-tile pairs and small crowns. min_area is in square metres."""
    import math
    from collections import Counter

    if frame.empty:
        raise ValueError("No input features")
    if not frame.crs or not frame.crs.is_projected:
        raise ValueError("Use a local projected CRS before inspection")
    if tile_column not in frame or frame[tile_column].isna().any():
        raise ValueError(f"Missing tile column or null IDs in {tile_column}")
    if not math.isfinite(min_area) or min_area < 0:
        raise ValueError("min_area must be finite and nonnegative")
    if any(c.lower().startswith("cc_") for c in frame.columns):
        raise ValueError("Rename existing cc_ columns before inspection")
    factors = [axis.unit_conversion_factor for axis in frame.crs.axis_info[:2]]
    if len(factors) != 2 or not all(math.isfinite(f) and f > 0 for f in factors):
        raise ValueError("Unknown CRS units")
    pairs = list(audit(frame.geometry, frame[tile_column].astype(str),
                       min_coverage=overlap_threshold))
    hits = Counter(i for p in pairs for i in (p.left, p.right))
    out = frame.copy()
    out["cc_id"] = range(len(frame))
    out["cc_hits"] = [hits[i] for i in range(len(frame))]
    out["cc_m2"] = frame.geometry.area * math.prod(factors)
    out["cc_small"] = out.cc_m2 < min_area
    return Report(out, pairs, overlap_threshold)


def main():
    import argparse
    import geopandas as gpd

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output", help="New review directory")
    parser.add_argument("--layer")
    parser.add_argument("--tile-column", default="tile_id")
    parser.add_argument("--min-area", type=float, default=0, help="Square metres")
    parser.add_argument("--coverage", type=float, default=.8)
    args = parser.parse_args()
    try:
        frame = gpd.read_file(args.source, layer=args.layer)
        report = inspect(frame, args.tile_column, min_area=args.min_area,
                         overlap_threshold=args.coverage)
        report.export(args.output)
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    print(report.summary())


if __name__ == "__main__":
    main()
