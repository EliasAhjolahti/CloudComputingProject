"""Laptop page: header with status, details, owner and ticket history."""

from html import escape

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QVBoxLayout, QWidget

from widgets import (
    Card,
    fill_table,
    format_datetime,
    hint,
    label,
    laptop_status,
    link,
    link_label,
    make_table,
    page_layout,
    row_data,
    ticket_status,
)


class LaptopPage(QWidget):
    customer_requested = Signal(str)  # customer ID: open the customer page
    ticket_requested = Signal(dict)   # ticket dict: show the ticket dialog

    def __init__(self):
        super().__init__()

        # --- Header: "Dell Latitude 5450" + status badge -------------------
        self.title = label("", "pageTitle")
        self.badge = label("")
        title_row = QHBoxLayout()
        title_row.setSpacing(14)
        title_row.addWidget(self.title)
        title_row.addWidget(self.badge)
        title_row.addStretch()
        self.subtitle = label("", "pageSubtitle")
        header = QVBoxLayout()
        header.setSpacing(2)
        header.addLayout(title_row)
        header.addWidget(self.subtitle)

        # --- Details ---------------------------------------------------------
        self.serial = label("")
        self.os = label("")
        self.site = label("")
        details_card = Card("Tiedot")
        form = QFormLayout()
        form.setHorizontalSpacing(24)
        form.setVerticalSpacing(8)
        form.addRow(hint("Sarjanumero"), self.serial)
        form.addRow(hint("Käyttöjärjestelmä"), self.os)
        form.addRow(hint("Toimipiste"), self.site)
        details_card.body.addLayout(form)

        # --- Owner: link to the customer page --------------------------------
        owner_card = Card("Omistaja")
        self.owner = link_label(self.customer_requested.emit)
        owner_card.body.addWidget(self.owner)

        # --- Tickets -----------------------------------------------------------
        self.tickets = make_table([
            ("Tiketti", lambda t: t["ticket_id"]),
            ("Avattu", lambda t: format_datetime(t["opened_at"])),
            ("Otsikko", lambda t: t["title"]),
            ("Tila", lambda t: ticket_status(t["status"])),
        ])
        self.tickets.cellDoubleClicked.connect(
            lambda row, _col: self.ticket_requested.emit(row_data(self.tickets, row))
        )
        self.tickets_hint = hint("")
        tickets_card = Card("Tiketit")
        tickets_card.body.addWidget(self.tickets_hint)
        tickets_card.body.addWidget(self.tickets)

        layout = QVBoxLayout()
        layout.addLayout(header)
        layout.addWidget(details_card)
        layout.addWidget(owner_card)
        layout.addWidget(tickets_card)
        layout.addStretch()
        self.setLayout(page_layout(layout))

    def show_laptop(self, laptop, tickets):
        """Fill the page from GET /api/laptops/<id> and .../tickets."""
        self.title.setText(f"{laptop['manufacturer']} {laptop['model']}")
        self.subtitle.setText(f"{laptop['device_id']} · {laptop['site']}")
        self.serial.setText(laptop["serial_number"])
        self.os.setText(laptop["operating_system"])
        self.site.setText(laptop["site"])

        # Orange badge for statuses that need attention, grey otherwise.
        self.badge.setText(laptop_status(laptop["status"]))
        self.badge.setObjectName("badge" if laptop["status"] == "in_repair" else "badgeMuted")
        self.badge.style().unpolish(self.badge)  # re-apply the stylesheet
        self.badge.style().polish(self.badge)

        owner = laptop.get("owner")
        if owner:
            self.owner.setText(
                link(owner["customer_id"],
                     f"{owner['organisation_name']} · {owner['customer_id']}")
                + f"<br><span style='color:#6b6f76'>{escape(owner['support_email'])}</span>"
            )
        else:
            self.owner.setText(link(laptop["customer_id"], laptop["customer_id"]))

        fill_table(self.tickets, tickets)
        self.tickets.setVisible(bool(tickets))
        self.tickets_hint.setText(
            "Avaa tiketin tiedot tuplaklikkaamalla." if tickets
            else "Kannettavalla ei ole tikettejä."
        )
