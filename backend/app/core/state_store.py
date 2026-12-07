"""Lightweight atomic JSON persistence for local restart survival."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

_DEFAULT_STATE_PATH = Path(__file__).resolve().parents[2] / ".routex_state.json"


def get_state_path() -> Path:
    override = os.environ.get("ROUTEX_STATE_FILE")
    return Path(override) if override else _DEFAULT_STATE_PATH


def load_state() -> dict[str, Any]:
    path = get_state_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_state_section(section: str, data: Any) -> None:
    path = get_state_path()
    state = load_state()
    state[section] = data
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, default=str), encoding="utf-8")
    tmp.replace(path)
