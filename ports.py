from __future__ import annotations

import json

from config import (
    BASE_DB,
    BASE_HTTP,
    BASE_MAILPIT_SMTP,
    BASE_MAILPIT_UI,
    BASE_PMA,
)
from models import Ports
from remote import RemoteHost


def get_used_ports(remote: RemoteHost) -> set[int]:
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

    result = remote.ssh(cmd, capture=True)
    stdout = result.stdout.strip() if result.stdout else "[]"

    try:
        return set(json.loads(stdout))
    except Exception as exc:
        raise SystemExit(
            f"Could not parse used ports from Pi.\nRaw output:\n{stdout}"
        ) from exc


def choose_ports(used_ports: set[int]) -> Ports:
    offset = 0

    while True:
        candidate = Ports(
            http_port=BASE_HTTP + offset,
            db_port=BASE_DB + offset,
            pma_port=BASE_PMA + offset,
            mailpit_ui_port=BASE_MAILPIT_UI + offset,
            mailpit_smtp_port=BASE_MAILPIT_SMTP + offset,
        )

        if all(port not in used_ports for port in candidate.values()):
            return candidate

        offset += 1


def resolve_ports(
    used_ports: set[int],
    *,
    http_port: int | None = None,
    db_port: int | None = None,
    pma_port: int | None = None,
    mailpit_ui_port: int | None = None,
    mailpit_smtp_port: int | None = None,
) -> Ports:
    auto_ports = choose_ports(used_ports)

    ports = Ports(
        http_port=http_port or auto_ports.http_port,
        db_port=db_port or auto_ports.db_port,
        pma_port=pma_port or auto_ports.pma_port,
        mailpit_ui_port=mailpit_ui_port or auto_ports.mailpit_ui_port,
        mailpit_smtp_port=mailpit_smtp_port or auto_ports.mailpit_smtp_port,
    )

    chosen = ports.values()

    if len(chosen) != 5:
        raise SystemExit(f"Ports must be unique: {ports.to_dict()}")

    if any(port in used_ports for port in chosen):
        raise SystemExit(
            f"Port already in use.\n"
            f"Used: {sorted(used_ports)}\n"
            f"Chosen: {ports.to_dict()}"
        )

    return ports