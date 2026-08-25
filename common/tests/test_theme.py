"""Guards the design system. These exist so a future edit cannot quietly
reintroduce the drift this module was created to remove."""
import re

import pytest

from common import theme

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

COLOUR_NAMES = [
    "BG", "PANEL", "PANEL_LIFT", "SURFACE_2", "ART_WELL",
    "BORDER", "INK", "INK_SOFT", "INK_FAINT",
    "AMBER", "SAGE", "CLAY", "SLATE", "NEUTRAL_BAR",
]


@pytest.fixture(scope="module", autouse=True)
def qt_app():
    """QFont needs an application instance on some platforms."""
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def test_every_colour_is_valid_hex():
    for name in COLOUR_NAMES:
        value = getattr(theme, name)
        assert HEX.match(value), f"{name} is not a 6-digit hex colour: {value!r}"


def test_rgb_tuples_match_their_hex():
    def to_rgb(h):
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

    assert theme.SAGE_RGB == to_rgb(theme.SAGE)
    assert theme.CLAY_RGB == to_rgb(theme.CLAY)


def test_neutral_bar_is_slate():
    assert theme.NEUTRAL_BAR == theme.SLATE


def test_type_scale_is_strictly_descending():
    scale = [
        theme.SIZE_TITLE, theme.SIZE_H1, theme.SIZE_H2, theme.SIZE_H3,
        theme.SIZE_H4, theme.SIZE_BODY, theme.SIZE_SMALL, theme.SIZE_META,
        theme.SIZE_EYEBROW, theme.SIZE_TINY,
    ]
    assert scale == sorted(scale, reverse=True), scale
    assert len(set(scale)) == len(scale), "type scale has duplicate steps"


def test_spacing_scale_is_strictly_ascending():
    scale = [
        theme.SPACE_XS, theme.SPACE_SM, theme.SPACE_MD,
        theme.SPACE_LG, theme.SPACE_XL, theme.SPACE_XXL,
    ]
    assert scale == sorted(scale), scale
    assert len(set(scale)) == len(scale)


def test_eyebrow_font_uses_the_mono_face():
    f = theme.eyebrow_font(size=13)
    assert f.family() == theme.FONT_MONO
    assert f.pixelSize() == 13


def test_display_and_body_fonts_use_their_faces():
    assert theme.display_font(theme.SIZE_H2).family() == theme.FONT_DISPLAY
    assert theme.body_font().family() == theme.FONT_BODY


def test_card_style_is_object_name_scoped():
    """An unscoped rule cascades onto child labels and draws boxes around the
    text inside every card."""
    style = theme.card_style("poseCard")
    assert "QFrame#poseCard" in style


def test_button_style_mentions_hover():
    assert ":hover" in theme.button_style()
