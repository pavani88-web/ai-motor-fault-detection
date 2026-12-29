"""Check that this computer is ready for the project.

Run from the project folder with:  python scripts/check_environment.py
"""

import importlib
import platform
import shutil
import sqlite3
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPORT_NAMES = {"scikit-learn": ["sklearn"], "PyYAML": ["yaml"]}
# These packages load most of their files only when a part is used, so check the
# parts this project needs.
PARTS = {
    "scipy": ["scipy.io", "scipy.signal", "scipy.stats"],
    "scikit-learn": ["sklearn.ensemble", "sklearn.linear_model", "sklearn.tree"],
    "matplotlib": ["matplotlib.pyplot"],
}
BLOCKED = "Windows is checking a new file. Wait a minute, then run this again."


def pinned_packages() -> dict[str, str]:
    """Read package names and versions from the requirements files."""
    pins = {}
    for name in ("requirements.txt", "requirements-dev.txt"):
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            if "==" in line and not line.startswith("#"):
                package, expected = line.strip().split("==")
                pins[package] = expected
    return pins


def main() -> int:
    problems = 0

    def report(ok: bool, text: str, fix: str = "") -> None:
        nonlocal problems
        problems += not ok
        print(f"[{'OK' if ok else 'FIX'}] {text}")
        if not ok and fix:
            print(f"      {fix}")

    report(
        sys.version_info[:2] == (3, 14),
        f"Python {platform.python_version()}",
        "Create the virtual environment again with Python 3.14.",
    )
    report(
        sys.prefix != sys.base_prefix,
        "Virtual environment is active",
        r"Run .venv\Scripts\Activate.ps1 first.",
    )
    report(shutil.which("git") is not None, "Git is installed", "Install Git, then reopen VS Code.")
    report(True, f"SQLite {sqlite3.sqlite_version} (built into Python)")

    for package, expected in pinned_packages().items():
        try:
            installed = version(package)
            if package != "ruff":  # ruff is a command, not an importable library
                default = [package.replace("-", "_")]
                for module in IMPORT_NAMES.get(package, default) + PARTS.get(package, []):
                    importlib.import_module(module)
        except (PackageNotFoundError, ImportError) as error:
            blocked = "Application Control" in str(error)
            fix = BLOCKED if blocked else "Run pip install -r requirements-dev.txt"
            report(False, f"{package}: {error}", fix)
        else:
            report(
                installed == expected,
                f"{package} {installed}",
                f"Expected {expected}. Run pip install -r requirements-dev.txt",
            )

    print()
    print("Ready." if problems == 0 else f"{problems} item(s) to fix. See the FIX lines above.")
    return int(problems > 0)


if __name__ == "__main__":
    raise SystemExit(main())
