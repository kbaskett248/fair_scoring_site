from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from model_bakery import baker

from apps.fair_projects.models import Project


class LogoutTests(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user("logout_user", password="pw12345!")
        self.client.force_login(self.user)

    def test_navbar_logout_is_post_form_with_csrf(self) -> None:
        response = self.client.get(reverse("home"), follow=True)
        content = response.content.decode()
        self.assertIn('<form method="post" action="/accounts/logout/"', content)
        start = content.index('id="logout-form"')
        form = content[start : content.index("</form>", start)]
        self.assertIn("csrfmiddlewaretoken", form)

    def test_logout_via_post(self) -> None:
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_via_get_not_allowed(self) -> None:
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


class ImportExportAdminTests(TestCase):
    def setUp(self) -> None:
        self.admin = User.objects.create_superuser(
            "admin_user", "admin@example.com", "pw12345!"
        )
        self.client.force_login(self.admin)

    def test_project_import_page_loads(self) -> None:
        response = self.client.get(reverse("admin:fair_projects_project_import"))
        self.assertEqual(response.status_code, 200)

    def test_project_export_page_loads(self) -> None:
        response = self.client.get(reverse("admin:fair_projects_project_export"))
        self.assertEqual(response.status_code, 200)

    def test_project_export_downloads_csv(self) -> None:
        baker.make(Project, title="Exported Project", number="1001")
        page = self.client.get(reverse("admin:fair_projects_project_export"))
        form = page.context["form"]
        # The export form names each field checkbox "<resource class>_<field>".
        data = {"format": "0"}
        data.update(
            {name: "on" for name in form.fields if name.startswith("projectresource")}
        )
        response = self.client.post(reverse("admin:fair_projects_project_export"), data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Exported Project", response.content.decode())
