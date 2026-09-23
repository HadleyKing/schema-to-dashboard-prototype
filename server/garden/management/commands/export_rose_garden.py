import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from garden.models import Amendment, Disease, Rose
from garden.serializers import AmendmentSerializer, DiseaseSerializer, RoseSerializer


class Command(BaseCommand):
    help = "Export the current rose-garden records as deterministic JSON"

    def add_arguments(self, parser):
        parser.add_argument(
            "output",
            nargs="?",
            type=Path,
            default=settings.REPOSITORY_ROOT / "client" / "public" / "rose-garden.json",
        )

    def handle(self, *args, **options):
        output = options["output"].resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "roses": RoseSerializer(Rose.objects.all(), many=True).data,
            "amendments": AmendmentSerializer(Amendment.objects.all(), many=True).data,
            "diseases": DiseaseSerializer(Disease.objects.all(), many=True).data,
        }
        output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Exported rose garden to {output}"))
