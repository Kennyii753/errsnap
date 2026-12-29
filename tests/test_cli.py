import sys

import pytest

from errsnap import cli


@pytest.fixture(autouse=True)
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "collect_environment", lambda path: {})


COMMAND = [sys.executable, "-c", "print('token=ghp_1234567'); exit(2)"]


def test_stdout(capsys):
    assert cli.main(["--stdout", "--", *COMMAND]) == 2
    report = capsys.readouterr().out
    assert "ghp_" not in report and "<TOKEN_1>" in report


def test_file(tmp_path):
    path = tmp_path / "report.md"
    assert cli.main(["--no-redact", "--exit-zero", "-o", str(path), *COMMAND]) == 0
    assert "WARNING" in path.read_text(encoding="utf-8")


def test_invalid():
    with pytest.raises(SystemExit):
        cli.main(["--redact-regex", "[", *COMMAND])


def test_fallback(monkeypatch, capsys):
    monkeypatch.setattr(cli, "copy_to_clipboard", lambda value: (False, "missing"))
    assert cli.main(COMMAND) == 2
    assert "## Command" in capsys.readouterr().out


def test_gh_missing(monkeypatch, capsys):
    monkeypatch.setattr(cli.shutil, "which", lambda name: None)
    assert cli.main(["--gh", *COMMAND]) == 2
    assert "gh unavailable" in capsys.readouterr().err
