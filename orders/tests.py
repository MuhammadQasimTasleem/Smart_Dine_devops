from decimal import Decimal
from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from admin_panel.models import Category, MenuItem, Order


class OrdersApiTests(APITestCase):
    def setUp(self):
        cat = Category.objects.create(name="Burgers", slug="burgers")
        self.burger = MenuItem.objects.create(
            name="Chicken Burger",
            description="Grilled chicken patty",
            price=Decimal("200.00"),
            category=cat,
            is_available=True,
        )
        self.user = User.objects.create_user(username="orduser", email="ord@example.com", password="OrderPass@1")

    def test_place_guest_order_calculates_totals_and_tracks(self):
        res = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Sara Khan",
                "customer_email": "sara@example.com",
                "customer_phone": "03001234567",
                "customer_address": "Street 5, Lahore",
                "order_type": "delivery",
                "items": [{"id": self.burger.id, "name": self.burger.name, "price": 200, "quantity": 2}],
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        order_id = res.data["order_id"]
        order = Order.objects.get(id=order_id)
        # subtotal=400, tax=20 (5%), delivery=150, total=570
        self.assertEqual(order.subtotal, Decimal("400.00"))
        self.assertEqual(order.tax, Decimal("20.00"))
        self.assertEqual(order.total, Decimal("570.00"))
        self.assertEqual(order.items.count(), 1)

        track = self.client.get(f"/api/orders/track/{order_id}/")
        self.assertEqual(track.status_code, 200)
        self.assertEqual(track.data["status"], "pending")

        missing = self.client.get("/api/orders/track/999999/")
        self.assertEqual(missing.status_code, 404)

    def test_place_order_rejects_empty_items(self):
        res = self.client.post(
            "/api/orders/",
            {"customer_name": "Empty", "customer_email": "e@example.com", "items": []},
            format="json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.data["success"])

    def test_order_history_requires_auth_and_scopes_to_user(self):
        self.assertEqual(self.client.get("/api/orders/history/").status_code, 401)
        Order.objects.create(
            user=self.user,
            customer_name="User Order",
            customer_email=self.user.email,
            customer_phone="03000000000",
            total=Decimal("300.00"),
        )
        Order.objects.create(
            user=None,
            customer_name="Guest Order",
            customer_email="guest@example.com",
            customer_phone="03000000001",
            total=Decimal("100.00"),
        )
        self.client.force_authenticate(user=self.user)
        res = self.client.get("/api/orders/history/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["customer_name"], "User Order")
