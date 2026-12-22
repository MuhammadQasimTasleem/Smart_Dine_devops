from django.test import TestCase


class HealthAndRootEndpointTests(TestCase):
    def test_health_endpoint_returns_ok(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_api_root_lists_core_endpoints(self):
        for url in ("/", "/api/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual(payload.get("message"), "Welcome to Smart Dine API")
            endpoints = payload.get("endpoints", {})
            for key in ("auth", "menu", "orders", "reservations", "payments", "admin_panel"):
                self.assertIn(key, endpoints)
