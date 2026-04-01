from __future__ import annotations

import subprocess
import threading
from collections.abc import Callable, Sequence


OutputCallback = Callable[[str], None]
FinishCallback = Callable[[int], None]
ErrorCallback = Callable[[str], None]


class ProcessRunner:
    def __init__(self) -> None:
        self._process: subprocess.Popen[str] | None = None
        self._thread: threading.Thread | None = None

    @property
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def run(
        self,
        command: Sequence[str],
        *,
        on_output: OutputCallback,
        on_finish: FinishCallback,
        on_error: ErrorCallback,
        cwd: str | None = None,
    ) -> None:
        if self.is_running:
            raise RuntimeError("A process is already running.")

        def worker() -> None:
            try:
                self._process = subprocess.Popen(
                    list(command),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    cwd=cwd,
                )

                assert self._process.stdout is not None

                for line in self._process.stdout:
                    on_output(line)

                return_code = self._process.wait()
                on_finish(return_code)

            except Exception as exc:
                on_error(str(exc))
            finally:
                self._process = None

        self._thread = threading.Thread(target=worker, daemon=True)
        self._thread.start()

    def terminate(self) -> bool:
        if not self.is_running or self._process is None:
            return False

        self._process.terminate()
        return True
    
    