from rest_framework import serializers

from garden.models import Amendment, Disease, Rose


class RoseSerializer(serializers.ModelSerializer):
    ARS_rating = serializers.FloatField(source="ars_rating", allow_null=True, required=False)
    amendment_count = serializers.IntegerField(source="amendments.count", read_only=True)
    disease_count = serializers.IntegerField(source="diseases.count", read_only=True)

    class Meta:
        model = Rose
        fields = (
            "identifier",
            "variety",
            "breeder",
            "breeder_code",
            "planting_season",
            "planting_year",
            "color",
            "fragrance",
            "us_intro",
            "location",
            "bloom_type",
            "plant_type",
            "image",
            "ARS_rating",
            "amendment_count",
            "disease_count",
        )


class AmendmentSerializer(serializers.ModelSerializer):
    rose_identifier = serializers.SlugRelatedField(
        source="rose", slug_field="identifier", queryset=Rose.objects.all()
    )

    class Meta:
        model = Amendment
        fields = (
            "identifier",
            "rose_identifier",
            "due_date",
            "completed_date",
            "action",
            "completed",
            "outcome",
        )

    def validate(self, attrs):
        completed = attrs.get("completed", getattr(self.instance, "completed", False))
        completed_date = attrs.get(
            "completed_date", getattr(self.instance, "completed_date", None)
        )
        if completed != bool(completed_date):
            raise serializers.ValidationError(
                {"completed_date": "Completed actions require a date; planned actions must not have one."}
            )
        return attrs


class DiseaseSerializer(serializers.ModelSerializer):
    rose_identifier = serializers.SlugRelatedField(
        source="rose", slug_field="identifier", queryset=Rose.objects.all()
    )
    amendment_identifiers = serializers.SlugRelatedField(
        source="amendments",
        slug_field="identifier",
        queryset=Amendment.objects.all(),
        many=True,
        required=False,
    )

    class Meta:
        model = Disease
        fields = (
            "identifier",
            "rose_identifier",
            "observation_date",
            "disease_name",
            "amendment_identifiers",
            "treatment_description",
            "resolved_date",
            "state",
            "severity",
        )

    def validate(self, attrs):
        rose = attrs.get("rose", getattr(self.instance, "rose", None))
        state = attrs.get("state", getattr(self.instance, "state", None))
        resolved_date = attrs.get(
            "resolved_date", getattr(self.instance, "resolved_date", None)
        )
        if (state == Disease.State.RESOLVED) != bool(resolved_date):
            raise serializers.ValidationError(
                {"resolved_date": "Resolved observations require a date; other states must not have one."}
            )

        amendments = attrs.get("amendments")
        if amendments is not None:
            identifiers = [item.identifier for item in amendments]
            if len(identifiers) != len(set(identifiers)):
                raise serializers.ValidationError(
                    {"amendment_identifiers": "Duplicate amendments are not allowed."}
                )
            invalid = [item.identifier for item in amendments if item.rose_id != rose.identifier]
            if invalid:
                raise serializers.ValidationError(
                    {"amendment_identifiers": f"Amendments belong to another rose: {', '.join(invalid)}"}
                )
        return attrs
