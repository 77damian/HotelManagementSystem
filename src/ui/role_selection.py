from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont


class RoleCard(QFrame):
    """Estetyczny kafelek wyboru roli użytkownika."""
    clicked = pyqtSignal(str)

    def __init__(self, title, desc, icon, role_key, color="#3498db"):
        super().__init__()
        self.role_key = role_key
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(260, 280)

        self.setStyleSheet(f"""
            RoleCard {{
                background-color: #ffffff;
                border: 2px solid #e2e8f0;
                border-radius: 12px;
            }}
            RoleCard:hover {{
                border: 2px solid {color};
                background-color: #f8fafc;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 25, 20, 25)
        layout.setAlignment(Qt.AlignCenter)

        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Emoji", 42))
        icon_label.setAlignment(Qt.AlignCenter)

        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #1e293b; margin-top: 10px;")

        desc_label = QLabel(desc)
        desc_label.setFont(QFont("Segoe UI", 10))
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setStyleSheet("color: #64748b; margin-top: 10px;")

        btn = QPushButton("Wybierz")
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                margin-top: 15px;
            }}
            QPushButton:hover {{
                opacity: 0.9;
            }}
        """)
        btn.clicked.connect(lambda: self.clicked.emit(self.role_key))

        layout.addWidget(icon_label)
        layout.addWidget(title_label)
        layout.addWidget(desc_label)
        layout.addStretch()
        layout.addWidget(btn)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.role_key)
        super().mousePressEvent(event)


class RoleSelectionWidget(QWidget):
    """Ekran wyboru profilu / roli użytkownika."""
    role_selected = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("background-color: #f1f5f9;")
        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignCenter)

        # Nagłówek
        header_layout = QVBoxLayout()
        title = QLabel("System Zarządzania Hotelem")
        title.setFont(QFont("Segoe UI", 24, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #0f172a;")

        subtitle = QLabel("Wybierz swój profil dostępu, aby przejść do odpowiedniego panelu:")
        subtitle.setFont(QFont("Segoe UI", 12))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #64748b; margin-bottom: 30px;")

        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        main_layout.addLayout(header_layout)

        # Kafelki z 3 rolami
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(25)

        card_guest = RoleCard(
            title="Gość",
            desc="Przeglądaj ofertę pokoi, składaj rezerwacje i sprawdzaj swoje rachunki.",
            icon="👤",
            role_key="GOSC",
            color="#0ea5e9"
        )
        card_guest.clicked.connect(self.role_selected.emit)

        card_reception = RoleCard(
            title="Recepcjonista",
            desc="Obsługa zameldowań, baza gości, meldunki oraz rozliczanie rachunków i usług.",
            icon="🛎️",
            role_key="RECEPCJA",
            color="#10b981"
        )
        card_reception.clicked.connect(self.role_selected.emit)

        card_manager = RoleCard(
            title="Kierownik",
            desc="Pełny dostęp zarządczy: raporty finansowe, obłożenie oraz konfiguracja pokoi i cen.",
            icon="👔",
            role_key="KIEROWNIK",
            color="#6366f1"
        )
        card_manager.clicked.connect(self.role_selected.emit)

        cards_layout.addWidget(card_guest)
        cards_layout.addWidget(card_reception)
        cards_layout.addWidget(card_manager)

        main_layout.addLayout(cards_layout)
