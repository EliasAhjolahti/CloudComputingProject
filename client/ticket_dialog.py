"""Dialog that shows one ticket in full: description, status, resolution."""

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from widgets import format_datetime, hint, label, ticket_status


def _text_box(text):
    """A read-only, scrollable box for long text such as the description."""
    box = QPlainTextEdit(text)
    box.setReadOnly(True)
    box.setMinimumHeight(80)
    return box


class TicketDialog(QDialog):
    """Shows a ticket dict as returned by the API.

    If open_laptop is given and the ticket is linked to a laptop, the dialog
    has an "Avaa kannettava" button that closes the dialog and calls
    open_laptop(device_id).
    """

    def __init__(self, ticket, parent=None, open_laptop=None):
        super().__init__(parent)
        self.setWindowTitle(f"Tiketti {ticket['ticket_id']}")
        self.resize(560, 480)

        form = QFormLayout()
        form.addRow(hint("Tunnus"), QLabel(ticket["ticket_id"]))
        form.addRow(hint("Avattu"), QLabel(format_datetime(ticket.get("opened_at"))))
        form.addRow(hint("Tila"), QLabel(ticket_status(ticket.get("status"))))
        form.addRow(hint("Asiakas"), QLabel(ticket.get("customer_id") or ""))
        # Account and sign-in tickets have no laptop (device_id is null).
        form.addRow(hint("Kannettava"), QLabel(ticket.get("device_id") or "Ei laitetta"))

        layout = QVBoxLayout(self)
        layout.addWidget(label(ticket.get("title") or "", "cardTitle"))
        layout.addLayout(form)
        layout.addWidget(hint("Kuvaus"))
        layout.addWidget(_text_box(ticket.get("description") or ""))
        layout.addWidget(hint("Ratkaisu"))
        layout.addWidget(_text_box(ticket.get("resolution") or "Ei ratkaisua vielä."))

        buttons = QDialogButtonBox()
        # Own button instead of the standard Close, which Qt shows in English.
        close = buttons.addButton("Sulje", QDialogButtonBox.RejectRole)
        close.setDefault(True)
        buttons.rejected.connect(self.reject)
        device_id = ticket.get("device_id")
        if open_laptop and device_id:
            button = QPushButton(f"Avaa kannettava {device_id}")
            buttons.addButton(button, QDialogButtonBox.ActionRole)

            def go():
                self.accept()
                open_laptop(device_id)

            button.clicked.connect(go)
        layout.addWidget(buttons)
