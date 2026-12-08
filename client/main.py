"""Entry point for the Company Brain desktop client.

Run with: python main.py
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from PySide6.QtWidgets import QApplication

from api_client import ApiClient
from main_window import MainWindow
from style import STYLESHEET


def main():
    # Read settings from client/.env (next to this file), so the app works
    # no matter which folder it is started from.
    load_dotenv(Path(__file__).with_name(".env"))

    # API address: the Nginx proxy in production. Without .env we assume a
    # Flask API running locally on port 5000.
    base_url = os.getenv("API_BASE_URL", "http://localhost:5000")

    # Every Qt app needs exactly one QApplication. It runs the event loop.
    app = QApplication(sys.argv)
    app.setApplicationName("Company Brain")
    # One stylesheet for the whole app, see style.py.
    app.setStyleSheet(STYLESHEET)

    window = MainWindow(ApiClient(base_url))
    window.show()

    # exec() blocks until the last window is closed and returns the exit code.
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
