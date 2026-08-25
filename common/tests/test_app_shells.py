import os

import pytest

try:
    from PySide6.QtWidgets import QApplication, QPushButton
    HAS_PYSIDE = True
except ImportError:
    HAS_PYSIDE = False

# App imports stay UNGUARDED on purpose. Wrapping them in the try above
# would turn any broken import inside the apps into "PySide6 is not
# available" and skip the test -- which is exactly how a missing ICON_SM
# import once shipped with a green suite.
from align.main import AlignApp
from poise.main import PoiseController, main
from poise.window import PoiseWindow

pytestmark = pytest.mark.skipif(not HAS_PYSIDE, reason="PySide6 is not available")


@pytest.fixture
def app():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    instance = QApplication.instance()
    if instance is None:
        instance = QApplication([])
    return instance


def test_poise_launches_to_the_landing_window_not_the_camera(app, monkeypatch):
    """Poise must open its landing window without touching the webcam.
    Starting monitoring on launch would grab the camera before the user
    has asked for it."""
    started = []
    monkeypatch.setattr("client.main.PostureWidget.start",
                        lambda self: started.append(True))
    monkeypatch.setattr("sys.exit", lambda code: None)
    monkeypatch.setattr(app, "exec", lambda *a, **k: 0)

    shown = []
    monkeypatch.setattr(PoiseWindow, "show", lambda self: shown.append(True))

    main()

    assert shown, "the landing window was never shown"
    assert not started, "monitoring must not start until requested"


def test_poise_controller_toggles_monitoring(app, monkeypatch):
    calls = {"start": 0, "pause": 0}
    monkeypatch.setattr("client.main.PostureWidget.start",
                        lambda self: calls.__setitem__("start", calls["start"] + 1))
    monkeypatch.setattr("client.main.PostureWidget.pause_watching",
                        lambda self: calls.__setitem__("pause", calls["pause"] + 1))
    monkeypatch.setattr("client.main.PostureWidget.show", lambda self: None)
    monkeypatch.setattr("client.main.PostureWidget.hide", lambda self: None)

    controller = PoiseController(app)
    assert not controller.window.is_monitoring()

    controller.window.start_requested.emit()
    assert calls["start"] == 1
    assert controller.window.is_monitoring()
    assert controller.window.toggle_button.text() == "Pause"

    controller.window.pause_requested.emit()
    assert calls["pause"] == 1
    assert not controller.window.is_monitoring()
    assert controller.window.toggle_button.text() == "Start monitoring"


def test_poise_window_has_its_controls(app):
    window = PoiseWindow()
    labels = {b.text() for b in window.findChildren(QPushButton)}
    for expected in ("Start monitoring", "Show widget", "Minimise", "Quit"):
        assert expected in labels


def test_minimise_never_hides_the_window_without_a_tray(app):
    """Hiding to a tray that does not exist would leave no way back."""
    window = PoiseWindow()
    window.show()
    window.minimise_to_tray()
    if window.has_tray():
        assert not window.isVisible()
    else:
        assert window.isVisible() and window.isMinimized()
    window.restore_from_tray()
    assert window.isVisible()


def test_align_app_construction(app, monkeypatch, tmp_path):
    monkeypatch.setattr("common.preferences.align_data_path",
                        lambda name: tmp_path / name)
    monkeypatch.setattr("yoga.programmes.progress.align_data_path",
                        lambda name: tmp_path / name)
    monkeypatch.setattr("yoga.history.practice_log.align_data_path",
                        lambda name: tmp_path / name)

    shell = AlignApp()
    assert shell is not None
    shell.close()
