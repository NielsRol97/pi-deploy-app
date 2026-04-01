from __future__ import annotations

from models import Ports


def build_remote_script(project_name: str, ports: Ports, template_dir: str) -> str:
    project_dir = f"/opt/{project_name}"
    port_map = ports.to_dict()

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
    ('"80:80"', '"{port_map["http_port"]}:80"'),
    ('"3306:3306"', '"{port_map["db_port"]}:3306"'),
    ('"8080:80"', '"{port_map["pma_port"]}:80"'),
    ('"8025:8025"', '"{port_map["mailpit_ui_port"]}:8025"'),
    ('"1025:1025"', '"{port_map["mailpit_smtp_port"]}:1025"'),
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