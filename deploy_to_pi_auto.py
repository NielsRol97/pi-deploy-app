#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


BASE_HTTP = 81
BASE_DB = 3307
BASE_PMA = 8081
BASE_MAILPIT_UI = 8026
BASE_MAILPIT_SMTP = 1026


def run(cmd: list[str], *, check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(
        cmd,
        check=check,
        text=True,
        capture_output=capture,
    )


def ssh(host: str, command: str, *, capture: bool = False) -> subprocess.CompletedProcess:
    return run(["ssh", host, command], capture=capture)


def scp_item(local_path: Path, remote_target: str) -> None:
    run(["scp", "-r", str(local_path), remote_target])


def validate_local_project(local_path: Path) -> None:
    required = ["artisan", "composer.json", "public", "routes", "app"]
    missing = [item for item in required if not (local_path / item).exists()]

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

    skip = {
        ".git",
        ".idea",
        ".vscode",
        "node_modules",
        "vendor",
        ".phpunit.result.cache",
    }

    for item in local_path.iterdir():
        if item.name in skip:
            continue

        target = staging / item.name

        if item.is_dir():
            shutil.copytree(item, target, dirs_exist_ok=True)
        else:
            shutil.copy2(item, target)

    return staging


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
    output = []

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


def get_used_ports(host: str) -> set[int]:
    cmd = """python3 - <<'PY'
import json
import subprocess

result = subprocess.run(
    ["docker", "ps", "--format", "{{json .Ports}}"],
    capture_output=True,
    text=True,
    check=False,
)

used = set()

for line in result.stdout.splitlines():
    line = line.strip()
    if not line:
        continue

    try:
        ports_text = json.loads(line)
    except Exception:
        continue

    for part in ports_text.split(","):
        part = part.strip()

        if "->" not in part:
            continue

        left = part.split("->", 1)[0].strip()

        if ":" in left:
            host_port = left.rsplit(":", 1)[1]
        else:
            host_port = left

        host_port = (
            host_port
            .replace("[::]", "")
            .replace("0.0.0.0", "")
            .replace(":", "")
            .strip()
        )

        if host_port.isdigit():
            used.add(int(host_port))

print(json.dumps(sorted(used)))
PY"""

    result = ssh(host, cmd, capture=True)
    stdout = result.stdout.strip() if result.stdout else "[]"

    try:
        return set(json.loads(stdout))
    except Exception:
        raise SystemExit(
            f"Could not parse used ports from Pi.\nRaw output:\n{stdout}"
        )


def choose_ports(used_ports: set[int]) -> dict[str, int]:
    offset = 0

    while True:
        candidate = {
            "http_port": BASE_HTTP + offset,
            "db_port": BASE_DB + offset,
            "pma_port": BASE_PMA + offset,
            "mailpit_ui_port": BASE_MAILPIT_UI + offset,
            "mailpit_smtp_port": BASE_MAILPIT_SMTP + offset,
        }

        if all(port not in used_ports for port in candidate.values()):
            return candidate

        offset += 1


def build_remote_script(project_name: str, ports: dict[str, int], template_dir: str) -> str:
    project_dir = f"/opt/{project_name}"

    return f'''set -euo pipefail

PROJECT_DIR="{project_dir}"
TEMPLATE_DIR="{template_dir}"

if [ ! -d "$TEMPLATE_DIR" ]; then
  echo "Template directory not found: $TEMPLATE_DIR"
  exit 1
fi

if [ -d "$PROJECT_DIR" ]; then
  echo "Project directory already exists: $PROJECT_DIR"
  exit 1
fi

cp -r "$TEMPLATE_DIR" "$PROJECT_DIR"
rm -rf "$PROJECT_DIR/site"
mkdir -p "$PROJECT_DIR/site"

python3 - <<'PY'
from pathlib import Path

project_dir = Path("{project_dir}")

compose = project_dir / "docker-compose.yml"
compose_text = compose.read_text(encoding="utf-8")

compose_lines = [
    line for line in compose_text.splitlines()
    if "container_name:" not in line
]

compose_text = "\\n".join(compose_lines) + "\\n"

compose_replacements = [
    ('"80:80"', '"{ports["http_port"]}:80"'),
    ('"3306:3306"', '"{ports["db_port"]}:3306"'),
    ('"8080:80"', '"{ports["pma_port"]}:80"'),
    ('"8025:8025"', '"{ports["mailpit_ui_port"]}:8025"'),
    ('"1025:1025"', '"{ports["mailpit_smtp_port"]}:1025"'),
    ('pi-php', 'php'),
]

for old, new in compose_replacements:
    if old in compose_text:
        compose_text = compose_text.replace(old, new)

compose.write_text(compose_text, encoding="utf-8")

nginx_conf = project_dir / "nginx" / "default.conf"
if nginx_conf.exists():
    nginx_text = nginx_conf.read_text(encoding="utf-8")

    nginx_replacements = [
        ('fastcgi_pass pi-php:9000;', 'fastcgi_pass php:9000;'),
        ('fastcgi_pass php-fpm:9000;', 'fastcgi_pass php:9000;'),
        ('root /usr/share/nginx/html/public;', 'root /var/www/html/public;'),
        ('root /usr/share/nginx/html;', 'root /var/www/html/public;'),
    ]

    for old, new in nginx_replacements:
        if old in nginx_text:
            nginx_text = nginx_text.replace(old, new)

    nginx_conf.write_text(nginx_text, encoding="utf-8")
PY

chown -R nielsrol:nielsrol "$PROJECT_DIR"

echo "Scaffold ready at $PROJECT_DIR"
'''


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deploy a local Laravel project to the Raspberry Pi template stack."
    )
    parser.add_argument("--project-name", required=True, help="Folder name to create in /opt on the Pi")
    parser.add_argument("--local-path", required=True, help="Path to local Laravel project root")
    parser.add_argument("--host", default="rpi", help="SSH host alias or user@ip")
    parser.add_argument("--host-ip", default="192.168.2.96", help="Pi IP used for APP_URL and printed URLs")
    parser.add_argument("--template-dir", default="/opt/pi-webserver", help="Template folder on the Pi")

    parser.add_argument("--http-port", type=int, help="Optional HTTP port override")
    parser.add_argument("--db-port", type=int, help="Optional DB port override")
    parser.add_argument("--pma-port", type=int, help="Optional phpMyAdmin port override")
    parser.add_argument("--mailpit-ui-port", type=int, help="Optional Mailpit UI port override")
    parser.add_argument("--mailpit-smtp-port", type=int, help="Optional Mailpit SMTP port override")

    parser.add_argument("--skip-migrate", action="store_true")
    args = parser.parse_args()

    local_path = Path(args.local_path).resolve()
    validate_local_project(local_path)

    used_ports = get_used_ports(args.host)
    auto_ports = choose_ports(used_ports)

    ports = {
        "http_port": args.http_port or auto_ports["http_port"],
        "db_port": args.db_port or auto_ports["db_port"],
        "pma_port": args.pma_port or auto_ports["pma_port"],
        "mailpit_ui_port": args.mailpit_ui_port or auto_ports["mailpit_ui_port"],
        "mailpit_smtp_port": args.mailpit_smtp_port or auto_ports["mailpit_smtp_port"],
    }

    chosen = set(ports.values())

    if len(chosen) != 5:
        raise SystemExit(f"Ports must be unique: {ports}")

    if any(port in used_ports for port in chosen):
        raise SystemExit(
            f"Port already in use.\nUsed: {sorted(used_ports)}\nChosen: {ports}"
        )

    project_dir = f"/opt/{args.project_name}"
    remote_site = f"{args.host}:{project_dir}/site/"

    staging = make_staging_copy(local_path)
    patch_env(staging / ".env", args.host_ip)

    try:
        auto_mode = not any([
            args.http_port,
            args.db_port,
            args.pma_port,
            args.mailpit_ui_port,
            args.mailpit_smtp_port,
        ])

        print("\n==> Auto-selected ports" if auto_mode else "\n==> Using supplied port overrides where provided")
        print(json.dumps(ports, indent=2))

        print("\n==> Preparing remote project scaffold")
        ssh(
            args.host,
            build_remote_script(
                args.project_name,
                ports,
                args.template_dir,
            ),
        )

        print("\n==> Uploading Laravel project")
        for item in staging.iterdir():
            scp_item(item, remote_site)

        print("\n==> Starting containers")
        ssh(args.host, f"cd {project_dir} && docker compose up -d --build")

        print("\n==> Fixing Laravel file permissions")
        ssh(
            args.host,
            f'''cd {project_dir} && docker compose exec -T php sh -lc "
        mkdir -p /var/www/html/storage/framework/views
        mkdir -p /var/www/html/storage/framework/cache
        mkdir -p /var/www/html/storage/framework/sessions
        mkdir -p /var/www/html/storage/logs
        mkdir -p /var/www/html/bootstrap/cache
        find /var/www/html -type d -exec chmod 755 {{}} \\;
        find /var/www/html -type f -exec chmod 644 {{}} \\;
        chmod -R 777 /var/www/html/storage /var/www/html/bootstrap/cache
        touch /var/www/html/storage/logs/laravel.log
        chmod 666 /var/www/html/storage/logs/laravel.log
        "'''
        )

        print("\n==> Installing Composer dependencies")
        ssh(
            args.host,
            f"cd {project_dir} && docker compose exec -T php composer install --no-interaction --prefer-dist --optimize-autoloader"
        )
        
        print("\n==> Generating Laravel app key")
        ssh(
            args.host,
            f"cd {project_dir} && docker compose exec -T php php artisan key:generate --force"
        )
        
        print("\n==> Verifying Laravel app key")
        ssh(
            args.host,
            f"""cd {project_dir} && docker compose exec -T php sh -lc '
        key=$(grep "^APP_KEY=" .env | cut -d= -f2-)
        if [ -z "$key" ]; then
        echo "APP_KEY is empty"
        exit 1
        fi
        echo "APP_KEY looks set"
        '"""
        )
        
        print("\n==> Waiting for MySQL to accept connections")
        ssh(
            args.host,
            f'''cd {project_dir} && sh -lc '
            for i in $(seq 1 30); do
            if docker compose exec -T mysql mysqladmin ping -h localhost -uapp -papp --silent; then
                exit 0
            fi
            echo "MySQL not ready yet... ($i/30)"
            sleep 2
            done
            echo "MySQL did not become ready in time"
            exit 1
            ' '''
        )
        
        if not args.skip_migrate:
            print("\n==> Running migrations")
            ssh(
                args.host,
                f"cd {project_dir} && docker compose exec -T php php artisan migrate --force"
            )

        print("\n==> Clearing Laravel caches")
        ssh(
            args.host,
            f"cd {project_dir} && docker compose exec -T php php artisan optimize:clear"
        )

        print("\n✅ Deploy complete")
        print(f"Laravel:     http://{args.host_ip}:{ports['http_port']}")
        print(f"phpMyAdmin:  http://{args.host_ip}:{ports['pma_port']}")
        print(f"Mailpit UI:  http://{args.host_ip}:{ports['mailpit_ui_port']}")
        print(f"Mailpit SMTP host={args.host_ip} port={ports['mailpit_smtp_port']}")

    finally:
        shutil.rmtree(staging.parent, ignore_errors=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(f"\nFAILED ({exc.returncode})")
        sys.exit(exc.returncode)