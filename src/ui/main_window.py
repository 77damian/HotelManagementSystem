from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QListWidget,
    QStackedWidget, QLabel, QListWidgetItem, QPushButton, QComboBox, QFrame
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from src.db import fetch_all

from src.ui.rooms_view import RoomsView
from src.ui.guests_view import GuestsView
from src.ui.bookings_view import BookingsView, BookingDialog
from src.ui.invoices_services_view import InvoicesServicesView
from src.ui.reports_view import ReportsView


class DashboardWidget(QWidget):
    """Panel roboczy z menu bocznym dostosowanym do wybranej roli."""
    def __init__(self, role: str, on_logout_callback):
        super().__init__()
        self.role = role
        self.on_logout_callback = on_logout_callback
        self.setup_ui()

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # -------------------------------------------------------------
        # 1. Pasek boczny (Sidebar)
        # -------------------------------------------------------------
        sidebar = QWidget()
        sidebar.setFixedWidth(230)
        sidebar.setStyleSheet("""
            QWidget {
                background-color: #1e293b;
                color: #e2e8f0;
            }
            QListWidget {
                border: none;
                background-color: transparent;
                outline: none;
            }
            QListWidget::item {
                height: 48px;
                padding-left: 15px;
                font-size: 14px;
                border-left: 4px solid transparent;
            }
            QListWidget::item:selected {
                background-color: #334155;
                color: #ffffff;
                font-weight: bold;
                border-left: 4px solid #38bdf8;
            }
            QListWidget::item:hover:!selected {
                background-color: #273549;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)

        role_names = {
            "GOSC": ("Panel Gościa", "#0ea5e9", "👤", "rola_klient"),
            "RECEPCJA": ("Panel Recepcji", "#10b981", "🛎️", "rola_recepcja"),
            "KIEROWNIK": ("Panel Kierownika", "#818cf8", "👔", "rola_kierownik")
        }
        role_label_text, role_color, role_icon, db_role = role_names.get(
            self.role, ("Hotel System", "#38bdf8", "🏨", "public")
        )

        header_label = QLabel(f"{role_icon}  {role_label_text}")
        header_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        header_label.setAlignment(Qt.AlignCenter)
        header_label.setStyleSheet(f"color: {role_color}; margin-bottom: 2px;")
        sidebar_layout.addWidget(header_label)

        db_role_label = QLabel(f"SQL: {db_role}")
        db_role_label.setFont(QFont("Segoe UI", 9))
        db_role_label.setAlignment(Qt.AlignCenter)
        db_role_label.setStyleSheet("color: #94a3b8; margin-bottom: 20px;")
        sidebar_layout.addWidget(db_role_label)

        # W profilu Gościa: selektor konkretnego konta gościa
        if self.role == "GOSC":
            guest_frame = QFrame()
            guest_frame.setStyleSheet("background-color: #0f172a; border-radius: 6px; padding: 6px; margin: 0 10px 15px 10px;")
            g_layout = QVBoxLayout(guest_frame)
            g_layout.setContentsMargins(6, 6, 6, 6)
            g_label = QLabel("👤 Zalogowany jako:")
            g_label.setStyleSheet("color: #38bdf8; font-weight: bold; font-size: 11px;")
            self.combo_guest = QComboBox()
            self.combo_guest.setStyleSheet("background-color: #1e293b; color: white; border: 1px solid #334155; padding: 4px; border-radius: 4px;")

            guests = fetch_all("SELECT id_goscia, imie, nazwisko, email FROM gosc ORDER BY id_goscia")
            for g in guests:
                self.combo_guest.addItem(f"{g['imie']} {g['nazwisko']}", g['id_goscia'])

            g_layout.addWidget(g_label)
            g_layout.addWidget(self.combo_guest)
            sidebar_layout.addWidget(guest_frame)

            initial_guest_id = self.combo_guest.currentData() if self.combo_guest.count() > 0 else None

            self.bookings_view = BookingsView(readonly_mode=True, guest_id=initial_guest_id)
            self.invoices_view = InvoicesServicesView(readonly_mode=True, guest_id=initial_guest_id)

            self.combo_guest.currentIndexChanged.connect(self._on_guest_changed)

        # Lista modułów dopasowana do ROLI
        self.menu_list = QListWidget()

        if self.role == "GOSC":
            menu_items = [
                ("🏨  Oferta pokoi", self._create_rooms_view(guest_mode=True)),
                ("📅  Złóż rezerwację", self._create_guest_booking_page()),
                ("📋  Moje rezerwacje", self.bookings_view),
                ("🧾  Moje rachunki i usługi", self.invoices_view)
            ]
        elif self.role == "RECEPCJA":
            menu_items = [
                ("🛎️  Status pokoi", self._create_rooms_view(guest_mode=False)),
                ("👥  Baza Gości", GuestsView(readonly_mode=False)),
                ("📅  Rezerwacje", BookingsView(readonly_mode=False)),
                ("🧾  Rachunki i Usługi", InvoicesServicesView(readonly_mode=False))
            ]
        else:  # KIEROWNIK
            menu_items = [
                ("📊  Raporty i Finanse", ReportsView()),
                ("🛎️  Zarządzanie pokojami", self._create_rooms_view(guest_mode=False)),
                ("👥  Baza Gości", GuestsView(readonly_mode=False)),
                ("📅  Wszystkie rezerwacje", BookingsView(readonly_mode=False)),
                ("🧾  Rozliczenia i Usługi", InvoicesServicesView(readonly_mode=False))
            ]

        # -------------------------------------------------------------
        # 2. Główny obszar zawartości (Stack)
        # -------------------------------------------------------------
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color: #f8fafc;")

        for text, widget in menu_items:
            self.menu_list.addItem(QListWidgetItem(text))
            self.stack.addWidget(widget)

        self.menu_list.setCurrentRow(0)
        self.menu_list.currentRowChanged.connect(self._on_tab_changed)
        sidebar_layout.addWidget(self.menu_list)

        sidebar_layout.addStretch()

        btn_logout = QPushButton("🚪 Zmień profil")
        btn_logout.setStyleSheet("""
            QPushButton {
                background-color: #dc2626;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 10px;
                margin: 0 15px;
            }
            QPushButton:hover {
                background-color: #b91c1c;
            }
        """)
        btn_logout.clicked.connect(self.on_logout_callback)
        sidebar_layout.addWidget(btn_logout)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.stack)

    def _on_tab_changed(self, index: int):
        """Zmienia aktywny widok i automatycznie odświeża jego dane na żywo z bazy."""
        self.stack.setCurrentIndex(index)
        widget = self.stack.widget(index)
        if hasattr(widget, 'load_data'):
            widget.load_data()
        elif hasattr(widget, 'load_invoices'):
            widget.load_invoices()
            if hasattr(widget, 'load_services'):
                widget.load_services()
        elif hasattr(widget, 'load_selected_report'):
            widget.load_selected_report()

    def _on_guest_changed(self):
        """Aktualizuje widoki rezerwacji i rachunków po zmianie tożsamości zalogowanego gościa."""
        guest_id = self.combo_guest.currentData()
        if hasattr(self, 'bookings_view'):
            self.bookings_view.set_guest_id(guest_id)
        if hasattr(self, 'invoices_view'):
            self.invoices_view.set_guest_id(guest_id)

    def _create_rooms_view(self, guest_mode: bool):
        return RoomsView(guest_mode=guest_mode)

    def _create_guest_booking_page(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)

        title = QLabel("Zarezerwuj pobyt w naszym hotelu")
        title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        title.setStyleSheet("color: #1e293b; margin-bottom: 10px;")

        desc = QLabel("Wybierz dogodny termin, pokój oraz zameldowane osoby.\nNasz system natychmiast zweryfikuje dostępność pokoju i wystawi rachunek.")
        desc.setFont(QFont("Segoe UI", 11))
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("color: #64748b; margin-bottom: 25px;")

        btn_open = QPushButton("📅 Rozpocznij nową rezerwację")
        btn_open.setStyleSheet("""
            QPushButton {
                background-color: #0ea5e9;
                color: white;
                font-size: 15px;
                font-weight: bold;
                padding: 12px 24px;
                border-radius: 8px;
                border: none;
            }
            QPushButton:hover {
                background-color: #0284c7;
            }
        """)
        btn_open.clicked.connect(self._open_new_booking_dialog)

        layout.addWidget(title)
        layout.addWidget(desc)
        layout.addWidget(btn_open)
        return widget

    def _open_new_booking_dialog(self):
        guest_id = self.combo_guest.currentData() if hasattr(self, 'combo_guest') else None
        dlg = BookingDialog(self, default_guest_id=guest_id)
        if dlg.exec_():
            if hasattr(self, 'bookings_view'):
                self.bookings_view.load_data()


class MainWindow(QMainWindow):
    """Okno nadrzędne zarządzające przełączaniem między wyborem roli a panelem roboczym."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("System Zarządzania Hotelem")
        self.resize(1180, 740)

        from src.ui.role_selection import RoleSelectionWidget

        self.main_stack = QStackedWidget()
        self.setCentralWidget(self.main_stack)

        self.role_selector = RoleSelectionWidget()
        self.role_selector.role_selected.connect(self.enter_role)
        self.main_stack.addWidget(self.role_selector)

        self.current_dashboard = None

    def enter_role(self, role: str):
        from src.db import set_active_role
        set_active_role(role)

        if self.current_dashboard is not None:
            self.main_stack.removeWidget(self.current_dashboard)
            self.current_dashboard.deleteLater()

        self.current_dashboard = DashboardWidget(role, on_logout_callback=self.back_to_roles)
        self.main_stack.addWidget(self.current_dashboard)
        self.main_stack.setCurrentWidget(self.current_dashboard)

    def back_to_roles(self):
        self.main_stack.setCurrentIndex(0)
