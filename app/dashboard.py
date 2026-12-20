"""Polished, self-contained HTML dashboard (no external assets needed).

Renders an SVG coordinate map of the sample Hyderabad landmarks, a
pass/fail donut, a pass-rate trend chart, recent runs, and the latest
validation results. Works offline; buttons call the REST API.
"""

from __future__ import annotations

import html
import math

LAYER_COLORS = {"landmarks": "#00e5ff", "water": "#4da3ff", "roads": "#ffb703", "parks": "#7ee787"}


def _svg_map(points: list[dict], routes: list[dict], width: int = 640, height: int = 420) -> str:
    if not points:
        return "<p>No placemarks to plot.</p>"
    lons = [p["coordinates"][0] for p in points]
    lats = [p["coordinates"][1] for p in points]
    pad_lon = max((max(lons) - min(lons)) * 0.18, 0.01)
    pad_lat = max((max(lats) - min(lats)) * 0.18, 0.01)
    min_lon, max_lon = min(lons) - pad_lon, max(lons) + pad_lon
    min_lat, max_lat = min(lats) - pad_lat, max(lats) + pad_lat

    def xy(lon: float, lat: float) -> tuple[float, float]:
        x = 30 + (lon - min_lon) / (max_lon - min_lon) * (width - 60)
        y = height - 30 - (lat - min_lat) / (max_lat - min_lat) * (height - 60)
        return round(x, 1), round(y, 1)

    parts = [f'<svg viewBox="0 0 {width} {height}" class="map" role="img" aria-label="Hyderabad landmark map">']
    for i in range(9):  # graticule
        x = 30 + i * (width - 60) / 8
        y = 30 + i * (height - 60) / 8
        parts.append(f'<line x1="{x}" y1="20" x2="{x}" y2="{height-20}" class="grid"/>')
        parts.append(f'<line x1="20" y1="{y}" x2="{width-20}" y2="{y}" class="grid"/>')
    for route in routes:
        coords = route.get("coordinates") or []
        if len(coords) >= 2:
            pts = " ".join(f"{xy(c[0], c[1])[0]},{xy(c[0], c[1])[1]}" for c in coords)
            parts.append(f'<polyline points="{pts}" class="route"/>')
    for p in points:
        x, y = xy(*p["coordinates"])
        color = LAYER_COLORS.get(str(p.get("layer")), "#ffffff")
        name = html.escape(str(p["name"]))
        parts.append(
            f'<g class="pin"><circle cx="{x}" cy="{y}" r="17" fill="{color}" opacity="0.18"/>'
            f'<circle cx="{x}" cy="{y}" r="7" fill="{color}" stroke="#fff" stroke-width="2"/>'
            f'<text x="{x+12}" y="{y+4}">{name}</text>'
            f'<title>{name} ({p["coordinates"][0]}, {p["coordinates"][1]})</title></g>'
        )
    parts.append(
        f'<text x="30" y="{height-8}" class="axis">lon {min_lon:.3f} → {max_lon:.3f}</text>'
        f'<text x="{width-170}" y="24" class="axis">lat {min_lat:.3f} → {max_lat:.3f}</text></svg>'
    )
    return "".join(parts)


def _donut(passed: int, total: int) -> str:
    pct = round(100 * passed / total, 1) if total else 0.0
    r, c = 62, 2 * math.pi * 62
    filled = c * pct / 100
    return (
        f'<svg viewBox="0 0 160 160" class="donut"><circle cx="80" cy="80" r="{r}" class="track"/>'
        f'<circle cx="80" cy="80" r="{r}" class="fill" stroke-dasharray="{filled:.1f} {c:.1f}"/>'
        f'<text x="80" y="76" class="donut-num">{pct}%</text>'
        f'<text x="80" y="98" class="donut-label">checks passed</text></svg>'
    )


def _trend(runs: list) -> str:
    if not runs:
        return "<p>No runs yet.</p>"
    bars = []
    for run in reversed(runs):
        pct = round(100 * run.passed / run.total) if run.total else 0
        bars.append(
            f'<div class="bar-wrap" title="{html.escape(run.name)}: {run.passed}/{run.total}">'
            f'<div class="bar" style="height:{max(pct, 4)}%"></div><span>{pct}%</span></div>'
        )
    return f'<div class="trend">{"".join(bars)}</div>'


def render_dashboard(app_name: str, runs: list, landmarks: dict, validation: dict) -> str:
    total_checks = sum(r.total for r in runs)
    passed_checks = sum(r.passed for r in runs)
    points = landmarks.get("named_points", [])
    routes = landmarks.get("routes_with_coordinates", [])
    rows = "".join(
        f"<tr><td>{html.escape(r.name)}</td><td><span class='badge {r.status}'>{r.status}</span></td>"
        f"<td>{r.passed}/{r.total}</td>"
        f"<td>{r.created_at.strftime('%Y-%m-%d %H:%M UTC') if r.created_at else ''}</td>"
        f"<td><a href='/runs/{r.id}/report.html'>HTML report</a> · "
        f"<a href='/runs/{r.id}/report.json'>JSON</a></td></tr>"
        for r in runs
    ) or "<tr><td colspan='5'>No runs yet — run the sample suite or seed demo data.</td></tr>"
    checks = "".join(
        f"<li class='{'ok' if c['passed'] else 'bad'}'>{'✅' if c['passed'] else '❌'} "
        f"<strong>{html.escape(c['name'])}</strong><span>{html.escape(c['detail'])}</span></li>"
        for c in validation.get("checks", [])
    )
    distances = validation.get("summary", {}).get("distances_km", [])
    dist_rows = "".join(
        f"<tr><td>{html.escape(d['from'])}</td><td>{html.escape(d['to'])}</td>"
        f"<td>{d['distance_km']} km</td></tr>" for d in distances
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(app_name)}</title><style>
*{{box-sizing:border-box}}body{{margin:0;font-family:Inter,system-ui,sans-serif;background:#071122;color:#e8f2fb}}
header{{padding:2rem clamp(1rem,4vw,3rem) 1rem;background:linear-gradient(120deg,#071122,#0b3552)}}
h1{{margin:.2rem 0;font-size:clamp(1.8rem,4vw,3rem)}}h1 span{{color:#00e5ff}}.sub{{color:#a9c6de;max-width:900px}}
.pill{{display:inline-block;border:1px solid #00e5ff66;color:#9beaff;border-radius:999px;padding:.3rem .8rem;font-size:.82rem;letter-spacing:.08em}}
main{{padding:1rem clamp(1rem,4vw,3rem) 3rem;display:grid;gap:1rem}}
.grid2{{display:grid;grid-template-columns:1.6fr 1fr;gap:1rem}}@media(max-width:900px){{.grid2{{grid-template-columns:1fr}}}}
.card{{background:#0c1d33;border:1px solid #1d3a5c;border-radius:18px;padding:1.2rem;box-shadow:0 12px 32px #0006}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:1rem}}
.num{{font-size:2.2rem;font-weight:800;color:#00e5ff}}.label{{color:#a9c6de}}
.map{{width:100%;height:auto;background:#081a30;border-radius:14px}}.grid{{stroke:#7ec8ff22}}.route{{fill:none;stroke:#ffb703;stroke-width:4;stroke-linejoin:round}}
.pin text{{fill:#e8f2fb;font-size:14px;font-weight:600}}.axis{{fill:#7fa6c4;font-size:12px}}
.donut{{width:170px}}.donut circle{{fill:none;stroke-width:16}}.track{{stroke:#1d3a5c}}
.fill{{stroke:#2ee66b;stroke-linecap:round;transform:rotate(-90deg);transform-origin:center}}
.donut-num{{fill:#fff;font-size:30px;font-weight:800;text-anchor:middle}}.donut-label{{fill:#a9c6de;font-size:12px;text-anchor:middle}}
.trend{{display:flex;align-items:flex-end;gap:.6rem;height:150px;border-bottom:1px solid #1d3a5c;padding-top:1rem}}
.bar-wrap{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;gap:.35rem;color:#a9c6de;font-size:.8rem}}
.bar{{width:100%;max-width:52px;background:linear-gradient(#00e5ff,#0077b6);border-radius:8px 8px 0 0}}
table{{width:100%;border-collapse:collapse}}th,td{{text-align:left;padding:.6rem;border-bottom:1px solid #1d3a5c}}a{{color:#00e5ff}}
.badge{{color:#fff;border-radius:999px;padding:.15rem .65rem}}.badge.passed{{background:#137333}}.badge.failed{{background:#b3261e}}
ul.checks{{list-style:none;padding:0;margin:0;display:grid;gap:.55rem}}ul.checks li{{display:grid;gap:.15rem;background:#081a30;border-radius:12px;padding:.7rem .9rem}}
ul.checks span{{color:#a9c6de;font-size:.92rem}}button{{background:#00b4d8;color:#04263b;border:0;border-radius:999px;padding:.75rem 1.3rem;font-weight:800;cursor:pointer}}
button.secondary{{background:transparent;color:#9beaff;border:1px solid #00b4d8}}.actions{{display:flex;gap:.7rem;flex-wrap:wrap;margin-top:1rem}}
code{{background:#081a30;padding:.15rem .4rem;border-radius:6px}}
</style></head><body>
<header><span class="pill">PYTHON • GEOSPATIAL AUTOMATION • AI/ML</span>
<h1>GeoVision <span>Automation Framework</span></h1>
<p class="sub">Interactive dashboard with sample Hyderabad landmark data: placemark map, validation
results, Haversine distances, route lengths, test-run charts and downloadable reports.
API docs at <a href="/docs">/docs</a>.</p>
<div class="actions"><button onclick="runSuite()">▶ Run sample suite</button>
<button class="secondary" onclick="seed()">Seed demo runs</button></div></header>
<main>
<section class="stats">
<div class="card"><div class="num">{len(runs)}</div><div class="label">recent runs</div></div>
<div class="card"><div class="num">{passed_checks}/{total_checks}</div><div class="label">checks passed</div></div>
<div class="card"><div class="num">{len(points)}</div><div class="label">named placemarks</div></div>
<div class="card"><div class="num">{len(validation.get('checks', []))}</div><div class="label">GeoJSON checks</div></div>
</section>
<section class="grid2"><div class="card"><h2>🗺️ Hyderabad placemarks (sample data)</h2>{_svg_map(points, routes)}</div>
<div class="card"><h2>Pass rate</h2>{_donut(passed_checks, total_checks)}<h3>Run trend</h3>{_trend(runs)}</div></section>
<section class="grid2"><div class="card"><h2>Validation results — sample GeoJSON</h2><ul class="checks">{checks}</ul></div>
<div class="card"><h2>Placemark distances (Haversine)</h2><table><tr><th>From</th><th>To</th><th>Distance</th></tr>{dist_rows}</table></div></section>
<section class="card"><h2>Recent test runs</h2><table><tr><th>Run</th><th>Status</th><th>Result</th><th>When</th><th>Report</th></tr>{rows}</table>
<p>Try it: <code>curl -X POST http://localhost:8000/runs -H "Content-Type: application/json" -d '{{}}'</code></p></section>
</main><script>
async function runSuite(){{await fetch('/runs',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:'{{}}'}});location.reload();}}
async function seed(){{await fetch('/demo/seed',{{method:'POST'}});location.reload();}}
</script></body></html>"""
