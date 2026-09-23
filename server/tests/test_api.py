from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from tempfile import TemporaryDirectory
import json
from pathlib import Path

from garden.models import Amendment, Disease, Rose


class GardenApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("import_rose_garden", verbosity=0)

    def setUp(self):
        self.client = APIClient()

    def test_imports_validated_relationships(self):
        self.assertEqual(Rose.objects.count(), 6)
        self.assertEqual(Amendment.objects.count(), 7)
        self.assertEqual(Disease.objects.count(), 4)
        disease = Disease.objects.get(identifier="DIS-001")
        self.assertEqual(
            set(disease.amendments.values_list("identifier", flat=True)),
            {"AMD-001", "AMD-004"},
        )

    def test_lists_roses_for_anonymous_users(self):
        response = self.client.get(reverse("rose-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 6)
        self.assertEqual(response.data[0]["identifier"], "1")

    def test_exports_deterministic_snapshot(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "garden.json"
            call_command("export_rose_garden", output, verbosity=0)
            payload = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(len(payload["roses"]), 6)
        self.assertEqual(payload["diseases"][0]["identifier"], "DIS-004")

    def test_rejects_anonymous_writes(self):
        response = self.client.post(reverse("disease-list"), {})
        self.assertEqual(response.status_code, 401)

    def test_rejects_cross_rose_amendment(self):
        user = get_user_model().objects.create_user("editor", password="test-password")
        self.client.force_authenticate(user)
        response = self.client.post(
            reverse("disease-list"),
            {
                "identifier": "DIS-005",
                "rose_identifier": "2",
                "observation_date": "2026-09-10",
                "disease_name": "black spot",
                "amendment_identifiers": ["AMD-003"],
                "state": "active",
                "severity": "low",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("amendment_identifiers", response.data)

    def test_rejects_resolved_disease_without_date(self):
        user = get_user_model().objects.create_user("editor", password="test-password")
        self.client.force_authenticate(user)
        response = self.client.post(
            reverse("disease-list"),
            {
                "identifier": "DIS-005",
                "rose_identifier": "2",
                "observation_date": "2026-09-10",
                "disease_name": "black spot",
                "state": "resolved",
                "severity": "low",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("resolved_date", response.data)
