from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QDialog, QLabel,
    QLineEdit, QDoubleSpinBox, QFormLayout, QComboBox, QTabWidget
)
from PyQt5.QtCore import Qt
from src.db import fetch_all, fetch_one, execute_query, get_connection


class ServiceDialog(QDialog):
    """Formularz dodawania nowej usługi hotelowej."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Dodaj nową usługę")
        self.resize(320, 160)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText("np. Śniadanie, Parking, Basen")

        self.input_price = QDoubleSpinBox()
        self.input_price.setRange(0.0, 99999.0)
        self.input_price.setDecimals(2)
        self.input_price.setValue(50.0)

        layout.addRow("Nazwa usługi *:", self.input_name)
        layout.addRow("Cena (zł) *:", self.input_price)

        buttons_layout = QHBoxLayout()
        btn_save = QPushButton("Zapisz")
        btn_cancel = QPushButton("Anuluj")
        btn_save.clicked.connect(self.save)
        btn_cancel.clicked.connect(self.reject)

        buttons_layout.addWidget(btn_save)
        buttons_layout.addWidget(btn_cancel)
        layout.addRow(buttons_layout)

    def save(self):
        name = self.input_name.text().strip()
        price = self.input_price.value()

        if not name:
            QMessageBox.warning(self, "Błąd walidacji", "Nazwa usługi nie może być pusta!")
            return

        try:
            execute_query("INSERT INTO usluga (nazwa_uslugi, cena) VALUES (%s, %s)", (name, price))
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Błąd", f"Nie udało się zapisać usługi:\n{e}")


class AddServiceToBookingDialog(QDialog):
    """Formularz przypisania usługi do konkretnej rezerwacji."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Dopisz usługę do rezerwacji")
        self.resize(380, 200)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.combo_bookings = QComboBox()
        self.combo_services = QComboBox()

        # Pobranie aktywnych rezerwacji
        query_bookings = """
            SELECT r.id_rezerwacji, p.numer_pokoju, r.data_od, r.data_do
            FROM rezerwacja r
            JOIN pokoj p ON r.id_pokoju = p.id_pokoju
            WHERE r.status = 'AKTYWNA'
            ORDER BY r.id_rezerwacji DESC
        """
        bookings = fetch_all(query_bookings)
        for b in bookings:
            txt = f"Rezerwacja #{b['id_rezerwacji']} (Pokój {b['numer_pokoju']}, {b['data_od']} - {b['data_do']})"
            self.combo_bookings.addItem(txt, b["id_rezerwacji"])

        # Pobranie usług
        services = fetch_all("SELECT id_uslugi, nazwa_uslugi, cena FROM usluga ORDER BY nazwa_uslugi")
        for s in services:
            txt = f"{s['nazwa_uslugi']} - {float(s['cena']):.2f} zł"
            self.combo_services.addItem(txt, s)

        layout.addRow("Wybierz rezerwację:", self.combo_bookings)
        layout.addRow("Wybierz usługę:", self.combo_services)

        buttons_layout = QHBoxLayout()
        btn_save = QPushButton("Dopisz usługę")
        btn_cancel = QPushButton("Anuluj")
        btn_save.clicked.connect(self.save)
        btn_cancel.clicked.connect(self.reject)

        buttons_layout.addWidget(btn_save)
        buttons_layout.addWidget(btn_cancel)
        layout.addRow(buttons_layout)

    def save(self):
        booking_id = self.combo_bookings.currentData()
        service_data = self.combo_services.currentData()

        if not booking_id or not service_data:
            QMessageBox.warning(self, "Błąd", "Wybierz rezerwację oraz usługę!")
            return

        service_id = service_data["id_uslugi"]
        service_price = float(service_data["cena"])

        conn = get_connection()
        try:
            cur = conn.cursor()
            # 1. Zapis powiązania (wyzwalacz trg_dolicz_usluge_insert w bazie automatycznie zwiększa kwotę rachunku)
            cur.execute(
                "INSERT INTO rezerwacja_usluga (id_rezerwacji, id_uslugi) VALUES (?, ?)",
                (booking_id, service_id)
            )

            conn.commit()
            QMessageBox.information(
                self, "Sukces",
                f"Dopisano usługę '{service_data['nazwa_uslugi']}' do rezerwacji #{booking_id}!\n"
                f"Kwota rachunku wzrosła o {service_price:.2f} zł."
            )
            self.accept()
        except Exception as e:
            conn.rollback()
            error_str = str(e)
            if "PRIMARY KEY" in error_str or "unique" in error_str.lower():
                QMessageBox.warning(self, "Uwaga", "Ta usługa została już wcześniej dopisana do tej rezerwacji!")
            else:
                QMessageBox.critical(self, "Błąd", f"Nie udało się dopisać usługi:\n{e}")
        finally:
            conn.close()


class InvoicesServicesView(QWidget):
    """Widok z dwiema zakładkami: Rachunki oraz Usługi hotelowe."""
    def __init__(self, readonly_mode=False, guest_id=None):
        super().__init__()
        self.readonly_mode = readonly_mode
        self.guest_id = guest_id
        self.setup_ui()
        self.load_invoices()
        self.load_services()

    def set_guest_id(self, guest_id):
        """Aktualizuje ID zalogowanego gościa i odświeża listę rachunków."""
        self.guest_id = guest_id
        self.load_invoices()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Zakładka 1: Rachunki
        self.tab_invoices = QWidget()
        self.setup_invoices_tab()
        self.tabs.addTab(self.tab_invoices, "🧾 Rachunki i Płatności")

        # Zakładka 2: Usługi
        self.tab_services = QWidget()
        self.setup_services_tab()
        self.tabs.addTab(self.tab_services, "⭐ Cennik Usług")

    def setup_invoices_tab(self):
        tab_layout = QVBoxLayout(self.tab_invoices)

        toolbar = QHBoxLayout()
        self.combo_invoice_filter = QComboBox()
        self.combo_invoice_filter.addItems(["Wszystkie", "NIEOPŁACONY", "OPŁACONY", "ANULOWANY"])
        self.combo_invoice_filter.currentIndexChanged.connect(self.load_invoices)
        toolbar.addWidget(QLabel("Filtruj status:"))
        toolbar.addWidget(self.combo_invoice_filter)

        self.btn_refresh_invoices = QPushButton("Odśwież")
        self.btn_refresh_invoices.clicked.connect(self.load_invoices)
        toolbar.addWidget(self.btn_refresh_invoices)

        if not self.readonly_mode:
            self.btn_add_service_to_res = QPushButton("➕ Dopisz usługę do rezerwacji")
            self.btn_mark_paid = QPushButton("💰 Zarejestruj płatność (Opłać)")

            self.btn_add_service_to_res.clicked.connect(self.add_service_to_booking)
            self.btn_mark_paid.clicked.connect(self.mark_as_paid)

            toolbar.addWidget(self.btn_add_service_to_res)
            toolbar.addWidget(self.btn_mark_paid)

        toolbar.addStretch()
        tab_layout.addLayout(toolbar)

        self.table_invoices = QTableWidget()
        self.table_invoices.setColumnCount(7)
        self.table_invoices.setHorizontalHeaderLabels([
            "ID Rachunku", "Nr Rezerwacji", "Pokój", "Goście", "Kwota do zapłaty", "Status płatności", "Dokupione usługi"
        ])
        self.table_invoices.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table_invoices.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.table_invoices.horizontalHeader().setSectionResizeMode(6, QHeaderView.Stretch)
        self.table_invoices.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_invoices.setSelectionMode(QTableWidget.SingleSelection)
        self.table_invoices.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_invoices.verticalHeader().setVisible(False)

        tab_layout.addWidget(self.table_invoices)
    
    def setup_services_tab(self):
        tab_layout = QVBoxLayout(self.tab_services)

        toolbar = QHBoxLayout()
        self.btn_refresh_services = QPushButton("Odśwież")
        self.btn_refresh_services.clicked.connect(self.load_services)
        toolbar.addWidget(self.btn_refresh_services)

        if not self.readonly_mode:
            self.btn_add_service = QPushButton("➕ Dodaj nową usługę")
            self.btn_add_service.clicked.connect(self.add_service)
            toolbar.addWidget(self.btn_add_service)

        toolbar.addStretch()
        tab_layout.addLayout(toolbar)

        self.table_services = QTableWidget()
        self.table_services.setColumnCount(3)
        self.table_services.setHorizontalHeaderLabels(["ID Usługi", "Nazwa usługi", "Cena"])
        self.table_services.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_services.setSelectionBehavior(QTableWidget.SelectRows)
        self.table_services.setSelectionMode(QTableWidget.SingleSelection)
        self.table_services.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_services.verticalHeader().setVisible(False)

        tab_layout.addWidget(self.table_services)

    def load_invoices(self):
        self.table_invoices.setRowCount(0)
        filter_status = self.combo_invoice_filter.currentText()

        query = """
            SELECT 
                rach.id_rachunku,
                rach.id_rezerwacji,
                p.numer_pokoju,
                rach.kwota_calkowita,
                rach.status_platnosci,
                (
                    SELECT GROUP_CONCAT(g.nazwisko || ' ' || g.imie, ', ')
                    FROM rezerwacja_gosc rg
                    JOIN gosc g ON rg.id_goscia = g.id_goscia
                    WHERE rg.id_rezerwacji = rach.id_rezerwacji
                ) AS goscie,
                (
                    SELECT GROUP_CONCAT(u.nazwa_uslugi || ' (' || u.cena || ' zł)', ', ')
                    FROM rezerwacja_usluga ru
                    JOIN usluga u ON ru.id_uslugi = u.id_uslugi
                    WHERE ru.id_rezerwacji = rach.id_rezerwacji
                ) AS uslugi_dodatkowe
            FROM rachunek rach
            JOIN rezerwacja r ON rach.id_rezerwacji = r.id_rezerwacji
            JOIN pokoj p ON r.id_pokoju = p.id_pokoju
        """

        conditions = []
        params = []

        if filter_status != "Wszystkie":
            conditions.append("rach.status_platnosci = %s")
            params.append(filter_status)

        # Filtrowanie rachunków tylko dla zalogowanego gościa (jeśli podano guest_id)
        if self.guest_id is not None:
            conditions.append("rach.id_rezerwacji IN (SELECT id_rezerwacji FROM rezerwacja_gosc WHERE id_goscia = %s)")
            params.append(self.guest_id)

        where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        full_query = query + where_clause + " ORDER BY rach.id_rachunku DESC"
        invoices = fetch_all(full_query, tuple(params) if params else None)

        self.table_invoices.setRowCount(len(invoices))
        for row_idx, inv in enumerate(invoices):
            item_id = QTableWidgetItem(str(inv["id_rachunku"]))
            item_res = QTableWidgetItem(f"#{inv['id_rezerwacji']}")
            item_room = QTableWidgetItem(str(inv["numer_pokoju"]))
            item_guests = QTableWidgetItem(inv["goscie"] or "-")
            item_price = QTableWidgetItem(f"{float(inv['kwota_calkowita']):.2f} zł")
            item_status = QTableWidgetItem(inv["status_platnosci"])
            item_services = QTableWidgetItem(inv["uslugi_dodatkowe"] or "Brak usług")

            item_id.setData(Qt.UserRole, inv)

            if inv["status_platnosci"] == "OPŁACONY":
                item_status.setForeground(Qt.darkGreen)
            elif inv["status_platnosci"] == "NIEOPŁACONY":
                item_status.setForeground(Qt.red)
            else:
                item_status.setForeground(Qt.gray)

            self.table_invoices.setItem(row_idx, 0, item_id)
            self.table_invoices.setItem(row_idx, 1, item_res)
            self.table_invoices.setItem(row_idx, 2, item_room)
            self.table_invoices.setItem(row_idx, 3, item_guests)
            self.table_invoices.setItem(row_idx, 4, item_price)
            self.table_invoices.setItem(row_idx, 5, item_status)
            self.table_invoices.setItem(row_idx, 6, item_services)

    def load_services(self):
        self.table_services.setRowCount(0)
        services = fetch_all("SELECT id_uslugi, nazwa_uslugi, cena FROM usluga ORDER BY cena")
        self.table_services.setRowCount(len(services))

        for row_idx, s in enumerate(services):
            self.table_services.setItem(row_idx, 0, QTableWidgetItem(str(s["id_uslugi"])))
            self.table_services.setItem(row_idx, 1, QTableWidgetItem(s["nazwa_uslugi"]))
            self.table_services.setItem(row_idx, 2, QTableWidgetItem(f"{float(s['cena']):.2f} zł"))

    def mark_as_paid(self):
        selected = self.table_invoices.selectedItems()
        if not selected:
            QMessageBox.information(self, "Brak zaznaczenia", "Zaznacz rachunek w tabeli.")
            return

        inv = self.table_invoices.item(self.table_invoices.currentRow(), 0).data(Qt.UserRole)
        if inv["status_platnosci"] == "OPŁACONY":
            QMessageBox.information(self, "Informacja", "Ten rachunek jest już opłacony!")
            return
        if inv["status_platnosci"] == "ANULOWANY":
            QMessageBox.warning(self, "Uwaga", "Nie można opłacić anulowanego rachunku!")
            return

        reply = QMessageBox.question(
            self, "Potwierdzenie płatności",
            f"Zarejestrować opłacenie rachunku #{inv['id_rachunku']} na kwotę {float(inv['kwota_calkowita']):.2f} zł?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
        )
        if reply == QMessageBox.Yes:
            execute_query("UPDATE rachunek SET status_platnosci = 'OPŁACONY' WHERE id_rachunku = %s", (inv["id_rachunku"],))
            self.load_invoices()

    def add_service(self):
        dlg = ServiceDialog(self)
        if dlg.exec_():
            self.load_services()

    def add_service_to_booking(self):
        dlg = AddServiceToBookingDialog(self)
        if dlg.exec_():
            self.load_invoices()
