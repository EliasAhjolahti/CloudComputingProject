"""Main window: customer search and results list."""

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

COLUMNS = [
    ("customer_id", "Tunnus"),
    ("organisation_name", "Organisaatio"),
    ("support_email", "Tukisähköposti"),
    ("site", "Toimipiste"),
]


class _Signals(QObject):
    done = Signal(object)
    failed = Signal(str)


class Worker(QRunnable):
    """Runs an API call in a background thread so the UI stays responsive."""

    def __init__(self, fn, *args):
        super().__init__()
        self.fn = fn
        self.args = args
        self.signals = _Signals()

    def run(self):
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
        self._workers = set()

        self.setWindowTitle("Company Brain – asiakashaku")
        self.resize(900, 550)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Hae asiakasta nimellä tai tunnuksella, esim. CUST-002"
        )
        self.search_input.returnPressed.connect(self.search)

        self.search_button = QPushButton("Hae")
        self.search_button.clicked.connect(self.search)

        search_row = QHBoxLayout()
        search_row.addWidget(self.search_input)
        search_row.addWidget(self.search_button)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([label for _, label in COLUMNS])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.cellDoubleClicked.connect(self.open_customer)

        layout = QVBoxLayout()
        layout.addLayout(search_row)
        layout.addWidget(self.table)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.statusBar().showMessage(f"Yhdistetään: {self.api.base_url}")
        self._run(self.api.health, on_done=lambda _: self.search(), on_failed=self.show_error)

    def _run(self, fn, *args, on_done, on_failed):
        worker = Worker(fn, *args)
        self._workers.add(worker)

        def finish(handler):
            def wrapped(value):
                self._workers.discard(worker)
                handler(value)
            return wrapped

        worker.signals.done.connect(finish(on_done))
        worker.signals.failed.connect(finish(on_failed))
        self.pool.start(worker)

    def search(self):
        query = self.search_input.text().strip()
        self.search_button.setEnabled(False)
        self.statusBar().showMessage("Haetaan…")
        self._run(
            self.api.search_customers, query,
            on_done=self.show_customers, on_failed=self.show_error,
        )

    def show_customers(self, customers):
        self.search_button.setEnabled(True)
        self.table.setRowCount(len(customers))
        for row, customer in enumerate(customers):
            for col, (key, _) in enumerate(COLUMNS):
                self.table.setItem(row, col, QTableWidgetItem(str(customer.get(key) or "")))
        self.statusBar().showMessage(f"Löytyi {len(customers)} asiakasta")

    def show_error(self, message):
        self.search_button.setEnabled(True)
        self.statusBar().showMessage(f"Virhe: {message}")

    def open_customer(self, row, _col):
        customer_id = self.table.item(row, 0).text()
        # Customer detail view comes in a later issue.
        self.statusBar().showMessage(f"Asiakasnäkymä tulossa ({customer_id})")
