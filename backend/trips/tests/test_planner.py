from datetime import UTC, datetime

from django.test import SimpleTestCase

from trips.planner import make_checkpoints, recommendation_key, summarize


def straight_route(miles=100, mph=50):
    # 101 points, one per mile, heading north from (40, -100).
    points = [[40 + i / 69, -100] for i in range(miles + 1)]
    return {
        "points": points,
        "miles": [float(i) for i in range(miles + 1)],
        "hours": [i / mph for i in range(miles + 1)],
    }


def option(no_travel=0, severe=0, high=0, average=0.0, hours=10.0):
    miles = {"Low": 0, "Moderate": 0, "High": high, "Severe": severe, "No Travel": no_travel}
    return {"summary": {"miles_by_level": miles, "average_risk": average, "duration_hours": hours}}


class CheckpointTests(SimpleTestCase):
    def test_spacing_and_eta(self):
        departure = datetime(2026, 12, 5, 8, tzinfo=UTC)
        checkpoints = make_checkpoints(straight_route(100, mph=50), 25, departure)
        self.assertEqual([cp["mile"] for cp in checkpoints], [0, 25, 50, 75, 100])
        self.assertEqual(checkpoints[2]["eta"], datetime(2026, 12, 5, 9, tzinfo=UTC))  # 50 mi at 50 mph
        self.assertEqual(sum(cp["covers_miles"] for cp in checkpoints), 100)

    def test_last_checkpoint_at_destination(self):
        checkpoints = make_checkpoints(straight_route(60), 25, datetime.now(UTC))
        self.assertEqual([cp["mile"] for cp in checkpoints], [0, 25, 50, 60])

    def test_summary_counts_miles_per_level(self):
        route = straight_route(100)
        checkpoints = make_checkpoints(route, 50, datetime.now(UTC))
        for cp, lvl in zip(checkpoints, [0, 3, 0]):
            cp["level"] = lvl
        summary = summarize(checkpoints, route)
        self.assertEqual(summary["miles_by_level"]["Severe"], 50)
        self.assertEqual(summary["average_risk"], 1.5)
        self.assertEqual(summary["worst_level"], "Severe")


class RecommendationTests(SimpleTestCase):
    def pick(self, *options):
        return min(options, key=recommendation_key)

    def test_order_of_preference(self):
        a, b = option(severe=10, hours=5), option(severe=0, high=200, hours=20)
        self.assertIs(self.pick(a, b), b)  # fewer severe miles beats everything below it
        a, b = option(high=50, average=0.1), option(high=10, average=2.0)
        self.assertIs(self.pick(a, b), b)  # then fewer high miles
        a, b = option(average=0.5, hours=5), option(average=0.2, hours=9)
        self.assertIs(self.pick(a, b), b)  # then lower average risk
        a, b = option(hours=12), option(hours=11)
        self.assertIs(self.pick(a, b), b)  # then the faster one

    def test_tiny_average_risk_difference_does_not_beat_time(self):
        a, b = option(average=0.03, hours=50), option(average=0.0, hours=55)
        self.assertIs(self.pick(a, b), a)

    def test_no_travel_miles_count_first(self):
        a, b = option(no_travel=5), option(severe=300)
        self.assertIs(self.pick(a, b), b)
