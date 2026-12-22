from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from admin_panel.models import Category


class AdminPanelApiTests(APITestCase):
    def setUp(self):
        self.regular = User.objects.create_user(username="cust", email="cust@example.com", password="CustPass@1")
        self.admin = User.objects.create_superuser(username="boss", email="boss@example.com", password="BossPass@1")

    def test_admin_endpoints_enforce_auth_and_role(self):
        self.assertEqual(self.client.get("/api/admin-panel/dashboard/stats/").status_code, 401)

        denied_login = self.client.post(
            "/api/admin-panel/login/",
            {"email": "cust@example.com", "password": "CustPass@1"},
            format="json",
        )
        self.assertEqual(denied_login.status_code, 403)

        self.client.force_authenticate(user=self.regular)
        self.assertEqual(self.client.get("/api/admin-panel/dashboard/stats/").status_code, 403)

    def test_admin_login_stats_and_category_crud(self):
        login = self.client.post(
            "/api/admin-panel/login/",
            {"email": "boss@example.com", "password": "BossPass@1"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        token = login.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

        stats = self.client.get("/api/admin-panel/dashboard/stats/")
        self.assertEqual(stats.status_code, 200)
        self.assertIn("orders", stats.data)
        self.assertIn("menu", stats.data)

        created = self.client.post(
            "/api/admin-panel/categories/",
            {"name": "Seafood", "slug": "seafood", "description": "Fresh catch"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        cat_id = created.data["id"]

        updated = self.client.put(
            f"/api/admin-panel/categories/{cat_id}/",
            {"name": "Fresh Seafood"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["name"], "Fresh Seafood")

        deleted = self.client.delete(f"/api/admin-panel/categories/{cat_id}/")
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Category.objects.filter(id=cat_id).exists())
