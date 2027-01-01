"""Self-contained offline report with progressive enhancement."""
from string import Template

page = Template("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CrownCheck · Tree crown review</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:32px 5vw 60px;max-width:1170px;background:#f7f8f4;color:#163e37;font:15px/1.5 system-ui}
header,nav{display:flex;align-items:center;gap:12px;flex-wrap:wrap}header{border-bottom:1px solid #cbd9d3;padding-bottom:14px}
header b{font-size:18px;letter-spacing:-.5px}header span{margin-left:auto;font-size:13px}
mark{background:#12554b;color:#baf1c7;width:33px;height:33px;border-radius:50% 50% 50% 4px;display:grid;place-items:center;font-weight:800}
h1{font-size:clamp(28px,4vw,42px);letter-spacing:-1.4px;margin:24px 0 16px}
section{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));background:#316158;gap:1px;border-radius:12px;overflow:hidden}
section div{background:#103e38;color:#d5eae2;padding:16px 20px;font-size:14px}strong{display:block;font-size:29px;color:white}
section div:last-child,section div:last-child strong{background:#b5efc4;color:#123e36}
article{overflow:auto;border:1px solid #dce5de;border-radius:10px}
table{width:100%;text-align:left;background:white;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{padding:11px 14px;border-bottom:1px solid #edf1eb}th{background:#e8eee8;font-size:13px;white-space:nowrap}
tr:hover td{background:#f0faf4}td:first-child{font-weight:650}td:nth-child(2){overflow-wrap:anywhere;min-width:155px}
h2{margin:30px 0 6px;letter-spacing:-.6px}p{color:#50665f;font-size:14px;margin:8px 0 14px}
nav{margin:15px 0}input,select,button{font:inherit;border:1px solid #becec6;border-radius:7px;background:white;color:inherit;padding:8px 12px}
input{width:145px}button{cursor:pointer}button:hover{background:#ddf3e4}output{margin-left:auto;font-size:14px}
[hidden]{display:none}code{background:#e4ece4;padding:2px 5px}svg{display:block}
@media(max-width:720px){section{grid-template-columns:repeat(2,minmax(0,1fr))}section div{padding:12px}body{padding:18px 4vw}nav{gap:6px}}
@media print{nav{display:none}article{overflow:visible}tr{break-inside:avoid}*{print-color-adjust:exact}}
</style>
<header><mark>✓</mark><b>CrownCheck</b><span>POLYGON QA &nbsp; / &nbsp; v0.2.1</span></header>
<h1>Tree crown review</h1><section>$stats</section>
<p>Flags can overlap. Total flagged counts each crown once. In QGIS, filter review.gpkg with <code>cc_review = 1</code>.</p>
<h2>Geometry checks</h2>
<p>Small under $area m². Slivers up to $sliver m² with aspect ratio ≥ $ratio. $limits. Unusable geometries are excluded from measurements.</p>
<nav hidden><select aria-label="Review reason" id="reason"><option value="">All reasons</option><option value="geometry">Geometry issues</option><option value="overlap">Overlap</option><option value="small">Small</option><option value="sliver">Sliver</option><option value="outlier">Area outlier</option></select>
<input type="search" id="lookup" aria-label="Exact crown ID" placeholder="Crown ID" inputmode="numeric"><button>Reset</button><output aria-live="polite"></output></nav>
<article><table><thead><tr><th>ID</th><th>Review reason</th><th>Area (m²)</th><th>Circularity</th><th>Aspect</th><th>Solidity</th></tr></thead><tbody id="records">$details</tbody></table></article>
<p>Filters cover $count of $total flagged rows. See quality.csv for all measurements.</p>
<h2>Cross-tile pairs</h2><p>At least $threshold of the smaller footprint overlaps. IoU measures overlap relative to the union. Each sketch uses its own scale.</p>
<article><table><thead><tr><th>Footprints</th><th>IDs</th><th>Coverage</th><th>IoU</th></tr></thead><tbody>$pairs</tbody></table></article>
<p>Showing $shown of $n pairs independently of the filters. Verify candidates against imagery before editing. All pairs are in pairs.csv.</p>
<script>
const bar=document.querySelector('nav'), reason=bar.querySelector('select'), field=bar.querySelector('input');
const rows=Array.from(document.querySelectorAll('#records tr'));
function refresh(){
  let count=0;
  for(const row of rows){
    row.hidden=(reason.value && !row.dataset.tags.split(' ').includes(reason.value)) ||
      (field.value.trim() && row.cells[0].textContent!==field.value.trim()) || false;
    if(!row.hidden) count++;
  }
  bar.querySelector('output').textContent=count ? count+' of '+rows.length+' visible' : 'No matching crowns';
}
bar.hidden=false;
reason.onchange=field.oninput=refresh;
bar.querySelector('button').onclick=()=>{reason.value=field.value='';refresh()};
refresh();
</script></html>""")
