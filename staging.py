from __future__ import annotations

import shutil
import tempfile
from pathlib import Path


REQUIRED_LARAVEL_ITEMS = ["artisan", "composer.json", "public", "routes", "app"]

SKIP_ITEMS = {
    ".git",
    ".idea",
    ".vscode",
    "node_modules",
    "vendor",
    ".phpunit.result.cache",
}


def validate_local_project(local_path: Path) -> None:
    missing = [item for item in REQUIRED_LARAVEL_ITEMS if not (local_path / item).exists()]

    if missing:
        raise SystemExit(
            "Local Laravel project looks wrong.\n"
            f"Path checked: {local_path}\n"
            f"Missing: {', '.join(missing)}"
        )


def make_staging_copy(local_path: Path) -> Path:
    temp_dir = Path(tempfile.mkdtemp(prefix="laravel_pi_deploy_"))
    staging = temp_dir / "site"
    staging.mkdir(parents=True, exist_ok=True)

    for item in local_path.iterdir():
        if item.name in SKIP_ITEMS:
            continue

        target = staging / item.name

        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target)

    return staging