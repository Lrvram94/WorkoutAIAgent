import subprocess

import pytest

import launcher


@pytest.fixture
def project(tmp_path):
    (tmp_path / "requirements.txt").write_text("pydantic>=2\n", encoding="utf-8")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "config.example.yaml").write_text("example: true\n", encoding="utf-8")
    return tmp_path


def create_fake_environment(path, with_pip):
    assert with_pip
    scripts = path / "Scripts"
    scripts.mkdir(parents=True)
    (scripts / "python.exe").touch()


def test_setup_installs_once_and_preserves_existing_config(project, monkeypatch):
    config = project / "config" / "config.yaml"
    config.write_text("custom: true\n", encoding="utf-8")
    calls = []
    monkeypatch.setattr(launcher.venv, "create", create_fake_environment)

    def run(command, **kwargs):
        calls.append(command)
        assert kwargs["cwd"] == project
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(launcher.subprocess, "run", run)
    python = launcher.setup(project)
    assert python == project / ".venv" / "Scripts" / "python.exe"
    assert sum("-m" in call for call in calls) == 1
    assert config.read_text(encoding="utf-8") == "custom: true\n"

    launcher.setup(project)
    assert sum("-m" in call for call in calls) == 1

    (project / "requirements.txt").write_text("pydantic>=2\npyyaml>=6\n", encoding="utf-8")
    launcher.setup(project)
    assert sum("-m" in call for call in calls) == 2
    assert config.read_text(encoding="utf-8") == "custom: true\n"


def test_missing_dependency_is_reinstalled(project, monkeypatch):
    monkeypatch.setattr(launcher.venv, "create", create_fake_environment)
    calls = []
    missing = False

    def run(command, **kwargs):
        nonlocal missing
        calls.append(command)
        if "-c" in command and missing:
            missing = False
            return subprocess.CompletedProcess(command, 1)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(launcher.subprocess, "run", run)
    launcher.setup(project)
    assert (project / "config" / "config.yaml").read_text(encoding="utf-8") == "example: true\n"
    missing = True
    launcher.setup(project)
    assert sum("-m" in call for call in calls) == 2


def test_failed_install_does_not_create_config_or_start_app(project, monkeypatch, capsys):
    monkeypatch.setattr(launcher, "ROOT", project)
    monkeypatch.setattr(launcher.venv, "create", create_fake_environment)
    calls = []

    def fail_install(command, **kwargs):
        calls.append(command)
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(launcher.subprocess, "run", fail_install)
    assert launcher.main() == 1
    assert "Could not start the app" in capsys.readouterr().err
    assert len(calls) == 1 and "-m" in calls[0]
    assert not (project / "config" / "config.yaml").exists()
    assert not (project / ".venv" / "workout-requirements.sha256").exists()


def test_existing_incomplete_environment_is_not_overwritten(project):
    (project / ".venv").mkdir()
    with pytest.raises(OSError, match="incomplete"):
        launcher.setup(project)
    assert not (project / "config" / "config.yaml").exists()


def test_launcher_starts_web_app_in_project_directory(project, monkeypatch):
    python = project / ".venv" / "Scripts" / "python.exe"
    monkeypatch.setattr(launcher, "ROOT", project)
    monkeypatch.setattr(launcher, "setup", lambda root: python)
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(launcher.subprocess, "run", run)
    assert launcher.main() == 0
    assert calls == [
        ([str(python), "-u", str(project / "web_app.py"), "--open-browser"], {"cwd": project})
    ]
