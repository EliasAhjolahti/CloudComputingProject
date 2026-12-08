"""Left sidebar: logo and the main sections."""

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from style import flame_pixmap, icon

# (key, label, icon name, enabled). Guides and Ask come in later issues.
SECTIONS = [
    ("devices", "Laitteet", "devices", True),
    ("customers", "Asiakkaat", "customers", True),
    ("guides", "Tukiohjeet", "guides", False),
    ("ask", "Kysy", "ask", False),
]


class Sidebar(QFrame):
    # Emitted with a section key ("devices", "customers") when clicked.
    section_selected = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(230)

        # --- Logo: flame + "Company Brain" / "Ember Island IT Services" ----
        flame = QLabel()
        flame.setPixmap(flame_pixmap(36))
        title = QLabel("Company Brain")
        title.setObjectName("logoTitle")
        subtitle = QLabel("Ember Island IT Services")
        subtitle.setObjectName("logoSubtitle")
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(title)
        names.addWidget(subtitle)
        logo = QHBoxLayout()
        logo.setContentsMargins(18, 22, 12, 26)
        logo.addWidget(flame)
        logo.addLayout(names)
        logo.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addLayout(logo)

        # --- Section buttons. A QButtonGroup keeps exactly one checked. ----
        self._buttons = {}
        group = QButtonGroup(self)
        group.setExclusive(True)
        for key, label, icon_name, enabled in SECTIONS:
            button = QPushButton(f"  {label}")
            button.setObjectName("navButton")
            button.setIcon(icon(icon_name))
            button.setIconSize(QSize(22, 22))
            button.setCheckable(True)
            button.setEnabled(enabled)
            if not enabled:
                button.setToolTip("Tulossa myöhemmin")
            button.clicked.connect(lambda _=False, k=key: self.section_selected.emit(k))
            group.addButton(button)
            layout.addWidget(button)
            self._buttons[key] = button
        layout.addStretch()

    def set_active(self, key):
        """Highlight a section without emitting section_selected."""
        self._buttons[key].setChecked(True)
