from django.test import Client, TestCase, override_settings


@override_settings(ALLOWED_HOSTS=["example.com"], SECURE_SSL_REDIRECT=True)
class HealthCheckTests(TestCase):
    def test_healthz_ignores_host_and_ssl_redirect(self):
        response = Client().get("/healthz/", HTTP_HOST="10.1.2.3:10000")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
        self.assertEqual(response["Content-Type"], "text/plain")

    def test_other_paths_still_redirect_to_https(self):
        response = Client().get("/projects/", HTTP_HOST="example.com")
        self.assertEqual(response.status_code, 301)
        self.assertTrue(response["Location"].startswith("https://example.com/"))

    @override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
    def test_forwarded_https_is_not_redirected(self):
        response = Client().get(
            "/projects/", HTTP_HOST="example.com", HTTP_X_FORWARDED_PROTO="https"
        )
        self.assertNotEqual(response.status_code, 301)
