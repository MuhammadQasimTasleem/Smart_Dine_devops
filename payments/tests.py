from django.test import override_settings
from rest_framework.test import APITestCase


class PaymentsApiTests(APITestCase):
    @override_settings(STRIPE_PUBLISHABLE_KEY="pk_test_example")
    def test_stripe_config_returns_publishable_key(self):
        res = self.client.get("/api/payments/config/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["publishableKey"], "pk_test_example")

    def test_session_status_requires_session_id(self):
        res = self.client.get("/api/payments/session-status/")
        self.assertEqual(res.status_code, 400)
        self.assertIn("error", res.data)

    @override_settings(STRIPE_WEBHOOK_SECRET="")
    def test_webhook_rejects_invalid_json_payload(self):
        res = self.client.post(
            "/api/payments/webhook/",
            data="{not-json",
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
