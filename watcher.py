from __future__ import annotations

import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .sync import should_sync, sync_file


class SyncEventHandler(FileSystemEventHandler):

    def __init__(self, local_root: Path, remote_root: str, host: str):
        self.local_root = local_root
        self.remote_root = remote_root
        self.host = host
        self.last_sync = 0

    def on_modified(self, event):

        if event.is_directory:
            return

        path = Path(event.src_path)

        if not should_sync(path):
            return

        now = time.time()

        if now - self.last_sync < 1:
            return

        self.last_sync = now

        print("sync:", path)

        sync_file(
            self.local_root,
            path,
            self.remote_root,
            self.host,
        )


def start_watch(local_root: Path, remote_root: str, host: str):

    handler = SyncEventHandler(local_root, remote_root, host)

    observer = Observer()
    observer.schedule(handler, str(local_root), recursive=True)

    observer.start()

    print("Watching backend for changes...")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        observer.stop()

    observer.join()