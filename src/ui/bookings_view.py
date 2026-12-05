from datetime import date, timedelta
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QDialog, QLabel,
    QDateEdit, QComboBox, QFormLayout, QListWidget, QListWidgetItem,
    QAbstractItemView
)
from PyQt5.QtCore import Qt, QDate
from src.db import fetch_all, fetch_one, execute_query, get_connection


class BookingDialog(QDialog):
    """Formularz tworzenia nowej rezerwacji wraz z przypisaniem gości do pokoju."""
    def __init__(self, parent=None, default_guest_id=None):
        super().__init__(parent)
        self.default_guest_id = default_guest_id
        self.setWindowTitle("Nowa rezerwacja pokoju")
        self.resize(520, 520)
        self.setup_ui()
        self.update_available_rooms()
        self.recalculate_cost()

    def setup_ui(self):
        layout = QFormLayout(self)

        # Daty rezerwacji
        today = QDate.currentDate()
        self.input_date_from = QDateEdit()
        self.input_date_from.setCalendarPopup(True)
        self.input_date_from.setDate(today.addDays(1))
        self.input_date_from.setMinimumDate(today)

        self.input_date_to = QDateEdit()
        self.input_date_to.setCalendarPopup(True)
        self.input_date_to.setDate(today.addDays(3))
        self.input_date_to.setMinimumDate(today.addDays(1))

        self.input_date_from.dateChanged.connect(self.on_date_changed)
        self.input_date_to.dateChanged.connect(self.on_date_changed)

        layout.addRow("Data przyjazdu (od):", self.input_date_from)
        layout.addRow("Data wyjazdu (do):", self.input_date_to)

        # Wybór pokoju
        self.combo_room = QComboBox()
        self.combo_room.currentIndexChanged.connect(self.recalculate_cost)
        layout.addRow("Wybierz dostępny pokój:", self.combo_room)

        # Podsumowanie liczby dób i kosztu
        self.label_summary = QLabel("Liczba dób: 2 | Łączny koszt pokoju: 0.00 zł")
        self.label_summary.setStyleSheet("font-weight: bold; color: #1e3a8a;")
        layout.addRow("Kalkulacja pobytu:", self.label_summary)

        # Lista gości do zameldowania (relacja N:M przez rezerwacja_gosc)
        layout.addRow(QLabel("Zaznacz gości meldowanych w pokoju (wielokrotny wybór):"))
        self.list_guests = QListWidget()
        self.list_guests.setSelectionMode(QAbstractItemView.MultiSelection)
        self.load_guests_list()
        layout.addRow(self.list_guests)

        # Przyciski
        buttons_layout = QHBoxLayout()
        btn_save = QPushButton("Zatwierdź rezerwację")
        btn_cancel = QPushButton("Anuluj")
        btn_save.clicked.connect(self.save_booking)
        btn_cancel.clicked.connect(self.reject)

        buttons_layout.addWidget(btn_save)
        buttons_layout.addWidget(btn_cancel)
        layout.addRow(buttons_layout)

    def load_guests_list(self):
        """Ładuje gości do listy z możliwością zaznaczenia wielu."""
        self.list_guests.clear()
        guests = fetch_all("SELECT id_goscia, imie, nazwisko, email FROM gosc ORDER BY nazwisko, imie")
        for g in guests:
            display_text = f"{g['nazwisko']} {g['imie']} ({g['email'] or 'brak e-mail'})"
            item = QListWidgetItem(display_text)
            item.setData(Qt.UserRole, g["id_goscia"])
            self.list_guests.addItem(item)
            if self.default_guest_id and g["id_goscia"] == self.default_guest_id:
                item.setSelected(True)

    def on_date_changed(self):
        d_from = self.input_date_from.date()
        d_to = self.input_date_to.date()
        if d_to <= d_from:
            self.input_date_to.setDate(d_from.addDays(1))
        self.update_available_rooms()
        self.recalculate_cost()

    def update_available_rooms(self):
        """Wyszukuje pokoje wolne w zadanym terminie (brak kolizji rezerwacji)."""
        current_room_id = self.combo_room.currentData()
        self.combo_room.clear()

        d_from = self.input_date_from.date().toString("yyyy-MM-dd")
        d_to = self.input_date_to.date().toString("yyyy-MM-dd")

        # Czysty SQL: pokój niewyłączony z użytku (nie w naprawie), który nie ma nakładających się rezerwacji AKTYWNYCH
        query = """
            SELECT p.id_pokoju, p.numer_pokoju, p.cena_za_dobe, tp.nazwa AS typ_nazwa, tp.max_osob
            FROM pokoj p
            JOIN typ_pokoju tp ON p.id_typu = tp.id_typu
            WHERE p.status != 'W_NAPRAWIE'
              AND p.id_pokoju NOT IN (
                  SELECT r.id_pokoju
                  FROM rezerwacja r
                  WHERE r.status = 'AKTYWNA'
                    AND NOT (r.data_do <= %s OR r.data_od >= %s)
              )
            ORDER BY p.numer_pokoju
        """
        free_rooms = fetch_all(query, (d_from, d_to))

        if not free_rooms:
            self.combo_room.addItem("Brak wolnych pokoi w tym terminie!", None)
            return

        for r in free_rooms:
            text = f"Pokój {r['numer_pokoju']} ({r['typ_nazwa']}, maks. {r['max_osob']} os.) - {r['cena_za_dobe']:.2f} zł/doba"
            self.combo_room.addItem(text, r)

        # Przywrócenie zaznaczenia, jeśli nadal wolny
        for i in range(self.combo_room.count()):
            room_obj = self.combo_room.itemData(i)
            if room_obj and current_room_id and room_obj["id_pokoju"] == current_room_id.get("id_pokoju"):
                self.combo_room.setCurrentIndex(i)
                break

    def recalculate_cost(self):
        room_data = self.combo_room.currentData()
        if not room_data:
            self.label_summary.setText("Wybierz dostępny pokój, aby obliczyć koszt.")
            return

        days = self.input_date_from.date().daysTo(self.input_date_to.date())
        if days < 1:
            days = 1
        price_per_night = float(room_data["cena_za_dobe"])
        total_price = days * price_per_night
        self.label_summary.setText(f"Dób: {days} | Cena za dobę: {price_per_night:.2f} zł | Razem za pobyt: {total_price:.2f} zł")

    def save_booking(self):
        room_data = self.combo_room.currentData()
        if not room_data:
            QMessageBox.warning(self, "Błąd", "Wybierz dostępny pokój z listy!")
            return

        selected_items = self.list_guests.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Błąd walidacji", "Musisz przypisać przynajmniej jednego gościa do rezerwacji!")
            return

        selected_guest_ids = [item.data(Qt.UserRole) for item in selected_items]
        max_osob = room_data["max_osob"]

        # Walidacja limitu osób
        if len(selected_guest_ids) > max_osob:
            QMessageBox.warning(
                self, "Przekroczenie pojemności",
                f"Wybrany pokój mieści maksymalnie {max_osob} os., a zaznaczono {len(selected_guest_ids)} os.!"
            )
            return

        d_from = self.input_date_from.date().toString("yyyy-MM-dd")
        d_to = self.input_date_to.date().toString("yyyy-MM-dd")
        days = self.input_date_from.date().daysTo(self.input_date_to.date())
        if days < 1:
            days = 1
        total_price = days * float(room_data["cena_za_dobe"])
        room_id = room_data["id_pokoju"]

        # Zapis transakcyjny 
        conn = get_connection()
        try:
            cur = conn.cursor()

            # 1. Sprawdzenie kolizji wewnątrz transakcji
            check_query = """
                SELECT id_rezerwacji FROM rezerwacja
                WHERE id_pokoju = %s AND status = 'AKTYWNA'
                  AND NOT (data_do <= %s OR data_od >= %s)
            """
            cur.execute(check_query, (room_id, d_from, d_to))
            if cur.fetchone():
                conn.rollback()
                QMessageBox.critical(self, "Kolizja", "Ten pokój został właśnie zarezerwowany w tym terminie!")
                return

            # 2. Wstawienie rezerwacji
            insert_res_query = """
                INSERT INTO rezerwacja (id_pokoju, data_od, data_do, status, wartosc)
                VALUES (%s, %s, %s, 'AKTYWNA', %s)
                RETURNING id_rezerwacji
            """
            cur.execute(insert_res_query, (room_id, d_from, d_to, total_price))
            new_booking_id = cur.fetchone()["id_rezerwacji"]

            # 3. Wstawienie gości do rezerwacja_gosc (relacja N:M)
            for guest_id in selected_guest_ids:
                cur.execute(
                    "INSERT INTO rezerwacja_gosc (id_rezerwacji, id_goscia) VALUES (%s, %s)",
                    (new_booking_id, guest_id)
                )

            # 4. Sprawdzenie, czy rachunek już powstał z triggera; jeśli nie - wstawienie go
            cur.execute("SELECT id_rachunku FROM rachunek WHERE id_rezerwacji = %s", (new_booking_id,))
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO rachunek (id_rezerwacji, kwota_calkowita, status_platnosci) VALUES (%s, %s, 'NIEOPŁACONY')",
                    (new_booking_id, total_price)
                )

            conn.commit()
            QMessageBox.information(
                self, "Sukces",
                f"Pomyślnie utworzono rezerwację #{new_booking_id} na pokój {room_data['numer_pokoju']}!\n"
                f"Wystawiono rachunek na kwotę: {total_price:.2f} zł."
            )
            self.accept()
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Błąd transakcji", f"Błąd podczas tworzenia rezerwacji:\n{e}")
        finally:
            conn.close()


class BookingsView(QWidget):
    """Widok tabelaryczny rezerwacji ze szczegółami gości i operacjami."""
    def __init__(self, readonly_mode=False, guest_id=None):
        super().__init__()
        self.readonly_mode = readonly_mode
        self.guest_id = guest_id
        self.setup_ui()
        self.load_data()

    def set_guest_id(self, guest_id):
        """Aktualizuje ID zalogowanego gościa i odświeża listę rezerwacji."""
        self.guest_id = guest_id
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        toolbar = QHBoxLayout()

        self.combo_filter_status = QComboBox()
        self.combo_filter_status.addItems(["Wszystkie statusy", "AKTYWNA", "ZAKOŃCZONA", "ANULOWANA"])
        self.combo_filter_status.currentIndexChanged.connect(self.load_data)
        toolbar.addWidget(QLabel("Filtruj status:"))
        toolbar.addWidget(self.combo_filter_status)

        self.btn_refresh = QPushButton("Odśwież")
        self.btn_refresh.clicked.connect(self.load_data)
        toolbar.addWidget(self.btn_refresh)

        if not self.readonly_mode:
            self.btn_add = QPushButton("➕ Nowa rezerwacja")
            self.btn_complete = QPushButton("✔ Zakończ / Wymelduj")
            self.btn_cancel = QPushButton("❌ Anuluj rezerwację")

            self.btn_add.clicked.connect(self.add_booking)
            self.btn_complete.clicked.connect(self.complete_booking)
            self.btn_cancel.clicked.connect(self.cancel_booking)

            toolbar.addWidget(self.btn_add)
            toolbar.addWidget(self.btn_complete)
            toolbar.addWidget(self.btn_cancel)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Tabela
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "ID", "Pokój", "Typ pokoju", "Data od", "Data do", "Goście w pokoju", "Wartość pobytu", "Status"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table)

    def load_data(self):
        self.table.setRowCount(0)
        status_filter = self.combo_filter_status.currentText()

        # Zapytanie łączące rezerwacje z pokojami, typem oraz zagregowanymi gośćmi
        base_query = """
            SELECT 
                r.id_rezerwacji,
                r.id_pokoju,
                p.numer_pokoju,
                tp.nazwa AS typ_nazwa,
                r.data_od,
                r.data_do,
                r.wartosc,
                r.status,
                STRING_AGG(g.nazwisko || ' ' || g.imie, ', ') AS lista_gosci
            FROM rezerwacja r
            JOIN pokoj p ON r.id_pokoju = p.id_pokoju
            JOIN typ_pokoju tp ON p.id_typu = tp.id_typu
            LEFT JOIN rezerwacja_gosc rg ON r.id_rezerwacji = rg.id_rezerwacji
            LEFT JOIN gosc g ON rg.id_goscia = g.id_goscia
        """

        conditions = []
        params = []

        if status_filter != "Wszystkie statusy":
            conditions.append("r.status = %s")
            params.append(status_filter)

        # Filtrowanie rezerwacji tylko dla zalogowanego gościa (jeśli podano guest_id)
        if self.guest_id is not None:
            conditions.append("r.id_rezerwacji IN (SELECT id_rezerwacji FROM rezerwacja_gosc WHERE id_goscia = %s)")
            params.append(self.guest_id)

        where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
        query = base_query + where_clause + " GROUP BY r.id_rezerwacji, r.id_pokoju, p.numer_pokoju, tp.nazwa, r.data_od, r.data_do, r.wartosc, r.status ORDER BY r.data_od DESC"
        bookings = fetch_all(query, tuple(params) if params else None)

        self.table.setRowCount(len(bookings))
        for row_idx, b in enumerate(bookings):
            item_id = QTableWidgetItem(str(b["id_rezerwacji"]))
            item_room = QTableWidgetItem(f"Pokój {b['numer_pokoju']}")
            item_type = QTableWidgetItem(b["typ_nazwa"])
            item_from = QTableWidgetItem(str(b["data_od"]))
            item_to = QTableWidgetItem(str(b["data_do"]))
            item_guests = QTableWidgetItem(b["lista_gosci"] or "Brak przypisanych gości")
            item_val = QTableWidgetItem(f"{float(b['wartosc']):.2f} zł")
            item_status = QTableWidgetItem(b["status"])

            item_id.setData(Qt.UserRole, b)

            # Kolorowanie statusów
            if b["status"] == "AKTYWNA":
                item_status.setForeground(Qt.darkGreen)
            elif b["status"] == "ANULOWANA":
                item_status.setForeground(Qt.red)
            else:
                item_status.setForeground(Qt.gray)

            self.table.setItem(row_idx, 0, item_id)
            self.table.setItem(row_idx, 1, item_room)
            self.table.setItem(row_idx, 2, item_type)
            self.table.setItem(row_idx, 3, item_from)
            self.table.setItem(row_idx, 4, item_to)
            self.table.setItem(row_idx, 5, item_guests)
            self.table.setItem(row_idx, 6, item_val)
            self.table.setItem(row_idx, 7, item_status)

    def _get_selected_booking(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Brak zaznaczenia", "Zaznacz rezerwację w tabeli.")
            return None
        return self.table.item(self.table.currentRow(), 0).data(Qt.UserRole)

    def add_booking(self):
        dlg = BookingDialog(self)
        if dlg.exec_():
            self.load_data()

    def complete_booking(self):
        booking = self._get_selected_booking()
        if not booking:
            return
        if booking["status"] != "AKTYWNA":
            QMessageBox.warning(self, "Uwaga", "Można zakończyć jedynie rezerwację o statusie AKTYWNA!")
            return

        # Sprawdzenie statusu płatności powiązanego rachunku
        invoice = fetch_one(
            "SELECT id_rachunku, kwota_calkowita, status_platnosci FROM rachunek WHERE id_rezerwacji = %s",
            (booking["id_rezerwacji"],)
        )

        warning_text = ""
        is_unpaid = invoice and invoice.get("status_platnosci") != "OPŁACONY"
        if is_unpaid:
            warning_text = (
                f"\n\nOSTRZEŻENIE: Rachunek #{invoice['id_rachunku']} na kwotę "
                f"{invoice['kwota_calkowita']:.2f} zł ma status: {invoice['status_platnosci']}!\n"
                f"Czy na pewno chcesz wymeldować gościa pomimo braku odnotowanej opłaty?"
            )

        reply = QMessageBox.question(
            self, "Potwierdzenie wymeldowania",
            f"Czy chcesz zakończyć (wymeldować) rezerwację #{booking['id_rezerwacji']} dla pokoju {booking['numer_pokoju']}?{warning_text}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No if is_unpaid else QMessageBox.Yes
        )
        if reply == QMessageBox.Yes:
            execute_query(
                "UPDATE rezerwacja SET status = 'ZAKOŃCZONA' WHERE id_rezerwacji = %s",
                (booking["id_rezerwacji"],)
            )
            self.load_data()

    def cancel_booking(self):
        booking = self._get_selected_booking()
        if not booking:
            return
        if booking["status"] != "AKTYWNA":
            QMessageBox.warning(self, "Uwaga", "Można anulować jedynie rezerwację o statusie AKTYWNA!")
            return

        reply = QMessageBox.question(
            self, "Potwierdzenie anulowania",
            f"Czy na pewno anulować rezerwację #{booking['id_rezerwacji']}?\nStatus rachunku zostanie automatycznie zmieniony na ANULOWANY przez wyzwalacz bazy danych.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            # Trigger trg_anuluj_rachunek_update automatycznie ustawi status_platnosci = 'ANULOWANY' w tabeli rachunek
            execute_query(
                "UPDATE rezerwacja SET status = 'ANULOWANA' WHERE id_rezerwacji = %s",
                (booking["id_rezerwacji"],)
            )
            self.load_data()
