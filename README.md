# permafrost-map

Plot [Circumpolar.ai](https://circumpolar.ai) permafrost data on an interactive map. Give it a coordinate (or several), and it queries the public Permafrost API and writes a self-contained HTML map with a colored marker per location.

No third-party packages. Just Python 3 and the standard library.

![zones legend: continuous, discontinuous, sporadic, isolated, none](https://img.shields.io/badge/zones-continuous%20%E2%86%92%20none-blue)

## Get an API key

Grab a free key at **https://circumpolar.ai/dashboard** and export it:

```bash
export CPOL_API_KEY=cpol_your_key
```

## Use it

```bash
# A single location (Fairbanks, AK)
python3 permafrost_map.py 64.84,-147.72

# Several at once
python3 permafrost_map.py 71.29,-156.79 68.36,-133.72 61.22,-149.90

# No arguments runs a built-in tour of Arctic reference locations
python3 permafrost_map.py
```

It writes `permafrost-map.html` and opens it in your browser. Pass `-o name.html` to change the output file, or `--no-open` to skip launching the browser.

## What you get

Each marker is colored by permafrost zone and its popup shows the API's full reading:

| Zone | Meaning |
|---|---|
| 🟣 continuous | permafrost nearly everywhere |
| 🔴 discontinuous | permafrost in 50–90% of the area |
| 🟠 sporadic | permafrost in 10–50% of the area |
| 🟡 isolated | permafrost in under 10% of the area |
| 🟢 none | no permafrost |

Popups include the risk score, mean annual ground temperature, and active layer thickness, each with a confidence range.

## API

This is a thin client over a single endpoint:

```
GET https://circumpolar.ai/api/v1/permafrost?lat=<lat>&lng=<lng>
Authorization: Bearer <CPOL_API_KEY>
```

Full reference: https://circumpolar.ai/docs/api/permafrost

## License

MIT
