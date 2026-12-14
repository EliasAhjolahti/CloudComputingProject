"""Look and feel: colours, the Qt stylesheet and the SVG icons.

The style follows the example UI mockups: a dark navy sidebar,
a light warm content area, white cards and burnt-orange accents.
"""

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

NAVY = "#1b2a41"         # sidebar background
NAVY_ACTIVE = "#2a3d5c"  # selected sidebar item
ORANGE = "#b5441b"       # buttons, links, "current" status
ORANGE_DARK = "#963815"  # button hover / pressed
ORANGE_LIGHT = "#f6e4da" # selected table row, result highlight
FLAME = "#f26b2a"        # logo and the active item's left bar
PAGE_BG = "#f7f4f1"
CARD_BG = "#ffffff"
BORDER = "#e1dbd5"
TEXT = "#1d1f24"
MUTED = "#6b6f76"

STYLESHEET = f"""
QWidget {{
    font-family: "Segoe UI", sans-serif;
    font-size: 10pt;
    color: {TEXT};
}}

/* --- Sidebar -------------------------------------------------------- */
#sidebar {{ background: {NAVY}; }}
#sidebar QLabel {{ color: white; }}
#logoTitle {{ font-size: 15pt; font-weight: 600; }}
#logoSubtitle {{ font-size: 9pt; color: #c9d1dc; }}
#navButton {{
    background: transparent;
    color: #e6ebf2;
    border: none;
    border-left: 4px solid transparent;
    text-align: left;
    padding: 10px 16px;
    font-size: 11pt;
}}
#navButton:hover {{ background: #233552; }}
#navButton:checked {{
    background: {NAVY_ACTIVE};
    border-left: 4px solid {FLAME};
    font-weight: 600;
    color: white;
}}
#navButton:disabled {{ color: #7d8aa0; }}

/* --- Content area ----------------------------------------------------- */
#content, #content QScrollArea, #page {{ background: {PAGE_BG}; }}
QScrollArea {{ border: none; }}
#pageTitle {{ font-size: 22pt; font-weight: 700; }}
#pageSubtitle {{ font-size: 12pt; color: {MUTED}; }}
#hint {{ color: {MUTED}; font-size: 9pt; }}

#card {{
    background: {CARD_BG};
    border: 1px solid {BORDER};
    border-radius: 4px;
}}
#card QLabel {{ background: transparent; }}
#cardTitle {{ font-size: 13pt; font-weight: 600; }}

/* Status text in the agreements list */
#statusCurrent {{ color: {ORANGE}; font-weight: 700; }}
#statusOther {{ color: {MUTED}; font-weight: 600; }}

/* Small coloured badge, e.g. laptop "Korjauksessa" */
#badge {{
    background: {ORANGE_LIGHT};
    color: {ORANGE_DARK};
    border-radius: 9px;
    padding: 2px 10px;
    font-weight: 600;
}}
#badgeMuted {{
    background: #e9e6e3;
    color: {MUTED};
    border-radius: 9px;
    padding: 2px 10px;
    font-weight: 600;
}}

/* --- Inputs and buttons ---------------------------------------------- */
QLineEdit {{
    background: white;
    border: 1px solid #c9c3bd;
    border-radius: 4px;
    padding: 7px 10px;
    font-size: 11pt;
}}
QLineEdit:focus {{ border: 1px solid {ORANGE}; }}

QPushButton {{
    background: {ORANGE};
    color: white;
    border: none;
    border-radius: 4px;
    padding: 7px 20px;
    font-weight: 600;
}}
QPushButton:hover {{ background: {ORANGE_DARK}; }}
QPushButton:disabled {{ background: #e3b8a5; color: #fff7f3; }}

/* Plain text button, e.g. "← Takaisin" */
#linkButton {{
    background: transparent;
    color: {ORANGE};
    padding: 2px 0;
    font-weight: 600;
    text-align: left;
}}
#linkButton:hover {{ color: {ORANGE_DARK}; text-decoration: underline; }}
#linkButton:disabled {{ color: transparent; }}

/* --- Tables ---------------------------------------------------------- */
QTableWidget {{
    background: white;
    border: 1px solid {BORDER};
    gridline-color: #eeeae6;
    selection-background-color: {ORANGE_LIGHT};
    selection-color: {TEXT};
}}
QTableWidget::item {{ padding-left: 8px; }}
QHeaderView::section {{
    background: #faf8f6;
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 6px 6px 6px 12px;
    font-weight: 600;
}}

/* --- Guides ------------------------------------------------------------ */
#guideTitle {{ font-size: 18pt; font-weight: 700; }}
#guideView {{ background: white; border: none; font-size: 11pt; }}
#guideList {{ background: white; border: none; outline: none; }}
#guideList::item {{
    padding: 8px 6px;
    border-left: 4px solid transparent;
    color: {TEXT};
}}
#guideList::item:hover {{ background: #faf3ee; }}
#guideList::item:selected {{
    background: {ORANGE_LIGHT};
    border-left: 4px solid {ORANGE};
}}

/* --- Dialogs ----------------------------------------------------------- */
QDialog {{ background: {PAGE_BG}; }}
QPlainTextEdit {{
    background: white;
    border: 1px solid {BORDER};
    border-radius: 4px;
    padding: 4px;
}}
QStatusBar {{ background: {PAGE_BG}; color: {MUTED}; }}
"""

# Rich-text links (QLabel with <a href>) use this colour.
LINK_STYLE = f"color: {ORANGE}; text-decoration: underline;"


# --- Icons: simple line icons drawn as SVG -----------------------------
# currentColor is replaced with the requested colour in icon().
_SVG = {
    "devices": (
        '<rect x="4" y="5" width="16" height="11" rx="1.5"/>'
        '<path d="M2 19h20"/>'
    ),
    "customers": (
        '<circle cx="9" cy="8" r="3.2"/>'
        '<path d="M3 19c0-3.3 2.7-5.5 6-5.5s6 2.2 6 5.5"/>'
        '<circle cx="17" cy="9" r="2.4"/>'
        '<path d="M16.5 13.6c2.6.2 4.5 2 4.5 4.9"/>'
    ),
    "guides": (
        '<path d="M2 5.5c3-1.2 6.5-1.2 10 1v13c-3.5-2.2-7-2.2-10-1z"/>'
        '<path d="M22 5.5c-3-1.2-6.5-1.2-10 1v13c3.5-2.2 7-2.2 10-1z"/>'
    ),
    "ask": (
        '<path d="M4 12a8 7 0 1 1 3.6 5.9L4 19.5l1.2-3.6A7 7 0 0 1 4 12z"/>'
    ),
}

_FLAME_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    f'<path fill="{FLAME}" d="M12 2c.6 3.2-1 5-2.6 6.8C7.8 10.6 6 12.6 6 15.4 '
    '6 19 8.7 22 12 22s6-3 6-6.6c0-2.6-1.3-4.6-2.6-6.1-.3 1.6-1.1 2.7-2.2 3.2'
    '.4-3.6-.3-7.6-1.2-10.5z"/>'
    '<path fill="#ffb36b" d="M12 13.5c-1.6 1.6-2.6 2.7-2.6 4.3 0 1.6 1.2 2.7 '
    '2.6 2.7s2.6-1.1 2.6-2.7c0-1.6-1-2.8-2.6-4.3z"/></svg>'
)


def _render(svg, size):
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return pixmap


def icon(name, color="#e6ebf2", size=48):
    """A sidebar icon (see _SVG) in the given colour."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.6" stroke-linecap="round" '
        f'stroke-linejoin="round">{_SVG[name]}</svg>'
    )
    return QIcon(_render(svg, size))


def flame_pixmap(size=36):
    """The Company Brain logo flame."""
    return _render(_FLAME_SVG, size)
