"""The inspector's bridge, when its task panel closes during an edit.

Run with: python3 tests/test_inspector_bridge.py
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import fakes  # noqa: E402
import shiboken6  # noqa: E402
from PySide6 import QtWidgets  # noqa: E402

App, Gui = fakes.install()
APP = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

from freecad.nxt.core import log  # noqa: E402
from freecad.nxt.inspector import bridge as inspector_bridge  # noqa: E402


class ClosedDuringEdit(unittest.TestCase):
    """OK or Cancel, taken while the edit recomputes, deletes the bridge."""

    def setUp(self) -> None:
        self.bridge = inspector_bridge.InspectorBridge(task=True)
        self.errors: list[str] = []
        for patcher in (mock.patch.object(log, "error", self.errors.append),
                        # Where PySide sends what leaves a slot.
                        mock.patch.object(sys, "excepthook", self.escaped)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def escaped(self, kind: type[BaseException], *_rest: object) -> None:
        self.errors.append("escaped: " + kind.__name__)

    def close(self, *_args: object, **_kwargs: object) -> bool:
        shiboken6.delete(self.bridge)
        return True

    def test_a_value(self) -> None:
        with mock.patch.object(inspector_bridge.inspector, "apply_many",
                               self.close):
            self.bridge.setValue("Occurrences", "=Sheet.count", "")
            self.bridge.apply_pending()
        self.assertFalse(shiboken6.isValid(self.bridge))
        self.assertEqual(self.errors, [])

    def test_a_pick(self) -> None:
        App.ActiveDocument = None
        self.bridge._picking = "Axis"
        with mock.patch.object(self.bridge, "_take_picks", self.close):
            self.bridge._timer.timeout.emit()
        self.assertFalse(shiboken6.isValid(self.bridge))
        self.assertEqual(self.errors, [])

    def test_a_refresh_still_waiting(self) -> None:
        self.bridge._refresh_later()
        self.close()
        APP.processEvents()
        self.assertEqual(self.errors, [])

    def test_a_failure_in_an_open_panel_is_reported(self) -> None:
        def fail() -> None:
            raise ValueError
        self.bridge._defer(fail)
        self.bridge.apply_pending()
        self.assertEqual(len(self.errors), 1)


if __name__ == "__main__":
    unittest.main()
