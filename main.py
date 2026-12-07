import sys
from PyQt6.QtWidgets import QApplication
from ui.dashboard import EcoSchedWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("EcoSched")
    window = EcoSchedWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
