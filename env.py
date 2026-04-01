from __future__ import annotations

from pathlib import Path


def patch_env(env_path: Path, host_ip: str) -> None:
    if not env_path.exists():
        return

    replacements = {
        "APP_URL": f"http://{host_ip}",
        "DB_CONNECTION": "mysql",
        "DB_HOST": "mysql",
        "DB_PORT": "3306",
        "DB_DATABASE": "app",
        "DB_USERNAME": "app",
        "DB_PASSWORD": "app",
        "MAIL_MAILER": "smtp",
        "MAIL_HOST": "mailpit",
        "MAIL_PORT": "1025",
        "MAIL_ENCRYPTION": "null",
        "CACHE_STORE": "file",
        "CACHE_DRIVER": "file",
        "SESSION_DRIVER": "file",
    }

    lines = env_path.read_text(encoding="utf-8").splitlines()
    seen = set()
    output: list[str] = []

    for line in lines:
        replaced = False

        for key, value in replacements.items():
            if line.startswith(f"{key}="):
                output.append(f"{key}={value}")
                seen.add(key)
                replaced = True
                break

        if not replaced:
            output.append(line)

    for key, value in replacements.items():
        if key not in seen:
            output.append(f"{key}={value}")

    env_path.write_text("\n".join(output) + "\n", encoding="utf-8")