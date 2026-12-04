"""Background worker for API calls, so the UI does not freeze while waiting
for the network."""

from PySide6.QtCore import QObject, QRunnable, Signal

from api_client import ApiError


class _Signals(QObject):
    """Signals for Worker.

    QRunnable is not a QObject, so it cannot have signals of its own.
    Signals are thread-safe: a slot connected to them runs in the UI thread
    even when the signal is emitted from a background thread.
    """

    done = Signal(object)    # the API call's return value
    failed = Signal(object)  # the ApiError


class Worker(QRunnable):
    """Runs fn(*args) in a thread from QThreadPool."""

    def __init__(self, fn, *args):
        super().__init__()
        self.fn = fn
        self.args = args
        self.signals = _Signals()

    def run(self):
        # Never touch widgets here: only emit signals and let the UI thread
        # do the updating.
        try:
            result = self.fn(*self.args)
        except ApiError as e:
            self.signals.failed.emit(e)
        else:
            self.signals.done.emit(result)
