from datetime import UTC, datetime, timedelta

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .geocoding import GeocodingError, search_places
from .planner import PlanningError, plan_trip
from .routing import RoutingError
from .serializers import TripRequestSerializer
from .weather import WeatherError

MAX_DAYS_AHEAD = 7  # forecasts get unreliable (and Open-Meteo stops at 16 days)


@api_view(["GET"])
def places(request):
    try:
        return Response(search_places(request.query_params.get("q", "")))
    except GeocodingError as e:
        return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)


@api_view(["POST"])
def plan(request):
    trip = TripRequestSerializer(data=request.data)
    trip.is_valid(raise_exception=True)
    data = trip.validated_data

    now = datetime.now(UTC)
    if not now - timedelta(hours=1) <= data["departure"] <= now + timedelta(days=MAX_DAYS_AHEAD):
        return Response(
            {"departure": [f"Pick a departure between now and {MAX_DAYS_AHEAD} days from now."]},
            status=status.HTTP_400_BAD_REQUEST,
        )

    origin, destination = data["origin"], data["destination"]
    try:
        result = plan_trip(
            origin=(origin["lat"], origin["lon"]),
            destination=(destination["lat"], destination["lon"]),
            departure=data["departure"],
            load_lbs=data["load_lbs"],
            every_miles=data["checkpoint_miles"],
        )
    except (RoutingError, WeatherError) as e:
        return Response({"error": str(e)}, status=status.HTTP_502_BAD_GATEWAY)
    except PlanningError as e:
        return Response({"error": str(e)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

    return Response({"departure": data["departure"], "load_lbs": data["load_lbs"], **result})
