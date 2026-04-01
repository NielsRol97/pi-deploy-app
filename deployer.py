from __future__ import annotations

import json
import shutil
from pathlib import Path

from env import patch_env
from models import DeployConfig
from remote import RemoteHost
from scaffold import build_remote_script
from staging import make_staging_copy


class LaravelPiDeployer:
    def __init__(self, config: DeployConfig, remote: RemoteHost) -> None:
        self.config = config
        self.remote = remote

    def deploy(self) -> None:
        staging = make_staging_copy(self.config.local_path)
        patch_env(staging / ".env", self.config.host_ip)

        try:
            self.print_port_summary()
            self.prepare_remote_project()
            self.upload_project(staging)
            self.start_containers()
            self.fix_permissions()
            self.install_composer()
            self.generate_app_key()
            self.verify_app_key()
            self.wait_for_mysql()

            if not self.config.skip_migrate:
                self.run_migrations()

            self.clear_caches()
            self.print_success_summary()
        finally:
            shutil.rmtree(staging.parent, ignore_errors=True)

    def print_port_summary(self) -> None:
        print("\n==> Selected ports")
        print(json.dumps(self.config.ports.to_dict(), indent=2))

    def prepare_remote_project(self) -> None:
        print("\n==> Preparing remote project scaffold")
        self.remote.ssh(
            build_remote_script(
                self.config.project_name,
                self.config.ports,
                self.config.template_dir,
            )
        )

    def upload_project(self, staging: Path) -> None:
        print("\n==> Uploading Laravel project")
        for item in staging.iterdir():
            self.remote.scp_item(item, self.config.remote_site)

    def start_containers(self) -> None:
        print("\n==> Starting containers")
        self.remote.ssh(
            f"cd {self.config.project_dir} && docker compose up -d --build"
        )

    def fix_permissions(self) -> None:
        print("\n==> Fixing Laravel file permissions")
        self.remote.ssh(
            f'''cd {self.config.project_dir} && docker compose exec -T php sh -lc "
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

    def install_composer(self) -> None:
        print("\n==> Installing Composer dependencies")
        self.remote.ssh(
            f"cd {self.config.project_dir} && "
            "docker compose exec -T php composer install "
            "--no-interaction --prefer-dist --optimize-autoloader"
        )

    def generate_app_key(self) -> None:
        print("\n==> Generating Laravel app key")
        self.remote.ssh(
            f"cd {self.config.project_dir} && "
            "docker compose exec -T php php artisan key:generate --force"
        )

    def verify_app_key(self) -> None:
        print("\n==> Verifying Laravel app key")
        self.remote.ssh(
            f"""cd {self.config.project_dir} && docker compose exec -T php sh -lc '
key=$(grep "^APP_KEY=" .env | cut -d= -f2-)
if [ -z "$key" ]; then
  echo "APP_KEY is empty"
  exit 1
fi
echo "APP_KEY looks set"
'"""
        )

    def wait_for_mysql(self) -> None:
        print("\n==> Waiting for MySQL to accept connections")
        self.remote.ssh(
            f"""cd {self.config.project_dir} && sh -lc 'for i in $(seq 1 30); do
    if docker compose exec -T php php -r "try {{
        new PDO(\\"mysql:host=mysql;port=3306;dbname=app\\", \\"app\\", \\"app\\");
        echo \\"MySQL connection OK\\\\n\\";
    }} catch (Throwable \\$e) {{
        exit(1);
    }}"; then
        exit 0
    fi
    echo "MySQL not ready yet... ($i/30)"
    sleep 2
    done
    echo "MySQL did not become ready in time"
    exit 1'"""
        )

    def run_migrations(self) -> None:
        print("\n==> Running migrations")
        command = f"""
    cd {self.config.project_dir} && sh -lc '
    for i in $(seq 1 5); do
    if docker compose exec -T php php artisan migrate --force; then
        exit 0
    fi
    echo "Migration failed, retrying... ($i/5)"
    sleep 3
    done
    echo "Migration failed after retries"
    exit 1
    '
    """.strip()

        self.remote.ssh(command)

    def clear_caches(self) -> None:
        print("\n==> Clearing Laravel caches")
        self.remote.ssh(
            f"cd {self.config.project_dir} && docker compose exec -T php php artisan optimize:clear"
        )

    def print_success_summary(self) -> None:
        ports = self.config.ports

        print("\n Deploy complete")
        print(f"Laravel:     http://{self.config.host_ip}:{ports.http_port}")
        print(f"phpMyAdmin:  http://{self.config.host_ip}:{ports.pma_port}")
        print(f"Mailpit UI:  http://{self.config.host_ip}:{ports.mailpit_ui_port}")
        print(f"Mailpit SMTP host={self.config.host_ip} port={ports.mailpit_smtp_port}")