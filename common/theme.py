from PySide6.QtGui import QFont

# --- Surfaces (darkest to lightest) ---
BG          = "#1C1A17"   # app canvas
PANEL       = "#211E1A"   # cards, panels, the widget body
PANEL_LIFT  = "#272320"   # hover state
SURFACE_2   = "#2A2622"   # video area
ART_WELL    = "#1F1C19"   # illustration background on pose cards

# --- Lines ---
BORDER      = "#3A352F"

# --- Text (strongest to faintest) ---
INK         = "#F3EEE4"
INK_SOFT    = "#9C9689"
INK_MUTED   = "#827C72"
INK_FAINT   = "#6B665E"

# --- Accent. Used sparingly: focus, hover, the one thing that matters. ---
AMBER       = "#C9A227"

# --- Semantic state. Separate from the accent on purpose:
#     "needs attention" must never be confused with "this is interactive".
SAGE        = "#7CA179"   # good / passing / completed
CLAY        = "#C15B3D"   # needs adjustment
SLATE       = "#55504A"   # no data / paused

SAGE_RGB    = (124, 161, 121)
CLAY_RGB    = (193, 91, 61)
NEUTRAL_BAR = SLATE       # keep the existing name as an alias

# --- Type ---
FONT_DISPLAY = "Georgia"          # headings, the one feedback line
FONT_BODY    = "Segoe UI"         # everything read as prose
FONT_MONO    = "Consolas"         # measurements, eyebrows, metadata

HEADING_TRACKING = -0.02

# --- Type scale (px) ---
SIZE_TITLE=36
SIZE_H1=30
SIZE_H2=24
SIZE_H3=20
SIZE_H4=18
SIZE_BODY=14
SIZE_SMALL=13
SIZE_META=12
SIZE_EYEBROW=11
SIZE_TINY=10

# --- Spacing (px) ---
SPACE_XS=4
SPACE_SM=8
SPACE_MD=12
SPACE_LG=16
SPACE_XL=24
SPACE_XXL=32
SPACE_SECTION=48

# --- Radius (px) ---
RADIUS_SM=4
RADIUS_MD=6
RADIUS_LG=8
RADIUS_CARD=12
RADIUS_PILL=999

# --- Icon sizes (px) ---
ICON_SM = 16
ICON_MD = 20
ICON_LG = 24

CARD_HEIGHT_PROGRAMME = 232

# Pose cards. The grid reflows: columns = viewport width // POSE_CARD_MIN_WIDTH,
# so a wider window shows more poses rather than wider cards. With 50 poses a
# fixed column count leaves most of the library below the fold.
CARD_HEIGHT_POSE = 176
POSE_CARD_MIN_WIDTH = 200
POSE_ART_HEIGHT = 96
SIDEBAR_WIDTH = 208

def eyebrow_font(size=SIZE_EYEBROW, spacing=1.6) -> QFont:
    font = QFont(FONT_MONO)
    font.setPixelSize(size)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    return font

def display_font(size) -> QFont:
    font = QFont(FONT_DISPLAY)
    font.setPixelSize(size)
    font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + (HEADING_TRACKING * 100))
    return font

def body_font(size=SIZE_BODY) -> QFont:
    font = QFont(FONT_BODY)
    font.setPixelSize(size)
    return font

def button_style(border=BORDER, hover_border=AMBER,
                 color=INK_SOFT, radius=RADIUS_SM, padding="6px 12px",
                 font_size=None) -> str:
    font_rule = f"font-size: {font_size}px;" if font_size else ""
    return f"""
        QPushButton {{
            background-color: transparent;
            border: 1px solid {border};
            color: {color};
            border-radius: {radius}px;
            padding: {padding};
            font-family: "{FONT_BODY}", sans-serif;
            {font_rule}
        }}
        QPushButton:hover {{
            border-color: {hover_border};
        }}
    """

def card_style(object_name, background=PANEL, border=BORDER,
               radius=RADIUS_CARD) -> str:
    return f"""
        QFrame#{object_name} {{
            background-color: {background};
            border: 1px solid {border};
            border-radius: {radius}px;
        }}
    """
