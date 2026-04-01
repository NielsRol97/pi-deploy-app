from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Ports:
    http_port: int
    db_port: int
    pma_port: int
    mailpit_ui_port: int
    mailpit_smtp_port: int

    def values(self) -> set[int]:
        return {
            self.http_port,
            self.db_port,
            self.pma_port,
            self.mailpit_ui_port,
            self.mailpit_smtp_port,
        }

    def to_dict(self) -> dict[str, int]:
        return {
            "http_port": self.http_port,
            "db_port": self.db_port,
            "pma_port": self.pma_port,
            "mailpit_ui_port": self.mailpit_ui_port,
            "mailpit_smtp_port": self.mailpit_smtp_port,
        }


@dataclass(frozen=True)
class DeployConfig:
    project_name: str
    local_path: Path
    host: str
    host_ip: str
    template_dir: str
    ports: Ports
    skip_migrate: bool

    @property
    def project_dir(self) -> str:
        return f"/opt/{self.project_name}"

    @property
    def remote_site(self) -> str:
        return f"{self.host}:{self.project_dir}/site/"