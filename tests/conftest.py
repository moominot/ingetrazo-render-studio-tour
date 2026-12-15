import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.environ.get("INGETRAZO_SRC", "."))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class _MemSettings:
    """What the edit window of a label remembers, kept in memory: the tests never touch the settings of whoever runs them."""
    store: dict = {}

    def value(self, key, default=None):
        return self.store.get(key, default)

    def setValue(self, key, value):
        self.store[key] = value


@pytest.fixture(autouse=True)
def _window_memory(monkeypatch):
    _MemSettings.store = {}
    try:
        from visita_virtual import label_editor
    except Exception:  # noqa: BLE001 - a test that runs without the program's modules
        return
    monkeypatch.setattr(label_editor, "QSettings", _MemSettings)
