from rest_framework import serializers


class HealthChecksSerializer(serializers.Serializer[dict[str, str]]):
    database = serializers.ChoiceField(choices=["ok", "error"])
    redis = serializers.ChoiceField(choices=["ok", "error"])


class HealthSerializer(serializers.Serializer[dict[str, object]]):
    status = serializers.ChoiceField(choices=["ok", "error"])
    checks = HealthChecksSerializer()
    version = serializers.CharField()
