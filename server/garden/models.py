from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Rose(models.Model):
    class Breeder(models.TextChoices):
        DAVID_AUSTIN = "David Austin"
        HEIRLOOM = "Heirloom"
        MEILLAND = "Meilland"

    class Season(models.TextChoices):
        SPRING = "spring"
        SUMMER = "summer"
        FALL = "fall"

    class BloomType(models.TextChoices):
        ROSETTE = "rosette"
        FULL = "full"
        CUPPED = "cupped"
        SINGLE = "single"

    class PlantType(models.TextChoices):
        SHRUB = "shrub"
        CLIMBER = "climber"
        GROUNDCOVER = "groundcover"

    identifier = models.CharField(max_length=64, primary_key=True)
    variety = models.CharField(max_length=200)
    breeder = models.CharField(max_length=32, choices=Breeder.choices)
    breeder_code = models.CharField(max_length=100)
    planting_season = models.CharField(max_length=12, choices=Season.choices)
    planting_year = models.IntegerField()
    color = models.CharField(max_length=100, blank=True)
    fragrance = models.CharField(max_length=3, blank=True, choices=(("*", "*"), ("**", "**"), ("***", "***")))
    us_intro = models.IntegerField(null=True, blank=True)
    location = models.CharField(max_length=100, blank=True)
    bloom_type = models.CharField(max_length=32, blank=True, choices=BloomType.choices)
    plant_type = models.CharField(max_length=32, blank=True, choices=PlantType.choices)
    image = models.CharField(max_length=500, blank=True)
    ars_rating = models.FloatField(db_column="ARS_rating", null=True, blank=True)

    class Meta:
        ordering = ("identifier",)

    def __str__(self):
        return f"{self.variety} ({self.identifier})"


class Amendment(models.Model):
    class Action(models.TextChoices):
        PEST_CONTROL = "pest control"
        FERTILIZER = "additional fertilizer"
        PRUNING = "pruning"
        FUNGICIDE = "fungicide application"

    identifier = models.CharField(max_length=64, primary_key=True)
    rose = models.ForeignKey(Rose, on_delete=models.CASCADE, related_name="amendments")
    due_date = models.DateField()
    completed_date = models.DateField(null=True, blank=True)
    action = models.CharField(max_length=40, choices=Action.choices)
    completed = models.BooleanField()
    outcome = models.TextField(blank=True)

    class Meta:
        ordering = ("due_date", "identifier")
        constraints = [
            models.CheckConstraint(
                condition=(Q(completed=True, completed_date__isnull=False) | Q(completed=False, completed_date__isnull=True)),
                name="amendment_completed_date_matches_state",
            )
        ]

    def clean(self):
        if self.completed != bool(self.completed_date):
            raise ValidationError({"completed_date": "Completed actions require a date; planned actions must not have one."})

    def __str__(self):
        return f"{self.action}: {self.rose_id}"


class Disease(models.Model):
    class State(models.TextChoices):
        SUSPECTED = "suspected"
        ACTIVE = "active"
        RESOLVED = "resolved"
        NOT_OBSERVED = "not_observed"
        UNKNOWN = "unknown"

    class Severity(models.TextChoices):
        LOW = "low"
        MODERATE = "moderate"
        HIGH = "high"
        UNKNOWN = "unknown"

    identifier = models.CharField(max_length=64, primary_key=True)
    rose = models.ForeignKey(Rose, on_delete=models.CASCADE, related_name="diseases")
    observation_date = models.DateField()
    disease_name = models.CharField(max_length=200)
    amendments = models.ManyToManyField(Amendment, blank=True, related_name="diseases")
    treatment_description = models.TextField(blank=True)
    resolved_date = models.DateField(null=True, blank=True)
    state = models.CharField(max_length=20, choices=State.choices)
    severity = models.CharField(max_length=12, blank=True, choices=Severity.choices)

    class Meta:
        ordering = ("-observation_date", "identifier")
        verbose_name_plural = "diseases"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(state="resolved", resolved_date__isnull=False)
                    | (~Q(state="resolved") & Q(resolved_date__isnull=True))
                ),
                name="disease_resolved_date_matches_state",
            )
        ]

    def clean(self):
        if (self.state == self.State.RESOLVED) != bool(self.resolved_date):
            raise ValidationError({"resolved_date": "Resolved observations require a date; other states must not have one."})

    def __str__(self):
        return f"{self.disease_name}: {self.rose_id}"
