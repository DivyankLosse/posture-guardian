import os

import pytest

try:
    from PySide6.QtWidgets import QApplication, QPushButton
    HAS_PYSIDE = True
except ImportError:
    HAS_PYSIDE = False

pytestmark = pytest.mark.skipif(not HAS_PYSIDE, reason="PySide6 is not available")


@pytest.fixture(scope="module")
def app():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    instance = QApplication.instance()
    if instance is None:
        instance = QApplication([])
    return instance


def _painted_pixels(pixmap) -> int:
    image = pixmap.toImage()
    return sum(
        1
        for x in range(image.width())
        for y in range(image.height())
        if image.pixelColor(x, y).alpha() > 0
    )


def test_icon_set_is_present(app):
    from common.icons import available_icons
    names = available_icons()
    assert names, "no icons found -- check that common/assets/icons ships"
    # Names referenced from UI code. Losing one silently would leave a
    # button with no icon rather than an error.
    for required in ("play", "skip", "check", "calendar", "spark", "rest"):
        assert required in names


def test_every_icon_renders_something(app):
    """A malformed SVG renders as a fully transparent pixmap without
    raising. Counting painted pixels is the only way to catch that."""
    from common.icons import available_icons, icon_pixmap
    from common.theme import INK

    blank = [n for n in available_icons()
             if _painted_pixels(icon_pixmap(n, INK)) == 0]
    assert blank == [], f"these icons rendered blank: {blank}"


def test_recolouring_changes_the_output(app):
    """If the currentColor substitution silently failed, both renders would
    be identical and every icon would come out the same colour."""
    from common.icons import icon_pixmap
    from common.theme import AMBER, SAGE

    assert icon_pixmap("play", SAGE).toImage() != icon_pixmap("play", AMBER).toImage()


def test_unknown_icon_raises_and_names_the_alternatives(app):
    from common.icons import icon_pixmap
    with pytest.raises(FileNotFoundError) as excinfo:
        icon_pixmap("definitely_not_an_icon")
    assert "definitely_not_an_icon" in str(excinfo.value)
    assert "play" in str(excinfo.value)


def test_requested_size_is_honoured(app):
    from common.icons import icon_pixmap
    from common.theme import ICON_SM

    pixmap = icon_pixmap("check", size=ICON_SM)
    assert pixmap.width() == int(ICON_SM * pixmap.devicePixelRatio())


def test_set_button_icon_attaches_a_real_icon(app):
    from common.icons import set_button_icon

    button = QPushButton("Start Day")
    assert button.icon().isNull()
    set_button_icon(button, "play")
    assert not button.icon().isNull()
