"""Dev runs with ENABLE_ADMIN=true (research R12): the admin and our read-only ModelAdmins must
load and pass Django's checks. Run in a subprocess because settings decide INSTALLED_APPS."""

import os
import subprocess
import sys
from pathlib import Path


def test_settings_with_admin_enabled_load_and_pass_checks():
    api_dir = Path(__file__).resolve().parents[2]
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "config.settings.test",
        "ENABLE_ADMIN": "true",
    }
    code = (
        "import django; django.setup();"
        "from django.core.management import call_command;"
        "call_command('check', '--fail-level', 'WARNING');"
        "from django.contrib import admin; from accounts.models import User;"
        "from projects.models import Project; assert admin.site.is_registered(User);"
        "assert admin.site.is_registered(Project)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=api_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr[-2000:]
