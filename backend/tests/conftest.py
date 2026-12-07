from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolated_state_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Isolate local state persistence per test so tests never share .routex_state.json."""
    monkeypatch.setenv("ROUTEX_STATE_FILE", str(tmp_path / "routex_test_state.json"))
