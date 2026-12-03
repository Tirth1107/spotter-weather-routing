from datetime import UTC

from rest_framework import serializers


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=200)
    lat = serializers.FloatField(min_value=18, max_value=72)
    lon = serializers.FloatField(min_value=-180, max_value=-60)


class TripRequestSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure = serializers.DateTimeField()
    load_lbs = serializers.IntegerField(min_value=0, max_value=200_000)
    checkpoint_miles = serializers.ChoiceField(choices=[10, 25, 50], default=25)

    def validate_departure(self, value):
        # Times without an offset are read as UTC; the frontend always sends the offset.
        return value.astimezone(UTC)

    def validate(self, data):
        origin, destination = data["origin"], data["destination"]
        if (origin["lat"], origin["lon"]) == (destination["lat"], destination["lon"]):
            raise serializers.ValidationError("Origin and destination are the same place.")
        return data
