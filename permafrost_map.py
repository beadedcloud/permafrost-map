#!/usr/bin/env python3
"""
Plot Circumpolar.ai permafrost data on an interactive map.

Queries the public Permafrost API for one or more locations and writes a
self-contained HTML map (Leaflet) with a colored marker per location. No
third-party Python packages required, only the standard library.

Get a free API key: https://circumpolar.ai/dashboard
API docs:           https://circumpolar.ai/docs/api/permafrost

Usage:
    export CPOL_API_KEY=cpol_your_key

    # one or more "lat,lng" pairs
    python3 permafrost_map.py 64.84,-147.72 71.29,-156.79

    # no arguments runs a built-in tour of Arctic reference locations
    python3 permafrost_map.py
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

BASE_URL = os.environ.get("BASE_URL", "https://circumpolar.ai").rstrip("/")
ENDPOINT = f"{BASE_URL}/api/v1/permafrost"

DEMO_LOCATIONS = [
    ("Utqiagvik (Barrow), AK", 71.29, -156.79),
    ("Deadhorse, AK", 70.20, -148.46),
    ("Fairbanks, AK", 64.84, -147.72),
    ("Inuvik, NT", 68.36, -133.72),
    ("Whitehorse, YT", 60.72, -135.05),
    ("Anchorage, AK", 61.22, -149.90),
]

ZONE_COLORS = {
    "continuous": "#6b21a8",
    "discontinuous": "#dc2626",
    "sporadic": "#f59e0b",
    "isolated": "#fcd34d",
    "none": "#16a34a",
}


def query(api_key, lat, lng):
    url = f"{ENDPOINT}?lat={lat}&lng={lng}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def parse_pairs(values):
    out = []
    for v in values:
        try:
            lat_s, lng_s = v.split(",")
            out.append((v, float(lat_s), float(lng_s)))
        except ValueError:
            print(f"skipping bad coordinate '{v}' (expected lat,lng)", file=sys.stderr)
    return out


def collect(api_key, locations):
    points = []
    for name, lat, lng in locations:
        try:
            data = query(api_key, lat, lng)
        except urllib.error.HTTPError as e:
            print(f"  {name}: HTTP {e.code} {e.read().decode()}", file=sys.stderr)
            continue
        except Exception as e:
            print(f"  {name}: {e}", file=sys.stderr)
            continue

        zone = data.get("zone", "none")
        points.append({
            "name": name,
            "lat": lat,
            "lng": lng,
            "zone": zone,
            "color": ZONE_COLORS.get(zone, "#64748b"),
            "data": data,
        })
        risk_label = (data.get("risk") or {}).get("label")
        label = zone if not risk_label else f"{zone} (risk {risk_label})"
        print(f"  {name}: {label}")
    return points


def estimate_of(obj):
    return obj.get("estimate") if isinstance(obj, dict) else None


def ground_temp(magt):
    if not isinstance(magt, dict):
        return None, None
    top = magt.get("at_top_of_permafrost")
    if estimate_of(top) is not None:
        return top["estimate"], "top of permafrost"
    for key, label in (("at_1m", "1 m"), ("at_0_5m", "0.5 m"), ("at_2m", "2 m")):
        level = magt.get(key)
        if estimate_of(level) is not None:
            return level["estimate"], label
    return None, None


def popup_html(p):
    d = p["data"]
    rows = [f"<b>{p['name']}</b>", f"Zone: {p['zone']}"]

    risk = d.get("risk")
    if risk:
        conf = round((risk.get("confidence") or 0) * 100)
        rows.append(f"Risk: {risk.get('label', '?')} (score {risk.get('score', '?')}, {conf}% conf)")

    maat = estimate_of(d.get("mean_annual_air_temperature_c"))
    if maat is not None:
        rows.append(f"Air temp: {maat} °C")

    temp, depth = ground_temp(d.get("mean_annual_ground_temperature_c"))
    if temp is not None:
        rows.append(f"Ground temp ({depth}): {temp} °C")

    alt = estimate_of(d.get("active_layer_thickness_m"))
    if alt is not None:
        rows.append(f"Active layer: {alt} m")

    talik = estimate_of(d.get("talik_thickness_m"))
    if talik:
        rows.append(f"Talik: {talik} m")

    return "<br>".join(rows)


def render(points, out_path):
    markers = [
        {
            "lat": p["lat"],
            "lng": p["lng"],
            "color": p["color"],
            "popup": popup_html(p),
        }
        for p in points
    ]
    legend = "".join(
        f'<div><span style="background:{c}"></span>{z}</div>'
        for z, c in ZONE_COLORS.items()
    )
    html = HTML_TEMPLATE.replace("__MARKERS__", json.dumps(markers)).replace(
        "__LEGEND__", legend
    )
    out_path.write_text(html, encoding="utf-8")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Permafrost map — Circumpolar.ai</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
  body { margin: 0; font: 14px system-ui, sans-serif; }
  #map { height: 100vh; }
  .legend { position: absolute; bottom: 20px; right: 12px; z-index: 1000;
    background: #fff; padding: 10px 12px; border-radius: 8px;
    box-shadow: 0 1px 6px rgba(0,0,0,.3); }
  .legend div { display: flex; align-items: center; gap: 8px; text-transform: capitalize; }
  .legend span { width: 14px; height: 14px; border-radius: 50%; display: inline-block; }
  .credit { position: absolute; top: 12px; left: 52px; z-index: 1000;
    background: #fff; padding: 6px 10px; border-radius: 8px;
    box-shadow: 0 1px 6px rgba(0,0,0,.3); font-weight: 600; }
</style>
</head>
<body>
<div id="map"></div>
<div class="credit">Permafrost data: Circumpolar.ai</div>
<div class="legend">__LEGEND__</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
  const markers = __MARKERS__;
  const map = L.map("map");
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap", maxZoom: 12
  }).addTo(map);
  const bounds = [];
  for (const m of markers) {
    L.circleMarker([m.lat, m.lng], {
      radius: 9, color: "#1f2937", weight: 1,
      fillColor: m.color, fillOpacity: 0.9
    }).addTo(map).bindPopup(m.popup);
    bounds.push([m.lat, m.lng]);
  }
  if (bounds.length === 1) map.setView(bounds[0], 6);
  else if (bounds.length) map.fitBounds(bounds, { padding: [50, 50] });
  else map.setView([66, -150], 3);
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Plot permafrost data on a map.")
    parser.add_argument("coords", nargs="*", help='locations as "lat,lng"')
    parser.add_argument("-o", "--output", default="permafrost-map.html")
    parser.add_argument("--no-open", action="store_true", help="do not open the map in a browser")
    args = parser.parse_args()

    api_key = os.environ.get("CPOL_API_KEY", "")
    if not api_key:
        print("Set CPOL_API_KEY. Get a free key at https://circumpolar.ai/dashboard", file=sys.stderr)
        sys.exit(1)

    if args.coords:
        locations = parse_pairs(args.coords)
    else:
        print("no coordinates given, running the Arctic demo tour")
        locations = DEMO_LOCATIONS

    if not locations:
        print("no valid locations to query", file=sys.stderr)
        sys.exit(1)

    print(f"querying {len(locations)} location(s) against {ENDPOINT}")
    points = collect(api_key, locations)
    if not points:
        print("no results, nothing to plot", file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.output).resolve()
    render(points, out_path)
    print(f"wrote {out_path} ({len(points)} markers)")
    if not args.no_open:
        webbrowser.open(out_path.as_uri())


if __name__ == "__main__":
    main()
