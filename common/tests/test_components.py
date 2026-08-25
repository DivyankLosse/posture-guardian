import os

import pytest

try:
    from PySide6.QtWidgets import QApplication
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


def test_every_component_constructs(app):
    """Constructing each widget is the point of this test. A missing signal,
    a wrong enum, or an attribute typo only shows up here -- none of it is
    visible to code review."""
    from common.components import (
        Badge, Card, Chip, Divider, EmptyState, GhostButton, Meter,
        PrimaryButton, SectionHeader, StatTile,
    )
    widgets = [
        Divider(),
        PrimaryButton("Start Day"),
        GhostButton("Change programme"),
        Badge("Day 3 of 7"),
        Card(),
        Card(interactive=True),
        SectionHeader("Choose a pose"),
        SectionHeader("Your practice", eyebrow="history",
                      action=GhostButton("Close")),
        StatTile("4", "day streak"),
        Meter(),
        EmptyState("Nothing here yet"),
        EmptyState("Start whenever you're ready.", "Pick a pose to begin.",
                   PrimaryButton("Browse poses")),
        Chip("Standing"),
    ]
    for w in widgets:
        w.show()
    app.processEvents()
    assert all(w is not None for w in widgets)


def test_card_click_only_when_interactive(app):
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    from common.components import Card

    def press(card):
        event = QMouseEvent(
            QMouseEvent.Type.MouseButtonPress, QPointF(1, 1), QPointF(1, 1),
            Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        card.mousePressEvent(event)

    fired = []
    plain = Card()
    plain.clicked.connect(lambda: fired.append("plain"))
    press(plain)
    assert fired == [], "a non-interactive Card must not emit clicked"

    live = Card(interactive=True)
    live.clicked.connect(lambda: fired.append("live"))
    press(live)
    assert fired == ["live"]


def test_cards_get_distinct_object_names(app):
    """Qt stylesheet selectors are global. Two cards sharing an objectName
    would restyle each other."""
    from common.components import Card
    names = {Card().objectName() for _ in range(5)}
    assert len(names) == 5
    assert all(n for n in names)


def test_meter_clamps_out_of_range_values(app):
    from common.components import Meter
    m = Meter()
    m.set_value(0.5)
    assert m.value() == pytest.approx(0.5)
    m.set_value(-3.0)
    assert m.value() == 0.0
    m.set_value(87.0)
    assert m.value() == 1.0


def test_meter_stretch_tracks_value(app):
    from common.components import Meter
    m = Meter()
    m.set_value(0.25)
    layout = m.layout()
    assert layout.stretch(0) == 250
    assert layout.stretch(1) == 750


def test_badge_tone_falls_back_for_unknown_tone(app):
    """An unknown tone must render in the neutral colour, not raise. A bad
    tone string should never take down a screen."""
    from common.components import TONES, Badge
    b = Badge("ok", tone="not_a_tone")
    assert TONES["neutral"] in b.styleSheet()


def test_components_define_no_literals():
    """theme.py is the single source of truth. This mirrors the rule the
    project already enforces, scoped to the new module."""
    import re
    from pathlib import Path

    src = Path(__file__).resolve().parents[1] / "components.py"
    text = src.read_text(encoding="utf-8")
    body = "\n".join(
        line for line in text.splitlines()
        if not line.strip().startswith("#")
    )
    offenders = re.findall(
        r'#[0-9A-Fa-f]{6}|"Georgia"|"Segoe UI"|"Consolas"', body)
    assert offenders == [], f"literals leaked into components.py: {offenders}"
