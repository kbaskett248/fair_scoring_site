from django.test import Client, SimpleTestCase


class HealthCheckTests(SimpleTestCase):
    def test_healthz_returns_ok(self):
        response = Client().get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
