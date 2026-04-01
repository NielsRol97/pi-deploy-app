from __future__ import annotations

from pathlib import Path

from .remote import ssh, scp_item

EXCLUDES = {
    ".git",
    "node_modules",
    "vendor",
    "storage/logs",
    "storage/framework",
    ".env",
}


def should_sync(path: Path) -> bool:
    return not any(part in EXCLUDES for part in path.parts)


def sync_file(
    local_root: Path,
    changed_file: Path,
    remote_root: str,
    host: str,
):
    rel = changed_file.relative_to(local_root)

    remote_target = f"{host}:{remote_root}/{rel.as_posix()}"

    scp_item(changed_file, remote_target)


def run_post_sync(host: str, project_path: str):
    ssh(
        host,
        f"cd {project_path} && docker compose exec -T php php artisan optimize:clear"
    )