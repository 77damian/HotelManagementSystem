from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel, QComboBox, QFrame
)
from PyQt5.QtGui import QFont
from src.db import fetch_all


class ReportsView(QWidget):
    """Panel raportów analitycznych opartych bezpośrednio na widokach SQL (CREATE VIEW)."""
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.load_selected_report()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Nagłówek panelu
        header_frame = QFrame()
        header_frame.setStyleSheet("background-color: #ffffff; border-radius: 8px; padding: 10px;")
        header_layout = QHBoxLayout(header_frame)

        label_title = QLabel("📊 Wybierz raport:")
        label_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        header_layout.addWidget(label_title)

        self.combo_report = QComboBox()
        self.combo_report.addItems([
            "1. Podsumowanie obłożenia pokoi (widok: widok_oblozenie_pokoi)",
            "2. Raport finansowy: Przychody wg typu pokoju (widok: widok_przychody_wg_typu_pokoju)",
            "3. Zestawienie nieopłaconych rachunków (widok: widok_nieoplacone_rachunki)",
            "4. Popularność usług dodatkowych (widok: widok_popularnosc_uslug)"
        ])
        self.combo_report.currentIndexChanged.connect(self.load_selected_report)
        header_layout.addWidget(self.combo_report, stretch=1)

        self.btn_refresh = QPushButton("Odśwież raport")
        self.btn_refresh.clicked.connect(self.load_selected_report)
        header_layout.addWidget(self.btn_refresh)

        layout.addWidget(header_frame)

        # Opis bieżącego raportu
        self.label_desc = QLabel()
        self.label_desc.setFont(QFont("Segoe UI", 10))
        self.label_desc.setStyleSheet("color: #475569; margin: 8px 4px;")
        layout.addWidget(self.label_desc)

        # Tabela wynikowa raportu
        self.table = QTableWidget()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.table)

    def load_selected_report(self):
        idx = self.combo_report.currentIndex()
        if idx == 0:
            self.report_occupancy()
        elif idx == 1:
            self.report_revenue_by_room_type()
        elif idx == 2:
            self.report_unpaid_invoices()
        elif idx == 3:
            self.report_services_popularity()

    def report_occupancy(self):
        """Raport 1: Obłożenie pokoi pobierane z widoku widok_oblozenie_pokoi."""
        self.label_desc.setText("Źródło danych: widok_oblozenie_pokoi (agregacja COUNT, SUM, CASE, GROUP BY).")
        rows = fetch_all("SELECT * FROM widok_oblozenie_pokoi ORDER BY max_osob")
        headers = ["Typ pokoju", "Maks. osób", "Wszystkich pokoi", "Dostępne", "Zajęte", "W naprawie"]
        self.fill_table(headers, rows, [
            lambda r: str(r["typ_pokoju"]),
            lambda r: str(r["max_osob"]),
            lambda r: str(r["lacznie_pokoi"]),
            lambda r: str(r["dostepne"]),
            lambda r: str(r["zajete"]),
            lambda r: str(r["w_naprawie"])
        ])

    def report_revenue_by_room_type(self):
        """Raport 2: Przychody wg typu pokoju pobierane z widoku widok_przychody_wg_typu_pokoju."""
        self.label_desc.setText("Źródło danych: widok_przychody_wg_typu_pokoju (agregacja SUM, AVG, GROUP BY, HAVING).")
        rows = fetch_all("SELECT * FROM widok_przychody_wg_typu_pokoju ORDER BY suma_wartosci_pobytow DESC")
        headers = ["Typ pokoju", "Liczba zrealizowanych rezerwacji", "Łączny przychód (zł)", "Średnia wartość rezerwacji (zł)"]
        self.fill_table(headers, rows, [
            lambda r: str(r["typ_pokoju"]),
            lambda r: str(r["liczba_rezerwacji"]),
            lambda r: f"{float(r['suma_wartosci_pobytow']):.2f} zł",
            lambda r: f"{float(r['srednia_wartosc_rezerwacji']):.2f} zł"
        ])

    def report_unpaid_invoices(self):
        """Raport 3: Lista nieopłaconych rachunków pobierana z widoku widok_nieoplacone_rachunki."""
        self.label_desc.setText("Źródło danych: widok_nieoplacone_rachunki (filtrowanie po statusie 'NIEOPŁACONY').")
        rows = fetch_all("SELECT * FROM widok_nieoplacone_rachunki ORDER BY kwota_calkowita DESC")
        headers = ["ID Rachunku", "Nr Rezerwacji", "Pokój", "Pobyt od", "Pobyt do", "Zaległa kwota"]
        self.fill_table(headers, rows, [
            lambda r: str(r["id_rachunku"]),
            lambda r: f"#{r['id_rezerwacji']}",
            lambda r: str(r["numer_pokoju"]),
            lambda r: str(r["data_od"]),
            lambda r: str(r["data_do"]),
            lambda r: f"{float(r['kwota_calkowita']):.2f} zł"
        ])

    def report_services_popularity(self):
        """Raport 4: Popularność usług dodatkowych pobierana z widoku widok_popularnosc_uslug."""
        self.label_desc.setText("Źródło danych: widok_popularnosc_uslug (agregacja COUNT, SUM, GROUP BY, HAVING).")
        rows = fetch_all("SELECT * FROM widok_popularnosc_uslug ORDER BY liczba_zamowien DESC, laczny_obrot DESC")
        headers = ["Nazwa usługi", "Cena jednostkowa", "Liczba zamówień", "Łączny obrót z usługi"]
        self.fill_table(headers, rows, [
            lambda r: str(r["nazwa_uslugi"]),
            lambda r: f"{float(r['cena']):.2f} zł",
            lambda r: str(r["liczba_zamowien"]),
            lambda r: f"{float(r['laczny_obrot']):.2f} zł"
        ])

    def fill_table(self, headers, rows, extractors):
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(rows))

        for row_idx, row in enumerate(rows):
            for col_idx, extractor in enumerate(extractors):
                item = QTableWidgetItem(extractor(row))
                self.table.setItem(row_idx, col_idx, item)
