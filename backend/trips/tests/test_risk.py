from django.test import SimpleTestCase

from trips.risk import HIGH, LOW, MODERATE, NO_TRAVEL, SEVERE, checkpoint_risk


def level(wind=0, rain=0, snow=0, load=20_000):
    return checkpoint_risk(wind, rain, snow, load)[0]


class WindTests(SimpleTestCase):
    def test_thresholds(self):
        cases = [
            (24.9, LOW),
            (25, MODERATE),
            (34.9, MODERATE),
            (35, HIGH),
            (45, SEVERE),
            (54.9, SEVERE),
            (55, NO_TRAVEL),
        ]
        for wind, expected in cases:
            with self.subTest(wind=wind):
                self.assertEqual(level(wind=wind), expected)

    def test_load_rules(self):
        self.assertEqual(level(wind=60, load=1_000), NO_TRAVEL)  # >= 55 mph, any load
        self.assertEqual(level(wind=50, load=30_000), SEVERE)  # not more than 30,000 lb
        self.assertEqual(level(wind=50, load=30_001), NO_TRAVEL)
        self.assertEqual(level(wind=40, load=40_000), HIGH)  # not more than 40,000 lb
        self.assertEqual(level(wind=40, load=40_001), SEVERE)
        self.assertEqual(level(wind=30, load=80_000), MODERATE)  # load rules don't touch moderate wind


class RainAndSnowTests(SimpleTestCase):
    def test_rain(self):
        cases = [(0.09, LOW), (0.10, MODERATE), (0.25, HIGH), (0.50, SEVERE), (1.00, SEVERE), (1.01, NO_TRAVEL)]
        for rain, expected in cases:
            with self.subTest(rain=rain):
                self.assertEqual(level(rain=rain), expected)

    def test_snow(self):
        cases = [(0.4, LOW), (0.5, MODERATE), (1.0, HIGH), (2.0, SEVERE), (3.0, SEVERE), (3.1, NO_TRAVEL)]
        for snow, expected in cases:
            with self.subTest(snow=snow):
                self.assertEqual(level(snow=snow), expected)

    def test_worst_condition_wins_and_is_named(self):
        self.assertEqual(checkpoint_risk(30, 0.3, 0, 20_000), (HIGH, ["rain"]))
        self.assertEqual(checkpoint_risk(5, 0, 0, 20_000), (LOW, []))
