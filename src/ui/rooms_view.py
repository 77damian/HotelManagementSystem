from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QMessageBox, QDialog, QLabel,
    QLineEdit, QComboBox, QDoubleSpinBox, QFormLayout
)
from PyQt5.QtCore import Qt
from src.db import fetch_all, execute_query


class RoomDialog(QDialog):
    """Formularz dodawania / edycji pokoju."""
    def __init__(self, parent=None, room_data=None):
        super().__init__(parent)
        self.room_data = room_data
        self.setWindowTitle("Dodaj nowy pokój" if not room_data else "Edycja pokoju")
        self.resize(350, 250)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout(self)

        self.input_number = QLineEdit()
        self.combo_type = QComboBox()
        self.input_price = QDoubleSpinBox()
        self.input_price.setRange(1.0, 99999.0)
        self.input_price.setDecimals(2)
        self.input_price.setValue(200.0)

        self.combo_status = QComboBox()
        self.combo_status.addItems(["DOSTĘPNY", "ZAJĘTY", "W_NAPRAWIE"])

        # Pobranie typów pokoi z bazy czystym zapytaniem SQL
        types = fetch_all("SELECT id_typu, nazwa, max_osob FROM typ_pokoju ORDER BY id_typu")
        for t in types:
            self.combo_type.addItem(f"{t['nazwa']} (maks. {t['max_osob']} os.)", t['id_typu'])

        layout.addRow("Numer pokoju:", self.input_number)
        layout.addRow("Typ pokoju:", self.combo_type)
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

    def save(self):
        number = self.input_number.text().strip()
        type_id = self.combo_type.currentData()
        price = self.input_price.value()
        status = self.combo_status.currentText()

        if not number:
            QMessageBox.warning(self, "Błąd walidacji", "Numer pokoju nie może być pusty!")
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
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Pasek narzędziowy
        toolbar = QHBoxLayout()
        self.btn_refresh = QPushButton("Odśwież")
        self.btn_add = QPushButton("Dodaj pokój")
        self.btn_edit = QPushButton("Edytuj zaznaczony")
        self.btn_delete = QPushButton("Usuń zaznaczony")

        self.btn_refresh.clicked.connect(self.load_data)
        self.btn_add.clicked.connect(self.add_room)
        self.btn_edit.clicked.connect(self.edit_room)
        self.btn_delete.clicked.connect(self.delete_room)

        toolbar.addWidget(self.btn_refresh)
        toolbar.addWidget(self.btn_add)
        toolbar.addWidget(self.btn_edit)
        toolbar.addWidget(self.btn_delete)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Tabela pokoi
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "ID", "Numer pokoju", "Typ pokoju", "Cena za dobę", "Status"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        layout.addWidget(self.table)

    def load_data(self):
        """Pobiera dane pokoi z bazy czystym SQL i wypełnia tabelę."""
        self.table.setRowCount(0)
        query = """
            SELECT p.id_pokoju, p.numer_pokoju, p.id_typu, tp.nazwa AS typ_nazwa, 
                   tp.max_osob, p.cena_za_dobe, p.status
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
            item_status = QTableWidgetItem(room['status'])

            # Ukryte przechowywanie surowych danych w wierszu dla edycji
            item_id.setData(Qt.UserRole, room)

            self.table.setItem(row_idx, 0, item_id)
            self.table.setItem(row_idx, 1, item_num)
            self.table.setItem(row_idx, 2, item_typ)
            self.table.setItem(row_idx, 3, item_cena)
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
