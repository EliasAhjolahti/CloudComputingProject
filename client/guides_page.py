"""Support guides page: search, result list on the left, guide on the right."""

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QTextCursor, QTextDocument
from PySide6.QtWidgets import (
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from style import ORANGE
from widgets import Card, format_date, hint, label, search_row

# Heading level -> font size in points. Level 1 is normally the guide's title,
# which is shown above the text.
HEADING_SIZES = {1: 16, 2: 14, 3: 12}


class GuideView(QTextBrowser):
    """Shows a guide's Markdown as formatted text: headings, lists, links."""

    # Emitted with a guide's slug when a link to another guide is clicked.
    guide_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("guideView")
        self.document().setDocumentMargin(0)  # align with the title
        # Links are handled in _open_link, not by the browser widget itself.
        self.setOpenLinks(False)
        self.anchorClicked.connect(self._open_link)

    def show_markdown(self, text):
        # HTML inside the Markdown is shown as plain text, not rendered.
        self.document().setMarkdown(
            text,
            QTextDocument.MarkdownFeature.MarkdownDialectGitHub
            | QTextDocument.MarkdownFeature.MarkdownNoHTML,
        )
        self._apply_style()
        # Start from the top, also when the previous guide was scrolled down.
        self.moveCursor(QTextCursor.Start)
        self.verticalScrollBar().setValue(0)

    def _apply_style(self):
        """Qt ignores stylesheets for Markdown, so set the heading sizes,
        spacing and link colour on the document's text blocks."""
        document = self.document()
        block = document.begin()
        while block.isValid():
            cursor = QTextCursor(block)
            block_format = block.blockFormat()
            level = block_format.headingLevel()
            if level:
                block_format.setTopMargin(16)
                block_format.setBottomMargin(6)
                cursor.select(QTextCursor.BlockUnderCursor)
                heading = cursor.charFormat()
                heading.setFontPointSize(HEADING_SIZES.get(level, 11))
                heading.setFontWeight(QFont.DemiBold)
                # Drop Qt's own relative heading size.
                heading.clearProperty(heading.Property.FontSizeAdjustment)
                cursor.setCharFormat(heading)
            else:
                margin = 3 if block.textList() else 8
                block_format.setTopMargin(margin)
                block_format.setBottomMargin(margin)
            QTextCursor(block).setBlockFormat(block_format)
            self._color_links(block)
            block = block.next()

    def _color_links(self, block):
        # Collect the links first: changing the format while iterating over
        # the fragments would invalidate the iterator.
        links = []
        for part in block:
            fragment = part.fragment()
            if fragment.charFormat().isAnchor():
                links.append((fragment.position(), fragment.length(), fragment.charFormat()))
        for position, length, text_format in links:
            text_format.setForeground(QColor(ORANGE))
            text_format.setFontUnderline(True)
            cursor = QTextCursor(self.document())
            cursor.setPosition(position)
            cursor.setPosition(position + length, QTextCursor.KeepAnchor)
            cursor.setCharFormat(text_format)

    def _open_link(self, url):
        """Guides link to each other by file name ("loan-device-policy.md");
        the name without .md is the guide's slug. Web and email links open in
        the user's own browser or email app. Anything else is ignored."""
        if url.scheme() in ("http", "https", "mailto"):
            QDesktopServices.openUrl(url)
        elif not url.scheme() and url.path().endswith(".md"):
            self.guide_requested.emit(QUrl(url).fileName().removesuffix(".md"))


class GuidesPage(QWidget):
    # Emitted with the search text. MainWindow does the API call.
    search_requested = Signal(str)
    # Emitted with a guide ID (int, from the list) or a slug (str, from a link).
    guide_requested = Signal(object)

    def __init__(self):
        super().__init__()
        self._guide_id = None  # the guide shown on the right
        self.loaded = False    # True after the first search has been shown

        self.search_input, self.search_button, row = search_row(
            "Hae ohjeista hakusanalla, esim. loan",
            lambda: self.search_requested.emit(self.search_input.text().strip()),
        )

        # --- Left: results ------------------------------------------------
        self.results = QListWidget()
        self.results.setObjectName("guideList")
        self.results.setWordWrap(True)
        self.results.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.results.itemClicked.connect(self._open_item)    # mouse
        self.results.itemActivated.connect(self._open_item)  # Enter key
        self.no_results = hint("Ei osumia.")
        self.no_results.hide()
        results_card = Card("Tulokset")
        results_card.setFixedWidth(260)
        results_card.body.addWidget(self.no_results)
        results_card.body.addWidget(self.results)

        # --- Right: the guide -----------------------------------------------
        self.title = label("", "guideTitle")
        self.title.setWordWrap(True)
        self.updated = hint("")
        self.view = GuideView()
        self.view.guide_requested.connect(self.guide_requested.emit)
        guide_card = Card()
        guide_card.body.addWidget(self.title)
        guide_card.body.addWidget(self.updated)
        guide_card.body.addWidget(self.view)

        columns = QHBoxLayout()
        columns.setSpacing(14)
        columns.addWidget(results_card)
        columns.addWidget(guide_card, stretch=1)

        # No page_layout() here: the list and the guide scroll separately.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 12, 28, 28)
        layout.setSpacing(16)
        layout.addWidget(label("Tukiohjeet", "pageTitle"))
        layout.addLayout(row)
        layout.addLayout(columns, stretch=1)
        self.clear_guide()

    def set_busy(self, busy):
        self.search_button.setEnabled(not busy)

    def _open_item(self, item):
        self.guide_requested.emit(item.data(Qt.UserRole))

    def show_guides(self, guides):
        """Fill the result list from GET /api/guides."""
        self.loaded = True
        self.results.clear()
        for guide in guides:
            item = QListWidgetItem(
                f"{guide['title']}\nPäivitetty {format_date(guide['updated_at'])}"
            )
            item.setData(Qt.UserRole, guide["guide_id"])
            self.results.addItem(item)
        self.no_results.setVisible(not guides)
        self._select_current()

    def show_guide(self, guide):
        """Show one guide from GET /api/guides/<id>."""
        self._guide_id = guide["guide_id"]
        self.title.setText(guide["title"])
        self.title.show()
        self.updated.setText(f"Päivitetty {format_date(guide['updated_at'])}")
        self.view.show_markdown(_without_title(guide["content_md"], guide["title"]))
        self._select_current()

    def clear_guide(self):
        """No guide open: ask the user to choose one."""
        self._guide_id = None
        self.title.hide()
        self.updated.setText("Valitse ohje listasta.")
        self.view.clear()
        self._select_current()

    def _select_current(self):
        """Highlight the open guide in the list, if it is there. A guide opened
        from a link may be missing from the current search results."""
        self.results.setCurrentItem(None)
        for i in range(self.results.count()):
            item = self.results.item(i)
            if item.data(Qt.UserRole) == self._guide_id:
                self.results.setCurrentItem(item)


def _without_title(markdown, title):
    """Drop a leading "# Title" line, because the title is already shown above
    the text."""
    first, _, rest = markdown.lstrip().partition("\n")
    return rest if first.strip() == f"# {title}" else markdown
