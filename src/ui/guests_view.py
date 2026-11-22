import re
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QDialog, QLabel,
    QLineEdit, QFormLayout
)
from PyQt5.QtCore import Qt
from src.db import fetch_all, execute_query


class GuestDialog(QDialog):
    """Formularz dodawania i edycji gościa z walidacją danych."""
    def __init__(self, parent=None, guest_data=None):
        super().__init__(parent)
        self.guest_data = guest_data
        self.setWindowTitle("Dodaj nowego gościa" if not guest_data else "Edycja danych gościa")
        self.resize(380, 220)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.input_first_name = QLineEdit()
        self.input_first_name.setPlaceholderText("np. Jan")

        self.input_last_name = QLineEdit()
        self.input_last_name.setPlaceholderText("np. Kowalski")

        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText("np. jan.kowalski@example.com")

        self.input_phone = QLineEdit()
        self.input_phone.setPlaceholderText("np. 123456789 lub +48123456789")

        layout.addRow("Imię *:", self.input_first_name)
        layout.addRow("Nazwisko *:", self.input_last_name)
        layout.addRow("Adres e-mail:", self.input_email)
        layout.addRow("Numer telefonu:", self.input_phone)

        # Wypełnienie jeśli edycja
        if self.guest_data:
            self.input_first_name.setText(self.guest_data.get("imie") or "")
            self.input_last_name.setText(self.guest_data.get("nazwisko") or "")
            self.input_email.setText(self.guest_data.get("email") or "")
            self.input_phone.setText(self.guest_data.get("telefon") or "")

        buttons_layout = QHBoxLayout()
        btn_save = QPushButton("Zapisz")
        btn_cancel = QPushButton("Anuluj")
        btn_save.clicked.connect(self.save)
        btn_cancel.clicked.connect(self.reject)

        buttons_layout.addWidget(btn_save)
        buttons_layout.addWidget(btn_cancel)
        layout.addRow(buttons_layout)

    def validate_inputs(self, first_name, last_name, email, phone):
        if not first_name or not last_name:
            QMessageBox.warning(self, "Błąd walidacji", "Imię i nazwisko są polami wymaganymi!")
            return False

        if email:
            email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
            if not re.match(email_pattern, email):
                QMessageBox.warning(self, "Błąd walidacji", "Podano niepoprawny format adresu e-mail!")
                return False

        if phone:
            phone_pattern = r"^\+?[0-9\s-]{7,15}$"
            if not re.match(phone_pattern, phone):
                QMessageBox.warning(self, "Błąd walidacji", "Numer telefonu powinien zawierać od 7 do 15 cyfr!")
                return False

        return True

    def save(self):
        first_name = self.input_first_name.text().strip()
        last_name = self.input_last_name.text().strip()
        email = self.input_email.text().strip() or None
        phone = self.input_phone.text().strip() or None

        if not self.validate_inputs(first_name, last_name, email, phone):
            return

        try:
            if not self.guest_data:
                execute_query("""
                    INSERT INTO gosc (imie, nazwisko, email, telefon)
                    VALUES (%s, %s, %s, %s)
                """, (first_name, last_name, email, phone))
            else:
                execute_query("""
                    UPDATE gosc
                    SET imie = %s, nazwisko = %s, email = %s, telefon = %s
                    WHERE id_goscia = %s
                """, (first_name, last_name, email, phone, self.guest_data["id_goscia"]))

            self.accept()
        except Exception as e:
            error_msg = str(e)
            if "UNIQUE constraint failed: gosc.email" in error_msg or "gosc_email_key" in error_msg:
                QMessageBox.critical(self, "Błąd", "Podany adres e-mail jest już przypisany do innego gościa!")
            else:
                QMessageBox.critical(self, "Błąd bazy danych", f"Nie udało się zapisać gościa:\n{error_msg}")


class GuestsView(QWidget):
    """Widok listy gości z możliwością wyszukiwania i operacji CRUD."""
    def __init__(self, readonly_mode=False):
        super().__init__()
        self.readonly_mode = readonly_mode
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Pasek narzędziowy
        toolbar = QHBoxLayout()

        self.input_search = QLineEdit()
        self.input_search.setPlaceholderText("🔍 Szukaj po nazwisku, imieniu, e-mailu...")
        self.input_search.textChanged.connect(self.load_data)
        toolbar.addWidget(self.input_search)

        self.btn_refresh = QPushButton("Odśwież")
        self.btn_refresh.clicked.connect(self.load_data)
        toolbar.addWidget(self.btn_refresh)

        if not self.readonly_mode:
            self.btn_add = QPushButton("Dodaj gościa")
            self.btn_edit = QPushButton("Edytuj zaznaczonego")
            self.btn_delete = QPushButton("Usuń zaznaczonego")

            self.btn_add.clicked.connect(self.add_guest)
            self.btn_edit.clicked.connect(self.edit_guest)
            self.btn_delete.clicked.connect(self.delete_guest)

            toolbar.addWidget(self.btn_add)
            toolbar.addWidget(self.btn_edit)
            toolbar.addWidget(self.btn_delete)

        layout.addLayout(toolbar)

        # Tabela gości
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "ID", "Imię", "Nazwisko", "Adres e-mail", "Numer telefonu"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table)

    def load_data(self):
        """Pobiera dane gości z opcjonalnym filtrem wyszukiwania."""
        self.table.setRowCount(0)
        search_text = self.input_search.text().strip()

        if search_text:
            query = """
                SELECT id_goscia, imie, nazwisko, email, telefon
                FROM gosc
                WHERE imie LIKE %s OR nazwisko LIKE %s OR email LIKE %s OR telefon LIKE %s
                ORDER BY nazwisko, imie
            """
            pattern = f"%{search_text}%"
            guests = fetch_all(query, (pattern, pattern, pattern, pattern))
        else:
            query = """
                SELECT id_goscia, imie, nazwisko, email, telefon
                FROM gosc
                ORDER BY nazwisko, imie
            """
            guests = fetch_all(query)

        self.table.setRowCount(len(guests))
        for row_idx, guest in enumerate(guests):
            item_id = QTableWidgetItem(str(guest["id_goscia"]))
            item_first = QTableWidgetItem(guest["imie"])
            item_last = QTableWidgetItem(guest["nazwisko"])
            item_email = QTableWidgetItem(guest["email"] or "-")
            item_phone = QTableWidgetItem(guest["telefon"] or "-")

            item_id.setData(Qt.UserRole, guest)

            self.table.setItem(row_idx, 0, item_id)
            self.table.setItem(row_idx, 1, item_first)
            self.table.setItem(row_idx, 2, item_last)
            self.table.setItem(row_idx, 3, item_email)
            self.table.setItem(row_idx, 4, item_phone)

    def _get_selected_guest(self):
        selected = self.table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Brak zaznaczenia", "Wybierz gościa z tabeli.")
            return None
        return self.table.item(self.table.currentRow(), 0).data(Qt.UserRole)

    def add_guest(self):
        dlg = GuestDialog(self)
        if dlg.exec_():
            self.load_data()

    def edit_guest(self):
        guest = self._get_selected_guest()
        if not guest:
            return
        dlg = GuestDialog(self, guest_data=guest)
        if dlg.exec_():
            self.load_data()

    def delete_guest(self):
        guest = self._get_selected_guest()
        if not guest:
            return

        reply = QMessageBox.question(
            self, "Potwierdzenie usunięcia",
            f"Czy na pewno chcesz usunąć gościa: {guest['imie']} {guest['nazwisko']}?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                execute_query("DELETE FROM gosc WHERE id_goscia = %s", (guest["id_goscia"],))
                self.load_data()
            except Exception as e:
                QMessageBox.critical(
                    self, "Błąd",
                    f"Nie można usunąć gościa, ponieważ jest powiązany z historią rezerwacji (ON DELETE RESTRICT).\nSzczegóły: {e}"
                )
