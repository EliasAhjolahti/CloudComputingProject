"""Customer page: header, support agreements, registered devices, tickets."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QPushButton, QVBoxLayout, QWidget

from widgets import (
    Card,
    agreement_status,
    fill_table,
    format_date,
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


def _clear(layout):
    """Remove all widgets from a layout (used when the page is refilled)."""
    while layout.count():
        item = layout.takeAt(0)
        if item.widget():
            item.widget().deleteLater()


class CustomerPage(QWidget):
    laptop_requested = Signal(str)   # device ID: open the laptop page
    ticket_requested = Signal(dict)  # ticket dict: show the ticket dialog
    pdf_requested = Signal(str)      # agreement ID: open the agreement PDF

    def __init__(self):
        super().__init__()

        # --- Header: "West Quay Accounting" / "CUST-002 · Central Office" --
        self.title = label("", "pageTitle")
        self.subtitle = label("", "pageSubtitle")
        self.email = label("", "pageSubtitle")
        header = QVBoxLayout()
        header.setSpacing(2)
        header.addWidget(self.title)
        header.addWidget(self.subtitle)
        header.addWidget(self.email)

        # --- Support agreements: one grid row per agreement --------------
        self.agreements_card = Card("Tukisopimukset")
        self.agreements = QGridLayout()
        self.agreements.setHorizontalSpacing(24)
        self.agreements.setVerticalSpacing(10)
        self.agreements.setColumnStretch(0, 2)
        self.agreements.setColumnStretch(1, 2)
        self.agreements.setColumnStretch(2, 2)
        self.agreements_card.body.addLayout(self.agreements)

        # --- Registered devices: links that open the laptop page ---------
        self.devices_card = Card("Rekisteröidyt laitteet")
        self.devices = link_label(self.laptop_requested.emit)
        self.devices_card.body.addWidget(self.devices)

        # --- Tickets ------------------------------------------------------
        self.tickets = make_table([
            ("Tiketti", lambda t: t["ticket_id"]),
            ("Avattu", lambda t: format_datetime(t["opened_at"])),
            ("Otsikko", lambda t: t["title"]),
            ("Laite", lambda t: t["device_id"] or "Ei laitetta"),
            ("Tila", lambda t: ticket_status(t["status"])),
        ])
        self.tickets.cellDoubleClicked.connect(
            lambda row, _col: self.ticket_requested.emit(row_data(self.tickets, row))
        )
        self.tickets_card = Card("Tiketit")
        self.tickets_card.body.addWidget(hint("Avaa tiketin tiedot tuplaklikkaamalla."))
        self.tickets_card.body.addWidget(self.tickets)

        layout = QVBoxLayout()
        layout.addLayout(header)
        layout.addWidget(self.agreements_card)
        layout.addWidget(self.devices_card)
        layout.addWidget(self.tickets_card)
        layout.addStretch()
        self.setLayout(page_layout(layout))

    def show_customer(self, customer):
        """Fill the page from GET /api/customers/<id>."""
        self.title.setText(customer["organisation_name"])
        self.subtitle.setText(f"{customer['customer_id']} · {customer['site']}")
        self.email.setText(customer["support_email"])
        self._show_agreements(customer["agreements"])
        self._show_devices(customer["laptops"])
        fill_table(self.tickets, customer["tickets"])

    def _show_agreements(self, agreements):
        _clear(self.agreements)
        if not agreements:
            self.agreements.addWidget(hint("Ei sopimuksia."), 0, 0)
            return
        # Current agreement first, then the rest newest first.
        ordered = [a for a in agreements if a["active"]] + sorted(
            (a for a in agreements if not a["active"]),
            key=lambda a: a["valid_from"], reverse=True,
        )
        for row, agreement in enumerate(ordered):
            status = agreement_status(agreement)
            status_label = label(status, "statusCurrent" if agreement["active"] else "statusOther")
            period = f"{format_date(agreement['valid_from'])} – {format_date(agreement['valid_until'])}"

            pdf = QPushButton("Avaa PDF")
            pdf.clicked.connect(
                lambda _=False, agreement_id=agreement["agreement_id"]:
                self.pdf_requested.emit(agreement_id)
            )

            self.agreements.addWidget(label(agreement["title"]), row, 0)
            self.agreements.addWidget(label(agreement["agreement_id"]), row, 1)
            loan = "Lainakone sisältyy" if agreement.get("loan_laptop") else "Ei lainakonetta"
            self.agreements.addWidget(
                hint(f"{agreement['support_plan']} · {period} · {loan}"), row, 2
            )
            self.agreements.addWidget(status_label, row, 3)
            self.agreements.addWidget(pdf, row, 4, alignment=Qt.AlignRight)

    def _show_devices(self, laptops):
        if not laptops:
            self.devices.setText("Ei rekisteröityjä laitteita.")
            return
        lines = []
        for laptop in laptops:
            text = f"{laptop['device_id']} · {laptop['manufacturer']} {laptop['model']}"
            line = link(laptop["device_id"], text)
            # Show the status only when it is not the normal "active".
            if laptop["status"] != "active":
                line += f' &nbsp;<span style="color:#6b6f76">({laptop_status(laptop["status"])})</span>'
            lines.append(line)
        self.devices.setText("<br><br>".join(lines))
