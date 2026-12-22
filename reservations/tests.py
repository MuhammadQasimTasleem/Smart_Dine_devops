from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from admin_panel.models import Reservation


class ReservationsApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="res_owner", email="owner@example.com", password="ResPass@1")
        self.other = User.objects.create_user(username="res_other", email="other@example.com", password="ResPass@1")

    def test_create_guest_reservation_and_validation(self):
        res = self.client.post(
            "/api/reservations/create/",
            {
                "customer_name": "Bilal Ahmed",
                "customer_email": "bilal@example.com",
                "customer_phone": "03001112233",
                "date": "2026-12-30",
                "time": "19:30",
                "party_size": 4,
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertTrue(Reservation.objects.filter(id=res.data["reservation_id"]).exists())

        missing = self.client.post("/api/reservations/create/", {"customer_name": "Only Name"}, format="json")
        self.assertEqual(missing.status_code, 400)

        bad_date = self.client.post(
            "/api/reservations/create/",
            {"customer_name": "X", "customer_email": "x@x.com", "date": "30-12-2026", "time": "19:30"},
            format="json",
        )
        self.assertEqual(bad_date.status_code, 400)

        bad_time = self.client.post(
            "/api/reservations/create/",
            {"customer_name": "X", "customer_email": "x@x.com", "date": "2026-12-30", "time": "7pm"},
            format="json",
        )
        self.assertEqual(bad_time.status_code, 400)

    def test_list_and_cancel_authorization(self):
        self.assertEqual(self.client.get("/api/reservations/").status_code, 401)
        r = Reservation.objects.create(
            user=self.owner,
            customer_name="Owner",
            customer_email=self.owner.email,
            customer_phone="0300",
            date="2026-12-31",
            time="20:00:00",
            party_size=2,
        )
        self.client.force_authenticate(user=self.other)
        self.assertEqual(self.client.delete(f"/api/reservations/cancel/{r.id}/").status_code, 403)

        self.client.force_authenticate(user=self.owner)
        listed = self.client.get("/api/reservations/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data), 1)

        cancel = self.client.delete(f"/api/reservations/cancel/{r.id}/")
        self.assertEqual(cancel.status_code, 200)
        r.refresh_from_db()
        self.assertEqual(r.status, "cancelled")
