"""The app on the pinned core: loaded ahead of the core, its static files
collected, and the PyLadies Vancouver preset loading into a fresh database. Run
inside the image (``make test``), where the core's settings and pytest
configuration apply."""

from pathlib import Path

import pytest
import yaml
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import override_settings

from portal.models import Conference
from speakers.models import ChecklistItem, Session

COMMUNITY = Path("/community")
PRESET = COMMUNITY / "presets/vancouver"


def test_the_app_is_loaded_ahead_of_the_core():
    apps = list(settings.INSTALLED_APPS)
    assert apps.index("flashlights_vancouver") < apps.index("portal")


@pytest.mark.parametrize("name", ["logo.png", "share.png"])
def test_the_images_the_identity_variables_point_at_exist(name):
    assert finders.find(f"flashlights_vancouver/{name}")


@pytest.mark.django_db
def test_the_preset_loads():
    with override_settings(DEBUG=True):
        call_command("load_preset", str(PRESET))
    assert Conference.objects.exists()
    on_schedule = Session.objects.filter(slot__isnull=False)
    assert on_schedule.exists()
    assert not on_schedule.exclude(status="PUBLISHED").exists()
    assert ChecklistItem.objects.exists()


def test_the_procfile_and_heroku_yml_run_the_same_processes():
    """Cabotage reads the Procfile and Heroku reads heroku.yml; the release
    step and the two required processes must not drift apart."""
    procfile = {}
    for line in (COMMUNITY / "Procfile").read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            name, command = line.split(":", 1)
            procfile[name] = command.strip()
    heroku = yaml.safe_load((COMMUNITY / "heroku.yml").read_text())
    assert procfile["release"] == heroku["release"]["command"][0]
    for name in ("web", "worker"):
        assert procfile[name] == heroku["run"][name]
