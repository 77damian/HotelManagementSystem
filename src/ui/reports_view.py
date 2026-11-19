from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel, QComboBox, QFrame
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from src.db import fetch_all


class ReportsView(QWidget):
    """Panel raportów analitycznych opartych o funkcje agregujące SQL."""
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
            "1. Podsumowanie obłożenia pokoi (wg typu i statusu)",
            "2. Raport finansowy: Przychody wg typu pokoju (GROUP BY, SUM, AVG)",
            "3. Zestawienie nieopłaconych rachunków z danymi gości",
            "4. Popularność usług dodatkowych (liczba zamówień i obrót)"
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
        """Raport 1: Obłożenie pokoi wg typu i statusu."""
        self.label_desc.setText("Raport agreguje liczbę pokoi w poszczególnych statusach z podziałem na kategorie.")
        query = """
            SELECT 
                tp.nazwa AS typ_pokoju,
                tp.max_osob,
                COUNT(p.id_pokoju) AS lacznie_pokoi,
                SUM(CASE WHEN p.status = 'DOSTĘPNY' THEN 1 ELSE 0 END) AS dostepne,
                SUM(CASE WHEN p.status = 'ZAJĘTY' THEN 1 ELSE 0 END) AS zajete,
                SUM(CASE WHEN p.status = 'W_NAPRAWIE' THEN 1 ELSE 0 END) AS w_naprawie
            FROM typ_pokoju tp
            LEFT JOIN pokoj p ON tp.id_typu = p.id_typu
            GROUP BY tp.id_typu, tp.nazwa, tp.max_osob
            ORDER BY tp.max_osob
        """
        rows = fetch_all(query)
        headers = ["Typ pokoju", "Maks. osób", "Wszystkich pokoi", "Dostępne", "Zajęte", "W naprawie"]
        self.fill_table(headers, rows, [
            lambda r: r["typ_pokoju"],
            lambda r: str(r["max_osob"]),
            lambda r: str(r["lacznie_pokoi"]),
            lambda r: str(r["dostepne"]),
            lambda r: str(r["zajete"]),
            lambda r: str(r["w_naprawie"])
        ])

    def report_revenue_by_room_type(self):
        """Raport 2: Przychody wg typu pokoju z GROUP BY, HAVING i SUM."""
        self.label_desc.setText("Raport finansowy przedstawiający łączny i średni przychód z rezerwacji dla poszczególnych typów pokoi.")
        query = """
            SELECT 
                tp.nazwa AS typ_pokoju,
                COUNT(r.id_rezerwacji) AS liczba_rezerwacji,
                COALESCE(SUM(r.wartosc), 0.0) AS suma_wartosci_pobytow,
                COALESCE(AVG(r.wartosc), 0.0) AS srednia_wartosc_rezerwacji
            FROM typ_pokoju tp
            JOIN pokoj p ON tp.id_typu = p.id_typu
            LEFT JOIN rezerwacja r ON p.id_pokoju = r.id_pokoju AND r.status != 'ANULOWANA'
            GROUP BY tp.id_typu, tp.nazwa
            HAVING COUNT(p.id_pokoju) > 0
            ORDER BY suma_wartosci_pobytow DESC
        """
        rows = fetch_all(query)
        headers = ["Typ pokoju", "Liczba zrealizowanych rezerwacji", "Łączny przychód (zł)", "Średnia wartość rezerwacji (zł)"]
        self.fill_table(headers, rows, [
            lambda r: r["typ_pokoju"],
            lambda r: str(r["liczba_rezerwacji"]),
            lambda r: f"{float(r['suma_wartosci_pobytow']):.2f} zł",
            lambda r: f"{float(r['srednia_wartosc_rezerwacji']):.2f} zł"
        ])

    def report_unpaid_invoices(self):
        """Raport 3: Lista nieopłaconych rachunków wraz z danymi kontaktowymi gości."""
        self.label_desc.setText("Zestawienie zaległych płatności – dane gości, numer pokoju i kwota do windykacji.")
        query = """
            SELECT 
                rach.id_rachunku,
                rach.id_rezerwacji,
                p.numer_pokoju,
                r.data_od,
                r.data_do,
                rach.kwota_calkowita,
                (
                    SELECT GROUP_CONCAT(g.nazwisko || ' ' || g.imie || ' (tel. ' || COALESCE(g.telefon, '-') || ')', '; ')
                    FROM rezerwacja_gosc rg
                    JOIN gosc g ON rg.id_goscia = g.id_goscia
                    WHERE rg.id_rezerwacji = rach.id_rezerwacji
                ) AS dane_gosci
            FROM rachunek rach
            JOIN rezerwacja r ON rach.id_rezerwacji = r.id_rezerwacji
            JOIN pokoj p ON r.id_pokoju = p.id_pokoju
            WHERE rach.status_platnosci = 'NIEOPŁACONY'
            ORDER BY rach.kwota_calkowita DESC
        """
        rows = fetch_all(query)
        headers = ["ID Rachunku", "Nr Rezerwacji", "Pokój", "Pobyt od - do", "Zaległa kwota", "Goście (dane kontaktowe)"]
        self.fill_table(headers, rows, [
            lambda r: str(r["id_rachunku"]),
            lambda r: f"#{r['id_rezerwacji']}",
            lambda r: str(r["numer_pokoju"]),
            lambda r: f"{r['data_od']} do {r['data_do']}",
            lambda r: f"{float(r['kwota_calkowita']):.2f} zł",
            lambda r: r["dane_gosci"] or "Brak przypisanych gości"
        ])

    def report_services_popularity(self):
        """Raport 4: Popularność usług dodatkowych."""
        self.label_desc.setText("Statystyka zamawianych usług hotelowych (np. parking, masaż, śniadanie) oraz wygenerowany przez nie obrót.")
        query = """
            SELECT 
                u.nazwa_uslugi,
                u.cena,
                COUNT(ru.id_rezerwacji) AS liczba_zamowien,
                COALESCE(SUM(u.cena), 0.0) AS laczny_przychod_z_uslugi
            FROM usluga u
            LEFT JOIN rezerwacja_usluga ru ON u.id_uslugi = ru.id_uslugi
            GROUP BY u.id_uslugi, u.nazwa_uslugi, u.cena
            ORDER BY liczba_zamowien DESC, laczny_przychod_z_uslugi DESC
        """
        rows = fetch_all(query)
        headers = ["Nazwa usługi", "Cena jednostkowa", "Liczba zamówień", "Łączny obrót z usługi"]
        self.fill_table(headers, rows, [
            lambda r: r["nazwa_uslugi"],
            lambda r: f"{float(r['cena']):.2f} zł",
            lambda r: str(r["liczba_zamowien"]),
            lambda r: f"{float(r['laczny_przychod_z_uslugi']):.2f} zł"
        ])

    def fill_table(self, headers, rows, extractors):
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(rows))

        for row_idx, row in enumerate(rows):
            for col_idx, extractor in enumerate(extractors):
                item = QTableWidgetItem(extractor(row))
                self.table.setItem(row_idx, col_idx, item)
