from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QDialog, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QFormLayout
)
from PyQt5.QtCore import Qt
from src.db import fetch_all, execute_query


class RoomTypeDialog(QDialog):
    """Formularz dodawania / edycji typu pokoju (tabela typ_pokoju)."""
    def __init__(self, parent=None, type_data=None):
        super().__init__(parent)
        self.type_data = type_data
        self.setWindowTitle("Dodaj typ pokoju" if not type_data else "Edycja typu pokoju")
        self.resize(320, 150)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.input_name = QLineEdit()
        self.input_max_persons = QSpinBox()
        self.input_max_persons.setRange(1, 20)
        self.input_max_persons.setValue(2)

        if self.type_data:
            self.input_name.setText(str(self.type_data["nazwa"]))
            self.input_max_persons.setValue(int(self.type_data["max_osob"]))

        layout.addRow("Nazwa typu pokoju:", self.input_name)
        layout.addRow("Maks. liczba osób:", self.input_max_persons)

        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Zapisz")
        btn_cancel = QPushButton("Anuluj")
        btn_save.clicked.connect(self.save)
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addRow(btn_layout)

    def save(self):
        name = self.input_name.text().strip()
        max_persons = self.input_max_persons.value()

        if not name:
            QMessageBox.warning(self, "Błąd walidacji", "Nazwa typu pokoju nie może być pusta!")
            return

        try:
            if not self.type_data:
                execute_query(
                    "INSERT INTO typ_pokoju (nazwa, max_osob) VALUES (%s, %s)",
                    (name, max_persons)
                )
            else:
                execute_query(
                    "UPDATE typ_pokoju SET nazwa = %s, max_osob = %s WHERE id_typu = %s",
                    (name, max_persons, self.type_data["id_typu"])
                )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Błąd bazy danych", f"Nie udało się zapisać typu pokoju:\n{e}")


class RoomTypesManagerDialog(QDialog):
    """Okno przeglądania i zarządzania typami pokoi (tabela typ_pokoju)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Zarządzanie kategoriami pokoi (tabela: typ_pokoju)")
        self.resize(550, 350)
        self.setup_ui()
        self.load_types()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Toolbar
        toolbar = QHBoxLayout()
        btn_add = QPushButton("➕ Dodaj nowy typ")
        btn_edit = QPushButton("✏️ Edytuj")
        btn_delete = QPushButton("🗑️ Usuń")
        btn_refresh = QPushButton("🔄 Odśwież")

        btn_add.clicked.connect(self.add_type)
        btn_edit.clicked.connect(self.edit_type)
        btn_delete.clicked.connect(self.delete_type)
        btn_refresh.clicked.connect(self.load_types)

        toolbar.addWidget(btn_add)
        toolbar.addWidget(btn_edit)
        toolbar.addWidget(btn_delete)
        toolbar.addStretch()
        toolbar.addWidget(btn_refresh)
        layout.addLayout(toolbar)

        # Tabela
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "Nazwa kategorii", "Maks. osób", "Liczba pokoi"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

        btn_close = QPushButton("Zamknij")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignRight)

    def load_types(self):
        self.table.setRowCount(0)
        query = """
            SELECT tp.id_typu, tp.nazwa, tp.max_osob, COUNT(p.id_pokoju) AS liczba_pokoi
            FROM typ_pokoju tp
            LEFT JOIN pokoj p ON tp.id_typu = p.id_typu
            GROUP BY tp.id_typu, tp.nazwa, tp.max_osob
            ORDER BY tp.id_typu
        """
        rows = fetch_all(query)
        self.table.setRowCount(len(rows))
        for row_idx, r in enumerate(rows):
            item_id = QTableWidgetItem(str(r["id_typu"]))
            item_name = QTableWidgetItem(str(r["nazwa"]))
            item_max = QTableWidgetItem(f"{r['max_osob']} os.")
            item_count = QTableWidgetItem(str(r["liczba_pokoi"]))

            item_id.setData(Qt.UserRole, r)

            self.table.setItem(row_idx, 0, item_id)
            self.table.setItem(row_idx, 1, item_name)
            self.table.setItem(row_idx, 2, item_max)
            self.table.setItem(row_idx, 3, item_count)

    def _get_selected(self):
        if not self.table.selectedItems():
            QMessageBox.information(self, "Brak zaznaczenia", "Zaznacz typ pokoju w tabeli.")
            return None
        return self.table.item(self.table.currentRow(), 0).data(Qt.UserRole)

    def add_type(self):
        dlg = RoomTypeDialog(self)
        if dlg.exec_():
            self.load_types()

    def edit_type(self):
        item = self._get_selected()
        if not item:
            return
        dlg = RoomTypeDialog(self, type_data=item)
        if dlg.exec_():
            self.load_types()

    def delete_type(self):
        item = self._get_selected()
        if not item:
            return

        if int(item["liczba_pokoi"]) > 0:
            QMessageBox.warning(
                self, "Nie można usunąć",
                f"Nie można usunąć kategorii '{item['nazwa']}', ponieważ są do niej przypisane pokoje ({item['liczba_pokoi']} szt.)!\n"
                "Najpierw zmień typ powiązanych pokoi lub je usuń."
            )
            return

        reply = QMessageBox.question(
            self, "Potwierdzenie usunięcia",
            f"Czy na pewno chcesz usunąć typ pokoju '{item['nazwa']}'?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                execute_query("DELETE FROM typ_pokoju WHERE id_typu = %s", (item["id_typu"],))
                self.load_types()
            except Exception as e:
                QMessageBox.critical(self, "Błąd", f"Nie udało się usunąć typu pokoju:\n{e}")


class RoomDialog(QDialog):
    """Formularz dodawania / edycji pokoju."""
    def __init__(self, parent=None, room_data=None):
        super().__init__(parent)
        self.room_data = room_data
        self.setWindowTitle("Dodaj nowy pokój" if not room_data else "Edycja pokoju")
        self.resize(400, 260)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.input_number = QLineEdit()

        # Wybór typu pokoju + szybki przycisk dodawania nowego typu
        type_layout = QHBoxLayout()
        self.combo_type = QComboBox()
        self.btn_quick_add_type = QPushButton("➕ Nowy typ")
        self.btn_quick_add_type.setToolTip("Dodaj nowy rodzaj pokoju do bazy danych")
        self.btn_quick_add_type.clicked.connect(self.quick_add_type)
        type_layout.addWidget(self.combo_type, stretch=1)
        type_layout.addWidget(self.btn_quick_add_type)

        self.input_price = QDoubleSpinBox()
        self.input_price.setRange(1.0, 99999.0)
        self.input_price.setDecimals(2)
        self.input_price.setValue(200.0)

        self.combo_status = QComboBox()
        self.combo_status.addItems(["DOSTĘPNY", "ZAJĘTY", "W_NAPRAWIE"])

        self.reload_room_types()

        layout.addRow("Numer pokoju:", self.input_number)
        layout.addRow("Typ pokoju:", type_layout)
        layout.addRow("Cena za dobę (zł):", self.input_price)
        layout.addRow("Status pokoju:", self.combo_status)

        # Wypełnij jeśli to edycja
        if self.room_data:
            self.input_number.setText(str(self.room_data['numer_pokoju']))
            self.input_price.setValue(float(self.room_data['cena_za_dobe']))
            idx_status = self.combo_status.findText(self.room_data['status'])
            if idx_status >= 0:
                self.combo_status.setCurrentIndex(idx_status)

            for i in range(self.combo_type.count()):
                if self.combo_type.itemData(i) == self.room_data['id_typu']:
                    self.combo_type.setCurrentIndex(i)
                    break

        buttons_layout = QHBoxLayout()
        btn_save = QPushButton("Zapisz")
        btn_cancel = QPushButton("Anuluj")
        btn_save.clicked.connect(self.save)
        btn_cancel.clicked.connect(self.reject)

        buttons_layout.addWidget(btn_save)
        buttons_layout.addWidget(btn_cancel)
        layout.addRow(buttons_layout)

    def reload_room_types(self):
        self.combo_type.clear()
        types = fetch_all("SELECT id_typu, nazwa, max_osob FROM typ_pokoju ORDER BY id_typu")
        for t in types:
            self.combo_type.addItem(f"{t['nazwa']} (maks. {t['max_osob']} os.)", t['id_typu'])

    def quick_add_type(self):
        dlg = RoomTypeDialog(self)
        if dlg.exec_():
            self.reload_room_types()
            self.combo_type.setCurrentIndex(self.combo_type.count() - 1)

    def save(self):
        number = self.input_number.text().strip()
        type_id = self.combo_type.currentData()
        price = self.input_price.value()
        status = self.combo_status.currentText()

        if not number:
            QMessageBox.warning(self, "Błąd walidacji", "Numer pokoju nie może być pusty!")
            return

        if not type_id:
            QMessageBox.warning(self, "Błąd walidacji", "Musisz wybrać typ pokoju!")
            return

        try:
            if not self.room_data:
                # Czysty INSERT
                execute_query("""
                    INSERT INTO pokoj (numer_pokoju, id_typu, cena_za_dobe, status)
                    VALUES (%s, %s, %s, %s)
                """, (number, type_id, price, status))
            else:
                # Czysty UPDATE
                execute_query("""
                    UPDATE pokoj
                    SET numer_pokoju = %s, id_typu = %s, cena_za_dobe = %s, status = %s
                    WHERE id_pokoju = %s
                """, (number, type_id, price, status, self.room_data['id_pokoju']))

            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Błąd bazy danych", f"Nie udało się zapisać danych:\n{e}")


class RoomsView(QWidget):
    """Główny widok listy pokoi i zarządzania nimi."""
    def __init__(self, guest_mode=False):
        super().__init__()
        self.guest_mode = guest_mode
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Pasek narzędziowy
        toolbar = QHBoxLayout()
        self.btn_refresh = QPushButton("Odśwież")
        self.btn_refresh.clicked.connect(self.load_data)
        toolbar.addWidget(self.btn_refresh)

        if not self.guest_mode:
            self.btn_add = QPushButton("Dodaj pokój")
            self.btn_edit = QPushButton("Edytuj zaznaczony")
            self.btn_delete = QPushButton("Usuń zaznaczony")
            self.btn_manage_types = QPushButton("🏷️ Zarządzaj typami pokoi")

            self.btn_add.clicked.connect(self.add_room)
            self.btn_edit.clicked.connect(self.edit_room)
            self.btn_delete.clicked.connect(self.delete_room)
            self.btn_manage_types.clicked.connect(self.manage_room_types)

            toolbar.addWidget(self.btn_add)
            toolbar.addWidget(self.btn_edit)
            toolbar.addWidget(self.btn_delete)
            toolbar.addWidget(self.btn_manage_types)

        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Tabela pokoi (dla gościa ukrywamy kolumnę Status)
        self.table = QTableWidget()
        if self.guest_mode:
            self.table.setColumnCount(4)
            self.table.setHorizontalHeaderLabels([
                "ID", "Numer pokoju", "Standard pokoju", "Cena za dobę"
            ])
        else:
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels([
                "ID", "Numer pokoju", "Typ pokoju", "Cena za dobę", "Status"
            ])

        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)

        layout.addWidget(self.table)

    def load_data(self):
        """Pobiera dane pokoi z bazy czystym SQL i wypełnia tabelę, dynamicznie wyliczając bieżący status pokoju."""
        self.table.setRowCount(0)
        query = """
            SELECT p.id_pokoju, p.numer_pokoju, p.id_typu, tp.nazwa AS typ_nazwa, 
                   tp.max_osob, p.cena_za_dobe,
                   CASE 
                       WHEN p.status = 'W_NAPRAWIE' THEN 'W_NAPRAWIE'
                       WHEN EXISTS (
                           SELECT 1 FROM rezerwacja r 
                           WHERE r.id_pokoju = p.id_pokoju 
                             AND r.status = 'AKTYWNA' 
                             AND CURRENT_DATE >= r.data_od 
                             AND CURRENT_DATE < r.data_do
                       ) THEN 'ZAJĘTY'
                       ELSE 'DOSTĘPNY'
                   END AS status
            FROM pokoj p
            JOIN typ_pokoju tp ON p.id_typu = tp.id_typu
            ORDER BY p.numer_pokoju
        """
        rooms = fetch_all(query)

        self.table.setRowCount(len(rooms))
        for row_idx, room in enumerate(rooms):
            item_id = QTableWidgetItem(str(room['id_pokoju']))
            item_num = QTableWidgetItem(str(room['numer_pokoju']))
            item_typ = QTableWidgetItem(f"{room['typ_nazwa']} ({room['max_osob']} os.)")
            item_cena = QTableWidgetItem(f"{room['cena_za_dobe']:.2f} zł")

            item_id.setData(Qt.UserRole, room)

            self.table.setItem(row_idx, 0, item_id)
            self.table.setItem(row_idx, 1, item_num)
            self.table.setItem(row_idx, 2, item_typ)
            self.table.setItem(row_idx, 3, item_cena)

            if not self.guest_mode:
                item_status = QTableWidgetItem(room['status'])
                if room['status'] == 'DOSTĘPNY':
                    item_status.setForeground(Qt.darkGreen)
                elif room['status'] == 'ZAJĘTY':
                    item_status.setForeground(Qt.red)
                elif room['status'] == 'W_NAPRAWIE':
                    item_status.setForeground(Qt.darkYellow)
                self.table.setItem(row_idx, 4, item_status)

    def _get_selected_room(self):
        selected_rows = self.table.selectedItems()
        if not selected_rows:
            QMessageBox.information(self, "Brak zaznaczenia", "Proszę wybrać wiersz z tabeli.")
            return None
        return self.table.item(self.table.currentRow(), 0).data(Qt.UserRole)

    def add_room(self):
        dlg = RoomDialog(self)
        if dlg.exec_():
            self.load_data()

    def edit_room(self):
        room = self._get_selected_room()
        if not room:
            return
        dlg = RoomDialog(self, room_data=room)
        if dlg.exec_():
            self.load_data()

    def delete_room(self):
        room = self._get_selected_room()
        if not room:
            return

        reply = QMessageBox.question(
            self, "Potwierdzenie usunięcia",
            f"Czy na pewno chcesz usunąć pokój numer {room['numer_pokoju']}?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                execute_query("DELETE FROM pokoj WHERE id_pokoju = %s", (room['id_pokoju'],))
                self.load_data()
            except Exception as e:
                QMessageBox.critical(
                    self, "Błąd",
                    f"Nie można usunąć pokoju (prawdopodobnie posiada rezerwacje):\n{e}"
                )

    def manage_room_types(self):
        """Otwiera formularz/zarządzanie tabelą typ_pokoju."""
        dlg = RoomTypesManagerDialog(self)
        dlg.exec_()
        self.load_data()
