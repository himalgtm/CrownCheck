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
            tags = " ".join(key for key, value in [("geometry",r.cc_issue),("overlap",r.cc_hits),("small",r.cc_small),("sliver",r.cc_sliver),("outlier",r.cc_outlier)] if value)
            details.append(f'<tr data-tags="{tags}">' + "".join(f"<td>{v}</td>" for v in values) + "</tr>")
        limits = (
            "Skipped with fewer than four usable polygons"
            if not self.fences
            else f"Expected area range {max(0, self.fences[0]):.2f} – {self.fences[1]:.2f} m²"
        )
        from .dashboard import page

        return page.substitute(
            stats=stats, details="".join(details), pairs="".join(rows),
            total=len(flagged), count=len(details), shown=len(rows), n=len(self.pairs),
            area=f"{self.min_area:g}", sliver=f"{self.sliver_area:g}",
            ratio=f"{self.sliver_ratio:g}", limits=limits, threshold=f"{self.threshold:.1%}",
        )
