import math
from dataclasses import dataclass
from html import escape

from geopandas import GeoDataFrame

from .pairs import Match


@dataclass
class Report:
    features: GeoDataFrame
    pairs: list[Match]
    threshold: float
    fences: tuple | None = None
    min_area: float = 0
    sliver_area: float = 2
    sliver_ratio: float = 8

    def summary(self):
        return {
            "Input crowns": len(self.features),
            "Candidate pairs": len(self.pairs),
            "Crowns to review": int((self.features.cc_hits > 0).sum()),
            "Small crowns": int(self.features.cc_small.sum()),
            "Geometry issues": int((self.features.cc_issue != "").sum()),
            "Slivers": int(self.features.cc_sliver.sum()),
            "Area outliers": int(self.features.cc_outlier.sum()),
            "Total flagged": int(self.features.cc_review.sum()),
        }

    def export(self, directory):
        """Write a new directory. Refuse to overwrite any existing results."""
        import csv
        from pathlib import Path

        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=False)
        self.features.to_file(folder / "review.gpkg", layer="crowns", index=False)
        self.features.filter(regex="^cc_").to_csv(folder / "quality.csv", index=False)
        with (folder / "pairs.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["left_id", "right_id", "iou", "coverage"])
            for p in self.pairs:
                writer.writerow([p.left, p.right, p.iou, p.coverage])
        (folder / "report.html").write_text(self._html(), encoding="utf-8")

    def _html(self):
        stats = "".join(
            f"<div>{('Paired crowns' if k == 'Crowns to review' else k)}<strong>{v}</strong></div>"
            for k, v in self.summary().items()
        )
        rows = []
        for p in self.pairs[:100]:
            a, b = self.features.geometry.iloc[[p.left, p.right]]
            x, y, X, Y = a.union(b).bounds
            size = max(X - x, Y - y)
            view = f"{x - size * 0.1} {-Y - size * 0.1} {X - x + size * 0.2} {Y - y + size * 0.2}"
            svg = (
                f'<svg width="130" height="95" viewBox="{view}"><g transform="scale(1,-1)">'
                + a.svg(size / 200, fill_color="#007c79")
                + b.svg(size / 200, fill_color="#f19a39")
                + "</g></svg>"
            )
            rows.append(
                f"<tr><td>{svg}</td><td>{p.left} / {p.right}</td>"
                f"<td>{p.coverage:.1%}</td><td>{p.iou:.1%}</td></tr>"
            )

        def fmt(x):
            return "—" if math.isnan(x) else f"{x:.3f}"

        flagged = self.features[self.features.cc_review]
        details = []
        for r in flagged.head(100).itertuples(index=False):
            flags = [
                label
                for label, active in [
                    (r.cc_issue, bool(r.cc_issue)),
                    ("Overlap", r.cc_hits),
                    ("Small", r.cc_small),
                    ("Sliver", r.cc_sliver),
                    ("Area outlier", r.cc_outlier),
                ]
                if active
            ]
            values = [
                r.cc_id,
                escape(", ".join(flags)),
                fmt(r.cc_m2),
                fmt(r.cc_circ),
                fmt(r.cc_ratio),
                fmt(r.cc_solid),
            ]
            details.append("<tr>" + "".join(f"<td>{v}</td>" for v in values) + "</tr>")
        limits = (
            "Skipped with fewer than four usable polygons"
            if not self.fences
            else f"Expected area range {max(0, self.fences[0]):.2f} – {self.fences[1]:.2f} m²"
        )
        return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>CrownCheck · Review</title><style>
body{{font:16px/1.55 system-ui;color:#153a38;background:#f5f7f4;max-width:990px;margin:4% auto;padding:16px}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(190px,100%),1fr));gap:1px;background:#35605b}}
section div{{background:#103e39;color:white;padding:17px}}section div:last-child{{background:#a7edcd;color:#133c34}}
strong{{display:block;font-size:2em}}article{{overflow:auto}}table{{width:100%;text-align:left;background:white;border-collapse:collapse}}
td,th{{border-bottom:1px solid #dde6e4;padding:12px}}th{{background:#e5ede8}}small{{color:#086960;letter-spacing:2px}}
h2{{margin:32px 0 0}}p{{max-width:80ch}}td{{font-variant-numeric:tabular-nums}}
</style><small>CROWNCHECK / 0.2.0</small><h1>Tree crown review</h1><section>{stats}</section>
<p>Counts can overlap. Total flagged counts each row once. In QGIS filter review.gpkg by <code>cc_review = 1</code> and match IDs to cc_id.</p>
<h2>Geometry checks</h2><p>Small under {self.min_area:g} m². Slivers at most {self.sliver_area:g} m² with aspect ratio ≥ {self.sliver_ratio:g}. {limits}. Unusable geometries are excluded from measurements.</p>
<article><table><tr><th>ID</th><th>Review reason</th><th>Area (m²)</th><th>Circularity</th><th>Aspect</th><th>Solidity</th></tr>
{"".join(details) or '<tr><td colspan="6">No flags</td></tr>'}</table></article>
<p>Showing {len(details)} of {len(flagged)} flagged rows. All measurements are in quality.csv.</p>
<h2>Cross-tile pairs</h2><p>At least {self.threshold:.1%} of the smaller footprint overlaps. IoU divides intersection by union. Each sketch uses its own scale. Verify pairs against imagery before editing.</p>
<article><table><tr><th>Footprints</th><th>IDs</th><th>Coverage</th><th>IoU</th></tr>
{"".join(rows) or '<tr><td colspan="4">No candidate pairs</td></tr>'}</table></article>
<p>Showing {len(rows)} of {len(self.pairs)} pairs. See pairs.csv for all pairs.</p></html>"""
