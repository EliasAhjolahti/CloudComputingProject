"""Main window: sidebar on the left, the current page on the right.

Pages only show data and emit signals ("open this laptop"). All API calls
and navigation happen here, including a back history.
"""

import re
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QThreadPool, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from customer_page import CustomerPage
from guides_page import GuidesPage
from laptop_page import LaptopPage
from search_page import CustomerSearchPage, DeviceSearchPage
from sidebar import Sidebar
from ticket_dialog import TicketDialog
from worker import Worker

# Which sidebar item is highlighted for each kind of page.
SECTION_OF = {
    "customers": "customers",
    "customer": "customers",
    "devices": "devices",
    "laptop": "devices",
    "guides": "guides",
    "guide": "guides",
}


class MainWindow(QMainWindow):
    def __init__(self, api):
        super().__init__()
        self.api = api
        self.pool = QThreadPool.globalInstance()
        # Keep running workers referenced so Python does not garbage-collect
        # them (and their signals) before they finish.
        self._workers = set()
        # Pages visited before the current one, as (kind, id) tuples, e.g.
        # ("customer", "CUST-002"). Sidebar sections are ("customers", None),
        # ("devices", None) and ("guides", None).
        self._history = []
        self._current = ("customers", None)
        # Increased on every request. An answer that arrives after the user
        # has already moved on is ignored (see _request).
        self._request_no = 0
        # Opened agreement PDFs are saved here. The folder is removed when the
        # app closes; a PDF still locked by the viewer is left behind.
        self._pdf_dir = TemporaryDirectory(prefix="company-brain-", ignore_cleanup_errors=True)

        self.setWindowTitle("Company Brain")
        self.resize(1150, 780)

        # --- Pages -------------------------------------------------------------
        self.customers_page = CustomerSearchPage()
        self.devices_page = DeviceSearchPage()
        self.customer_page = CustomerPage()
        self.laptop_page = LaptopPage()
        self.guides_page = GuidesPage()
        self.search_pages = (self.customers_page, self.devices_page, self.guides_page)

        self.stack = QStackedWidget()
        for page in (self.customers_page, self.devices_page,
                     self.customer_page, self.laptop_page, self.guides_page):
            self.stack.addWidget(page)

        # Connect the pages' signals to navigation.
        self.customers_page.search_requested.connect(self.search)
        self.customers_page.laptop_requested.connect(self.open_laptop)
        self.customers_page.customer_requested.connect(self.open_customer)
        self.devices_page.laptop_requested.connect(self.open_laptop)
        self.customer_page.laptop_requested.connect(self.open_laptop)
        self.customer_page.ticket_requested.connect(self.show_ticket)
        self.customer_page.pdf_requested.connect(self.open_pdf)
        self.laptop_page.customer_requested.connect(self.open_customer)
        self.laptop_page.ticket_requested.connect(self.show_ticket)
        self.guides_page.search_requested.connect(self.search_guides)
        self.guides_page.guide_requested.connect(self.open_guide)

        # --- Sidebar -------------------------------------------------------------
        self.sidebar = Sidebar()
        self.sidebar.section_selected.connect(self.open_section)

        # --- Content: back link above the current page --------------------------
        self.back_button = QPushButton("← Takaisin")
        self.back_button.setObjectName("linkButton")
        self.back_button.clicked.connect(self.go_back)
        back_row = QHBoxLayout()
        back_row.setContentsMargins(28, 14, 28, 0)
        back_row.addWidget(self.back_button)
        back_row.addStretch()

        content = QFrame()
        content.setObjectName("content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addLayout(back_row)
        content_layout.addWidget(self.stack)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.sidebar)
        layout.addWidget(content)
        self.setCentralWidget(central)
        self._update_nav()

        # On start, check that the API answers, then list all customers.
        self.statusBar().showMessage(f"Yhdistetään: {self.api.base_url}")
        self._run(self.api.health, on_done=lambda _: self.search(""), on_failed=self.show_error)

    # --- Background calls --------------------------------------------------------

    def _run(self, fn, *args, on_done, on_failed):
        """Run fn(*args) in the background.

        on_done(result) or on_failed(error) is then called in the UI thread.
        """
        worker = Worker(fn, *args)
        self._workers.add(worker)

        def finish(handler):
            # Wrap the handler so the worker is released once it has finished.
            def wrapped(value):
                self._workers.discard(worker)
                handler(value)
            return wrapped

        worker.signals.done.connect(finish(on_done))
        worker.signals.failed.connect(finish(on_failed))
        self.pool.start(worker)

    def _set_busy(self, busy):
        for page in self.search_pages:
            page.set_busy(busy)

    def _request(self, fn, on_done):
        """Fetch with fn() in the background and pass the result to
        on_done(data).

        Only the latest request counts: if the user clicks something else
        before the answer arrives, the older answer is ignored.
        """
        self._request_no += 1
        request_no = self._request_no
        self._set_busy(True)
        self.statusBar().showMessage("Haetaan…")

        def done(data):
            if request_no == self._request_no:
                self._set_busy(False)
                on_done(data)

        def failed(error):
            if request_no == self._request_no:
                self.show_error(error)

        self._run(fn, on_done=done, on_failed=failed)

    def _show_page(self, target, page, back):
        """Make page the visible page. target is its (kind, id) entry.

        Normal navigation stores the page being left in the history.
        Going back instead removes the entry we returned to. Both happen
        only after the data has loaded, so a failed request changes nothing.
        """
        if back:
            self._history.pop()
        elif target != self._current:
            self._history.append(self._current)
        self._current = target
        self.stack.setCurrentWidget(page)
        self._update_nav()

    # --- Navigation ----------------------------------------------------------------

    def open_section(self, key, back=False):
        """Sidebar click: show a section's search page. The pages keep their
        last results, so only the first visit to the guides calls the API."""
        self._request_no += 1  # ignore any answer still on its way
        self._set_busy(False)
        self.statusBar().clearMessage()
        page = {
            "customers": self.customers_page,
            "devices": self.devices_page,
            "guides": self.guides_page,
        }[key]
        if key == "guides":
            page.clear_guide()
        self._show_page((key, None), page, back)
        page.search_input.setFocus()
        if key == "guides" and not page.loaded:
            self.search_guides("")  # list all guides

    def search(self, query):
        """Customer search. Searches are not added to the history: "back"
        from a customer returns to the latest results."""
        def show(customers):
            self.customers_page.show_customers(customers)
            self.statusBar().showMessage(f"Löytyi {len(customers)} asiakasta")

        self._request(lambda: self.api.search_customers(query), show)

    def open_customer(self, customer_id, back=False):
        def show(customer):
            self.customer_page.show_customer(customer)
            self._show_page(("customer", customer_id), self.customer_page, back)
            self.statusBar().showMessage(f"Asiakas {customer['customer_id']}")

        self._request(lambda: self.api.get_customer(customer_id), show)

    def open_laptop(self, device_id, back=False):
        def fetch():
            # Two calls: the laptop with its owner, and its tickets.
            return self.api.get_laptop(device_id), self.api.get_laptop_tickets(device_id)

        def show(data):
            laptop, tickets = data
            self.laptop_page.show_laptop(laptop, tickets)
            self._show_page(("laptop", device_id), self.laptop_page, back)
            self.statusBar().showMessage(f"Kannettava {laptop['device_id']}")

        self._request(fetch, show)

    def open_pdf(self, agreement_id):
        """Fetch an agreement's PDF and open it in the computer's PDF viewer."""
        def show(content):
            # The ID becomes a file name, so keep only safe characters.
            name = re.sub(r"[^A-Za-z0-9_-]", "_", agreement_id)
            path = Path(self._pdf_dir.name) / f"{name}.pdf"
            try:
                path.write_bytes(content)
            except OSError as e:
                # Some viewers lock an open file. Then the earlier copy is
                # still there and can be shown again.
                if not path.exists():
                    self.show_error(f"PDF:n tallennus epäonnistui ({e})")
                    return
            if QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                self.statusBar().showMessage(f"Avattu sopimus {agreement_id}")
            else:
                self.show_error("PDF:n avaaminen epäonnistui: PDF-ohjelmaa ei löydy")

        self._request(lambda: self.api.get_agreement_pdf(agreement_id), show)

    def search_guides(self, query):
        """Guide search. An open guide stays open next to the new results."""
        def show(guides):
            self.guides_page.show_guides(guides)
            self.statusBar().showMessage(f"Löytyi {len(guides)} ohjetta")

        self._request(lambda: self.api.search_guides(query), show)

    def open_guide(self, guide_ref, back=False):
        """guide_ref is a guide ID, or a slug when a link was clicked."""
        def show(guide):
            self.guides_page.show_guide(guide)
            # Always store the ID, so the same guide has one history entry
            # whether it was opened from the list or from a link.
            self._show_page(("guide", guide["guide_id"]), self.guides_page, back)
            self.statusBar().showMessage(f"Ohje {guide['title']}")

        self._request(lambda: self.api.get_guide(guide_ref), show)

    def show_ticket(self, ticket):
        """Ticket details in a dialog. From a customer page the dialog can
        also open the ticket's laptop."""
        open_laptop = self.open_laptop if self._current[0] == "customer" else None
        TicketDialog(ticket, self, open_laptop=open_laptop).exec()

    def go_back(self):
        if not self._history:
            return
        kind, item_id = self._history[-1]
        if kind == "customer":
            self.open_customer(item_id, back=True)
        elif kind == "laptop":
            self.open_laptop(item_id, back=True)
        elif kind == "guide":
            self.open_guide(item_id, back=True)
        else:
            self.open_section(kind, back=True)

    def _update_nav(self):
        self.back_button.setEnabled(bool(self._history))
        self.sidebar.set_active(SECTION_OF[self._current[0]])

    def show_error(self, error):
        """Show an API error in the status bar. The app keeps running and
        stays on the current page."""
        self._set_busy(False)
        self.statusBar().showMessage(f"Virhe: {error}")
