# Weather-Aware Truck Routing

A React + Django app that helps a truck driver pick the safest route. You enter origin,
destination, departure time and load weight; it builds 3 routes, checks the forecast at every
checkpoint for the time the truck will actually be there, scores the risk with the given
risk/load rules, and recommends a route. Everything is shown on a map, with a weather heatmap
along the corridor and a 0–48 hour slider.

## Run locally

Backend (Python 3.12+):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver
```

Frontend (Node 20+), in another terminal:

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, /api is proxied to Django on :8000
```

Tests: `cd backend && python manage.py test`

### Docker (what runs in production)

```bash
docker build -t weather-routing .
docker run -p 8000:8000 -e DJANGO_ALLOWED_HOSTS=localhost weather-routing
```

One container: Node builds the React app, Django serves it (WhiteNoise) together with the API
(gunicorn). Settings come from environment variables: `DJANGO_SECRET_KEY`,
`DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, and optionally `OSRM_URL`,
`OPEN_METEO_URL`, `PHOTON_URL`, `WEATHER_GRID_DEG`.

## Services used (all free, no API keys)

| What | Service |
|---|---|
| Place search | Photon (OpenStreetMap), limited to the USA |
| Routes | OSRM public server |
| Weather | Open-Meteo hourly forecast (wind mph, rain and snowfall in/hr) |
| Map tiles | Esri World Street Map |

## How it works

`backend/trips/`

1. **Routes** (`routing.py`). One OSRM request with `alternatives=3`. The public server
   returns at most 2, so if we have fewer than 3 we ask for a route through a point to the
   side of the main route's midpoint (one or two extra requests). Duplicates are dropped.
   OSRM's car speeds are capped at 65 mph, since a loaded truck can't drive faster.
2. **Checkpoints** (`planner.py`). Every 10, 25 or 50 miles along each route, plus the
   destination. Each checkpoint's ETA comes from the per-segment travel times OSRM returns.
3. **Weather** (`weather.py`). Checkpoints and heatmap cells are snapped to a 0.6° grid
   (~40 miles), all fetched in a few batched Open-Meteo requests and cached for 30 minutes.
   Each checkpoint uses the forecast hour closest to its ETA. The grid keeps a coast-to-coast
   trip inside Open-Meteo's free limit (600 locations a minute); with a paid or self-hosted
   Open-Meteo, set `WEATHER_GRID_DEG=0.25` for finer detail.
4. **Risk** (`risk.py`). Wind, rain and snow are each graded with the assessment table; the
   checkpoint gets the worst one. Load rules: ≥55 mph is No Travel for any load; 45–54 mph is
   No Travel above 30,000 lb; 35–44 mph is Severe above 40,000 lb. Values on a boundary go to
   the higher level (25 mph is Moderate), except Rain > 1.00 and Snow > 3.0, which the table
   says are strictly greater.
5. **Recommendation** (`planner.py`). Each checkpoint's level counts for the miles up to the
   next checkpoint. Routes are compared by fewest No Travel miles, then Severe miles, then High
   miles, then lowest average risk (mile-weighted, compared to one decimal), then shortest
   time. No Travel comes first because it is worse than Severe. Comparing average risk to one
   decimal stops a 0.03 vs 0.00 difference from beating several hours of driving.
6. **Heatmap**. A band of grid cells along all three routes (the route plus 40 miles either
   side). For each hour 0–48 after departure the backend sends every cell's risk level for the
   given load.

`frontend/src/`

- `TripForm` and `PlaceInput`: the inputs, with place suggestions as you type.
- `RouteCards`: the three routes with time, distance, average risk and a bar of miles per level.
- `TripMap`: the selected route is colored by risk between checkpoints. Hovering a checkpoint
  shows its ETA, wind, gusts, rain, snow and why it got its level. The other routes are dashed;
  click one to select it. A truck marker shows where the truck is at the slider's hour.
- `HeatLayer`: each grid cell is a rectangle on its own canvas pane, blurred with CSS so it
  reads as a heatmap. The cells are created once per trip and only recolored when the slider
  moves, so scrubbing through 48 hours stays smooth. (A density heatmap plugin was avoided on
  purpose: it adds overlapping points together, so a cluster of calm cells would look risky.)

## Assumptions and limits

- Departure must be within the next 7 days (forecast quality drops after that).
- Wind level uses sustained wind as the table says; gusts are shown but not scored.
- Weather is per ~40-mile grid cell, because of the free API limit (see above).
- Times are shown in the browser's time zone.
- If many people plan long trips in the same minute, Open-Meteo's free tier can refuse requests.
  The app says so and asks to try again in a minute.
