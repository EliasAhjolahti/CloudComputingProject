import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from PySide6.QtWidgets import QApplication

from api_client import ApiClient
from main_window import MainWindow


def main():
    load_dotenv(Path(__file__).with_name(".env"))
    base_url = os.getenv("API_BASE_URL", "http://localhost:5000")

    app = QApplication(sys.argv)
    app.setApplicationName("Company Brain")
    window = MainWindow(ApiClient(base_url))
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
