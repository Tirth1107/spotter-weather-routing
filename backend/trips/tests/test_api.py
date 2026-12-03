from datetime import UTC, datetime, timedelta
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from trips.geo import snap


def fake_routes(origin, destination):
    routes = []
    for number, mph in enumerate([60, 55, 50]):
        points = [[40 + i / 69, -100 + number * 0.5] for i in range(201)]
        routes.append(
            {"points": points, "miles": [float(i) for i in range(201)], "hours": [i / mph for i in range(201)]}
        )
    return routes


def fake_forecasts(points, start, end):
    """Calm weather everywhere except a windy band on the first route."""
    hours = int((end - start).total_seconds() // 3600) + 1
    times = [(start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(hours)]
    windy_lon = snap(-100, 0.6)
    return {
        p: {t: {"wind": 50 if p[1] == windy_lon else 5, "gust": 60, "rain": 0, "snow": 0} for t in times}
        for p in points
    }


@override_settings(ALLOWED_HOSTS=["testserver"])
@mock.patch("trips.planner.get_forecasts", side_effect=fake_forecasts)
@mock.patch("trips.planner.get_three_routes", side_effect=fake_routes)
class PlanApiTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def post(self, **changes):
        body = {
            "origin": {"label": "A", "lat": 40, "lon": -100},
            "destination": {"label": "B", "lat": 43, "lon": -100},
            "departure": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
            "load_lbs": 35_000,
            "checkpoint_miles": 25,
            **changes,
        }
        return self.client.post("/api/plan/", body, content_type="application/json")

    def test_three_routes_with_a_recommendation(self, routes, forecasts):
        response = self.post()
        self.assertEqual(response.status_code, 200, response.content)
        data = response.json()
        self.assertEqual(len(data["routes"]), 3)
        recommended = [r for r in data["routes"] if r["recommended"]]
        self.assertEqual(len(recommended), 1)
        self.assertNotEqual(recommended[0]["id"], 1)  # route 1 is fast but windy (No Travel at 35,000 lb)
        self.assertEqual(data["routes"][0]["summary"]["worst_level"], "No Travel")
        self.assertEqual(len(data["heatmap"]), 49)
        self.assertEqual(len(data["routes"][1]["checkpoints"]), 9)  # 0, 25, ... 200 miles

    def test_light_load_is_only_severe(self, routes, forecasts):
        data = self.post(load_lbs=20_000).json()
        self.assertEqual(data["routes"][0]["summary"]["worst_level"], "Severe")

    def test_validation(self, routes, forecasts):
        self.assertEqual(self.post(checkpoint_miles=30).status_code, 400)
        self.assertEqual(self.post(load_lbs=-5).status_code, 400)
        self.assertEqual(self.post(departure="2020-01-01T00:00:00Z").status_code, 400)
        self.assertEqual(self.post(origin={"label": "London", "lat": 51.5, "lon": -0.1}).status_code, 400)
