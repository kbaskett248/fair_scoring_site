import importlib

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import clear_url_caches

import fair_scoring_site.urls


def _routes_debug_toolbar() -> bool:
    importlib.reload(fair_scoring_site.urls)
    clear_url_caches()
    return any(
        "__debug__" in str(pattern.pattern)
        for pattern in fair_scoring_site.urls.urlpatterns
    )


class DebugToolbarUrlTests(SimpleTestCase):
    def tearDown(self) -> None:
        _routes_debug_toolbar()

    def _installed_apps(self, with_toolbar: bool) -> list[str]:
        apps = [app for app in settings.INSTALLED_APPS if app != "debug_toolbar"]
        return apps + ["debug_toolbar"] if with_toolbar else apps

    def test_routed_when_debug_and_installed(self) -> None:
        with override_settings(
            DEBUG=True, INSTALLED_APPS=self._installed_apps(True)
        ):
            self.assertTrue(_routes_debug_toolbar())

    def test_not_routed_when_debug_off(self) -> None:
        with override_settings(
            DEBUG=False, INSTALLED_APPS=self._installed_apps(True)
        ):
            self.assertFalse(_routes_debug_toolbar())

    def test_not_routed_when_not_installed(self) -> None:
        with override_settings(
            DEBUG=True, INSTALLED_APPS=self._installed_apps(False)
        ):
            self.assertFalse(_routes_debug_toolbar())
