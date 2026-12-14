"""Shared building blocks for the pages: page header, cards, links, tables
and value formatting."""

from datetime import date, datetime
from html import escape

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from style import LINK_STYLE

# API status values -> text shown to the user. Unknown values are shown as is.
LAPTOP_STATUS = {
    "active": "Käytössä",
    "in_repair": "Korjauksessa",
    "retired": "Poistettu käytöstä",
}
TICKET_STATUS = {
    "open": "Avoin",
    "resolved": "Ratkaistu",
}


def laptop_status(value):
    return LAPTOP_STATUS.get(value, value or "")


def ticket_status(value):
    return TICKET_STATUS.get(value, value or "")


def agreement_status(agreement):
    """"Voimassa", "Päättynyt" or "Tuleva" for an agreement dict.

    `active` comes from the API (in force today). Otherwise the end date
    tells whether the agreement has ended or not started yet.
    """
    if agreement["active"]:
        return "Voimassa"
    if date.fromisoformat(agreement["valid_until"][:10]) < date.today():
        return "Päättynyt"
    return "Tuleva"


def format_date(value):
    """"2026-10-01" -> "1.10.2026". Empty for null."""
    if not value:
        return ""
    d = date.fromisoformat(value[:10])
    return f"{d.day}.{d.month}.{d.year}"


def format_datetime(value):
    """"2026-11-20T17:30:00" -> "20.11.2026 17:30". Empty for null."""
    if not value:
        return ""
    dt = datetime.fromisoformat(value)
    return f"{dt.day}.{dt.month}.{dt.year} {dt:%H:%M}"


# --- Layout pieces -------------------------------------------------------


def label(text, name=None):
    """A QLabel with an object name, so the stylesheet can style it."""
    widget = QLabel(text)
    if name:
        widget.setObjectName(name)
    return widget


def hint(text):
    """Small grey help text."""
    return label(text, "hint")


def search_row(placeholder, on_search):
    """Search field + "Hae" button. Enter in the field also searches."""
    field = QLineEdit()
    field.setPlaceholderText(placeholder)
    field.setClearButtonEnabled(True)
    field.returnPressed.connect(on_search)
    button = QPushButton("Hae")
    button.clicked.connect(on_search)
    row = QHBoxLayout()
    row.setSpacing(10)
    row.addWidget(field)
    row.addWidget(button)
    return field, button, row


def page_layout(inner_layout):
    """Wrap a page's content layout in a scroll area, so long pages scroll.

    Returns a layout to set on the page widget (page.setLayout(...)).
    """
    page = QWidget()
    page.setObjectName("page")
    inner_layout.setContentsMargins(28, 12, 28, 28)
    inner_layout.setSpacing(16)
    page.setLayout(inner_layout)
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(page)
    outer = QVBoxLayout()
    outer.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(area)
    return outer


class Card(QFrame):
    """White box with a title, as in the mockups ("Support agreements")."""

    def __init__(self, title=None):
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 14, 18, 18)
        self.body.setSpacing(10)
        if title:
            self.title = label(title, "cardTitle")
            self.body.addWidget(self.title)


def link_label(on_click):
    """A QLabel that shows <a> links. Clicking a link calls on_click(href).

    Fill it with set_links().
    """
    widget = QLabel()
    widget.setTextFormat(Qt.RichText)
    widget.setTextInteractionFlags(Qt.LinksAccessibleByMouse)
    widget.setOpenExternalLinks(False)
    widget.linkActivated.connect(on_click)
    widget.setWordWrap(True)
    return widget


def link(href, text):
    """HTML for one link, coloured like the mockups."""
    return f'<a href="{escape(href)}" style="{LINK_STYLE}">{escape(text)}</a>'


# --- Tables -----------------------------------------------------------------


def make_table(columns):
    """A read-only table that selects whole rows and grows to fit its rows
    (the page scrolls instead of the table).

    columns is a list of (heading, function(row_dict) -> text).
    """
    table = QTableWidget(0, len(columns))
    table.setHorizontalHeaderLabels([title for title, _ in columns])
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.setSelectionMode(QAbstractItemView.SingleSelection)
    table.setShowGrid(False)
    table.setAlternatingRowColors(False)
    table.setFocusPolicy(Qt.NoFocus)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(34)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.horizontalHeader().setHighlightSections(False)
    table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    table.columns = columns
    return table


def fill_table(table, rows, bold_if=None):
    """Fill a table made by make_table with a list of dicts.

    The whole dict is stored on the row's first cell (Qt.UserRole), so a
    click handler can get it back with row_data(). Rows for which
    bold_if(row) is true are shown in bold.
    """
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        bold = bool(bold_if and bold_if(row))
        for c, (_, get_text) in enumerate(table.columns):
            item = QTableWidgetItem(get_text(row) or "")
            if bold:
                font = QFont(item.font())
                font.setBold(True)
                item.setFont(font)
            if c == 0:
                item.setData(Qt.UserRole, row)
            table.setItem(r, c, item)
    # Fixed height = header + all rows, so no inner scroll bar is needed.
    height = table.horizontalHeader().sizeHint().height() + 2
    height += sum(table.rowHeight(r) for r in range(table.rowCount()))
    table.setFixedHeight(height)


def row_data(table, row):
    """The dict stored on a row by fill_table()."""
    return table.item(row, 0).data(Qt.UserRole)
