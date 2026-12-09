import os

import pytest

try:
    from PySide6.QtWidgets import QApplication
    HAS_PYSIDE = True
except ImportError:
    HAS_PYSIDE = False

# Unguarded on purpose: a broken import inside the app must fail collection,
# not masquerade as "PySide6 is not available".
from align.main import HOME, LOG, NAV_KEYS, POSES, AlignApp
from common.theme import CARD_HEIGHT_POSE, POSE_CARD_MIN_WIDTH
from yoga.ui.pose_browser import PoseBrowser

pytestmark = pytest.mark.skipif(not HAS_PYSIDE, reason="PySide6 is not available")


@pytest.fixture
def app():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    instance = QApplication.instance()
    if instance is None:
        instance = QApplication([])
    return instance


@pytest.fixture
def shell(app, monkeypatch, tmp_path):
    for module in ("common.preferences", "yoga.programmes.progress",
                   "yoga.history.practice_log"):
        monkeypatch.setattr(f"{module}.align_data_path",
                            lambda name: tmp_path / name)
    widget = AlignApp()
    widget.resize(1280, 800)
    widget.show()
    app.processEvents()
    yield widget
    widget.close()


def test_shell_has_three_destinations(shell):
    assert [shell.nav.widget(key).text() for key in NAV_KEYS] == [
        "Home", "Poses", "Practice log"]


def test_navigation_switches_pages(shell, app):
    for index in (HOME, POSES, LOG):
        shell.go_to(index)
        app.processEvents()
        assert shell.stack.currentIndex() == index
        assert shell.sidebar.isVisible(), "sidebar belongs on every non-practice page"


def test_sidebar_hides_during_practice(shell, app):
    """While the camera runs the user should see themselves, not navigation."""
    shell.yoga.stack.setCurrentIndex(1)
    app.processEvents()
    assert not shell.sidebar.isVisible()

    shell.yoga.stack.setCurrentIndex(0)
    app.processEvents()
    assert shell.sidebar.isVisible()
    assert shell.stack.currentIndex() == HOME


def test_mediapipe_is_not_loaded_just_to_browse(shell):
    """Constructing the extractor loads the pose model. Someone opening the
    app to look at poses should not pay for that."""
    assert shell._extractor is None


def test_extractor_is_bound_before_the_first_frame(shell, app):
    """setCurrentIndex emits synchronously from start_pose, ahead of the
    frame timer, so practice never runs with a None extractor."""
    shell.yoga.stack.setCurrentIndex(1)
    app.processEvents()
    assert shell.yoga.extractor is not None


@pytest.fixture
def browser(app, shell):
    """The Poses page must be the current stack page: a widget on a
    non-current page has no viewport size and reports isVisible() False,
    so measuring it from Home tests nothing."""
    shell.go_to(POSES)
    app.processEvents()
    shell.browser.rebuild()
    return shell.browser


def test_browser_shows_the_whole_library(app, shell, browser):
    assert len(browser.pose_cards) == len(shell.pose_library)


def test_grid_reflows_with_width(app, shell, browser):
    widths = {}
    for width in (900, 1280, 1600):
        shell.resize(width, 800)
        app.processEvents()
        browser.rebuild()
        widths[width] = browser.column_count()
    assert widths[900] < widths[1600], f"grid did not reflow: {widths}"
    assert all(count >= 1 for count in widths.values())


def test_cards_are_short_enough_to_show_several_rows(app, shell, browser):
    """The reason this screen exists: 50 poses at the old 232px card height
    left barely two rows visible."""
    viewport = browser.scroll.viewport()
    rows_visible = viewport.height() // CARD_HEIGHT_POSE
    assert rows_visible >= 3
    assert rows_visible * browser.column_count() >= 12


def test_search_filters_and_empty_state_appears(app, shell, browser):
    browser.search_input.setText("warrior")
    app.processEvents()
    assert browser.visible_pose_ids()
    assert all("warrior" in pid for pid in browser.visible_pose_ids())

    browser.search_input.setText("zzzznotapose")
    app.processEvents()
    assert browser.empty_state.isVisible()
    assert not browser.scroll.isVisible()

    browser.search_input.setText("")
    app.processEvents()
    assert browser.scroll.isVisible()


def test_choosing_a_pose_starts_practice(app, shell, monkeypatch):
    started = []
    monkeypatch.setattr(shell.yoga, "start_pose", lambda pid: started.append(pid))
    shell.go_to(POSES)
    shell.browser.pose_chosen.emit("mountain_pose")
    app.processEvents()
    assert started == ["mountain_pose"]
    assert shell.stack.currentIndex() == HOME


def test_pose_browser_survives_an_empty_library(app):
    """A library filtered to nothing must show the empty state, not divide
    by a zero column count."""
    browser = PoseBrowser({})
    browser.resize(1280, 800)
    browser.rebuild()
    assert browser.pose_cards == []
    assert browser.column_count() >= 1


def test_min_card_width_is_a_token():
    assert POSE_CARD_MIN_WIDTH > 0 and CARD_HEIGHT_POSE > 0
