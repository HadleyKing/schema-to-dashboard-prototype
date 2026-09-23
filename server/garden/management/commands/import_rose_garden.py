import csv
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from garden.models import Amendment, Disease, Rose
from tools.check_tables import TableCheckError, check_directory


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def optional_date(value):
    return date.fromisoformat(value) if value else None


class Command(BaseCommand):
    help = "Validate and import the rose-garden TSV example"

    def add_arguments(self, parser):
        parser.add_argument(
            "directory",
            nargs="?",
            type=Path,
            default=settings.REPOSITORY_ROOT / "examples" / "rose-garden",
        )
        parser.add_argument(
            "--replace",
            action="store_true",
            help="Delete existing garden records before importing",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        directory = options["directory"].resolve()
        try:
            check_directory(directory)
        except (OSError, TableCheckError) as error:
            raise CommandError(str(error)) from error

        if options["replace"]:
            Rose.objects.all().delete()

        for row in read_rows(directory / "roses_data.tsv"):
            rose = Rose.objects.filter(identifier=row["identifier"]).first()
            rose = rose or Rose(identifier=row["identifier"])
            values = {
                "variety": row["variety"],
                "breeder": row["breeder"],
                "breeder_code": row["breeder_code"],
                "planting_season": row["planting_season"],
                "planting_year": int(row["planting_year"]),
                "color": row["color"],
                "fragrance": row["fragrance"],
                "us_intro": int(row["us_intro"]) if row["us_intro"] else None,
                "location": row["location"],
                "bloom_type": row["bloom_type"],
                "plant_type": row["plant_type"],
                "image": row["image"],
                "ars_rating": float(row["ARS_rating"]) if row["ARS_rating"] else None,
            }
            for field, value in values.items():
                setattr(rose, field, value)
            rose.full_clean()
            rose.save()

        for row in read_rows(directory / "amendment_data.tsv"):
            amendment = Amendment.objects.filter(identifier=row["identifier"]).first()
            amendment = amendment or Amendment(identifier=row["identifier"])
            values = {
                "rose": Rose.objects.get(identifier=row["rose_identifier"]),
                "due_date": date.fromisoformat(row["due_date"]),
                "completed_date": optional_date(row["completed_date"]),
                "action": row["action"],
                "completed": row["completed"] == "true",
                "outcome": row["outcome"],
            }
            for field, value in values.items():
                setattr(amendment, field, value)
            amendment.full_clean()
            amendment.save()

        for row in read_rows(directory / "disease_data.tsv"):
            disease = Disease.objects.filter(identifier=row["identifier"]).first()
            disease = disease or Disease(identifier=row["identifier"])
            values = {
                "rose": Rose.objects.get(identifier=row["rose_identifier"]),
                "observation_date": date.fromisoformat(row["observation_date"]),
                "disease_name": row["disease_name"],
                "treatment_description": row["treatment_description"],
                "resolved_date": optional_date(row["resolved_date"]),
                "state": row["state"],
                "severity": row["severity"],
            }
            for field, value in values.items():
                setattr(disease, field, value)
            disease.full_clean()
            disease.save()
            identifiers = row["amendment_identifiers"].split("|") if row["amendment_identifiers"] else []
            disease.amendments.set(Amendment.objects.filter(identifier__in=identifiers))

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported {Rose.objects.count()} roses, "
                f"{Amendment.objects.count()} amendments, and "
                f"{Disease.objects.count()} disease observations"
            )
        )
