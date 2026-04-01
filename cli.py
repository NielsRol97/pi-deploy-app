#!/usr/bin/env python3
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from config import DEFAULT_HOST, DEFAULT_HOST_IP, DEFAULT_TEMPLATE_DIR
from deployer import LaravelPiDeployer
from models import DeployConfig
from ports import get_used_ports, resolve_ports
from remote import RemoteHost
from runner import CommandRunner
from staging import validate_local_project

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deploy a local Laravel project to the Raspberry Pi template stack."
    )
    parser.add_argument("--project-name", required=True, help="Folder name to create in /opt on the Pi")
    parser.add_argument("--local-path", required=True, help="Path to local Laravel project root")
    parser.add_argument("--host", default=DEFAULT_HOST, help="SSH host alias or user@ip")
    parser.add_argument("--host-ip", default=DEFAULT_HOST_IP, help="Pi IP used for APP_URL and printed URLs")
    parser.add_argument("--template-dir", default=DEFAULT_TEMPLATE_DIR, help="Template folder on the Pi")

    parser.add_argument("--http-port", type=int, help="Optional HTTP port override")
    parser.add_argument("--db-port", type=int, help="Optional DB port override")
    parser.add_argument("--pma-port", type=int, help="Optional phpMyAdmin port override")
    parser.add_argument("--mailpit-ui-port", type=int, help="Optional Mailpit UI port override")
    parser.add_argument("--mailpit-smtp-port", type=int, help="Optional Mailpit SMTP port override")

    parser.add_argument("--skip-migrate", action="store_true")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    local_path = Path(args.local_path).resolve()
    validate_local_project(local_path)

    runner = CommandRunner()
    remote = RemoteHost(args.host, runner)

    used_ports = get_used_ports(remote)
    ports = resolve_ports(
        used_ports,
        http_port=args.http_port,
        db_port=args.db_port,
        pma_port=args.pma_port,
        mailpit_ui_port=args.mailpit_ui_port,
        mailpit_smtp_port=args.mailpit_smtp_port,
    )

    config = DeployConfig(
        project_name=args.project_name,
        local_path=local_path,
        host=args.host,
        host_ip=args.host_ip,
        template_dir=args.template_dir,
        ports=ports,
        skip_migrate=args.skip_migrate,
    )

    deployer = LaravelPiDeployer(config, remote)
    deployer.deploy()


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(f"\nFAILED ({exc.returncode})")
        sys.exit(exc.returncode)