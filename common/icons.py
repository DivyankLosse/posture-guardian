"""Theme-aware SVG icons.

Icon files in common/assets/icons/ are drawn with stroke="currentColor".
Qt does not resolve currentColor, so this module substitutes it for a real
theme colour before rendering. That is what lets one file serve INK, SAGE
and CLAY without shipping three copies of the same drawing.

Renders go through QSvgRenderer into a QPixmap rather than QSvgWidget,
because a pixmap can sit inside a QPushButton or QLabel; a QSvgWidget
cannot.

A missing icon name raises. Icon names are written by us in source, never
supplied by a user, so an unknown one is a typo -- and a blank square that
renders silently is exactly the kind of defect this project keeps shipping.
"""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from common.paths import resource_path
from common.theme import ICON_LG, INK_SOFT

_SENTINEL = "currentColor"


def icons_dir() -> Path:
    return Path(resource_path("common", "assets", "icons"))


def available_icons() -> list[str]:
    """Sorted names, without the .svg suffix. Returns empty if the directory
    is missing; callers asking for a specific icon still raise."""
    directory = icons_dir()
    if not directory.is_dir():
        return []
    return sorted(p.stem for p in directory.glob("*.svg"))


@lru_cache(maxsize=256)
def _svg_bytes(name: str, colour: str) -> QByteArray:
    path = icons_dir() / f"{name}.svg"
    if not path.is_file():
        raise FileNotFoundError(
            f"No icon named {name!r} in {icons_dir()}. "
            f"Available: {', '.join(available_icons()) or 'none'}"
        )
    text = path.read_text(encoding="utf-8").replace(_SENTINEL, colour)
    return QByteArray(text.encode("utf-8"))


def icon_pixmap(name: str, colour: str = INK_SOFT,
                size: int = ICON_LG) -> QPixmap:
    """Render one icon at `size` px square, tinted `colour`.

    Drawn at the display's device pixel ratio so strokes stay crisp on a
    high-DPI screen instead of being upscaled from 24px.
    """
    renderer = QSvgRenderer(_svg_bytes(name, colour))
    ratio = QPixmap().devicePixelRatio() or 1.0
    pixmap = QPixmap(int(size * ratio), int(size * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    try:
        renderer.render(painter)
    finally:
        # end() must run even if render raises: a QPainter still active when
        # its QPixmap is destroyed warns on some platforms and can leave the
        # pixmap blank.
        painter.end()
    return pixmap


def icon(name: str, colour: str = INK_SOFT, size: int = ICON_LG) -> QIcon:
    return QIcon(icon_pixmap(name, colour, size))


def set_button_icon(button, name: str, colour: str = INK_SOFT,
                    size: int = ICON_LG) -> None:
    """Put an icon on a QPushButton. The colour cannot be read back out of a
    stylesheet, so pass one explicitly when the button is not ghost-styled."""
    button.setIcon(icon(name, colour, size))
    button.setIconSize(QSize(size, size))


__all__ = [
    "available_icons", "icon", "icon_pixmap", "icons_dir", "set_button_icon",
]
