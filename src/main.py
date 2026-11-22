import sys
import os

# Dodanie katalogu głównego projektu do ścieżki Pythona
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import QApplication
from src.ui.main_window import MainWindow
from src.db import ensure_database_ready


def main():
    # Upewnienie się, że baza danych i widoki są zainicjalizowane
    ensure_database_ready()

    app = QApplication(sys.argv)
    
    # Prosty styl globalny aplikacji
    app.setStyle("Fusion")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
