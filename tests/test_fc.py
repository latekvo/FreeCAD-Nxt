"""Typed FreeCAD wrappers (core/fc.py).

Run with: python3 tests/test_fc.py
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import fakes  # noqa: E402

App, Gui = fakes.install()

from freecad.nxt.core import fc  # noqa: E402


class PartWorkbench:
    """A Python workbench before Initialize(): no C++ side yet."""

    def name(self) -> str:
        raise AttributeError(
            "'PartWorkbench' object has no attribute '__Workbench__'")


class ActiveWorkbench(unittest.TestCase):

    def active(self, workbench: object) -> str:
        with mock.patch.object(Gui, "activeWorkbench", create=True,
                               new=lambda: workbench):
            return fc.active_workbench_name()

    def test_a_loaded_workbench_names_itself(self) -> None:
        loaded = mock.Mock(**{"name.return_value": "SketcherWorkbench"})
        self.assertEqual(self.active(loaded), "SketcherWorkbench")

    def test_one_loading_for_the_first_time_by_its_class(self) -> None:
        self.assertEqual(self.active(PartWorkbench()), "PartWorkbench")

    def test_none_while_there_is_none(self) -> None:
        def raises() -> object:
            raise AssertionError("No active workbench")
        with mock.patch.object(Gui, "activeWorkbench", create=True,
                               new=raises):
            self.assertEqual(fc.active_workbench_name(), "")


class SetEdit(unittest.TestCase):
    """A pattern's panel needs a 3D view in front, or FreeCAD crashes."""

    def edit(self, active: object, views: list[object],
             kind: str = "PartDesign::Transformed") -> list[str]:
        log: list[str] = []
        doc = mock.Mock(ActiveView=active)
        doc.mdiViewsOfType.return_value = views
        doc.createView.side_effect = lambda _t: log.append("create")
        doc.setEdit.side_effect = lambda *_a: log.append("edit")
        window = mock.Mock()
        window.setActiveWindow.side_effect = log.append
        obj = mock.Mock(Parents=())
        obj.isDerivedFrom.side_effect = lambda base: base == kind
        with mock.patch.object(Gui, "getMainWindow", create=True,
                               new=lambda: window):
            fc.set_edit(doc, obj)
        return log

    def test_a_spreadsheet_in_front_gives_way_first(self) -> None:
        self.assertEqual(self.edit(object(), ["3d"]), ["3d", "edit"])

    def test_a_closed_3d_view_is_opened(self) -> None:
        self.assertEqual(self.edit(object(), []), ["create", "edit"])

    def test_a_3d_view_in_front_stays(self) -> None:
        view = mock.Mock(spec=["getSceneGraph"])
        self.assertEqual(self.edit(view, ["other"]), ["edit"])

    def test_a_drawing_stays_in_front_for_its_own_items(self) -> None:
        self.assertEqual(self.edit(object(), ["3d"], "TechDraw::DrawView"),
                         ["edit"])


if __name__ == "__main__":
    unittest.main()
