"""
Weather risk levels from the assessment's rules.

Each condition is checked against its thresholds; the checkpoint gets the worst level.
A value on a boundary goes to the higher level (25 mph wind is Moderate, 0.25 in/hr rain is High),
except the top Rain and Snow levels, which the table defines as "more than".
"""

LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = range(5)
LEVEL_NAMES = ["Low", "Moderate", "High", "Severe", "No Travel"]

WIND_MPH = [25, 35, 45, 55]  # Moderate, High, Severe, No Travel start here (inclusive)
RAIN_IN_PER_HR = [0.10, 0.25, 0.50]  # inclusive; No Travel is > 1.00
SNOW_IN_PER_HR = [0.5, 1.0, 2.0]  # inclusive; No Travel is > 3.0


def level_from_thresholds(value, thresholds, no_travel_above=None):
    if no_travel_above is not None and value > no_travel_above:
        return NO_TRAVEL
    return sum(value >= limit for limit in thresholds)


def wind_level(wind_mph, load_lbs):
    level = level_from_thresholds(wind_mph, WIND_MPH)
    # Load rules: heavy trucks are pushed around more by side winds.
    if level == SEVERE and load_lbs > 30_000:
        return NO_TRAVEL
    if level == HIGH and load_lbs > 40_000:
        return SEVERE
    return level


def checkpoint_risk(wind_mph, rain_in, snow_in, load_lbs):
    """Returns (level, reasons) where reasons lists what caused the level."""
    levels = {
        "wind": wind_level(wind_mph, load_lbs),
        "rain": level_from_thresholds(rain_in, RAIN_IN_PER_HR, no_travel_above=1.00),
        "snow": level_from_thresholds(snow_in, SNOW_IN_PER_HR, no_travel_above=3.0),
    }
    worst = max(levels.values())
    reasons = [name for name, level in levels.items() if level == worst and worst > LOW]
    return worst, reasons
