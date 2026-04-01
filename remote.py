from __future__ import annotations

import subprocess
from pathlib import Path

from runner import CommandRunner


class RemoteHost:
    def __init__(self, host: str, runner: CommandRunner) -> None:
        self.host = host
        self.runner = runner

    def ssh(self, command: str, *, capture: bool = False) -> subprocess.CompletedProcess:
        return self.runner.run(["ssh", self.host, command], capture=capture)

    def scp_item(self, local_path: Path, remote_target: str) -> None:
        self.runner.run(["scp", "-r", str(local_path), remote_target])