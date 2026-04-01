from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class DeployFormData:
    project_name: str = ""
    local_path: str = ""
    host: str = "rpi"
    host_ip: str = "192.168.2.96"
    template_dir: str = "/opt/pi-webserver"

    http_port: str = ""
    db_port: str = ""
    pma_port: str = ""
    mailpit_ui_port: str = ""
    mailpit_smtp_port: str = ""

    skip_migrate: bool = False

    def to_dict(self):
        return asdict(self)


class DeployViewModel:

    def __init__(self, script_name: str = "main.py"):
        self.script_name = script_name


    def validate(self, data: DeployFormData):

        errors = []

        if not data.project_name:
            errors.append("project name required")

        if not data.local_path:
            errors.append("local path required")

        elif not Path(data.local_path).exists():
            errors.append("local path does not exist")

        if not data.host:
            errors.append("host required")

        if not data.host_ip:
            errors.append("host ip required")

        return errors


    def build_command(self, data: DeployFormData):

        cmd = [
            "python",
            self.script_name,

            "--project-name",
            data.project_name,

            "--local-path",
            data.local_path,

            "--host",
            data.host,

            "--host-ip",
            data.host_ip,

            "--template-dir",
            data.template_dir,
        ]


        optional_ports = {

            "--http-port": data.http_port,
            "--db-port": data.db_port,
            "--pma-port": data.pma_port,
            "--mailpit-ui-port": data.mailpit_ui_port,
            "--mailpit-smtp-port": data.mailpit_smtp_port,
        }


        for flag, value in optional_ports.items():

            if value:
                cmd.extend([flag, value])


        if data.skip_migrate:
            cmd.append("--skip-migrate")


        return cmd