from io import BytesIO
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Complaint, ComplaintStatusHistory

User = get_user_model()


class ComplaintAPITestCase(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="StrongPass123!",
            first_name="Admin",
            last_name="User",
            role=User.Role.ADMIN,
        )

    def test_complaint_list_requires_authentication(self):
        response = self.client.get(reverse("complaint-list-create"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_can_create_complaint(self):
        self.client.force_authenticate(user=self.admin)
        payload = {
            "title": "Broken streetlight",
            "description": "The streetlight on Main Street is not working.",
            "category": "streetlight",
            "latitude": "12.345678",
            "longitude": "98.765432",
            "address": "Main Street, Civic City",
        }

        response = self.client.post(reverse("complaint-list-create"), payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Complaint.objects.count(), 1)
        self.assertEqual(response.data["title"], payload["title"])

    def test_admin_can_attach_photo_to_complaint(self):
        self.client.force_authenticate(user=self.admin)
        image = BytesIO()
        Image.new("RGB", (2, 2), color="red").save(image, format="PNG")
        image.seek(0)
        payload = {
            "title": "Broken streetlight",
            "description": "The streetlight on Main Street is not working.",
            "category": "streetlight",
            "latitude": "12.345678",
            "longitude": "98.765432",
            "address": "Main Street, Civic City",
            "photo": SimpleUploadedFile("evidence.png", image.read(), content_type="image/png"),
        }

        with tempfile.TemporaryDirectory() as media_dir, override_settings(MEDIA_ROOT=media_dir):
            response = self.client.post(reverse("complaint-list-create"), payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("evidence.png", response.data["photo"])

    def test_unrelated_citizen_cannot_update_complaint_progress(self):
        reporter = User.objects.create_user(
            username="reporter",
            email="reporter@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        complaint = Complaint.objects.create(
            title="Broken streetlight",
            description="The streetlight on Main Street is not working.",
            category=Complaint.Category.STREETLIGHT,
            latitude="12.345678",
            longitude="98.765432",
            reporter=reporter,
        )
        unrelated_citizen = User.objects.create_user(
            username="neighbor",
            email="neighbor@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        self.client.force_authenticate(user=unrelated_citizen)

        response = self.client.patch(
            reverse("complaint-progress", args=[complaint.pk]),
            {"status": Complaint.Status.IN_PROGRESS},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_assigned_worker_can_submit_repair_for_verification(self):
        reporter = User.objects.create_user(
            username="reporter",
            email="reporter@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        worker = User.objects.create_user(
            username="worker",
            email="worker@example.com",
            password="StrongPass123!",
            role=User.Role.WORKER,
        )
        complaint = Complaint.objects.create(
            title="Blocked storm drain",
            description="Water is covering the curb ramp after heavy rain.",
            category=Complaint.Category.DRAINAGE,
            status=Complaint.Status.IN_PROGRESS,
            latitude="12.345678",
            longitude="98.765432",
            reporter=reporter,
            assigned_worker=worker,
        )
        self.client.force_authenticate(user=worker)

        response = self.client.patch(
            reverse("complaint-progress", args=[complaint.pk]),
            {
                "status": Complaint.Status.REPAIR_SUBMITTED,
                "repair_notes": "Drain cleared; ready for review.",
                "repair_photo": self.make_test_image("repair-proof.png"),
            },
            format="multipart",
        )

        complaint.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(complaint.status, Complaint.Status.REPAIR_SUBMITTED)
        self.assertEqual(complaint.repair_notes, "Drain cleared; ready for review.")
        self.assertTrue(complaint.repair_photo.name.endswith("repair-proof.png"))
        self.assertEqual(ComplaintStatusHistory.objects.filter(complaint=complaint).count(), 1)

    def test_worker_cannot_submit_repair_without_proof_photo(self):
        reporter = User.objects.create_user(username="owner", email="owner@example.com", password="StrongPass123!", role=User.Role.CITIZEN)
        worker = User.objects.create_user(username="worker", email="worker@example.com", password="StrongPass123!", role=User.Role.WORKER)
        complaint = Complaint.objects.create(
            title="Blocked storm drain",
            description="Water is covering the curb ramp after heavy rain.",
            category=Complaint.Category.DRAINAGE,
            status=Complaint.Status.IN_PROGRESS,
            latitude="12.345678",
            longitude="98.765432",
            reporter=reporter,
            assigned_worker=worker,
        )
        self.client.force_authenticate(user=worker)

        response = self.client.patch(
            reverse("complaint-progress", args=[complaint.pk]),
            {"status": Complaint.Status.REPAIR_SUBMITTED, "repair_notes": "Drain cleared."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("repair_photo", response.data)
        complaint.refresh_from_db()
        self.assertEqual(complaint.status, Complaint.Status.IN_PROGRESS)

    @staticmethod
    def make_test_image(name):
        image = BytesIO()
        Image.new("RGB", (2, 2), color="green").save(image, format="PNG")
        image.seek(0)
        return SimpleUploadedFile(name, image.read(), content_type="image/png")

    def test_worker_cannot_skip_repair_verification(self):
        reporter = User.objects.create_user(
            username="reporter",
            email="reporter@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        worker = User.objects.create_user(
            username="worker",
            email="worker@example.com",
            password="StrongPass123!",
            role=User.Role.WORKER,
        )
        complaint = Complaint.objects.create(
            title="Blocked storm drain",
            description="Water is covering the curb ramp after heavy rain.",
            category=Complaint.Category.DRAINAGE,
            status=Complaint.Status.IN_PROGRESS,
            latitude="12.345678",
            longitude="98.765432",
            reporter=reporter,
            assigned_worker=worker,
        )
        self.client.force_authenticate(user=worker)

        response = self.client.patch(
            reverse("complaint-progress", args=[complaint.pk]),
            {"status": Complaint.Status.RESOLVED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reporter_can_dispute_a_resolved_complaint(self):
        reporter = User.objects.create_user(
            username="reporter",
            email="reporter@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        complaint = Complaint.objects.create(
            title="Broken streetlight",
            description="The streetlight on Main Street is not working.",
            category=Complaint.Category.STREETLIGHT,
            status=Complaint.Status.RESOLVED,
            latitude="12.345678",
            longitude="98.765432",
            reporter=reporter,
        )
        self.client.force_authenticate(user=reporter)

        response = self.client.patch(
            reverse("complaint-progress", args=[complaint.pk]),
            {"status": Complaint.Status.DISPUTED, "status_note": "The light is still out."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], Complaint.Status.DISPUTED)

    def test_reporter_can_verify_a_submitted_repair(self):
        reporter = User.objects.create_user(
            username="reporter",
            email="reporter@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        complaint = Complaint.objects.create(
            title="Broken streetlight",
            description="The streetlight on Main Street is not working.",
            category=Complaint.Category.STREETLIGHT,
            status=Complaint.Status.REPAIR_SUBMITTED,
            latitude="12.345678",
            longitude="98.765432",
            reporter=reporter,
        )
        self.client.force_authenticate(user=reporter)

        response = self.client.patch(
            reverse("complaint-progress", args=[complaint.pk]),
            {"status": Complaint.Status.RESOLVED, "status_note": "Repair confirmed."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], Complaint.Status.RESOLVED)

    def test_citizen_cannot_view_another_reporters_duplicate_suggestions(self):
        reporter = User.objects.create_user(
            username="reporter",
            email="reporter@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        complaint = Complaint.objects.create(
            title="Broken streetlight",
            description="The streetlight on Main Street is not working.",
            category=Complaint.Category.STREETLIGHT,
            latitude="12.345678",
            longitude="98.765432",
            reporter=reporter,
        )
        stranger = User.objects.create_user(
            username="stranger",
            email="stranger@example.com",
            password="StrongPass123!",
            role=User.Role.CITIZEN,
        )
        self.client.force_authenticate(user=stranger)

        response = self.client.get(reverse("complaint-duplicates", args=[complaint.pk]))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
