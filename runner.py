from __future__ import annotations

import subprocess


class CommandRunner:
    def run(
        self,
        cmd: list[str],
        *,
        check: bool = True,
        capture: bool = False,
    ) -> subprocess.CompletedProcess:
        print(f"$ {' '.join(cmd)}")
        return subprocess.run(
            cmd,
            check=check,
            text=True,
            capture_output=capture,
        )
        