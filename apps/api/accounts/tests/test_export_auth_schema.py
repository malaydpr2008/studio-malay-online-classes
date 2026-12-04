from pathlib import Path

from django.core.management import call_command

from accounts.management.commands.export_auth_schema import FIXED_UUID


def test_export_is_identical_across_runs(tmp_path: Path) -> None:
    first, second = tmp_path / "a.json", tmp_path / "b.json"
    call_command("export_auth_schema", file=str(first))
    call_command("export_auth_schema", file=str(second))
    assert first.read_text(encoding="utf-8") == second.read_text(encoding="utf-8")
    assert FIXED_UUID in first.read_text(encoding="utf-8")
