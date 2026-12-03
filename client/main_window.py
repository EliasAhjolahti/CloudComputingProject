"""Main window: customer search box and results table."""

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from api_client import ApiError

# Table columns: (key in the API's JSON, column heading shown to the user).
# The column order here is the order in the table.
COLUMNS = [
    ("customer_id", "Tunnus"),
    ("organisation_name", "Organisaatio"),
    ("support_email", "Tukisähköposti"),
    ("site", "Toimipiste"),
]


class _Signals(QObject):
    """Signals for Worker.

    QRunnable is not a QObject, so it cannot have signals of its own.
    Signals are thread-safe: a slot connected to them runs in the UI thread
    even when the signal is emitted from a background thread.
    """

    done = Signal(object)  # the API call's return value
    failed = Signal(str)   # the ApiError message


class Worker(QRunnable):
    """Runs one API call in a background thread so the UI does not freeze
    while waiting for the network."""

    def __init__(self, fn, *args):
        super().__init__()
        self.fn = fn
        self.args = args
        self.signals = _Signals()

    def run(self):
        # Runs in a thread from QThreadPool. Never touch widgets here:
        # only emit signals and let the UI thread do the updating.
        try:
            result = self.fn(*self.args)
        except ApiError as e:
            self.signals.failed.emit(str(e))
        else:
            self.signals.done.emit(result)


class MainWindow(QMainWindow):
    def __init__(self, api):
        super().__init__()
        self.api = api
        self.pool = QThreadPool.globalInstance()
        # Keep running workers referenced so Python does not garbage-collect
        # them (and their signals) before they finish.
        self._workers = set()

        self.setWindowTitle("Company Brain – asiakashaku")
        self.resize(900, 550)

        # --- Search row: text field + button -------------------------------
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Hae asiakasta nimellä tai tunnuksella, esim. CUST-002"
        )
        # Pressing Enter in the field searches, same as clicking the button.
        self.search_input.returnPressed.connect(self.search)

        self.search_button = QPushButton("Hae")
        self.search_button.clicked.connect(self.search)

        search_row = QHBoxLayout()
        search_row.addWidget(self.search_input)
        search_row.addWidget(self.search_button)

        # --- Results table --------------------------------------------------
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([label for _, label in COLUMNS])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)  # read-only
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)  # whole row
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)  # hide row numbers
        # Spread the columns evenly across the window width.
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.cellDoubleClicked.connect(self.open_customer)

        # --- Window layout: search row on top, table below ------------------
        layout = QVBoxLayout()
        layout.addLayout(search_row)
        layout.addWidget(self.table)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        # On start, check that the API answers, then list all customers.
        # The status bar at the bottom shows progress and errors.
        self.statusBar().showMessage(f"Yhdistetään: {self.api.base_url}")
        self._run(self.api.health, on_done=lambda _: self.search(), on_failed=self.show_error)

    def _run(self, fn, *args, on_done, on_failed):
        """Run fn(*args) in the background.

        on_done(result) or on_failed(message) is then called in the UI thread.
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

    def search(self):
        """Search customers with the text in the search field.

        An empty field returns all customers.
        """
        query = self.search_input.text().strip()
        # Disable the button so the user cannot start overlapping searches.
        self.search_button.setEnabled(False)
        self.statusBar().showMessage("Haetaan…")
        self._run(
            self.api.search_customers, query,
            on_done=self.show_customers, on_failed=self.show_error,
        )

    def show_customers(self, customers):
        """Fill the table with the API result (a list of customer dicts)."""
        self.search_button.setEnabled(True)
        self.table.setRowCount(len(customers))
        for row, customer in enumerate(customers):
            for col, (key, _) in enumerate(COLUMNS):
                # A missing or NULL value is shown as an empty cell.
                self.table.setItem(row, col, QTableWidgetItem(str(customer.get(key) or "")))
        self.statusBar().showMessage(f"Löytyi {len(customers)} asiakasta")

    def show_error(self, message):
        """Show an API error in the status bar. The app keeps running."""
        self.search_button.setEnabled(True)
        self.statusBar().showMessage(f"Virhe: {message}")

    def open_customer(self, row, _col):
        """Double-clicking a row. Placeholder for the customer view."""
        customer_id = self.table.item(row, 0).text()
        # TODO: open the customer detail view (laptops, agreements, tickets)
        # once the API has GET /api/customers/<id>.
        self.statusBar().showMessage(f"Asiakasnäkymä tulossa ({customer_id})")
