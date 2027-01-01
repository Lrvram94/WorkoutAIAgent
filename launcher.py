"""Prepare and start the local app from the Windows launcher."""

import hashlib
import os
import subprocess
import sys
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MIN_PYTHON = (3, 10)


def setup(root: Path) -> Path:
    environment = root / ".venv"
    python = environment / "Scripts" / "python.exe"
    requirements = root / "requirements.txt"
    stamp = environment / "workout-requirements.sha256"
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()

    if not python.is_file():
        if environment.exists():
            raise OSError(
                "The existing .venv is incomplete. Rename it and start the launcher again."
            )
        print("Creating a Python environment...")
        venv.create(environment, with_pip=True)

    probe = [
        str(python),
        "-c",
        "import yaml; from pydantic import BaseModel, ConfigDict; BaseModel.model_validate_json",
    ]
    current = stamp.is_file() and stamp.read_text(encoding="ascii").strip() == digest
    if current:
        current = (
            subprocess.run(
                probe, cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            ).returncode
            == 0
        )
    if not current:
        print("Installing or updating dependencies. Internet may be required...")
        subprocess.run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-input",
                "-r",
                str(requirements),
            ],
            cwd=root,
            check=True,
        )
        subprocess.run(probe, cwd=root, check=True)
        stamp.write_text(digest + "\n", encoding="ascii")

    config = root / "config" / "config.yaml"
    if not config.exists():
        example = (root / "config" / "config.example.yaml").read_bytes()
        try:
            with config.open("xb") as output:
                output.write(example)
        except FileExistsError:
            pass
        else:
            print("Created your local configuration from the example.")
    return python


def main() -> int:
    if sys.version_info < MIN_PYTHON:
        print("Python 3.10 or newer is required.", file=sys.stderr)
        return 1
    try:
        python = setup(ROOT)
        print("Starting the app. Keep this window open; press Ctrl+C to stop.")
        return subprocess.run(
            [str(python), "-u", str(ROOT / "web_app.py"), "--open-browser"],
            cwd=ROOT,
        ).returncode
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Could not start the app: {error}", file=sys.stderr)
        print(
            "Check your Python installation and internet connection, then try again.",
            file=sys.stderr,
        )
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0


if __name__ == "__main__":
    os.chdir(ROOT)
    raise SystemExit(main())
