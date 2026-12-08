"""Search pages: customers (name or ID) and devices (device ID)."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from widgets import Card, fill_table, hint, label, make_table, page_layout, row_data


def _search_row(placeholder, on_search):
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


class CustomerSearchPage(QWidget):
    # Emitted with the search text. MainWindow does the API call.
    search_requested = Signal(str)
    # Emitted with a device ID when the user types one ("LT-...").
    laptop_requested = Signal(str)
    # Emitted with a customer ID when a result row is double-clicked.
    customer_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.search_input, self.search_button, search_row = _search_row(
            "Hae asiakasta nimellä tai tunnuksella, esim. CUST-002", self._search
        )

        self.table = make_table([
            ("Tunnus", lambda c: c["customer_id"]),
            ("Organisaatio", lambda c: c["organisation_name"]),
            ("Tukisähköposti", lambda c: c["support_email"]),
            ("Toimipiste", lambda c: c["site"]),
        ])
        self.table.cellDoubleClicked.connect(
            lambda row, _col: self.customer_requested.emit(
                row_data(self.table, row)["customer_id"]
            )
        )

        results = Card("Tulokset")
        results.body.addWidget(hint("Avaa asiakas tuplaklikkaamalla."))
        results.body.addWidget(self.table)

        layout = QVBoxLayout()
        layout.addWidget(label("Asiakkaat", "pageTitle"))
        layout.addLayout(search_row)
        layout.addWidget(results)
        layout.addStretch()
        self.setLayout(page_layout(layout))

    def _search(self):
        text = self.search_input.text().strip()
        # A device ID typed here opens that laptop directly.
        if text.upper().startswith("LT-"):
            self.laptop_requested.emit(text.upper())
        else:
            self.search_requested.emit(text)

    def set_busy(self, busy):
        """Disable the button while a request runs, so searches do not overlap."""
        self.search_button.setEnabled(not busy)

    def show_customers(self, customers):
        fill_table(self.table, customers)


class DeviceSearchPage(QWidget):
    """Find a laptop by its device ID (exact match, e.g. LT-1042)."""

    laptop_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.search_input, self.search_button, search_row = _search_row(
            "Laitetunnus, esim. LT-1042", self._search
        )

        info = Card()
        info.body.addWidget(hint(
            "Kirjoita kannettavan laitetunnus. Kannettavan näkymässä näkyvät "
            "sen tiedot, omistaja ja tiketit."
        ))

        layout = QVBoxLayout()
        layout.addWidget(label("Laitteet", "pageTitle"))
        layout.addLayout(search_row)
        layout.addWidget(info)
        layout.addStretch()
        self.setLayout(page_layout(layout))

    def _search(self):
        text = self.search_input.text().strip().upper()
        if text:
            self.laptop_requested.emit(text)

    def set_busy(self, busy):
        self.search_button.setEnabled(not busy)
