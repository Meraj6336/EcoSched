import sys
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from ui.dashboard import EcoSchedWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("EcoSched")
    icon_path = Path(__file__).resolve().parent / "ui" / "ecosched.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    window = EcoSchedWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
