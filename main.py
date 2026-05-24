import sys
import requests
from collections import defaultdict
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QLabel, QTableWidget, QTableWidgetItem,
    QTabWidget, QMessageBox
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont

API_KEY = "83d1652358b8a927f3db9e54bcb4bd2a"


# Stažení dat v samostatném vlákně, aby GUI nezamrzlo
class FetchThread(QThread):
    done = Signal(dict)
    error = Signal(str)

    def __init__(self, city):
        super().__init__()
        self.city = city

    def run(self):
        try:
            r = requests.get(
                "https://api.openweathermap.org/data/2.5/forecast",
                params={"q": self.city, "appid": API_KEY, "units": "metric", "lang": "cz"},
                timeout=10
            )
            r.raise_for_status()
            self.done.emit(r.json())
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Počasí")
        self.setMinimumSize(750, 500)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)

        # --- Řádek s vyhledáváním ---
        search_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Zadej město...")
        self.input.setText("Praha")
        self.input.setFixedHeight(35)
        self.input.returnPressed.connect(self.hledat)

        self.btn = QPushButton("Hledat")
        self.btn.setFixedHeight(35)
        self.btn.clicked.connect(self.hledat)

        search_row.addWidget(self.input)
        search_row.addWidget(self.btn)
        layout.addLayout(search_row)

        # --- Název města ---
        self.city_label = QLabel("")
        self.city_label.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(self.city_label)

        # --- Záložky pro dny ---
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Načti hned při startu
        self.hledat()

    def hledat(self):
        city = self.input.text().strip()
        if not city:
            return
        self.btn.setEnabled(False)
        self.btn.setText("Načítám...")

        self.thread = FetchThread(city)
        self.thread.done.connect(self.zobraz)
        self.thread.error.connect(self.ukaz_chybu)
        self.thread.start()

    def zobraz(self, data):
        self.btn.setEnabled(True)
        self.btn.setText("Hledat")

        self.city_label.setText(f"{data['city']['name']}, {data['city']['country']}")

        # Rozdělení po dnech
        grouped = defaultdict(list)
        for item in data["list"]:
            day = item["dt_txt"].split(" ")[0]
            grouped[day].append(item)

        self.tabs.clear()

        for datum, zaznamy in list(grouped.items())[:7]:
            tabulka = QTableWidget()
            tabulka.setColumnCount(7)
            tabulka.setHorizontalHeaderLabels(
                ["Čas", "Teplota", "Pocitová", "Vlhkost", "Vítr (m/s)", "Popis", "Srážky"]
            )
            tabulka.setRowCount(len(zaznamy))
            tabulka.verticalHeader().setVisible(False)
            tabulka.setEditTriggers(QTableWidget.NoEditTriggers)
            tabulka.setAlternatingRowColors(True)
            tabulka.horizontalHeader().setStretchLastSection(True)

            for i, z in enumerate(zaznamy):
                cas = z["dt_txt"].split(" ")[1][:5]
                temp = f"{z['main']['temp']:.1f} °C"
                feels = f"{z['main']['feels_like']:.1f} °C"
                humidity = f"{z['main']['humidity']} %"
                wind = f"{z['wind']['speed']:.1f}"
                desc = z["weather"][0]["description"]
                rain = z.get("rain", {}).get("3h", 0)
                rain_str = f"{rain:.1f} mm" if rain else "—"

                for j, hodnota in enumerate([cas, temp, feels, humidity, wind, desc, rain_str]):
                    item = QTableWidgetItem(hodnota)
                    item.setTextAlignment(Qt.AlignCenter)
                    tabulka.setItem(i, j, item)

            tabulka.resizeColumnsToContents()
            self.tabs.addTab(tabulka, datum)

    def ukaz_chybu(self, msg):
        self.btn.setEnabled(True)
        self.btn.setText("Hledat")
        QMessageBox.warning(self, "Chyba", msg)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())