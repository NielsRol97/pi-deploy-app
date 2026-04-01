from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PROFILE_FILE = Path.home() / ".pi_deploy_profiles.json"


def load_profiles() -> dict[str, dict[str, Any]]:
    if not PROFILE_FILE.exists():
        return {}

    try:
        return json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_profiles(profiles: dict[str, dict[str, Any]]) -> None:
    PROFILE_FILE.write_text(
        json.dumps(profiles, indent=2),
        encoding="utf-8",
    )


def save_profile(name: str, data: dict[str, Any]) -> None:
    profiles = load_profiles()
    profiles[name] = data
    save_profiles(profiles)


def delete_profile(name: str) -> None:
    profiles = load_profiles()
    profiles.pop(name, None)
    save_profiles(profiles)


def get_profile(name: str) -> dict[str, Any] | None:
    return load_profiles().get(name)